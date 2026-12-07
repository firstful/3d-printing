#!/usr/bin/env python3
import numpy as np, trimesh, os, itertools
from xml.etree import ElementTree as ET
from analysis import BYNAME, load_mesh

BASE=os.path.join(os.path.dirname(__file__),'inspect','extracted')
NS="{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
root=ET.parse(os.path.join(BASE,'3D/3dmodel.model')).getroot()

# build items: objectid -> 3x4
def parse_tf(it):
    m=[float(x) for x in it.get('transform').split()]
    T=np.eye(4); T[:3,0]=m[0:3];T[:3,1]=m[3:6];T[:3,2]=m[6:9];T[:3,3]=m[9:12]
    return T

build=root.find(NS+'build')
TB={int(it.get('objectid')):parse_tf(it) for it in build}
# assemble items
cfg=ET.parse(os.path.join(BASE,'Metadata/model_settings.config')).getroot()
TA={}
for it in cfg.iter('assemble_item'):
    TA[int(it.get('object_id'))]=parse_tf(it)

idname={2:'K30',4:'K31',6:'K32',8:'K33',10:'K24',12:'K6',14:'K27',16:'K26',18:'K28'}

def meshes(Tmap):
    M={}
    for oid,name in idname.items():
        _,fname,ext,off=BYNAME[name]
        V,F,P=load_mesh(fname)
        m=trimesh.Trimesh(V,F,process=True)
        m.apply_transform(Tmap[oid])
        M[name]=m
    return M

for label,Tmap in [('ASSEMBLE',TA),('BUILD',TB)]:
    print(f"\n===== {label} =====")
    M=meshes(Tmap)
    for n,m in M.items():
        print(f"  {n:4s} bbox {m.bounds[0].round(0)}..{m.bounds[1].round(0)}")
    print("  near pairs (<30mm surface):")
    for a,b in itertools.combinations(sorted(M),2):
        A,B=M[a],M[b]
        if np.any(A.bounds[1]<B.bounds[0]-30) or np.any(B.bounds[1]<A.bounds[0]-30):continue
        _,d,_=trimesh.proximity.closest_point(B,A.vertices[:5000])
        if d.min()<30: print(f"     {a}-{b}: {d.min():.2f}")
