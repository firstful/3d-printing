#!/usr/bin/env python3
import re, sys, glob, os
from xml.etree import ElementTree as ET

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"

def load(path):
    tree = ET.parse(path)
    root = tree.getroot()
    verts=[]
    tris=[]
    for obj in root.iter(NS+"object"):
        mesh = obj.find(NS+"mesh")
        if mesh is None: continue
        vs = mesh.find(NS+"vertices")
        for v in vs.findall(NS+"vertex"):
            verts.append((float(v.get("x")),float(v.get("y")),float(v.get("z"))))
        ts = mesh.find(NS+"triangles")
        for t in ts.findall(NS+"triangle"):
            tris.append((int(t.get("v1")),int(t.get("v2")),int(t.get("v3")), t.get("paint_color")))
    return verts,tris

for f in sorted(glob.glob(sys.argv[1] if len(sys.argv)>1 else "3D/Objects/*.model")):
    v,t = load(f)
    xs=[p[0] for p in v]; ys=[p[1] for p in v]; zs=[p[2] for p in v]
    print(f"{os.path.basename(f):20s} verts={len(v):6d} tris={len(t):6d}")
    print(f"   X {min(xs):8.2f}..{max(xs):8.2f} ({max(xs)-min(xs):7.2f})")
    print(f"   Y {min(ys):8.2f}..{max(ys):8.2f} ({max(ys)-min(ys):7.2f})")
    print(f"   Z {min(zs):8.2f}..{max(zs):8.2f} ({max(zs)-min(zs):7.2f})")
