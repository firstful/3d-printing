#!/usr/bin/env python3
import numpy as np, trimesh, os
from analysis import BYNAME, load_mesh
from xml.etree import ElementTree as ET

BASE=os.path.join(os.path.dirname(__file__),'inspect','extracted')
# parse build items objectid -> 4x4 transform
root=ET.parse(os.path.join(BASE,'3D/3dmodel.model')).getroot()
build=root.find('{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}build')
T={}
for it in build:
    oid=int(it.get('objectid'))
    vals=[float(x) for x in it.get('transform').split()]
    M=np.eye(4)
    # 3MF/OpenSCAD style: row-major 4x3? transform has 12 numbers = 3x4
    # layout: m00 m01 m02 m10 m11 m12 m20 m21 m22 tx ty tz  (row-major 3x4)
    m=vals
    M[:3,0]=m[0:3]; M[:3,1]=m[3:6]; M[:3,2]=m[6:9]; M[:3,3]=m[9:12]
    T[oid]=M

# map object id -> name
idname={oid:v[0] for oid,v in BYNAME.items()} if False else {2:'K30',4:'K31',6:'K32',8:'K33',10:'K24',12:'K6',14:'K27',16:'K26',18:'K28'}
print(f"{'part':5s} {'as-printed bbox min':28s} {'max':28s} footprint")
for oid,name in idname.items():
    _,fname,ext,off=BYNAME[name]
    V,F,P=load_mesh(fname)
    m=trimesh.Trimesh(V,F,process=True)
    m.apply_transform(T[oid])
    b=m.bounds
    fp=(b[1,0]-b[0,0])*(b[1,1]-b[0,1])
    print(f"{name:5s} {str(b[0].round(1)):28s} {str(b[1].round(1)):28s} {b[1,0]-b[0,0]:.0f}x{b[1,1]-b[0,1]:.0f}")
