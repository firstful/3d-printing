#!/usr/bin/env python3
"""Segment each object's mesh by paint color and report whether the
color regions are printable (watertight solids) or open surface patches."""
import sys, os, glob, numpy as np, trimesh
from xml.etree import ElementTree as ET
NS="{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"

def load(path):
    root=ET.parse(path).getroot();V=[];F=[];P=[]
    for obj in root.iter(NS+"object"):
        mesh=obj.find(NS+"mesh")
        if mesh is None: continue
        base=len(V)
        for v in mesh.find(NS+"vertices").findall(NS+"vertex"):
            V.append((float(v.get('x')),float(v.get('y')),float(v.get('z'))))
        for t in mesh.find(NS+"triangles").findall(NS+"triangle"):
            F.append((base+int(t.get('v1')),base+int(t.get('v2')),base+int(t.get('v3'))))
            P.append(t.get('paint_color') or '-')
    return np.array(V,float),np.array(F,int),np.array(P)

for f in sorted(glob.glob(sys.argv[1])):
    V,F,P=load(f)
    print(f"\n=== {os.path.basename(f)} tris={len(F)} ===")
    for col in sorted(set(P)):
        sel=F[P==col]
        # remap vertices
        used=np.unique(sel)
        remap={o:i for i,o in enumerate(used)}
        VV=V[used]; FF=np.array([[remap[a],remap[b],remap[c]] for a,b,c in sel])
        m=trimesh.Trimesh(VV,FF,process=True)
        comps=m.split(only_watertight=False)
        wt=sum(1 for c in comps if c.is_watertight)
        vol=sum(c.volume for c in comps if c.is_watertight)/1000
        print(f"  color {col:>3}: {len(sel):6d} tris  components={len(comps):4d} watertight={wt:4d} closed_vol={vol:9.2f}cm3")
