"""Final builder v8: hybrid5 greedy + per-component center optimization for fan cycles.
- Weld-if-safe (round3 + drop degenerates) else unwelded; try_repair_orig for 48.
- Candidates per canonical cycle: dp / earclip / pm(validated) / fan(compCen).
- Greedy by full-part rays (matched cycles).
- Then per-component center optimization: for each boundary component, try candidate centers
  {compCen, each loop centroid in comp, medoid, bbox center} applied to ALL fan cycles in comp (shared coords, distinct indices):
  pick minimizing sum rays over participants (volume telescopes for ANY common center -> exactness preserved).
- Export exact_split_v3 (overwrite) + stats.
"""
import numpy as np, trimesh, zipfile, sys, time, os, json
sys.path.insert(0,'/mnt/raid_store/3mf_color_split'); sys.path.insert(0,'/mnt/raid_store/3mf_color_split/pawpatrol'); sys.path.insert(0,'/tmp')
from split_exact import parse_obj_model, directed_loops, split_self_touching, try_repair_orig, bad_edge_count, component_centroids
from collections import Counter, defaultdict
from scipy.spatial import cKDTree
import pymeshfix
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

def pm_cap(V,loop,cen):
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
    extras=[]; gmap=[]
    for j in range(len(pv)):
        if d[j]<=1e-3:
            gmap.append(loop[idx[j]] if idx[j]<n else -1)
        else:
            gmap.append(len(V)+len(extras)); extras.append(pv[j].copy())
    caps=[]
    for f in pf:
        g=[gmap[int(i)] for i in f]
        if len(set(g))<3: continue
        caps.append(g)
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
    return caps, extras

def build_final8(V,tris_r,cols_r):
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
    # component verts for center candidates
    ef_all=defaultdict(list)
    for fi,tri in enumerate(tris_r):
        for k in range(3):
            a=int(tri[k]); b=int(tri[(k+1)%3]); ef_all[tuple(sorted((a,b)))].append(fi)
    bedges=[ek for ek,fis in ef_all.items() if len(set(int(fc[f]) for f in fis))>1]
    compverts=defaultdict(set)
    for a,b in bedges:
        r=find_c(a); compverts[r].add(a); compverts[r].add(b)
    # center choice per component root (default compcen)
    center_of=dict(compcen_c)
    def candidates_for(key,canon):
        n=len(canon); cen=center_of[find_c(canon[0])]
        cands={}
        fan_faces=[[len(V),canon[i],canon[(i+1)%n]] for i in range(n)]
        cands['fan']=(fan_faces,[cen])
        forb=set(); pos={v:i for i,v in enumerate(canon)}
        for cj in canon_to_colors.get(key,set()):
            for (a,b) in interior[cj]:
                if a in pos and b in pos: forb.add(tuple(sorted((pos[a],pos[b]))))
        pts=V[list(canon)]
        if n<=200:
            dp_idx=dp_constrained_fast(pts,forb)
            if dp_idx is not None:
                cands['dp']=([[canon[i],canon[j],canon[k]] for i,j,k in dp_idx],[])
        ec_faces=triangulate_loop(V,canon)
        if ec_faces is not None:
            loopedges=set(tuple(sorted((canon[i],canon[(i+1)%n]))) for i in range(n))
            bad=False
            for f in ec_faces:
                for k in range(3):
                    ee=tuple(sorted((pos[f[k]],pos[f[(k+1)%3]])))
                    if ee in forb and tuple(sorted((f[k],f[(k+1)%3]))) not in loopedges: bad=True
            if not bad:
                cands['earclip']=(ec_faces,[])
        pm=pm_cap(V,canon,cen)
        if pm is not None:
            caps_pm,extras=pm
            # caps_pm: -1 centroid, >=len(V) extras (in order). Convert to Vall convention: centroid=len(V), extras offset+1
            pm_faces=[[len(V) if x==-1 else (x+1 if x>=len(V) else x) for x in f] for f in caps_pm]
            cands['pymeshfix']=(pm_faces,[cen]+list(extras))
        return cands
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
            base=len(verts); newidx={}
            for ei,ec in enumerate(extra):
                v=ec.copy()
                if ei==0: v=v+0.001*np.array([1.0,0.37,0.61])
                verts.append(v); newidx[len(V)+ei]=base+ei
            faces_i=[[newidx[x] if x>=len(V) else x for x in f] for f in faces_can]
        else:
            pos={v:i for i,v in enumerate(canon)}
            seq=[pos[v] for v in loop]; nn=len(loop)
            diffs=[(seq[(i+1)%nn]-seq[i])%nn for i in range(nn)]
            faces_i=[[t[0],t[2],t[1]] for t in faces_can] if all(d==nn-1 for d in diffs) else [list(t) for t in faces_can]
        rev=[[t[0],t[2],t[1]] for t in faces_i]
        return faces_i if bconf(faces_i)<=bconf(rev) else rev
    def build_part(ci,choice_map):
        verts=[v.copy() for v in V]
        caps=[]
        for loop in loops_by[ci]:
            key,canon=canonical_cycle(loop)
            kind,faces_can,extra=choice_map[key]
            # for fan kind, extra[0] must reflect CURRENT center_of (centers may have been optimized after cand generation)
            if kind=='fan':
                extra=[center_of[find_c(loop[0])]]
            caps.extend(instantiate(ci,loop,kind,faces_can,extra,canon,verts))
        Vall=np.array(verts,float)
        m=trimesh.Trimesh(vertices=Vall,faces=np.array(orig_by[ci]+caps,dtype=int),process=False)
        try: trimesh.repair.fix_normals(m)
        except Exception: pass
        return m,caps,Vall
    all_keys=[]; canon_of={}
    for ci,loops in loops_by.items():
        for l in loops:
            key,canon=canonical_cycle(l)
            if key not in canon_of:
                canon_of[key]=canon; all_keys.append(key)
    cand_cache={}
    def cand_for(key):
        if key not in cand_cache: cand_cache[key]=candidates_for(key,canon_of[key])
        return cand_cache[key]
    choice={}
    for key in all_keys:
        c=cand_for(key); choice[key]=('fan',c['fan'][0],c['fan'][1])
    orig_vol=abs(trimesh.Trimesh(vertices=V,faces=tris_r,process=False).volume)
    def total_score(cm):
        tot=0; volsum=0
        for cj in range(len(uniq)):
            m,_,_=build_part(cj,cm)
            if not m.is_watertight: return 10**9,0
            tot+=ray_shorts(m); volsum+=abs(m.volume)
        if orig_vol>0 and abs(volsum-orig_vol)/orig_vol>0.0005:
            return 10**9,volsum
        return tot,volsum
    def cand_area(faces_can,extra):
        Vall=np.vstack([V,np.array(extra,float)]) if extra else V
        tri=Vall[np.array(faces_can)]
        return float((0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)).sum())
    base_rs,_=total_score(choice)
    for key in sorted(all_keys,key=lambda k:-len(k)):
        participants=sorted(canon_to_colors.get(key,set()))
        if False: continue
        cands=cand_for(key)
        if len(cands)<=1: continue
        best_kind='fan'; best_rs=base_rs; best_area=cand_area(cands['fan'][0],cands['fan'][1])
        for cname,(faces_c,extra) in cands.items():
            if cname=='fan': continue
            trial=dict(choice); trial[key]=(cname,faces_c,extra)
            rs,_=total_score(trial); ar=cand_area(faces_c,extra)
            if (rs,ar)<(best_rs,best_area):
                best_rs,best_area,best_kind=rs,ar,cname
        if best_kind!='fan':
            choice[key]=(best_kind,cands[best_kind][0],cands[best_kind][1]); base_rs=best_rs
    # per-component center optimization (fan cycles only; changing center preserves telescoping volume)
    # participants per component = colors touching it
    comp_colors={}
    for key in all_keys:
        r=find_c(canon_of[key][0])
        comp_colors.setdefault(r,set()).update(canon_to_colors.get(key,set()))
    for r,parts_set in comp_colors.items():
        # only optimize if component has fan cycles
        has_fan=any(choice[k][0]=='fan' and find_c(canon_of[k][0])==r for k in all_keys)
        if not has_fan: continue
        cands_c={'compCen':compcen_c[r]}
        # each loop centroid in comp
        for key in all_keys:
            if find_c(canon_of[key][0])==r:
                cands_c[f'loop{k_size(key)}']=V[list(canon_of[key])].mean(0)
        cv=sorted(compverts.get(r,[]))
        if cv:
            cands_c['medoid']=V[min(cv,key=lambda v: np.linalg.norm(V[v]-compcen_c[r]))]
            cands_c['bboxCen']=V[cv].mean(0)  # same as compcen roughly; keep
        best_c=center_of[r]; best_rs,_=total_score(choice)
        for cname,cen in cands_c.items():
            old=center_of[r]; center_of[r]=cen
            # fan choice extras are stale (generated with old cen coords in faces? faces use placeholder len(V) + extra[0] at instantiate time via center_of override in build_part for fan kind: extra replaced. Good.
            rs,_=total_score(choice)
            if rs<best_rs:
                best_rs=rs; best_c=cen
            center_of[r]=old
        center_of[r]=best_c
    results={}
    for ci,col in enumerate(uniq):
        m,caps,Vall=build_part(ci,choice)
        if caps:
            tri=Vall[np.array(caps)]
            ca=float((0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)).sum())
        else: ca=0.0
        log=[]
        for loop in loops_by[ci]:
            key,_=canonical_cycle(loop)
            log.append((len(loop),choice[key][0]))
        results[col]=(m,caps,log,ca)
    return results

def k_size(key): return len(key)

def weld_try(V,tris,cols):
    keys={}; remap=np.empty(len(V),dtype=int); newV=[]
    for i,p in enumerate(V):
        k=tuple(np.round(p,3))
        if k not in keys:
            keys[k]=len(newV); newV.append(p.copy())
        remap[i]=keys[k]
    newV=np.array(newV,float)
    newT=remap[np.array(tris)]
    mask=np.array([len(set(map(int,t)))==3 for t in newT])
    return newV,newT[mask],[cols[i] for i in range(len(cols)) if mask[i]]

if __name__=='__main__':
    z=zipfile.ZipFile('/mnt/raid_store/3mf_color_split/pawpatrol/source.3mf')
    outdir='/mnt/raid_store/3mf_color_split/pawpatrol/exact_split_v3'
    os.makedirs(outdir,exist_ok=True)
    all_stats=[]
    for name in ['object_7','object_6','object_32','object_41','object_46','object_48','object_43','object_8','object_9']:
        data=z.read(f'3D/Objects/{name}.model').decode('utf-8',errors='ignore')
        V0,tris0,cols0=parse_obj_model(data)
        Vw,Tw,Cw=weld_try(V0,tris0,cols0)
        mw=trimesh.Trimesh(vertices=Vw,faces=Tw,process=False)
        if mw.is_watertight:
            V,tris,cols=Vw,Tw,Cw; weld_note=f"welded V{len(V0)}->{len(Vw)}"
        else:
            V,tris,cols=V0,tris0,cols0; weld_note="unwelded"
        tris_r,cols_r,rep=try_repair_orig(V,tris,cols)
        uniq=sorted(set(cols_r))
        full=trimesh.Trimesh(vertices=V,faces=tris_r,process=False)
        ov=abs(full.volume); base_rs=ray_shorts(full)
        print(f"\n{name} orig={ov:.1f} wt={full.is_watertight} baseline_rays={base_rs} weld={weld_note} repair={rep}",flush=True)
        if len(uniq)<=1:
            full.export(os.path.join(outdir,f"{name}__{uniq[0]}.stl")); full.export(os.path.join(outdir,f"{name}__{uniq[0]}.3mf"))
            print("  single",flush=True)
            all_stats.append({"object":name,"orig_vol":ov,"baseline_rays":base_rs,"weld":weld_note,"mode":"single","parts":[{"color":uniq[0],"wt":bool(full.is_watertight),"bad":bad_edge_count(full),"vol":ov,"cap_area":0.0,"ray_shorts":base_rs,"faces":len(full.faces),"file":f"{name}__{uniq[0]}.stl"}]}); continue
        t0=time.time()
        res=build_final8(V,tris_r,cols_r)
        print(f"  build={time.time()-t0:.1f}s",flush=True)
        obj={"object":name,"orig_vol":ov,"baseline_rays":base_rs,"weld":weld_note,"repair":rep,"parts":[]}; s=0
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
