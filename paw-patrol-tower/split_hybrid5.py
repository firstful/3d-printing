"""Final builder v5: score candidates by FULL-PART ray shorts via localised full-part trials.
Per canonical cycle: tentatively build each participating part with candidate for this cycle (others fan), ray-shorts full part, sum. Pick min (rays, area).
Cycles <= ~12 per object; trials = cycles*candidates*participants builds+raycasts. Cache parts.
For 43 big loops DP build 82s in python DP (old slow DP) - new dp_constrained_fast is vectorized (build 11s incl scoring in v4). Trials multiply cost: cap by only scoring cycles where fan/dp differ in (hits proxy): first compute cheap tri-tri hits correctly (no index exclusion, cap+patch and cap+cap with proper pairs) to shortlist; if tie/zero both, use area.
Actually simpler: score = full-part rays but only for cycles with n>=8 or area diff >10%. Small cycles area diff negligible.
Sharing: choice per canonical cycle shared across participants (same triangulation mirrored).
Junction/unmatched cycles: forced fan (telescoping) - but 46 NONE rays=76 came mostly from matched 21-loop DP (score 61 local) + fan loops. Forced-fan unmatched loops (3-loop fan area 1511 degenerate?) - check after.
"""
import numpy as np, trimesh, zipfile, sys, time, os, json
sys.path.insert(0,'/mnt/raid_store/3mf_color_split'); sys.path.insert(0,'/mnt/raid_store/3mf_color_split/pawpatrol'); sys.path.insert(0,'/tmp')
from split_exact import parse_obj_model, directed_loops, split_self_touching, try_repair_orig, bad_edge_count, component_centroids
from collections import Counter, defaultdict
exec(open('/tmp/test_hybrid.py').read().split("def build_hybrid")[0].split("if __name__")[0])
exec(open('/tmp/test_earclip.py').read().split("def build(")[0].split("z=zipfile")[0])

def ray_shorts(m, thresh=0.05, n=28):
    total=0
    for axis in range(3):
        lo,hi=m.bounds
        others=[i for i in range(3) if i!=axis]
        grids=[np.linspace(lo[ax]+(hi[ax]-lo[ax])*0.02, hi[ax]-(hi[ax]-lo[ax])*0.02, n) for ax in others]
        origins=[]; dirs=[]
        d=np.zeros(3); d[axis]=1.0
        for a in grids[0]:
            for b in grids[1]:
                o=np.zeros(3); o[axis]=lo[axis]-5.0; o[others[0]]=a; o[others[1]]=b
                origins.append(o); dirs.append(d)
        origins=np.array(origins); dirs=np.array(dirs)
        loc,ray_idx,tri_idx=m.ray.intersects_location(ray_origins=origins,ray_directions=dirs,multiple_hits=True)
        if len(loc)==0: continue
        dists=(loc-origins[ray_idx])[:,axis]
        by=defaultdict(list)
        for r,dd in zip(ray_idx,dists): by[int(r)].append(float(dd))
        for r,lst in by.items():
            lst.sort()
            for i in range(0,len(lst)-1,2):
                if lst[i+1]-lst[i] < thresh: total+=1
    return total

def pymeshfix_cap_faces(V,loop,cen):
    import pymeshfix
    from scipy.spatial import cKDTree
    n=len(loop)
    verts=np.vstack([V[loop],cen.reshape(1,3)])
    faces=np.array([[n,i,(i+1)%n] for i in range(n)],dtype=int)
    fixer=pymeshfix.MeshFix(verts.copy(),faces.copy())
    fixer.repair(joincomp=False, remove_smallest_components=False)
    pv=np.asarray(fixer.points); pf=np.asarray(fixer.faces)
    if len(pf)==0: return None
    targets=np.vstack([V[loop],cen.reshape(1,3)])
    tree=cKDTree(targets)
    d,idx=tree.query(pv)
    if d.max()>1e-3: return None
    gmap=[loop[j] if j<n else -1 for j in idx]
    caps=[]
    for f in pf:
        g=[gmap[int(i)] for i in f]
        if len(set(g))<3: continue
        caps.append(g)
    # validate manifold contribution
    ef=Counter()
    for f in caps:
        for k in range(3): ef[tuple(sorted((f[k],f[(k+1)%3])))]+=1
    loopedges=set(tuple(sorted((loop[i],loop[(i+1)%n]))) for i in range(n))
    for e,c in ef.items():
        if e in loopedges:
            if c!=1: return None
        elif c!=2: return None
    if set(ef.keys()) & loopedges != loopedges: return None
    if len(set(tuple(sorted(f)) for f in caps))!=len(caps): return None
    return caps

def build_final5(V,tris_r,cols_r):
    uniq=sorted(set(cols_r)); fc=np.array([uniq.index(c) for c in cols_r])
    find_c,compcen_c=component_centroids(V,tris_r,fc)
    interior={}; orig_by={}; origdir_by={}
    for ci in range(len(uniq)):
        fidx=[i for i,x in enumerate(fc) if int(x)==ci]
        orig=[[int(tris_r[fi][0]),int(tris_r[fi][1]),int(tris_r[fi][2])] for fi in fidx]
        orig_by[ci]=orig
        od=set()
        for a,b,c in orig:
            od.add((a,b)); od.add((b,c)); od.add((c,a))
        origdir_by[ci]=od
        ef=Counter()
        for fi in fidx:
            tri=tris_r[fi]
            for k in range(3):
                a=int(tri[k]); b=int(tri[(k+1)%3]); ef[tuple(sorted((a,b)))]+=1
        interior[ci]={e for e,c in ef.items() if c>=2}
    loops_by={}
    for ci in range(len(uniq)):
        raw=directed_loops(tris_r,fc,ci)
        loops=[]
        for l in raw: loops.extend(split_self_touching(l))
        loops_by[ci]=loops
    canon_to_colors=defaultdict(set)
    for ci,loops in loops_by.items():
        for l in loops:
            key,_=canonical_cycle(l); canon_to_colors[key].add(ci)
    # candidate generation per canonical cycle (canonical faces, -1 = centroid placeholder)
    def candidates_for(key,canon):
        n=len(canon); cen=compcen_c[find_c(canon[0])]
        cands={}
        fan_faces=[[len(V),canon[i],canon[(i+1)%n]] for i in range(n)]  # placeholder len(V) = centroid index in scoring Vall
        Vall_f=np.vstack([V,cen.reshape(1,3)])
        tri=Vall_f[np.array(fan_faces)]
        fan_area=float((0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)).sum())
        cands['fan']=(fan_faces,[cen],fan_area)
        forb=set(); pos={v:i for i,v in enumerate(canon)}
        for cj in canon_to_colors.get(key,set()):
            for (a,b) in interior[cj]:
                if a in pos and b in pos: forb.add(tuple(sorted((pos[a],pos[b]))))
        pts=V[list(canon)]
        dp_idx=dp_constrained_fast(pts,forb) if n<=200 else None
        if dp_idx is not None:
            dp_faces=[[canon[i],canon[j],canon[k]] for i,j,k in dp_idx]
            tri=V[np.array(dp_faces)]
            cands['dp']=(dp_faces,[],float((0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)).sum()))
        ec_faces=triangulate_loop(V,canon)
        if ec_faces is not None:
            loopedges=set(tuple(sorted((canon[i],canon[(i+1)%n]))) for i in range(n))
            bad=False
            for f in ec_faces:
                for k in range(3):
                    ee=tuple(sorted((pos[f[k]],pos[f[(k+1)%3]])))
                    if ee in forb and tuple(sorted((f[k],f[(k+1)%3]))) not in loopedges: bad=True
            if not bad:
                tri=V[np.array(ec_faces)]
                cands['earclip']=(ec_faces,[],float((0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)).sum()))
        pm=pymeshfix_cap_faces(V,canon,cen)
        if pm is not None:
            pm_faces=[[len(V) if x==-1 else x for x in f] for f in pm]
            tri=Vall_f[np.array(pm_faces)]
            cands['pymeshfix']=(pm_faces,[cen],float((0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)).sum()))
        return cands
    # instantiate helper: given ci, loop, candidate (faces_canonical, extra) -> faces in Vall(ci) indices (verts = V + appended centroids in order)
    def instantiate(ci,loop,kind,faces_can,extra,canon,verts):
        orig_dir=origdir_by[ci]
        loopset=set(tuple(sorted((loop[i],loop[(i+1)%len(loop)]))) for i in range(len(loop)))
        def bconf(cand):
            nn=0
            for tri in cand:
                for k in range(3):
                    e=(tri[k],tri[(k+1)%3])
                    if e in orig_dir and tuple(sorted(e)) in loopset: nn+=1
            return nn
        if kind in ('fan','pymeshfix'):
            cidx=len(verts); verts.append(extra[0].copy()+0.001*np.array([1.0,0.37,0.61]))
            faces_i=[[cidx if x==len(V) else x for x in f] for f in faces_can]
        else:
            pos={v:i for i,v in enumerate(canon)}
            seq=[pos[v] for v in loop]; nn=len(loop)
            diffs=[(seq[(i+1)%nn]-seq[i])%nn for i in range(nn)]
            faces_i=[[t[0],t[2],t[1]] for t in faces_can] if all(d==nn-1 for d in diffs) else [list(t) for t in faces_can]
        rev=[[t[0],t[2],t[1]] for t in faces_i]
        return faces_i if bconf(faces_i)<=bconf(rev) else rev
    def build_part(ci, choice_map):
        verts=[v.copy() for v in V]
        caps=[]
        for loop in loops_by[ci]:
            key,canon=canonical_cycle(loop)
            kind,faces_can,extra = choice_map[key]
            caps.extend(instantiate(ci,loop,kind,faces_can,extra,canon,verts))
        Vall=np.array(verts,float)
        m=trimesh.Trimesh(vertices=Vall,faces=np.array(orig_by[ci]+caps,dtype=int),process=False)
        try: trimesh.repair.fix_normals(m)
        except Exception: pass
        return m,caps,Vall
    # initial choice: fan everywhere (exact telescoping baseline)
    all_keys=[]
    for ci,loops in loops_by.items():
        for l in loops:
            k,_=canonical_cycle(l)
            if k not in all_keys: all_keys.append(k)
    cand_cache={}
    def cand_for(key):
        if key not in cand_cache:
            _,canon=canonical_cycle(list(key)) if False else (key,list(key))
            cand_cache[key]=candidates_for(key,canon)
        return cand_cache[key]
    choice_map={}
    for key in all_keys:
        cands=cand_for(key)
        # fan is always available
        choice_map[key]=('fan',cands['fan'][0],cands['fan'][1])
    # greedy per-cycle improvement by full-part rays (only matched cycles; unmatched forced fan)
    for key in all_keys:
        participants=sorted(canon_to_colors.get(key,set()))
        if len(participants)<=1: continue
        cands=cand_for(key)
        if len(cands)<=1: continue
        # baseline score
        def total_rays(choice_map_try):
            tot=0; ok=True
            for cj in participants:
                m,_,_=build_part(cj,choice_map_try)
                if not m.is_watertight: return 10**9
                tot+=ray_shorts(m)
            return tot
        best_kind='fan'; best_rs=total_rays(choice_map); best_area=cands['fan'][2]
        for cname,(faces_c,extra,area) in cands.items():
            if cname=='fan': continue
            trial=dict(choice_map); trial[key]=(cname,faces_c,extra)
            rs=total_rays(trial)
            if (rs,area) < (best_rs,best_area):
                best_rs,best_area,best_kind=rs,area,cname
        if best_kind!='fan':
            choice_map[key]=(best_kind,cands[best_kind][0],cands[best_kind][1])
    # final build
    results={}
    for ci,col in enumerate(uniq):
        m,caps,Vall=build_part(ci,choice_map)
        if caps:
            tri=Vall[np.array(caps)]
            ca=float((0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)).sum())
        else: ca=0.0
        log=[]
        for loop in loops_by[ci]:
            key,_=canonical_cycle(loop)
            log.append((len(loop),choice_map[key][0]))
        results[col]=(m,caps,log,ca)
    return results

if __name__=='__main__':
    z=zipfile.ZipFile('/mnt/raid_store/3mf_color_split/pawpatrol/source.3mf')
    outdir='/mnt/raid_store/3mf_color_split/pawpatrol/exact_split_v3'
    os.makedirs(outdir,exist_ok=True)
    all_stats=[]
    for name in ['object_7','object_6','object_32','object_41','object_46','object_48','object_43','object_8','object_9']:
        data=z.read(f'3D/Objects/{name}.model').decode('utf-8',errors='ignore')
        V,tris,cols=parse_obj_model(data)
        tris_r,cols_r,rep=try_repair_orig(V,tris,cols)
        uniq=sorted(set(cols_r))
        full=trimesh.Trimesh(vertices=V,faces=tris_r,process=False)
        ov=abs(full.volume); base_rs=ray_shorts(full)
        print(f"\n{name} orig={ov:.1f} wt={full.is_watertight} baseline_rays={base_rs} repair={rep}",flush=True)
        if len(uniq)<=1:
            full.export(os.path.join(outdir,f"{name}__{uniq[0]}.stl")); full.export(os.path.join(outdir,f"{name}__{uniq[0]}.3mf"))
            print("  single",flush=True)
            all_stats.append({"object":name,"orig_vol":ov,"baseline_rays":base_rs,"mode":"single","parts":[{"color":uniq[0],"wt":bool(full.is_watertight),"bad":bad_edge_count(full),"vol":ov,"cap_area":0.0,"ray_shorts":base_rs,"faces":len(full.faces),"file":f"{name}__{uniq[0]}.stl"}]}); continue
        t0=time.time()
        res=build_final5(V,tris_r,cols_r)
        print(f"  build={time.time()-t0:.1f}s",flush=True)
        obj={"object":name,"orig_vol":ov,"baseline_rays":base_rs,"repair":rep,"parts":[]}; s=0
        for col,(m,caps,log,ca) in res.items():
            wt=m.is_watertight; vol=float(abs(m.volume)) if wt else None
            s+=(vol or 0)
            rs=ray_shorts(m) if wt else None
            safe=col.replace('/','_')
            m.export(os.path.join(outdir,f"{name}__color_{safe}.stl")); m.export(os.path.join(outdir,f"{name}__color_{safe}.3mf"))
            print(f"  {col}: wt={wt} bad={bad_edge_count(m)} vol={vol if vol is None else round(vol,1)} capArea={ca:.1f} rays={rs} choices={log}",flush=True)
            obj["parts"].append({"color":col,"wt":wt,"bad":bad_edge_count(m),"vol":vol,"cap_area":ca,"ray_shorts":rs,"faces":len(m.faces),"file":f"{name}__color_{safe}.stl","choices":log})
        obj["sum_vol"]=s; obj["diff"]=s-ov; obj["pct"]=abs(s-ov)/ov*100 if ov else 0
        print(f"  SUM={s:.1f} diff={s-ov:.1f} ({obj['pct']:.4f}%)",flush=True)
        all_stats.append(obj)
    with open(os.path.join(outdir,'stats.json'),'w') as f: json.dump(all_stats,f,indent=2)
    print("\nDONE",flush=True)
