#!/usr/bin/env python3
import sys, os, glob, itertools
import numpy as np
import trimesh
from xml.etree import ElementTree as ET
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"

names = {
 'object_48.model':'K28','object_46.model':'K26','object_43.model':'K27',
 'object_9.model':'K33','object_7.model':'K31','object_32.model':'K24',
 'object_41.model':'K32','object_6.model':'K6','object_8.model':'K30'}
off = {'K28':(-245.0,-229.98,50),'K26':(-9.55,-229.99,50),'K27':(43.80,0.03,-0.006),
 'K33':(-257.74,-224.18,696.99),'K31':(-170.0,-190.0,260.5),'K24':(-198.03,-205.08,353.78),
 'K32':(148.67,-192.22,687.19),'K6':(-40.53,-205.06,353.65),'K30':(115.45,-185.0,260.5)}

def load(path):
    root = ET.parse(path).getroot()
    V=[]; F=[]
    for obj in root.iter(NS+"object"):
        mesh = obj.find(NS+"mesh")
        if mesh is None: continue
        base = len(V)
        for v in mesh.find(NS+"vertices").findall(NS+"vertex"):
            V.append((float(v.get('x')),float(v.get('y')),float(v.get('z'))))
        for t in mesh.find(NS+"triangles").findall(NS+"triangle"):
            F.append((base+int(t.get('v1')),base+int(t.get('v2')),base+int(t.get('v3'))))
    return np.array(V,float), np.array(F,int)

base = sys.argv[1] if len(sys.argv)>1 else '.'
meshes={}
for f in glob.glob(os.path.join(base,'3D/Objects/*.model')):
    n=names[os.path.basename(f)]
    V,F=load(f); V=V+np.array(off[n])
    m=trimesh.Trimesh(vertices=V,faces=F,process=True,validate=False)
    meshes[n]=m
    print(f"{n}: watertight={m.is_watertight} vol={m.volume/1000:9.1f} cm3 faces={len(m.faces)}")
    print(f"    bbox min={m.bounds[0].round(1)} max={m.bounds[1].round(1)}")

print("\n=== pairwise proximity (triangle surface sampling) ===")
samples={n: m.sample(4000) for n,m in meshes.items()}
from scipy.spatial import cKDTree
for a,b in itertools.combinations(sorted(meshes),2):
    A=meshes[a]; B=meshes[b]
    ba=A.bounds; bb=B.bounds
    if np.any(ba[1] < bb[0]-3) or np.any(bb[1] < ba[0]-3): continue
    ta=cKDTree(samples[a]); d,_=ta.query(samples[b])
    tb=cKDTree(samples[b]); d2,_=tb.query(samples[a])
    near=min(d.min(),d2.min())
    if near < 6:
        print(f"{a}-{b}: near={near:6.2f}mm  A-near-B<2:{(d<2).sum():4d} B-near-A<2:{(d2<2).sum():4d}")
