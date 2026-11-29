"""Unexecuted original Growers geometry using existing Ward/Hydroponics helpers.

Run only in the lead's owned/capped authoring slot after site fit. Outputs remain
beside this source; never imports the old author_hydroponics (it resets Blender
at module scope), writes Assets or modifies the Unity scene.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'art/ward_masonry_kit'),str(ROOT/'art/ward_residential_greybox_20261127'),str(ROOT/'art/hydroponics_20261001')]
import ward_masonry as W
import hykit as HY
from ward_masonry import Part,Frame,fill_wall,finalize_parts,stone_tint,U,export,tri_count
from clean_geometry import clean

MATERIAL_ALIASES={}
PREVIEW={}


def box(part,lo,hi,mat,bevel=.006):
    tint=stone_tint('rough' if mat=='VH_AshlarRough' else 'ashlar') if mat.startswith('VH_Ashlar') else (.5,.5,.5)
    bid=part.new_block(tint=tint,erode=.0015)
    _,faces=part.box(lo,hi,mat,bid)
    if bevel:part.bevel_edges(list({e for f in faces.values() for e in f.edges}),bevel,1)


def fbox(part,F,a,b,y0,y1,d0,d1,mat,bevel=.006):
    bid=part.new_block(tint=(.5,.5,.5),erode=.001)
    _,faces=F.box(part,a,b,y0,y1,d0,d1,mat,bid)
    if bevel:part.bevel_edges(list({e for f in faces.values() for e in f.edges}),bevel,1)


def pitched_plate(part,x0,x1,z0,z1,y0,y1,mat,thickness=.04):
    part.hexa([(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1),
               (x0,y0+thickness,z0),(x1,y0+thickness,z0),
               (x1,y1+thickness,z1),(x0,y1+thickness,z1)],mat,
              part.new_block(tint=(.5,.5,.5),erode=.001))


def start(name,lod):
    W.set_state(lod,random.Random('growers-'+name),'Growers'+name)
    W.reset_materials();W.WEAR['ground_y']=0;W.TINT[:]=[1.01,1.0,.96]
    col=bpy.data.collections.new('GrowersDraft_'+name+'_LOD'+str(lod))
    bpy.context.scene.collection.children.link(col)
    return col,Part(name+'_Stone_LOD'+str(lod)),Part(name+'_Frame_LOD'+str(lod),False),Part(name+'_Repairs_LOD'+str(lod),False)


def audit_objects(objects):
    rows=[]
    for obj in objects:
        me=obj.data;errors=[]
        if not me.uv_layers:errors.append('missing UV')
        if any(not math.isfinite(c) for v in me.vertices for c in v.co):errors.append('nonfinite vertex')
        if any(p.material_index>=len(me.materials) for p in me.polygons):errors.append('material slot')
        rows.append({'object':obj.name,'errors':errors})
    if any(row['errors'] for row in rows):raise ValueError(rows)
    return rows


def finish(name,lod,col,parts,extras=(),kind='architecture'):
    finalize_parts(parts)
    objects=[p.build(col,ground_y=0,macro=.12,splash=.34) for p in parts if p.bm.faces]
    cleanup={o.name:clean(o) for o in objects}
    # Keep custom crop-card normals intact: no bmesh cleanup after their conversion.
    objects+=list(extras)
    checks=audit_objects(objects)
    export(objects,HERE/'staged-models'/(name+'_LOD'+str(lod)+'.glb'))
    return {'name':name,'kind':kind,'lod':lod,'triangles':tri_count(objects),'cleanup':cleanup,
            'geometry_audit':checks,'materials':sorted({m.name for o in objects for m in o.data.materials}),
            'status':'authored source only; native materials/collision/day-night/performance unverified'}


def preview_material(canonical):
    """Own preview material; canonical Unity remap is written explicitly at export."""
    if canonical in PREVIEW:return PREVIEW[canonical]
    mat=bpy.data.materials.new('GrowersPreview_'+canonical);mat.use_nodes=True;mat.use_backface_culling=False
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value=(1,1,1,1);node.inputs['Roughness'].default_value=.65
    filename='HY_CropAtlas.png' if canonical=='HY_Crop' else 'HY_ShadeCloth.png'
    path=ROOT/'art/hydroponics_20261001/textures'/filename
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=False)
    mat.node_tree.links.new(tex.outputs['Color'],node.inputs['Base Color'])
    mat.node_tree.links.new(tex.outputs['Alpha'],node.inputs['Alpha'])
    if canonical=='HY_Crop':
        normal=mat.node_tree.nodes.new('ShaderNodeTexImage')
        normal.image=bpy.data.images.load(str(path.with_name('HY_CropAtlas_Normal.png')),check_existing=False)
        valid={i.identifier for i in normal.image.colorspace_settings.bl_rna.properties['name'].enum_items}
        if 'Non-Color' not in valid:raise RuntimeError('Normal-map Non-Color profile unavailable; inspect Blender color configuration.')
        normal.image.colorspace_settings.name='Non-Color'
        mapping=mat.node_tree.nodes.new('ShaderNodeNormalMap');mapping.inputs['Strength'].default_value=.6
        mat.node_tree.links.new(normal.outputs['Color'],mapping.inputs['Color'])
        mat.node_tree.links.new(mapping.outputs['Normal'],node.inputs['Normal'])
    MATERIAL_ALIASES[mat.name]={'canonical':canonical,
                               'unity_material':'Assets/AthenHill/Art/Hydroponics/Materials/'+canonical+'.mat'}
    PREVIEW[canonical]=mat
    return mat


def cloth(col,name,bounds,y,canonical,lod):
    x0,z0,x1,z1=bounds;nx,nz=(16,8) if lod==0 else (8,4)
    vertices=[];uv=[];faces=[]
    layers=[0] if canonical=='HY_ShadeCloth' else [0,1]
    for layer in layers:
        for j in range(nz+1):
            t=j/nz
            for i in range(nx+1):
                s=i/nx;drop=.17*math.sin(math.pi*s)*math.sin(math.pi*t)
                vertices.append(U((x0+s*(x1-x0),y-.07*t-drop-.007*layer,z0+t*(z1-z0))))
                uv.append((s*(x1-x0),t*(z1-z0)))
    count=(nx+1)*(nz+1)
    for j in range(nz):
        for i in range(nx):
            a=j*(nx+1)+i;face=(a,a+nx+1,a+nx+2,a+1)
            faces.append(tuple(reversed(face)))
            if len(layers)==2:faces.append(tuple(v+count for v in face))
    # Close sheet hems with actual thickness, no global modifier/context changes.
    edges=[]
    for i in range(nx):edges.extend([(i,i+1),(nz*(nx+1)+i+1,nz*(nx+1)+i)])
    for j in range(nz):edges.extend([((j+1)*(nx+1),j*(nx+1)),(j*(nx+1)+nx,(j+1)*(nx+1)+nx)])
    if len(layers)==2:faces.extend((a,b,b+count,a+count) for a,b in edges)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    layer=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        for loop in poly.loop_indices:layer.data[loop].uv=uv[mesh.loops[loop].vertex_index]
    mesh.materials.append(preview_material(canonical) if canonical=='HY_ShadeCloth' else W.material(canonical))
    obj=bpy.data.objects.new(name,mesh);col.objects.link(obj)
    return obj


def nursery(spec,lod):
    name=spec['name'];x0,z0,x1,z1=spec['bounds_xz'];top=spec['roof_y']
    col,stone,frame,repairs=start(name,lod)
    for x in [x0+.1,x1-.1]:
        for z in [z0+.1,z1-.1]:
            box(stone,(x-.15,-.08,z-.15),(x+.15,.14,z+.15),'VH_AshlarRough')
            frame.tube([(x,.1,z),(x,top,z)],.06,'VH_Steel',8)
            frame.tube([(x,top-.8,z),(x+(.65 if x<x0+1 else -.65),top-.08,z)],.035,'WS_Deck',6)
    # No centre posts or waist belts on either open working face.
    for z in [z0+.1,z1-.1]:
        frame.tube([(x0+.1,top-.05,z),(x1-.1,top-.05,z)],.065,'VH_Steel',8)
        frame.tube([(x0+.1,top-.35,z),(x1-.1,top-.35,z)],.035,'VH_Steel',8)
        for i in range(4):
            a=x0+.1+i*(x1-x0-.2)/4;b=x0+.1+(i+1)*(x1-x0-.2)/4
            frame.tube([(a,top-.05,z),((a+b)/2,top-.35,z),(b,top-.05,z)],.025,'VH_Steel',6)
    for x in [x0+.1,(x0+x1)/2,x1-.1]:frame.tube([(x,top-.04,z0+.1),(x,top-.04,z1-.1)],.035,'VH_Steel',6)
    extras=[cloth(col,name+'_net_LOD'+str(lod),[x0-.12,z0-.1,x1+.12,z1+.1],top+.02,'HY_ShadeCloth',lod),
            cloth(col,name+'_canvas_patch_LOD'+str(lod),[x0+.5,z0+.2,x0+2.4,z0+1.2],top+.06,'WS_ClothBone',lod)]
    return finish(name,lod,col,[stone,frame,repairs],extras)


def raised_bed(spec,lod):
    name=spec['name'];x0,z0,x1,z1=spec['bounds_xz'];rim=spec['rim_y'];soil=spec['soil_y']
    col,stone,frame,repairs=start(name,lod)
    for origin,u,n,length in [((x0,0,z0),(1,0,0),(0,0,-1),x1-x0),
                              ((x1,0,z1),(-1,0,0),(0,0,1),x1-x0),
                              ((x0,0,z1),(0,0,-1),(-1,0,0),z1-z0),
                              ((x1,0,z0),(0,0,1),(1,0,0),z1-z0)]:
        F=Frame(origin,u,n);fill_wall(stone,F,0,length,[0,.32,rim-.06],[],mat='VH_AshlarRough',key=name+str(origin),depth=.14)
        fbox(repairs,F,0,length,rim-.06,rim,-.15,.025,'WS_Deck')
    box(repairs,(x0+.15,.10,z0+.15),(x1-.15,soil,z1-.15),'HY_Soil',0)
    frame.tube([(x0+.2,soil+.018,z0+.2),(x0+.2,soil+.018,z1-.2)],.017,'HY_Hose',6)
    return finish(name,lod,col,[stone,frame,repairs])


def channel_frame(spec,lod):
    name=spec['name'];x0,z0,x1,z1=spec['bounds_xz'];y=spec['channel_top_y'];top=spec['net_roof_y']
    col,stone,frame,repairs=start(name,lod)
    for x in [x0+.2,(x0+x1)/2,x1-.2]:
        for z in [z0+.2,z1-.2]:
            frame.tube([(x,0,z),(x,y-.1,z)],.035,'HY_Galv',8)
        box(frame,(x-.035,y-.17,z0+.15),(x+.035,y-.10,z1-.15),'HY_Galv')
    for z in spec['channel_centers_z']:
        box(repairs,(x0+.15,y-.11,z-.16),(x1-.15,y-.08,z+.16),'HY_PVC',.003)
        for a,b in [(z-.16,z-.12),(z+.12,z+.16)]:
            box(repairs,(x0+.15,y-.08,a),(x1-.15,y,b),'HY_PVC',.003)
        for i in range(12):
            x=x0+.4+i*.47
            frame.tube([(x,y-.08,z),(x,y+.025,z)],.055,'HY_BlackPlastic',10 if lod==0 else 6)
    for x in [x0-.12,x1+.12]:
        for z in [z0-.12,z1+.12]:
            box(stone,(x-.13,-.05,z-.13),(x+.13,.12,z+.13),'VH_AshlarRough')
            frame.tube([(x,.08,z),(x,top,z)],.045,'VH_Steel',8)
    for z in [z0-.12,z1+.12]:
        frame.tube([(x0-.12,top,z),(x1+.12,top,z)],.05,'VH_Steel',8)
    for x in [x0-.12,(x0+x1)/2,x1+.12]:frame.tube([(x,top,z0-.12),(x,top,z1+.12)],.04,'VH_Steel',8)
    extras=[]
    for i in range(3):
        a=x0-.14+i*2.08;b=min(a+1.75,x1+.14)
        extras.append(cloth(col,name+'_net_'+str(i)+'_LOD'+str(lod),[a,z0-.14,b,z1+.14],top+.025,'HY_ShadeCloth',lod))
    frame.tube([(x0+.22,.2,z0+.55),(x0+.22,y,z0+.55),(x0+.22,y,z1-.3)],.022,'HY_Hose',6)
    return finish(name,lod,col,[stone,frame,repairs],extras)


def packing_shelter(spec,lod):
    name=spec['name'];x0,z0,x1,z1=spec['bounds_xz'];top=spec['roof_y'];a,b=spec['clear_front_x'];head=spec['minimum_head_y']
    col,stone,frame,repairs=start(name,lod)
    def roof_y(z):return top-.25*(z-z0)/(z1-z0)
    for side,origin,u,n,length in [('front',(x0,0,z0),(1,0,0),(0,0,-1),x1-x0),
                                  ('rear',(x1,0,z1),(-1,0,0),(0,0,1),x1-x0),
                                  ('west',(x0,0,z1),(0,0,-1),(-1,0,0),z1-z0),
                                  ('east',(x1,0,z0),(0,0,1),(1,0,0),z1-z0)]:
        F=Frame(origin,u,n);holes=[(a-x0,b-x0,0,head)] if side=='front' else []
        fill_wall(stone,F,0,length,[0,.3,.6,.9],holes,key=side,depth=.17)
        # Exterior stonework alone is open-backed; the packing room needs a
        # solid reused masonry core and inward-facing courses as well.
        for lo,hi in W.course_intervals(0,length,holes,0,.9):fbox(stone,F,lo,hi,0,.9,-.20,.025,'VH_Mortar',.002)
        inner=Frame(F.o-F.n*.20,F.u,-F.n)
        fill_wall(stone,inner,0,length,[0,.3,.6,.9],holes,mat='VH_AshlarRough',key=side+'inside',depth=.065)
        for lo,hi in W.course_intervals(0,length,holes,.83,.9):fbox(frame,F,lo,hi,.83,.9,-.17,.025,'VH_Steel')
        if side!='front':
            for i in range(math.ceil(length/.8)):
                lo=i*.8;hi=min(length,lo+.78)
                fbox(repairs,F,lo,hi,.88,2.55-(.18 if i%4==0 else 0),-.16,-.10,'WS_ContainerRust' if i%5==0 else 'WS_Deck')
        for k in [0,length]:
            p=F.P(k,0,-.12);frame.tube([(p.x,0,p.z),(p.x,roof_y(p.z)-.12,p.z)],.06,'VH_Steel',8)
    for lo,hi in [(a-.09,a),(b,b+.09)]:box(frame,(lo,0,z0-.06),(hi,top-.18,z0+.06),'VH_Steel')
    for z in [z0+.12,(z0+z1)/2,z1-.12]:
        ry=roof_y(z)
        frame.tube([(x0+.12,ry-.15,z),(x1-.12,ry-.15,z)],.065,'VH_Steel',8)
        frame.tube([(x0+.12,ry-.65,z),(x1-.12,ry-.65,z)],.04,'VH_Steel',8)
        for i in range(5):
            lo=x0+.12+i*(x1-x0-.24)/5;hi=x0+.12+(i+1)*(x1-x0-.24)/5
            frame.tube([(lo,ry-.15,z),((lo+hi)/2,ry-.65,z),(hi,ry-.15,z)],.03,'VH_Steel',6)
        for x in [x0+.12,x1-.12]:frame.tube([(x,0,z),(x,ry-.12,z)],.065,'WS_Deck',8)
    for i in range(math.ceil((x1-x0+.3)/1.03)):
        lo=x0-.15+i*1.03;hi=min(lo+1.01,x1+.15)
        pitched_plate(repairs,lo,hi,z0-.18,z1+.18,roof_y(z0-.18),roof_y(z1+.18),'WS_ContainerRust' if i%4==0 else 'VH_PaintedSteel')
        for offset in ([.03,.28,.53,.78] if lod==0 else [.03,.53]):
            if lo+offset+.022<hi:pitched_plate(repairs,lo+offset,lo+offset+.022,z0-.18,z1+.18,roof_y(z0-.18)+.04,roof_y(z1+.18)+.04,'VH_Steel',.025)
    # Header is above headroom. Never add a low beam/post across the entrance.
    box(frame,(a-.1,head,z0-.14),(b+.1,head+.12,z0+.06),'VH_Steel')
    c=spec['counter'];bx,bz,bx1,bz1=c['bounds_xz'];y=c['top_y']
    box(repairs,(bx,y-.07,bz),(bx1,y,bz1),'WS_Deck')
    for x in [bx+.15,(bx+bx1)/2,bx1-.15]:
        for z in [bz+.1,bz1-.1]:box(frame,(x-.04,0,z-.04),(x+.04,y-.07,z+.04),'VH_Steel')
    frame.tube([(x1+.1,roof_y(z1+.12)-.1,z1+.12),(x1+.1,.25,z1+.12),(x1+.3,.1,z1+.12)],.045,'VH_Steel',8,clamps=1.2)
    return finish(name,lod,col,[stone,frame,repairs])


def water_manifold(spec,lod):
    name=spec['name'];col,stone,frame,repairs=start(name,lod)
    # Supported reclaimed wash basin near the tote bank; no animated water/system.
    for x in [-9.45,-8.15]:
        for z in [49.25,49.85]:frame.tube([(x,0,z),(x,.84,z)],.035,'HY_Galv',8)
    box(frame,(-9.55,.65,49.15),(-8.05,.69,49.95),'HY_Galv')
    for lo,hi in [((-9.55,.69,49.15),(-9.5,.88,49.95)),((-8.1,.69,49.15),(-8.05,.88,49.95)),
                  ((-9.5,.69,49.15),(-8.1,.88,49.2)),((-9.5,.69,49.9),(-8.1,.88,49.95))]:box(frame,lo,hi,'HY_Galv')
    box(stone,(-11.3,0,49.2),(-10.7,.18,49.8),'VH_AshlarRough')
    frame.tube([(-11,.3,49.25),(-11,.3,49.75)],.16,'HY_Galv',12 if lod==0 else 8)
    frame.tube([(-12.6,.25,49.8),(-11,.25,49.8),(-8.8,.25,48.8),(-8.8,1.05,49.1),(-8.8,1.05,49.45)],.025,'HY_Hose',8)
    lo,hi=spec['display_board']['bounds_xyz'];box(repairs,lo,hi,'WS_Deck')
    for x in [lo[0]+.1,hi[0]-.1]:frame.tube([(x,0,49.53),(x,hi[1]+.1,49.53)],.035,'VH_Steel',8)
    return finish(name,lod,col,[stone,frame,repairs])


def buried_header(frame,z,x0,x1):
    cuts=[(-38.35,-35.65),(-23.85,-21.15),(-13.15,-10.85)]
    cursor=x0
    for a,b in cuts:
        a=max(a,x0);b=min(b,x1)
        if b<=a:continue
        if a>cursor:frame.tube([(cursor,.15,z),(a,.15,z),(a,-.16,z)],.025,'HY_Hose',6)
        frame.tube([(a,-.16,z),(b,-.16,z),(b,.15,z)],.025,'HY_Hose',6);cursor=b
    if cursor<x1:frame.tube([(cursor,.15,z),(x1,.15,z)],.025,'HY_Hose',6)


def irrigation(layout,lod):
    name='IrrigationSpines';col,stone,frame,repairs=start(name,lod)
    frame.tube([(-11,.25,49.8),(-10.75,.15,51),(-10.75,-.16,51.8),(-10.75,-.16,56.2),(-10.75,.15,57)],.025,'HY_Hose',6)
    for z in [57,65.7]:buried_header(frame,z,-41.8,-3.8)
    frame.tube([(-20.6,.15,57),(-20.6,.15,62.6),(-20.6,-.16,62.6),(-20.6,-.16,65.4),(-20.6,.15,65.4),(-20.6,.15,65.7)],.025,'HY_Hose',6)
    for bed in layout['beds']:
        x,z,_,_=bed['bounds_xz'];header=57 if z<64 else 65.7
        frame.tube([(x+.2,.15,header),(x+.2,.15,z+.2),(x+.2,bed['soil_y']+.018,z+.2)],.017,'HY_Hose',6)
    return finish(name,lod,col,[stone,frame,repairs])


def trellis(spec,lod):
    name=spec['name'];col,stone,frame,repairs=start(name,lod);top=spec['top_y'];z=spec['z']
    for x in spec['posts_x']:
        box(stone,(x-.13,-.08,z-.13),(x+.13,.12,z+.13),'VH_AshlarRough')
        frame.tube([(x,.08,z),(x,top,z)],.05,'WS_Deck',8)
    for y in [.8,1.6]:
        for a,b in spec['low_wire_spans_x']:frame.tube([(a,y,z),(b,y,z)],.012,'VH_Steel',6)
    frame.tube([(spec['x'][0],top-.05,z),(spec['x'][1],top-.05,z)],.012,'VH_Steel',6)
    for a,b in spec['planter_spans_x']:
        box(repairs,(a,0,z-.45),(b,.12,z+.45),'HY_Soil',0)
        for lo,hi in [((a-.04,0,z-.49),(b+.04,.22,z-.43)),((a-.04,0,z+.43),(b+.04,.22,z+.49)),
                      ((a-.04,0,z-.43),(a+.02,.22,z+.43)),((b-.02,0,z-.43),(b+.04,.22,z+.43))]:box(repairs,lo,hi,'WS_Deck')
    # Low wires and rooted planter strips both respect the field-aisle gap.
    return finish(name,lod,col,[stone,frame,repairs])


def crop_to_blender(g,name,col):
    """Existing Geo's UVs and dome normals retained; no legacy author import."""
    positions=np.asarray(g.v,float)
    converted=np.stack([-positions[:,0],-positions[:,2],positions[:,1]],1)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(converted.tolist(),[],[tuple(reversed(f)) for f in g.f])
    mesh.materials.append(preview_material('HY_Crop'))
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.to_mesh(mesh);bm.free()
    uv=mesh.uv_layers.new(name='UVMap');indices=np.zeros(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',indices)
    uv.data.foreach_set('uv',np.asarray(g.uv,float)[indices].ravel());mesh.update()
    fallback={}
    for poly in mesh.polygons:
        for vi in poly.vertices:fallback.setdefault(vi,poly.normal.copy())
    normals=[fallback.get(i,Vector((0,0,1))) if n is None else Vector((-n[0],-n[2],n[1])).normalized() for i,n in enumerate(g.n)]
    mesh.normals_split_custom_set_from_vertices(normals)
    if mesh.validate(clean_customdata=False):raise RuntimeError('Crop mesh required repair; reject before export and inspect UV/normals.')
    obj=bpy.data.objects.new(name,mesh);col.objects.link(obj)
    return obj


def crops(section,lod):
    name=section['name'];col,stone,frame,repairs=start(name,lod);g=HY.Geo()
    for plant in section['plants']:
        kind=plant['kind'];size=plant['size'];p=plant['p'];yaw=plant['yaw'];rng=random.Random(plant['seed'])
        if lod==2:
            cell={'butter':'butter_a','cos':'cos_a','lollo':'oak_red','chard':'chard_red','basil':'basil_leaf','mint':'mint_leaf','tomato':'tomato_leaf_a','bean':'bean_leaf_a'}[kind]
            if kind in ['tomato','bean']:
                for y in np.arange(p[1]+.15,plant['top_y'],.34):HY.cross_card(g,'HY_Crop',(p[0],y,p[2]),.4,.55,cell,yaw=yaw,n=2)
            else:HY.cross_card(g,'HY_Crop',p,size*.65 if kind in ['butter','cos','lollo'] else size,size*1.25,cell,yaw=yaw,n=2)
        elif kind in ['butter','cos','lollo']:HY.lettuce(g,'HY_Crop',kind,size,rng,lod=lod,at=p,yaw=yaw)
        elif kind=='chard':HY.chard(g,'HY_Crop',size,rng,lod=lod,at=p,yaw=yaw)
        elif kind in ['basil','mint']:HY.basil(g,'HY_Crop',size,rng,lod=lod,at=p,yaw=yaw,cell='basil_leaf' if kind=='basil' else 'mint_leaf')
        elif kind=='tomato':HY.tomato_vine(g,'HY_Crop',p,plant['top_y'],rng,lod=lod,facing=yaw)
        elif kind=='bean':HY.bean_vine(g,'HY_Crop',p,plant['top_y'],rng,lod=lod,facing=yaw)
    obj=crop_to_blender(g,name+'_LOD'+str(lod),col)
    return finish(name,lod,col,[stone,frame,repairs],[obj],kind='crops')


def main():
    layout=json.loads((HERE/'layout-draft.json').read_text())
    if any(c.name.startswith('GrowersDraft_') for c in bpy.data.collections):raise RuntimeError('GrowersDraft collections already exist; review before rerunning, no automatic deletion.')
    (HERE/'staged-models').mkdir(parents=True,exist_ok=True);rows=[]
    for lod in [0,1]:
        for spec in layout['nursery_shades']:rows.append(nursery(spec,lod))
        for spec in layout['beds']:rows.append(raised_bed(spec,lod))
        for spec in layout['channels']:rows.append(channel_frame(spec,lod))
        rows.extend([packing_shelter(layout['harvest_shelter'],lod),water_manifold(layout['water_fixture'],lod),
                     irrigation(layout,lod),trellis(layout['trellis'],lod)])
    for section in layout['crop_sections']:
        for lod in [0,1,2]:rows.append(crops(section,lod))
    collections={c for c in bpy.data.collections if c.name.startswith('GrowersDraft_')}
    bpy.data.libraries.write(str(HERE/'growers-source.blend'),collections)
    (HERE/'authored-source-audit.json').write_text(json.dumps(rows,indent=2)+'\n')
    (HERE/'material-remap.json').write_text(json.dumps(MATERIAL_ALIASES,indent=2)+'\n')
    print('RESULT '+json.dumps(rows),flush=True)


if __name__=='__main__':main()
