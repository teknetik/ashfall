"""Editable bounded controls. No source action is left linked to override manual poses.
Constraint-evaluated transforms must be baked by export_hauler.py.
"""
import bpy, math, json
from pathlib import Path
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parent.parent
V=Vector
root=bpy.data.objects['RH_ROOT']
col=bpy.data.collections['Road Hauler 02']
CONTROLS={}

def prop(n,default=0.,lo=0.,hi=1.,description=''):
    root[n]=default;root.id_properties_ui(n).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=description)
    CONTROLS[n]={'default':default,'min':lo,'max':hi,'description':description}

def drive(o,path,index,control,expression):
    fc=o.driver_add(path,index);d=fc.driver;d.type='SCRIPTED'
    var=d.variables.new();var.name='v';var.type='SINGLE_PROP';var.targets[0].id=root;var.targets[0].data_path='["'+control+'"]'
    d.expression=expression

def mover(cid,control,path,index,amount,default=0.,lo=0.,hi=1.,description=''):
    o=bpy.data.objects['RH_'+cid];o.rotation_mode='XYZ'
    prop(control,default,lo,hi,description)
    base=getattr(o,path)[index];drive(o,path,index,control,f'{base:.12f}+({amount:.12f})*v')

def attach(o,parent):
    bpy.context.view_layer.update();m=o.matrix_world.copy();o.parent=parent;o.matrix_world=m

def anchor(n,at):
    o=bpy.data.objects.new('RH_'+n,None);col.objects.link(o);o.location=at;attach(o,root);o['component_id']=n
    return o

def reframe(o,start,end):
    bpy.context.view_layer.update();old=o.matrix_world.copy()
    xf=Matrix.Translation(V(start))@V((0,0,1)).rotation_difference(V(end)-V(start)).to_matrix().to_4x4()
    # Mesh geometry is transformed into the new local joint frame without changing its surface.
    o.data.transform(xf.inverted()@old);o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=xf

def track(o,target):
    c=o.constraints.new('TRACK_TO');c.target=target
    for propname,want in [('track_axis','TRACK_Z'),('up_axis','UP_X')]:
        allowed=[x.identifier for x in c.bl_rna.properties[propname].enum_items]
        if want not in allowed:raise RuntimeError((propname,allowed))
        setattr(c,propname,want)

def length_driver(o,target,start,rest):
    fc=o.driver_add('scale',2);d=fc.driver;d.type='SCRIPTED'
    for i,ax in enumerate('xyz'):
        var=d.variables.new();var.name=ax;var.type='TRANSFORMS';var.targets[0].id=target;var.targets[0].transform_type='LOC_'+ax.upper();var.targets[0].transform_space='WORLD_SPACE'
    d.expression=f'sqrt((x-({start[0]}))**2+(y-({start[1]}))**2+(z-({start[2]}))**2)/{rest}'

mover('cab_tilt','cab_tilt','rotation_euler',1,-.85,description='Stationary service; doors closed; front exclusion zone')
mover('door_L','door_left','rotation_euler',2,-1.18)
mover('door_R','door_right','rotation_euler',2,1.18)
mover('tailgate','tailgate','rotation_euler',1,1.50)
mover('service_panel_L','service_left','rotation_euler',0,1.10)
mover('service_panel_R','service_right','rotation_euler',0,-1.10)
mover('power_cassette','power_out','location',1,-1.75,description='Lateral extraction in inter-axle bay; service panel open')
mover('tank_pallet','tank_lift','location',2,1.70,description='External workshop lift; load straps released')
mover('brake','brake','rotation_euler',1,.25)
mover('throttle','throttle','rotation_euler',1,.25)
prop('steering',0.,-1.,1.,'Positive driver-right (+Y); central front steer ±30 degrees; tandem reference at X2.625')
wheelbase=5.275
for side,s in [('L',-1),('R',1)]:
    o=bpy.data.objects['RH_steer_F'+side]
    drive(o,'rotation_euler',2,'steering',f'-atan(tan(v*.5235987756)/(1-({s}*1.08/{wheelbase})*tan(v*.5235987756)))')
wheel=bpy.data.objects['RH_steering_wheel'];wheel.rotation_mode='QUATERNION'
axis=V((.78,0,.62)).normalized()
for i,expr in enumerate(['cos(v*1.8325957145)',f'-{axis.x}*sin(v*1.8325957145)','0',f'-{axis.z}*sin(v*1.8325957145)']):
    drive(wheel,'rotation_quaternion',i,'steering',expr)

checks=[]
native_corners=[]
for axle,x in [('F',-2.65),('M',1.90),('R',3.35)]:
    for side,s in [('L',-1),('R',1)]:
        key=axle+side
        native={'key':key,'wheel':'RH_wheel_'+key,'upright':'RH_steer_'+key,'suspension':'RH_suspension_'+key,'links':[]}
        mover('wheel_'+key,'spin_'+key,'rotation_euler',1,-2*math.pi,description='Positive forward rolling about source -Y')
        prop('travel_'+key,0.,-.09,.09,'Metres, independently at each corner; fixed diff and articulated halfshaft')
        lateral='sqrt(.38*.38-v*v)-.38'
        for cid in ['steer_'+key,'suspension_'+key]:
            o=bpy.data.objects['RH_'+cid];base=o.location.z;drive(o,'location',2,'travel_'+key,f'{base}+v')
            drive(o,'location',1,'travel_'+key,f'{o.location.y}+({s})*({lateral})')
        foot=(x,s*.98,.72);top=(x,s*.77,1.29)
        moving=anchor('shock_foot_'+key,foot);drive(moving,'location',2,'travel_'+key,'.72+v')
        drive(moving,'location',1,'travel_'+key,f'{foot[1]}+({s})*({lateral})')
        fixed=anchor('shock_top_'+key,top)
        # The individual body and rod keep physical lengths and telescope at the overlap.
        for module_name,target,start,end in [('damper_body_'+key,moving,top,foot),('damper_rod_'+key,fixed,foot,top),('coil_'+key,fixed,(x,s*.98,.76),top)]:
            parent=bpy.data.objects['RH_'+module_name]
            children=[o for o in col.objects if o.type=='MESH' and o.parent==parent]
            for o in children:
                reframe(o,start,end)
                if module_name.startswith(('damper_rod','coil')):drive(o,'location',2,'travel_'+key,f'{start[2]}+v')
                if module_name.startswith(('damper_rod','coil')):drive(o,'location',1,'travel_'+key,f'{start[1]}+({s})*({lateral})')
                track(o,target)
                if module_name.startswith('coil'):
                    # Driver uses endpoint distance from its moving foot.
                    fc=o.driver_add('scale',2);d=fc.driver;d.type='SCRIPTED';var=d.variables.new();var.name='v';var.type='SINGLE_PROP';var.targets[0].id=root;var.targets[0].data_path='["travel_'+key+'"]'
                    rest=(V(end)-V(start)).length;d.expression=f'sqrt(({end[1]}-({start[1]}+({s})*({lateral})))**2+({end[2]}-({start[2]}+v))**2)/{rest}'
                checks.append(o.name)
                native['shockBody' if module_name.startswith('damper_body') else 'shockRod' if module_name.startswith('damper_rod') else 'coil']=o.name
        # Reframe halfshaft at the fixed differential. Moving endpoint tracks the hub.
        parent=bpy.data.objects['RH_suspension_'+key]
        shaft=next(o for o in col.objects if o.type=='MESH' and o.parent==parent and o.name.startswith('RH_half_shaft'))
        end=(x,s*1.02,.68);start=(x,s*.36,.68)
        endpoint=anchor('shaft_end_'+key,end);drive(endpoint,'location',2,'travel_'+key,'.68+v')
        drive(endpoint,'location',1,'travel_'+key,f'{end[1]}+({s})*({lateral})')
        reframe(shaft,start,end);track(shaft,endpoint);length_driver(shaft,endpoint,start,(V(end)-V(start)).length)
        native['shaft']={'node':shaft.name,'start':list(start),'end':list(end)}
        # Radius links rotate about their fixed chassis bush, rather than floating it.
        for level,z in [('lower',.68),('upper',.96)]:
            links=sorted([o for o in col.objects if o.type=='MESH' and o.parent==parent and o.name.startswith('RH_'+level+'_radius_link')],key=lambda o:o.name)
            for dx,o in zip([-.25,.25],links):
                start=(x+dx,s*.55,z);end=(x,s*.93,z)
                target=anchor('link_end_'+level+'_'+key+str(dx),end);drive(target,'location',2,'travel_'+key,f'{z}+v')
                drive(target,'location',1,'travel_'+key,f'{end[1]}+({s})*({lateral})')
                reframe(o,start,end);track(o,target)
                native['links'].append({'node':o.name,'start':list(start),'end':list(end)})
        # Chassis bushings stay fixed; only hub carrier follows corner travel.
        for o in list(col.objects):
            if o.type=='MESH' and o.parent==parent and o.name.startswith('RH_link_bush'):attach(o,root)
        native_corners.append(native)

root['mechanism_contract']='Six independent corners; front Ackermann, fixed diff articulated shafts, telescoping dampers; portable bake required. No linked action overrides manual controls.'
bpy.context.view_layer.update()
for name,info in CONTROLS.items():root[name]=info['default']
for o in col.objects:
    if o.animation_data:
        for fc in o.animation_data.drivers:fc.driver.expression=fc.driver.expression+' '
root.update_tag();bpy.context.view_layer.update()
(ROOT/'review/rig-contract.json').write_text(json.dumps({'controls':CONTROLS,'damper_meshes':checks,'wheelbase_reference_m':wheelbase,'wheel_track_m':2.16,'source_action_linked':False,'suspension':'Parallel rigid upper/lower links,38cm lateral reach,9cm bump/droop; inward track change follows sqrt(reach²-travel²). Telescoping CV halfshaft and dampers.','limitations':'Discrete source tests and export pending; not continuous collision or engineering/load certification.'},indent=2))
(ROOT/'review/native-bindings.json').write_text(json.dumps({'revision':'r2','axes':'Source metres Z up, nose -X, driver left -Y; normalized Unity point=(sourceY,sourceZ,-sourceX). Verify against all six imported hubs.','corners':native_corners},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
print('RH_RIGGED',len(CONTROLS),'controls',flush=True)
