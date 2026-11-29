"""Live 0–1 controls and portable baked service/motion demonstration.
Run after build_mule.py in the same Blender process. No Unity runtime is implied.
"""
import bpy,math,json
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parent.parent
V=Vector
root=bpy.data.objects['YM_ROOT']
scene=bpy.context.scene
def driver(o,path,index,expr):
    fc=o.driver_add(path,index);d=fc.driver;d.type='SCRIPTED'
    var=d.variables.new();var.name='v';var.type='SINGLE_PROP'
    var.targets[0].id=root;var.targets[0].data_path='["'+CURRENT+'"]'
    d.expression=expr
    return fc
def prop(name,default=.0):
    global CURRENT
    CURRENT=name;root[name]=default;root.id_properties_ui(name).update(min=0.,max=1.,soft_min=0.,soft_max=1.)
def attach(o,parent):
    bpy.context.view_layer.update();m=o.matrix_world.copy();o.parent=parent;o.matrix_world=m
def frame_object(o,at,toward):
    """Reframe geometry without moving its surface; enables proper axial motion."""
    bpy.context.view_layer.update();world=o.matrix_world.copy()
    q=V((0,0,1)).rotation_difference((V(toward)-V(at)).normalized())
    new=Matrix.Translation(V(at))@q.to_matrix().to_4x4()
    o.data.transform(new.inverted()@world);o.matrix_world=new
    o.rotation_mode='XYZ'

prop('hood_open');driver(bpy.data.objects['YM_nose_service'],'rotation_euler',1,'1.40*min(1,max(0,v))')
prop('battery_out');driver(bpy.data.objects['YM_power_cassette'],'location',0,'.75+1.40*min(1,max(0,v))')
prop('tailgate_open');driver(bpy.data.objects['YM_tailgate'],'rotation_euler',1,'1.50*min(1,max(0,v))')
prop('steering',.5)
steer_input=bpy.data.objects['YM_steering_input'];steer_input.rotation_mode='QUATERNION'
driver(steer_input,'rotation_quaternion',0,'cos((min(1,max(0,v))-.5)*4.188790205)')
driver(steer_input,'rotation_quaternion',1,'.3401360816*sin((min(1,max(0,v))-.5)*4.188790205)')
driver(steer_input,'rotation_quaternion',2,'0')
driver(steer_input,'rotation_quaternion',3,'.9403762258*sin((min(1,max(0,v))-.5)*4.188790205)')
for key,side in [('FL',-1),('FR',1)]:
    # Ackermann: wheelbase2.04, kingpin track1.38; denominator chooses the inner wheel.
    expr=f'atan(tan((min(1,max(0,v))-.5)*.837758)/(1-({side}*.69/2.04)*tan((min(1,max(0,v))-.5)*.837758)))'
    driver(bpy.data.objects['YM_upright_'+key],'rotation_euler',2,expr)
for key in ['FL','FR','RL','RR']:
    prop('wheel_spin_'+key)
    driver(bpy.data.objects['YM_wheel_'+key],'rotation_euler',1,'6.28318530718*min(1,max(0,v))')

col=bpy.data.collections['Karaveen Yard Mule 20261128']
# Coupled suspension at every corner: real arm pivots, arc-following upright,
# compressing coil and separate fixed-length damper body/telescoping rod.
for key,x,side in [('FL',-1.02,-1),('FR',-1.02,1),('RL',1.02,-1),('RR',1.02,1)]:
    prop('suspension_'+key,.5)
    d='(.14*(min(1,max(0,v))-.5))';theta=f'asin({d}/.31)'
    hub=bpy.data.objects['YM_upright_'+key]
    driver(hub,'location',1,f'{side}*(.38+sqrt(.31*.31-{d}*{d}))')
    driver(hub,'location',2,f'.43+{d}')
    for label,z in [('lower',.38),('upper',.66)]:
        arms=sorted([o for o in col.all_objects if o.type=='MESH' and o.name.startswith(key+'_'+label+'_arm')],key=lambda o:sum(v.co.x for v in o.data.vertices)/len(o.data.vertices))
        for i,(o,dx) in enumerate(zip(arms,[-.17,.17])):
            pivot=bpy.data.objects.new('YM_'+key+'_'+label+'_pivot_'+str(i),None);col.objects.link(pivot);pivot.location=(x+dx,side*.38,z);pivot.parent=root
            pivot['component_id']='suspension_'+key;attach(o,pivot)
            driver(pivot,'rotation_euler',0,f'{side}*{theta}')
        # Ball joints follow wishbone translation, not steering rotation about the wheel centre.
        ball=bpy.data.objects[key+'_'+label+'_ball']
        ball.data.transform(Matrix.Translation(V((-x,-side*.69,-z))));ball.location=(x,side*.69,z)
        driver(ball,'location',1,f'{side}*(.38+sqrt(.31*.31-{d}*{d}))')
        driver(ball,'location',2,f'{z}+{d}')
    foot=V((x,side*.62,.43));top=V((x,side*.40,.94));L=(top-foot).length
    fy=f'({side}*(.38+.24*cos({theta})-.05*sin({theta})))';fz=f'(.38+.24*sin({theta})+.05*cos({theta}))';ty=side*.40
    mount=bpy.data.objects[key+'_shock_foot_mount']
    mount.data.transform(Matrix.Translation(-foot));mount.location=foot
    driver(mount,'location',1,fy);driver(mount,'location',2,fz)
    driver(mount,'rotation_euler',0,f'{side}*{theta}')
    for name,isbody in [(key+'_coil',False),(key+'_shock_rod',False),(key+'_shock_body',True)]:
        o=bpy.data.objects[name];frame_object(o,top if isbody else foot,foot if isbody else top)
        if not isbody:
            driver(o,'location',1,fy);driver(o,'location',2,fz)
            driver(o,'rotation_euler',0,f'-atan2({ty}-({fy}),.94-({fz}))')
        else:driver(o,'rotation_euler',0,f'-atan2(({fy})-({ty}),({fz})-.94)')
        if name==key+'_coil':driver(o,'scale',2,f'sqrt(({ty}-({fy}))**2+(.94-({fz}))**2)/{L}')

# Source controls remain usable. Animation later baked onto actual driven transform channels for glTF.
channels={
 'steering':[(1,.5),(21,0.),(41,1.),(61,.5),(121,.5)],
 'hood_open':[(1,0.),(61,0.),(81,1.),(111,1.),(121,0.)],
 'battery_out':[(1,0.),(81,0.),(101,1.),(111,1.),(121,0.)],
 'tailgate_open':[(1,0.),(61,0.),(81,1.),(111,1.),(121,0.)],
}
for key in ['FL','FR','RL','RR']:
    channels['suspension_'+key]=[(1,.5),(21,1. if key in ['FL','RR'] else 0.),(41,0. if key in ['FL','RR'] else 1.),(61,.5),(121,.5)]
for key in ['FL','FR','RL','RR']:channels['wheel_spin_'+key]=[(1,0.),(61,1.),(121,1.)]
for name,keys in channels.items():
    for f,val in keys:root[name]=val;root.keyframe_insert(data_path='["'+name+'"]',frame=f,group='Yard Mule controls')
if root.animation_data and root.animation_data.action:root.animation_data.action.name='YM_source_controls'
scene.frame_set(1)
for o in bpy.data.collections['Karaveen Yard Mule 20261128'].all_objects:
    if o.animation_data:
        for f in o.animation_data.drivers:f.driver.expression=f.driver.expression+' '
root.update_tag();bpy.context.view_layer.update()
root['mechanism_notes']='Source controls 0..1. Four-corner travel uses wishbone arcs and telescoping dampers. Demo export is baked transforms, not vehicle physics.'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'yard-mule-r1.blend'))
(ROOT/'review/rig-contract.json').write_text(json.dumps({'controls':list(channels),'frames':121,'fps':30,'steering':'Ackermann, wheelbase 2.04, track 1.48, central limit24degrees','four_corner_travel_m':[-.07,.07],'service_motion':'hood 1.40rad, tailgate1.50rad, pack rear+1.40m','status':'constructed; sweeps and export verification pending'},indent=2))
print('YARD_MULE_RIGGED',len(channels),'controls')
