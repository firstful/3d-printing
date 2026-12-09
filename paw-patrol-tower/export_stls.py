#!/usr/bin/env python3
"""Export single-color STLs per part in print orientation, grouped by color."""
import os, pickle, numpy as np, trimesh
from xml.etree import ElementTree as ET
from analysis import BYNAME, load_mesh, BASE

COLOR={'K30':'yellow','K31':'blue','K32':'red','K33':'red','K24':'blue','K6':'blue','K27':'yellow','K26':'blue','K28':'blue'}
OBJID={'K28':18,'K26':16,'K27':14,'K33':8,'K31':4,'K24':10,'K32':6,'K6':12,'K30':2}
PRETTY={'K28':'Koerper28','K26':'Koerper26','K27':'Koerper27','K33':'Koerper33','K31':'Koerper31',
        'K24':'Koerper24','K32':'Koerper32','K6':'Koerper6','K30':'Koerper30'}
NS='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
ROOT='build/stls'

def parse_tf(s):
    m=[float(x) for x in s.split()]; T=np.eye(4)
    T[:3,0]=m[0:3];T[:3,1]=m[3:6];T[:3,2]=m[6:9];T[:3,3]=m[9:12]; return T

def main():
    dr=pickle.load(open('build/drilled.pkl','rb')); drilled=dr['drilled']; dowels=dr['dowels']; RD=dr['rd']
    root=ET.parse(os.path.join(BASE,'3D/3dmodel.model')).getroot()
    Rot={int(it.get('objectid')):parse_tf(it.get('transform'))[:3,:3] for it in root.find(NS+'build')}
    for c in ['blue','yellow','red']: os.makedirs(os.path.join(ROOT,c),exist_ok=True)
    for name,(_,fname,ext,off) in BYNAME.items():
        if name in drilled: V=drilled[name].vertices-np.array(off); F=drilled[name].faces
        else: V,F,_=load_mesh(fname)
        m=trimesh.Trimesh(V,F,process=True)
        if not m.is_volume:
            comps=m.split(only_watertight=False)
            keep=[c for c in comps if c.is_watertight and abs(c.volume)>1.0]
            m=trimesh.util.concatenate(keep)
        m.apply_transform(rot4(Rot[OBJID[name]]))
        m.apply_translation([-m.centroid[0],-m.centroid[1],-m.bounds[0,2]])
        fn=os.path.join(ROOT,COLOR[name],PRETTY[name]+'.stl')
        m.export(fn)
        print(f"{fn}  {len(m.faces)}f  {m.bounds[1]-m.bounds[0]}")
    # dowels
    cyls=[]
    for c in dowels:
        L=float(c.extents.max()); cy=trimesh.creation.cylinder(radius=RD,height=L,sections=48)
        cyls.append(cy)
    dw=trimesh.util.concatenate(cyls)
    dw.apply_translation([-(dw.bounds[0,0]+dw.bounds[1,0])/2,-(dw.bounds[0,1]+dw.bounds[1,1])/2,-dw.bounds[0,2]])
    os.makedirs(os.path.join(ROOT,'red'),exist_ok=True)
    dw.export(os.path.join(ROOT,'red','Dowels.stl'))
    print("whichever", os.path.join(ROOT,'red','Dowels.stl'))

def rot4(R):
    T=np.eye(4); T[:3,:3]=R; return T

if __name__=='__main__': main()
