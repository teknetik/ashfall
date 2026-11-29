"""Actual model review, source or GLB reimport. CPU Cycles, four threads.
Separate render calls permit bounded MCP progress and resource handoffs.
"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector, Quaternion
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'source'))
import importlib,export_hauler
importlib.reload(export_hauler)
from export_hauler import apply_pose,pose
VIEWS={
 'reference_eye':((-12,-18,3.0),(0,0,1.75),10.8),
 'front_three_quarter':((-12,-13,7.5),(0,0,1.7),11.7),
 'rear_three_quarter':((11,12,6.5),(.2,0,1.7),11.7),
 'left':((0,-15,1.8),(0,0,1.8),10.5),
 'front':((-15,0,1.8),(0,0,1.8),4.9),
 'top':((0,0,16),(0,0,0),10.5),
 'cab_detail':((-6.6,-6.3,4.2),(-2.75,-.3,2.4),4.5),
 'power_detail':((-.5,-5.5,3.3),(-.4,0,2.25),3.8),
 'cargo_detail':((5.5,-7.2,4.8),(2.5,0,2.3),6.0),
 'cab_service':((-9,-10,6.7),(-2.1,0,2.6),11.7),
 'suspension':((-4.6,-4.3,1.15),(-2.65,-.7,.8),2.7),
 'interior':((-3.9,-3.9,3.2),(-2.50,-.3,2.35),3.0)
}

def setup(scene_name='RH_SOURCE'):
    scene=bpy.data.scenes[scene_name];bpy.context.window.scene=scene
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=16;scene.cycles.use_denoising=True
    allowed=[x.identifier for x in scene.render.bl_rna.properties['threads_mode'].enum_items]
    if 'FIXED' not in allowed:raise RuntimeError(allowed)
    scene.render.threads_mode='FIXED';scene.render.threads=4
    scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    allowed=[x.identifier for x in scene.render.image_settings.bl_rna.properties['file_format'].enum_items]
    scene.render.image_settings.file_format=next(x for x in allowed if x=='PNG')
    scene.render.film_transparent=False
    if not scene.world:scene.world=bpy.data.worlds.new('RH_REVIEW_WORLD_'+scene_name)
    scene.world.use_nodes=True;bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.36,.40,.47,1);bg.inputs['Strength'].default_value=.55
    for n,at,power,size in [('key',(-6,-5,10),2000,7),('fill',(1,7,6),1800,6),('rim',(6,-1,9),2400,5)]:
        name='RH_REVIEW_'+scene_name+'_'+n
        o=bpy.data.objects.get(name)
        if not o:
            d=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,d);scene.collection.objects.link(o)
        o.location=at;o.data.energy=power;o.data.size=size;o.rotation_euler=(Vector((0,0,1.7))-o.location).to_track_quat('-Z','Y').to_euler()
    name='RH_REVIEW_'+scene_name+'_floor'
    if not bpy.data.objects.get(name):
        me=bpy.data.meshes.new(name);me.from_pydata([(-100,-100,-.02),(100,-100,-.02),(100,100,-.02),(-100,100,-.02)],[],[(0,1,2,3)]);me.update();o=bpy.data.objects.new(name,me);scene.collection.objects.link(o)
        m=bpy.data.materials.new(name);m.use_nodes=True;p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.18,.16,.13,1);p.inputs['Roughness'].default_value=.95;me.materials.append(m)
    name='RH_REVIEW_'+scene_name+'_camera';o=bpy.data.objects.get(name)
    if not o:d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);scene.collection.objects.link(o)
    scene.camera=o
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.region_3d.view_location=(0,0,1.7);sp.region_3d.view_distance=12;sp.region_3d.view_rotation=Quaternion((.83,.32,-.18,-.42)).normalized()
                sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
    print('RH_REVIEW_READY',scene_name,flush=True)

def render(name,scene_name='RH_SOURCE',frame=1):
    scene=bpy.data.scenes[scene_name];bpy.context.window.scene=scene
    if scene_name=='RH_SOURCE':apply_pose(pose(frame),frame)
    else:scene.frame_set(frame);bpy.context.view_layer.update()
    at,target,scale=VIEWS[name]
    o=scene.camera;o.location=at;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    o.data.type='ORTHO';o.data.ortho_scale=scale
    if name=='reference_eye':
        # A real eye-level perspective avoids orthographic rays beginning beneath the floor.
        o.data.type='PERSP';o.data.lens=65
    out=ROOT/'review'/('reimport' if scene_name=='RH_VERIFY_IMPORT' else 'source');out.mkdir(exist_ok=True)
    scene.render.filepath=str(out/f'{name}-f{frame}.png');bpy.ops.render.render(write_still=True)
    print('RH_RENDERED',scene.render.filepath,flush=True)

if __name__=='__main__':setup()
