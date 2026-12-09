#!/usr/bin/env python3
"""Characterize painted accent patches: bbox, area, planarity, base plane."""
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
    print(f"\n=== {os.path.basename(f)} tris={len(F)} bbox={V.min(0).round(1)}..{V.max(0).round(1)} ===")
    for col in sorted(set(P)):
        if col=='-': continue
        sel=F[P==col]
        tri=V[sel]  # n,3,3
        cen=tri.mean(1)
        # face normals
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        ln=np.linalg.norm(n,axis=1); n=n/np.clip(ln[:,None],1e-9,None)
        area=0.5*ln
        # planarity: spread of normals
        mean_n=n.mean(0); mean_n/=np.linalg.norm(mean_n)+1e-9
        align=np.abs(n@mean_n)
        print(f"  color {col:>3}: {len(sel):5d} tris area={area.sum():8.1f}mm2 bbox {tri.reshape(-1,3).min(0).round(0)}..{tri.reshape(-1,3).max(0).round(0)}")
        print(f"      normal spread: mean_align={align.mean():.3f} min={align.min():.3f}  dominant_n={mean_n.round(2)}")
