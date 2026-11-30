"""Review each owned character collection with its own rig and clips in live Blender."""
import bpy
import json
from mathutils import Vector
from pathlib import Path
import runpy
import traceback

HERE=Path(__file__).resolve().parent
state=bpy.context.scene
def render(person,pose,lod=0,back=False):
    arm=bpy.data.objects['Armature']
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(HERE/'runtime'/person/'input'/(pose+'.glb')))
    imported=list(set(bpy.data.objects)-before)
    src=next(o for o in imported if o.type=='ARMATURE' and o.animation_data and o.animation_data.action)
    arm.animation_data_create()
    arm.animation_data.action=src.animation_data.action
    arm.animation_data.action_slot=src.animation_data.action_slot
    for ob in imported:
        bpy.data.objects.remove(ob,do_unlink=True)
    state.frame_set(int(arm.animation_data.action.frame_range[1]*.35))
    bpy.context.view_layer.update()
    state.render.engine='CYCLES'
    state.cycles.device='CPU'
    state.cycles.samples=8
    state.cycles.use_denoising=True
    state.render.threads_mode='FIXED'
    state.render.threads=4
    state.render.resolution_x=512
    state.render.resolution_y=640
    state.render.resolution_percentage=100
    formats=[i.identifier for i in state.render.image_settings.bl_rna.properties['file_format'].enum_items]
    state.render.image_settings.file_format=next(v for v in formats if v=='PNG')
    if state.world is None:
        state.world=bpy.data.worlds.new('People review world')
    state.world.use_nodes=True
    bg=next(n for n in state.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.22,.24,.27,1)
    bg.inputs['Strength'].default_value=.65
    obj=bpy.data.objects['char1']
    vertices=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    low=min(v.z for v in vertices)
    high=max(v.z for v in vertices)
    height=high-low
    target=Vector((0,0,(high+low)/2))
    for ob in state.objects:
        ob.hide_render=ob.type=='MESH' and ob.name not in ('char1','char1_lod1')
    bpy.data.objects['char1'].hide_render=bool(lod)
    bpy.data.objects['char1_lod1'].hide_render=not bool(lod)
    cam=bpy.data.objects.get('People review camera')
    if cam is None:
        cam=bpy.data.objects.new('People review camera',bpy.data.cameras.new('People review camera'))
        state.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.ortho_scale=height*1.25
    cam.location=(0,4*height if back else -4*height,target.z)
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    state.camera=cam
    for name,position,power in [('key',(-3,-4,5),500),('fill',(3,-2,3),350),('rim',(1,3,4),500)]:
        ob=bpy.data.objects.get('People review '+name)
        if ob is None:
            ob=bpy.data.objects.new('People review '+name,bpy.data.lights.new(name,'AREA'))
            state.collection.objects.link(ob)
        ob.location=position
        ob.data.energy=power
        ob.data.size=4
        ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    suffix='_back' if back else '_far' if lod else ''
    state.render.filepath=str(HERE/'review'/(person+'_'+pose+suffix+'.png'))
    bpy.ops.render.render(write_still=True)

def process_all():
    try:
        prep=runpy.run_path(str(HERE/'prepare_people.py'))
        for person in json.loads((HERE/'people.json').read_text()):
            name=person['id']
            if (HERE/'review'/(name+'-review-ready.json')).exists():
                continue
            if not all((HERE/name/(clip+'.glb')).exists() for clip in ('rigged','human_000090','human_000093','human_000089')):
                continue
            # The private session owns only these collections.
            for col in list(bpy.data.collections):
                if col.name.startswith('Ward person '):
                    for ob in list(col.all_objects):
                        bpy.data.objects.remove(ob,do_unlink=True)
                    bpy.data.collections.remove(col)
            prep['run'](name)
            import subprocess,sys
            subprocess.run(['/usr/bin/python3',str(HERE/'prepare_clips.py')],check=True)
            render(name,'idle')
            render(name,'idle',back=True)
            render(name,'walk')
            render(name,'idle',lod=1)
            (HERE/'review'/(name+'-review-ready.json')).write_text(json.dumps({'rendered':True,'nativeReviewPending':True}))
            return 1.0
        count=len(list((HERE/'review').glob('*-review-ready.json')))
        if count<10:
            return 10.0
        (HERE/'review/batch-ready.json').write_text(json.dumps({'rendered':10,'nativeReviewPending':True}))
    except Exception:
        (HERE/'review/error.txt').write_text(traceback.format_exc())
    return None
