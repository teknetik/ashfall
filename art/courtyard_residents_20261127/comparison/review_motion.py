"""Four original walk clips, in place, at the same elapsed time; fixed floor offset per character."""
import bpy,json,math,sys,numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.anim_utils import action_get_channelbag_for_slot
H=Path(__file__).resolve().parent;OUT=H/'review/motion';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=12
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.threads_mode='FIXED';sc.render.threads=6;sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
world=bpy.data.worlds.new('Walk studio');world.use_nodes=True;sc.world=world
world.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.75,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35
for pos,energy,size in [((2,-4,5),600,5),((-4,-1,3),300,4),((1,3,4),400,4)]:
    light=bpy.data.objects.new('Softbox',bpy.data.lights.new('Softbox','AREA'));sc.collection.objects.link(light);light.location=pos
    light.data.energy=energy;light.data.shape='DISK';light.data.size=size;light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.01));floor=bpy.context.object
mat=bpy.data.materials.new('Floor');mat.diffuse_color=(.12,.14,.16,1);floor.data.materials.append(mat)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=5.3
cam.location=(0,-7,2.6);cam.rotation_euler=(Vector((0,0,.9))-cam.location).to_track_quat('-Z','Y').to_euler()
heights={'mender':1.78,'child_a':1.23};models=[]
def points(meshes):
    dg=bpy.context.evaluated_depsgraph_get();v=[]
    for ob in meshes:
        e=ob.evaluated_get(dg);mesh=e.to_mesh();v.extend(e.matrix_world@v.co for v in mesh.vertices);e.to_mesh_clear()
    return np.array(v)
for x,(person,provider) in zip([-1.95,-.65,.65,1.95],[('mender','rodin'),('mender','meshy'),('child_a','rodin'),('child_a','meshy')]):
    before=set(sc.objects);path=H/provider/person/('human_000089.glb' if provider=='rodin' else 'walking.glb')
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True,bone_heuristic='BLENDER');objects=list(set(sc.objects)-before)
    arm=next(o for o in objects if o.type=='ARMATURE');meshes=[o for o in objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
    arm.data.pose_position='REST';bpy.context.view_layer.update();v=points(meshes);low=float(v[:,2].min());scale=heights[person]/float(np.ptp(v[:,2]))
    group=bpy.data.objects.new(person+' '+provider,None);sc.collection.objects.link(group)
    for o in objects:
        if o.parent not in objects:o.parent=group
    group.scale=(scale,)*3;group.location=(x,0,-low*scale);arm.data.pose_position='POSE';bpy.context.view_layer.update()
    actions=[]
    for ob in objects:
        ad=ob.animation_data
        if ad and ad.action:
            bag=action_get_channelbag_for_slot(ad.action,ad.action_slot)
            if bag:
                for fc in bag.fcurves:
                    if not any(m.type=='CYCLES' for m in fc.modifiers):fc.modifiers.new('CYCLES')
            actions.append(ad.action.name)
    sc.frame_set(0);bpy.context.view_layer.update();hip=arm.pose.bones['Hips'];reference=(arm.matrix_world@hip.head).copy()
    rec=dict(person=person,provider=provider,arm=arm,meshes=meshes,group=group,x=x,basez=group.location.z,reference=reference,actions=actions,sole=[])
    # One fixed correction measured over the complete cycle; no per-frame vertical correction.
    for i in range(25):
        t=i/24*12*1.0333333333;sc.frame_set(int(t),subframe=t-int(t));bpy.context.view_layer.update();rec['sole'].append(float(points(meshes)[:,2].min()))
    rec['floor_offset']=-min(rec['sole']);models.append(rec)
    label=bpy.data.curves.new('Label','FONT');label.body=('ADULT' if person=='mender' else 'CHILD')+' / '+provider.upper();label.align_x='CENTER';label.size=.105
    ob=bpy.data.objects.new(label.body,label);sc.collection.objects.link(ob);ob.location=(x,0,2.05);ob.rotation_euler=(math.pi/2,0,0)
caption=bpy.data.curves.new('Caption','FONT');caption.body='Walking in place / original provider clips / matched elapsed time';caption.align_x='CENTER';caption.size=.09
ob=bpy.data.objects.new('Caption',caption);sc.collection.objects.link(ob);ob.location=(0,-.3,2.30);ob.rotation_euler=(math.pi/2,0,0)
for i in range(48):
    sc.frame_set(i)
    for m in models:
        m['group'].location=(m['x'],0,m['basez']+m['floor_offset']);bpy.context.view_layer.update()
        hip=m['arm'].matrix_world@m['arm'].pose.bones['Hips'].head
        m['group'].location.x-=hip.x-m['reference'].x;m['group'].location.y-=hip.y-m['reference'].y
    bpy.context.view_layer.update();sc.render.filepath=str(OUT/f'{i:04d}.png');bpy.ops.render.render(write_still=True)
report=[]
for m in models:
    report.append({k:m[k] for k in ['person','provider','actions','sole','floor_offset']})
    report[-1]['maximum_walk_sole_height_m']=max(m['sole'])+m['floor_offset']
(OUT/'motion-review.json').write_text(json.dumps(report,indent=1));bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'walking-comparison.blend'))
print('WALK_REVIEW_DONE',flush=True)
