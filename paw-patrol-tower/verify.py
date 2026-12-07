#!/usr/bin/env python3
"""Independent verification of tower_final.3mf."""
import zipfile, io, numpy as np, trimesh
from xml.etree import ElementTree as ET
from analysis import BYNAME, load_mesh

CORE='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
Z='build/tower_final.3mf'
zf=zipfile.ZipFile(Z)

def load_obj_mesh(zf, path):
    root=ET.parse(zf.open(path.lstrip('/'))).getroot()
    oid=root.find('.//'+CORE+'object').get('id')
    V=[];F=[]
    for obj in root.iter(CORE+'object'):
        mesh=obj.find(CORE+'mesh')
        if mesh is None: continue
        base=len(V)
        for v in mesh.find(CORE+'vertices').findall(CORE+'vertex'):
            V.append((float(v.get('x')),float(v.get('y')),float(v.get('z'))))
        for t in mesh.find(CORE+'triangles').findall(CORE+'triangle'):
            F.append((base+int(t.get('v1')),base+int(t.get('v2')),base+int(t.get('v3'))))
    return np.array(V),np.array(F),oid

# map component path -> name
name_by_path={f'/3D/Objects/{v[1]}':n for n,v in BYNAME.items()}
drilled={'K26','K28','K24','K6'}
import pickle as _pk
_bv=_pk.load(open('build/drilled.pkl','rb')).get('base_vol',{})
print("== mesh integrity + peg holes ==")
ok=True
for path,name in name_by_path.items():
    V,F,oid=load_obj_mesh(zf,path)
    m=trimesh.Trimesh(V,F,process=True)
    vol=m.volume; pvol=_bv.get(name,vol)
    htag=''
    if name in drilled:
        htag=f"  holes_volume_removed={pvol-vol:.0f}mm3"
        if pvol-vol < 150: ok=False; htag+=' <-- NO HOLES?'
    print(f" {name:4s} faces={len(F):6d} watertight={m.is_watertight} vol={vol/1000:8.1f}cm3{htag}")
    if not m.is_watertight: ok=False
# dowels
V,F,oid=load_obj_mesh(zf,'3D/Objects/object_dowels.model')
print(f" Dowels faces={len(F)} watertight={trimesh.Trimesh(V,F).is_watertight}")
print("MESH OK" if ok else "MESH PROBLEM")

# plates / colors
r=ET.parse(zf.open('Metadata/model_settings.config')).getroot()
idn={o.get('id'):[m.get('value') for m in o.findall('metadata') if m.get('key')=='name'][0] for o in r.findall('object')}
ext={o.get('id'):[m.get('value') for m in o.findall('metadata') if m.get('key')=='extruder'][0] for o in r.findall('object')}
print("\n== plates ==")
allok=True; seen=set()
for p in r.findall('plate'):
    pid=[m.get('value') for m in p.findall('metadata') if m.get('key')=='plater_id'][0]
    objs=[mi.find("metadata[@key='object_id']").get('value') for mi in p.findall('model_instance')]
    cols={ext.get(o) for o in objs}; seen|=set(objs)
    if len(cols)>1: allok=False
    print(f" plate {pid:>2}: "+", ".join(f"{idn.get(o)}[e{ext.get(o)}]" for o in objs)+('' if len(cols)<=1 else '  MIXED'))
missing=[idn[o] for o in idn if o not in seen]
print("unplaced:",missing or "none")
print("RESULT:", "PASS - every plate one colour, all parts placed" if (allok and not missing and ok) else "FAIL")
