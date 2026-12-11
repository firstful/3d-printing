"""Final v9 = final8 but allow DP/earclip on unmatched cycles when full-object volume drift stays <0.05%.
Greedy scoring already enforces volume gate in total_score (rejects >0.05%). Remove participants<=1 skip, keep gate.
Also fix: build_part fan extra uses center_of (optimized) - already in final8. Just change skip condition.
Export to exact_split_v3 (overwrite) - but preserve v8 results? Copy v3 dir to exact_split_v3b8 backup first in main.
"""
import numpy as np, trimesh, zipfile, sys, time, os, json, shutil
sys.path.insert(0,'/mnt/raid_store/3mf_color_split'); sys.path.insert(0,'/mnt/raid_store/3mf_color_split/pawpatrol'); sys.path.insert(0,'/tmp')
# load final8 machinery without running main
import importlib.util as _ilu
_spec=_ilu.spec_from_file_location('tf8','/tmp/test_final8.py'); _tf8=_ilu.module_from_spec(_spec); _spec.loader.exec_module(_tf8)
parse_obj_model=_tf8.parse_obj_model; try_repair_orig=_tf8.try_repair_orig; bad_edge_count=_tf8.bad_edge_count; ray_shorts=_tf8.ray_shorts; weld_try=_tf8.weld_try
import importlib.util as _ilu2
_spec2=_ilu2.spec_from_file_location('tf8m','/tmp/test_final8m.py'); _tf8m=_ilu2.module_from_spec(_spec2); _spec2.loader.exec_module(_tf8m)
build_final9=_tf8m.build_final8

if __name__=='__main__':
    # backup v8 output
    srcdir='/mnt/raid_store/3mf_color_split/pawpatrol/exact_split_v3'
    bak='/mnt/raid_store/3mf_color_split/pawpatrol/exact_split_v3_fan8'
    if os.path.exists(srcdir) and not os.path.exists(bak):
        shutil.copytree(srcdir,bak)
        print(f"backed up v8 -> {bak}",flush=True)
    from split_exact import parse_obj_model, try_repair_orig, bad_edge_count
    z=zipfile.ZipFile('/mnt/raid_store/3mf_color_split/pawpatrol/source.3mf')
    outdir=srcdir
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
        res=build_final9(V,tris_r,cols_r)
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
