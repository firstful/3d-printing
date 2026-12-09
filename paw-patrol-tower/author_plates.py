#!/usr/bin/env python3
"""Author a multi-plate, single-color-per-plate 3MF directly.
Plate grid convention (derived from Bambu arrange output):
  plate n (1-based): col=(n-1)%2, row=(n-1)//2, cell origin=(col*256, -row*256)
"""
import os, shutil, pickle, zipfile, uuid, numpy as np, trimesh
from xml.etree import ElementTree as ET
from analysis import BYNAME, load_mesh, BASE

OUT='build/out3mf'
NS='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'

COLOR={'K30':1,'K31':2,'K32':3,'K33':3,'K24':2,'K6':2,'K27':2,'K26':2,'K28':2}
OBJID={'K28':18,'K26':16,'K27':14,'K33':8,'K31':4,'K24':10,'K32':6,'K6':12,'K30':2}

# plate plan: list of (plate_num, [part names], extruder)
PLATES=[(1,['K26'],2),(2,['K28'],2),(3,['K24'],2),(4,['K6'],2),
        (5,['K27'],2),(6,['K31'],2),(7,['K30'],1),(8,['K32'],3),
        (9,['K33'],3),(10,['__DOWELS__'],1)]
MARGIN=3.0

def parse_tf(s):
    m=[float(x) for x in s.split()]
    T=np.eye(4); T[:3,0]=m[0:3];T[:3,1]=m[3:6];T[:3,2]=m[6:9];T[:3,3]=m[9:12]
    return T

def tf_str(T):
    m=list(T[:3,:3].reshape(-1))+list(T[:3,3])
    return ' '.join(f'{v:.8g}' for v in m)

def cell_origin(plate):
    col=(plate-1)%2; row=(plate-1)//2
    return np.array([col*256.0, -row*256.0, 0.0])

def main():
    dr=pickle.load(open('build/drilled.pkl','rb'))
    drilled=dr['drilled']; dowels=dr['dowels']; RD=dr['rd']
    # original build transforms (rotation per object)
    root=ET.parse(os.path.join(BASE,'3D/3dmodel.model')).getroot()
    build=root.find(NS+'build')
    Rot={int(it.get('objectid')):parse_tf(it.get('transform'))[:3,:3].copy() for it in build}

    # ---- load / orient / place each part ----
    placements={}   # name -> (name, R, localV, localF, T)
    for plate,names,ext in PLATES:
        for name in names:
            if name=='__DOWELS__': continue
            _,fname,e,off=BYNAME[name]; oid=OBJID[name]
            if name in drilled:
                m=drilled[name]; V=m.vertices-np.array(off); F=m.faces
            else:
                V,F,P=load_mesh(fname)
            R=Rot[oid]
            printed=V@R.T
            mn=printed.min(0); mx=printed.max(0)
            # center footprint on plate bed
            txy=np.array([ (256.0-(mx[0]-mn[0]))/2 - mn[0],
                           (256.0-(mx[1]-mn[1]))/2 - mn[1] ])
            T=np.eye(4); T[:3,:3]=R
            T[:3,3]=cell_origin(plate)+np.array([txy[0],txy[1],-mn[2]])
            placements[name]=(R,V,F,T)
            fp=(mx[0]-mn[0], mx[1]-mn[1])
            print(f"plate {plate:2d} {name:4s} ext{ext} footprint {fp[0]:6.1f}x{fp[1]:6.1f} "
                  f"{'FITS' if max(fp)<=256-2*MARGIN else 'TOO BIG'}")

    # ---- dowels mesh (Z-standing row, centered) ----
    cyls=[]; x=0.0; lens=[]
    for c in dowels:
        L=float(c.extents.max()); lens.append(L)
        cy=trimesh.creation.cylinder(radius=RD,height=L,sections=48)
        cy.apply_translation([x,0,L/2]); cyls.append(cy); x+=2*RD+4
    dow=trimesh.util.concatenate(cyls)
    dw= dow.bounds; shift=np.array([-(dw[0,0]+dw[1,0])/2, -(dw[0,1]+dw[1,1])/2, 0])
    dow.apply_translation(shift)
    dw=dow.bounds
    T=np.eye(4)
    T[:3,3]=cell_origin(10)+np.array([(256-(dw[1,0]-dw[0,0]))/2-dw[0,0],
                                      (256-(dw[1,1]-dw[0,1]))/2-dw[0,1], -dw[0,2]])
    placements['__DOWELS__']=(np.eye(3), dow.vertices, dow.faces, T)
    print(f"plate 10 dowels ext1 footprint {(dw[1,0]-dw[0,0]):.1f}x{(dw[1,1]-dw[0,1]):.1f} lens={[round(l,1) for l in lens]}")

    # ---- rewrite object model files (local coords) ----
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

    if os.path.exists(OUT): shutil.rmtree(OUT)
    shutil.copytree(BASE,OUT)
    for name,(oid,fname,e,off) in BYNAME.items():
        R,V,F,T=placements[name]
        iid=ET.parse(os.path.join(BASE,'3D/Objects',fname)).getroot().find('.//'+NS+'object').get('id')
        write_obj(os.path.join(OUT,'3D/Objects',fname),iid,V,F,str(uuid.uuid4()))
    # dowels object file
    write_obj(os.path.join(OUT,'3D/Objects/object_dowels.model'),19,placements['__DOWELS__'][1],placements['__DOWELS__'][2],str(uuid.uuid4()))

    # ---- 3dmodel.model: add dowels object + rewrite build items ----
    dm=ET.parse(os.path.join(BASE,'3D/3dmodel.model')).getroot()
    # register namespaces
    ET.register_namespace('', 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02')
    ET.register_namespace('p','http://schemas.microsoft.com/3dmanufacturing/production/2015/06')
    ET.register_namespace('BambuStudio','http://schemas.bambulab.com/package/2021')
    res=dm.find(NS+'resources')
    o20=ET.SubElement(res,NS+'object',{'id':'20','p:UUID':str(uuid.uuid4()),'type':'model'})
    comps=ET.SubElement(o20,NS+'components')
    ET.SubElement(comps,NS+'component',{'p:path':'/3D/Objects/object_dowels.model','objectid':'19','p:UUID':str(uuid.uuid4()),'transform':'1 0 0 0 1 0 0 0 1 0 0 0'})
    # build items
    b=dm.find(NS+'build')
    for it in list(b): b.remove(it)
    name2oid={n:OBJID[n] for n in OBJID}
    def add_item(objid,T):
        ET.SubElement(b,NS+'item',{'objectid':str(objid),'p:UUID':str(uuid.uuid4()),'transform':tf_str(T),'printable':'1'})
    for plate,names,ext in PLATES:
        for name in names:
            if name=='__DOWELS__': add_item(20,placements['__DOWELS__'][3])
            else: add_item(OBJID[name],placements[name][3])
    ET.ElementTree(dm).write(os.path.join(OUT,'3D/3dmodel.model'),encoding='UTF-8',xml_declaration=True)
    # convert self-closing item style is fine

    # ---- rels: add dowels ----
    rp=os.path.join(OUT,'3D/_rels/3dmodel.model.rels')
    rt=ET.parse(rp).getroot()
    nsr='{http://schemas.openxmlformats.org/package/2006/relationships}'
    ET.SubElement(rt,nsr+'Relationship',{'Target':'/3D/Objects/object_dowels.model','Id':'rel-10','Type':'http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'})
    ET.ElementTree(rt).write(rp,encoding='UTF-8',xml_declaration=True)

    # ---- model_settings: extruders + plates + dowels object ----
    ms=ET.parse(os.path.join(OUT,'Metadata/model_settings.config')).getroot()
    id2name={v:k for k,v in OBJID.items()}
    for o in ms.findall('object'):
        oid=int(o.get('id'))
        if oid in id2name:
            nm=id2name[oid]
            for md in o.findall('metadata'):
                if md.get('key')=='extruder': md.set('value',str(COLOR[nm]))
    # add dowels object entry
    od=ET.SubElement(ms,'object',{'id':'20'})
    for k,val in [('name','Dowels'),('extruder','1'),('face_count',str(len(placements['__DOWELS__'][2])))]:
        ET.SubElement(od,'metadata',{'key':k,'value':val})
    p=ET.SubElement(od,'part',{'id':'19','subtype':'normal_part'})
    for k,val in [('name','Dowels'),('matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'),('source_object_id','19'),('source_volume_id','0')]:
        ET.SubElement(p,'metadata',{'key':k,'value':val})
    # remove old plates
    for pl in list(ms.findall('plate')): ms.remove(pl)
    asm=ms.find('assemble')
    def make_plate(pid,items):
        pe=ET.Element('plate')
        for k,val in [('plater_id',str(pid)),('plater_name',''),('locked','false'),('filament_map_mode','Auto For Flush'),('filament_maps','1 1 1 1'),('filament_volume_maps','0 0 0 0')]:
            ET.SubElement(pe,'metadata',{'key':k,'value':val})
        for oid,ident in items:
            mi=ET.SubElement(pe,'model_instance')
            ET.SubElement(mi,'metadata',{'key':'object_id','value':str(oid)})
            ET.SubElement(mi,'metadata',{'key':'instance_id','value':'0'})
            ET.SubElement(mi,'metadata',{'key':'identify_id','value':str(ident)})
        return pe
    ident=360
    for plate,names,ext in PLATES:
        items=[]
        for name in names:
            oid=20 if name=='__DOWELS__' else OBJID[name]
            items.append((oid,ident)); ident+=1
        ms.insert(list(ms).index(asm) if asm is not None else len(ms), make_plate(plate,items))
    ET.ElementTree(ms).write(os.path.join(OUT,'Metadata/model_settings.config'),encoding='UTF-8',xml_declaration=True)

    # ---- zip ----
    zpath='build/tower_plate_color.3mf'
    if os.path.exists(zpath): os.remove(zpath)
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for d,_,files in os.walk(OUT):
            for fn in files:
                pth=os.path.join(d,fn); z.write(pth,os.path.relpath(pth,OUT))
    print("wrote",zpath,os.path.getsize(zpath))

if __name__=='__main__': main()
