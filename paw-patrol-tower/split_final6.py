"""Final v6 builder: hybrid5 + loop cleaning (collapse consecutive near-duplicate verts tol 5e-4 in GEOMETRY for cap triangulation,
but emit cap tris on cleaned loop then expand: cap tri using merged representative index; boundary zero-edges (99-100) get no cap edge ->
fix by ALSO emitting degenerate connector? Instead: weld ONLY coincident pairs (dist<5e-4) globally when orig remains watertight after weld (test per object at runtime).
Objects: try weld tol 5e-4 (round 3dp? use exact distance clustering via grid hash round 3dp = 0.001mm). For 46: 99/100 differ 9.9e-5 in x -> round3: -55.551 both? -55.5508881 rounds -55.551, -55.5507889 rounds -55.551. Yes weld.
For 43: weld breaks wt -> skip weld, use unwelded hybrid5 choices (rays baseline-dominated anyway).
Scoring: full-part rays A/B per cycle as in hybrid5 (greedy), candidates fan/dp/earclip/pymeshfix(validated).
Export exact_split_v3 (overwrite) + stats.
"""
import numpy as np, trimesh, zipfile, sys, time, os, json
sys.path.insert(0,'/mnt/raid_store/3mf_color_split'); sys.path.insert(0,'/mnt/raid_store/3mf_color_split/pawpatrol'); sys.path.insert(0,'/tmp')
# reuse build_final5 machinery by exec up to build_final5 def, then custom main with weld option
src=open('/tmp/test_final5.py').read()
import importlib.util as _ilu; _spec=_ilu.spec_from_file_location('tf5','/tmp/test_final5.py'); _tf5=_ilu.module_from_spec(_spec); _spec.loader.exec_module(_tf5); build_final5=_tf5.build_final5; ray_shorts=_tf5.ray_shorts; parse_obj_model=_tf5.parse_obj_model; try_repair_orig=_tf5.try_repair_orig; bad_edge_count=_tf5.bad_edge_count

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
    if (~mask).any():
        # dropped degenerate faces whose color? keep only if dropped faces are zero-area slivers; still test wt
        pass
    m=trimesh.Trimesh(vertices=newV,faces=newT[mask],process=False)
    return newV,newT[mask],[cols[i] for i in range(len(cols)) if mask[i]],m

z=zipfile.ZipFile('/mnt/raid_store/3mf_color_split/pawpatrol/source.3mf')
outdir='/mnt/raid_store/3mf_color_split/pawpatrol/exact_split_v3'
os.makedirs(outdir,exist_ok=True)
all_stats=[]
for name in ['object_7','object_6','object_32','object_41','object_46','object_48','object_43','object_8','object_9']:
    data=z.read(f'3D/Objects/{name}.model').decode('utf-8',errors='ignore')
    V0,tris0,cols0=parse_obj_model(data)
    # weld attempt (before repair_orig? repair_orig on welded for 48; order: weld test on orig, if wt preserved use welded else raw)
    Vw,Tw,Cw,mw=weld_try(V0,tris0,cols0)
    m0=trimesh.Trimesh(vertices=V0,faces=tris0,process=False)
    use_weld = mw.is_watertight and not m0.is_watertight  # only if weld fixes? For 46 orig already wt, weld keeps wt -> use weld to remove slivers
    # Actually use weld whenever welded is watertight (46,6,7,32,41) even if orig wt; skip when weld breaks (43) or orig non-wt stays non-wt (48 pre-repair)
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
    res=build_final5(V,tris_r,cols_r)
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
