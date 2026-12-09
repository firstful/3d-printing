#!/usr/bin/env python3
"""Build a single-color-per-part 3MF from the original.
- strips paint_color from every triangle
- assigns each part its dominant original color (yellow=1, blue=2, red=3)
- replaces the 4 drilled parts' meshes (peg holes)
Then Bambu CLI arranges it by color."""
import os, shutil, pickle, numpy as np, trimesh, uuid
from xml.etree import ElementTree as ET
from analysis import BYNAME, load_mesh, BASE

OUT='build/out3mf'
SRC=os.path.join(BASE)
NS="{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"

# part -> extruder
COLOR={'K30':1,'K31':2,'K32':3,'K33':3,'K24':2,'K6':2,'K27':2,'K26':2,'K28':2}
OBJID={'K28':18,'K26':16,'K27':14,'K33':8,'K31':4,'K24':10,'K32':6,'K6':12,'K30':2}

def inner_object_id(fname):
    root=ET.parse(os.path.join(SRC,'3D/Objects',fname)).getroot()
    return root.find('.//'+NS+'object').get('id')

def write_object_model(path, oid, V, F, uu):
    with open(path,'w') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<model unit="millimeter" xml:lang="en-US" ')
        f.write('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" ')
        f.write('xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" ')
        f.write('xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" ')
        f.write('requiredextensions="p">\n')
        f.write('<metadata name="BambuStudio:3mfVersion">1</metadata>\n')
        f.write('<resources>\n')
        f.write(f'<object id="{oid}" p:UUID="{uu}" type="model">\n<mesh>\n<vertices>\n')
        for x,y,z in V:
            f.write(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>\n')
        f.write('</vertices>\n<triangles>\n')
        for a,b,c in F:
            f.write(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n')
        f.write('</triangles>\n</mesh>\n</object>\n</resources>\n<build/>\n</model>\n')

def main():
    if os.path.exists(OUT): shutil.rmtree(OUT)
    shutil.copytree(SRC, OUT)
    dr=pickle.load(open('build/drilled.pkl','rb'))['drilled']
    for name,(oid,fname,ext,off) in BYNAME.items():
        if name in dr:
            m=dr[name]
            V=m.vertices - np.array(off)   # assembly -> local
            F=m.faces
        else:
            V,F,P=load_mesh(fname)         # local coords, paint dropped
        iid=inner_object_id(fname)
        write_object_model(os.path.join(OUT,'3D/Objects',fname), iid, V, F, str(uuid.uuid4()))
        print(f"{name}: {fname} -> {len(F)} faces, local bbox {V.min(0).round(0)}..{V.max(0).round(0)}")
    # model_settings: set extruders
    ms=ET.parse(os.path.join(OUT,'Metadata/model_settings.config')).getroot()
    for o in ms.findall('object'):
        oid=int(o.get('id'))
        name=[v[0] for v in BYNAME.values() if v[0]=={18:'K28',16:'K26',14:'K27',8:'K33',4:'K31',10:'K24',6:'K32',12:'K6',2:'K30'}[oid]][0]
        for md in o.findall('metadata'):
            if md.get('key')=='extruder': md.set('value',str(COLOR[name]))
            if md.get('key')=='face_count':
                md.set('value', str(len(dr[name].faces)) if name in dr else md.get('value'))
        for part in o.findall('part'):
            for md in part.findall('metadata'):
                if md.get('key')=='face_count':
                    md.set('value', str(len(dr[name].faces)) if name in dr else md.get('value'))
    ET.ElementTree(ms).write(os.path.join(OUT,'Metadata/model_settings.config'),encoding='UTF-8',xml_declaration=True)
    # zip
    import zipfile
    zpath='build/tower_singlecolor.3mf'
    if os.path.exists(zpath): os.remove(zpath)
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for d,_,files in os.walk(OUT):
            for fn in files:
                p=os.path.join(d,fn); arc=os.path.relpath(p,OUT)
                z.write(p,arc)
    print("wrote",zpath, os.path.getsize(zpath))

if __name__=='__main__': main()
