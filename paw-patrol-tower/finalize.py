#!/usr/bin/env python3
"""FINAL: build tower_final.3mf
- all parts single color (yellow=1, blue=2, red=3), paint stripped
- K26/K28/K24/K6 drilled for dowels
- K31 moved off the mixed yellow plate to its own plate (9)
- dowels added on plate 1 (red, with K32)
- original print orientations / plate positions preserved (Bambu-valid)
"""
import os, shutil, pickle, zipfile, uuid, re, numpy as np, trimesh
from xml.etree import ElementTree as ET
from analysis import BYNAME, load_mesh, BASE

WORK='build/final_pre'
NS='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
COLOR={'K30':1,'K31':2,'K32':3,'K33':3,'K24':2,'K6':2,'K27':2,'K26':2,'K28':2}
OBJID={'K28':18,'K26':16,'K27':14,'K33':8,'K31':4,'K24':10,'K32':6,'K6':12,'K30':2}
FILENAME={n:v[1] for n,v in BYNAME.items()}

def write_obj(path,iid,V,F,u):
    with open(path,'w') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n')
        f.write('<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n')
        f.write(f'<object id="{iid}" p:UUID="{u}" type="model">\n<mesh>\n<vertices>\n')
        for a,b,c in V: f.write(f'<vertex x="{a:.6f}" y="{b:.6f}" z="{c:.6f}"/>\n')
        f.write('</vertices>\n<triangles>\n')
        for a,b,c in F: f.write(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n')
        f.write('</triangles>\n</mesh>\n</object>\n</resources>\n<build/>\n</model>\n')

def main():
    if os.path.exists(WORK): shutil.rmtree(WORK)
    shutil.copytree(BASE,WORK)
    dr=pickle.load(open('build/drilled.pkl','rb'))
    drilled=dr['drilled']; dowels=dr['dowels']; RD=dr['rd']

    # 1) object meshes
    for name,(_,fname,ext,off) in BYNAME.items():
        if name in drilled:
            V=drilled[name].vertices-np.array(off); F=drilled[name].faces
        else:
            V,F,_=load_mesh(fname)
            m=trimesh.Trimesh(V,F,process=True)
            if not m.is_volume:
                # keep only real watertight solids; drop degenerate fragments
                comps=m.split(only_watertight=False)
                keep=[c for c in comps if c.is_watertight and abs(c.volume)>1.0]
                m=trimesh.util.concatenate(keep)
                V=m.vertices; F=m.faces
                print(f"  rebuilt non-watertight part {name}: kept {len(keep)} solid(s), "
                      f"watertight={m.is_watertight} vol={m.volume/1000:.1f}cm3")
        iid=ET.parse(os.path.join(BASE,'3D/Objects',fname)).getroot().find('.//'+NS+'object').get('id')
        write_obj(os.path.join(WORK,'3D/Objects',fname),iid,V,F,str(uuid.uuid4()))
    # dowels mesh: Z-standing row, base at z=0, centered on x
    cyls=[]; x=0.0
    for c in dowels:
        L=float(c.extents.max()); cy=trimesh.creation.cylinder(radius=RD,height=L,sections=48)
        cy.apply_translation([x,0,L/2]); cyls.append(cy); x+=2*RD+4
    dow=trimesh.util.concatenate(cyls)
    dup=dow.bounds; dow.apply_translation([-(dup[0,0]+dup[1,0])/2, -(dup[0,1]+dup[1,1])/2, -dup[0,2]])
    write_obj(os.path.join(WORK,'3D/Objects/object_dowels.model'),19,dow.vertices,dow.faces,str(uuid.uuid4()))

    # 2) 3dmodel.model text edits
    p=os.path.join(WORK,'3D/3dmodel.model'); s=open(p,encoding='utf-8').read()
    # move K31 (objectid 4) to free cell (2,2)
    def repl(mo):
        tag=mo.group(0); tf=re.search(r'transform="([^"]*)"',tag).group(1).split()
        tf[9]='735'; tf[10]='-515'
        return re.sub(r'transform="[^"]*"','transform="'+' '.join(tf)+'"',tag)
    s=re.sub(r'<item objectid="4"[^>]*>',repl,s,count=1)
    if 'objectid="20"' not in s:
        obj20=(f'<object id="20" p:UUID="{uuid.uuid4()}" type="model"><components>'
               f'<component p:path="/3D/Objects/object_dowels.model" objectid="19" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></components></object>\n')
        s=s.replace('</resources>',obj20+'</resources>')
        item20=f'<item objectid="20" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 128 228 0" printable="1"/>\n'
        s=s.replace('</build>',item20+'</build>')
    open(p,'w',encoding='utf-8').write(s)

    # 3) rels
    rp=os.path.join(WORK,'3D/_rels/3dmodel.model.rels'); rt=open(rp,encoding='utf-8').read()
    if 'object_dowels.model' not in rt:
        rt=rt.replace('</Relationships>','<Relationship Target="/3D/Objects/object_dowels.model" Id="rel-10" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>')
        open(rp,'w',encoding='utf-8').write(rt)

    # 4) model_settings
    mp=os.path.join(WORK,'Metadata/model_settings.config'); r=ET.parse(mp).getroot()
    id2name={v:k for k,v in OBJID.items()}
    for o in r.findall('object'):
        oid=int(o.get('id'))
        if oid in id2name:
            nm=id2name[oid]
            for md in o.findall('metadata'):
                if md.get('key')=='extruder': md.set('value',str(COLOR[nm]))
    # dowels object
    od=ET.SubElement(r,'object',{'id':'20'})
    for k,v in [('name','Dowels'),('extruder','3'),('face_count',str(len(dow.faces)))]:
        ET.SubElement(od,'metadata',{'key':k,'value':v})
    pt=ET.SubElement(od,'part',{'id':'19','subtype':'normal_part'})
    for k,v in [('name','Dowels'),('matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'),('source_object_id','19'),('source_volume_id','0')]:
        ET.SubElement(pt,'metadata',{'key':k,'value':v})
    # move K31 off plate3 -> plate9
    for pl in r.findall('plate'):
        for mi in list(pl.findall('model_instance')):
            if mi.find("metadata[@key='object_id']").get('value')=='4': pl.remove(mi)
    new9=ET.SubElement(r,'plate')
    for k,v in [('plater_id','9'),('plater_name',''),('locked','false'),('filament_map_mode','Auto For Flush'),('filament_maps','1 1 1 1'),('filament_volume_maps','0 0 0 0')]:
        ET.SubElement(new9,'metadata',{'key':k,'value':v})
    mi=ET.SubElement(new9,'model_instance')
    for k,v in [('object_id','4'),('instance_id','0'),('identify_id','999')]: ET.SubElement(mi,'metadata',{'key':k,'value':v})
    # dowels on plate1
    p1=[pl for pl in r.findall('plate') if pl.find("metadata[@key='plater_id']").get('value')=='1'][0]
    mi=ET.SubElement(p1,'model_instance')
    for k,v in [('object_id','20'),('instance_id','0'),('identify_id','998')]: ET.SubElement(mi,'metadata',{'key':k,'value':v})
    ET.ElementTree(r).write(mp,encoding='UTF-8',xml_declaration=True)

    # 5) zip
    out='build/tower_final.3mf'
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for d,_,fs in os.walk(WORK):
            for f in fs: z.write(os.path.join(d,f),os.path.relpath(os.path.join(d,f),WORK))
    print("wrote",out,os.path.getsize(out))

if __name__=='__main__': main()
