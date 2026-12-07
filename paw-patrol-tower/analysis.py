#!/usr/bin/env python3
"""Canonical part data for the Paw Patrol tower 3MF.
Correct object-file -> part-name mapping is derived from
3D/3dmodel.model <component path=...> matched to
Metadata/model_settings.config object id -> name.
"""
import os, glob, itertools, numpy as np, trimesh
from xml.etree import ElementTree as ET

BASE = os.path.join(os.path.dirname(__file__), 'inspect', 'extracted')
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"

# object_id -> (name, component file, base extruder, source offset)
OBJECTS = {
  2:  ('K30', 'object_6.model',  1, (115.45078992843628, -184.99500274658203, 260.5)),
  4:  ('K31', 'object_7.model',  1, (-170.00021362304688, -189.99500274658203, 260.5)),
  6:  ('K32', 'object_8.model',  3, (148.66814041137695, -192.21852874755859, 687.19314575195312)),
  8:  ('K33', 'object_9.model',  3, (-257.73591613769531, -224.18136596679688, 696.99099731445312)),
  10: ('K24', 'object_32.model', 4, (-198.03462982177734, -205.07801818847656, 353.77899169921875)),
  12: ('K6',  'object_41.model', 4, (-40.525583267211914, -205.06344604492188, 353.64825439453125)),
  14: ('K27', 'object_43.model', 4, (43.796188354492188, 0.026754379272460938, -0.005863189697265625)),
  16: ('K26', 'object_46.model', 1, (-9.5492095947265625, -229.98999786376953, 50)),
  18: ('K28', 'object_48.model', 1, (-245.00021362304688, -229.98499298095703, 50)),
}
BYNAME = {v[0]: v for v in OBJECTS.values()}


def load_mesh(fname):
    path = os.path.join(BASE, '3D/Objects', fname)
    root = ET.parse(path).getroot()
    V=[]; F=[]; P=[]
    for obj in root.iter(NS+"object"):
        mesh = obj.find(NS+"mesh")
        if mesh is None: continue
        base = len(V)
        for v in mesh.find(NS+"vertices").findall(NS+"vertex"):
            V.append((float(v.get('x')),float(v.get('y')),float(v.get('z'))))
        for t in mesh.find(NS+"triangles").findall(NS+"triangle"):
            F.append((base+int(t.get('v1')),base+int(t.get('v2')),base+int(t.get('v3'))))
            P.append(t.get('paint_color') or '-')
    return np.array(V,float), np.array(F,int), np.array(P)


def assembled(name, local=True):
    """Mesh in assembly coordinates (local=False) or local mesh coords."""
    _, fname, ext, off = BYNAME[name]
    V,F,P = load_mesh(fname)
    if not local:
        V = V + np.array(off)
    m = trimesh.Trimesh(V,F,process=True)
    return m,P


if __name__ == '__main__':
    print(f"{'part':5s} {'vol_cm3':>8s} {'faces':>6s} {'base':>4s}  assembled bbox")
    M={}
    for name,(_,fname,ext,off) in BYNAME.items():
        m,P=assembled(name,local=False)
        M[name]=m
        b=np.vstack([m.bounds[0],m.bounds[1]])
        print(f"{name:5s} {m.volume/1000:8.1f} {len(m.faces):6d} {ext:4d}  min={m.bounds[0].round(1)} max={m.bounds[1].round(1)}")
    print("\nNearest-surface pair distances (mm):")
    for a,b in sorted(itertools.combinations(M,2)):
        A,B=M[a],M[b]
        if np.any(A.bounds[1] < B.bounds[0]-60) or np.any(B.bounds[1] < A.bounds[0]-60):
            continue
        _,d,_=trimesh.proximity.closest_point(B, A.vertices[:4000])
        print(f"   {a}-{b}: {d.min():7.2f}")
