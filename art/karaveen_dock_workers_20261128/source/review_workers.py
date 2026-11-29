"""CPU4 studio review within the exclusive worker Blender window; no scene reset."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector,Quaternion
H=Path(__file__).resolve().parent.parent
s=bpy.context.scene
def setup(name):
    col=bpy.data.collections['Karaveen worker '+name+' 20261128']
    for o in s.objects:
        if not o.name.startswith('KW_REVIEW_'):
            o.hide_render=o.name not in col.all_objects or o.name.endswith('LOD1') or (o.type=='MESH' and not o.name.startswith('DockWorker_'))
            o.hide_set(o.hide_render)
            if o.name in ['Cube','Light','Camera']:o.hide_set(True)
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=12;s.cycles.use_denoising=True
    s.render.threads_mode='FIXED';s.render.threads=4;s.render.resolution_x=768;s.render.resolution_y=960;s.render.resolution_percentage=100
    formats=[e.identifier for e in s.render.image_settings.bl_rna.properties['file_format'].enum_items];s.render.image_settings.file_format=next(x for x in formats if x=='PNG')
    if s.world is None:s.world=bpy.data.worlds.new('KW_REVIEW_world')
    s.world.use_nodes=True;p=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');p.inputs['Color'].default_value=(.25,.27,.30,1);p.inputs['Strength'].default_value=.55
    for n,at,power,size in [('key',(-3,-4,5),550,4),('fill',(3,-1,3),400,3),('rim',(1,3,4),650,3)]:
        obj=bpy.data.objects.get('KW_REVIEW_'+n)
        if not obj:
            data=bpy.data.lights.new('KW_REVIEW_'+n,'AREA');obj=bpy.data.objects.new('KW_REVIEW_'+n,data);s.collection.objects.link(obj)
        obj.location=at;obj.data.energy=power;obj.data.size=size
        obj.rotation_euler=(Vector((0,0,.9))-obj.location).to_track_quat('-Z','Y').to_euler();obj.hide_render=False
    cam=bpy.data.objects.get('KW_REVIEW_camera')
    if not cam:
        data=bpy.data.cameras.new('KW_REVIEW_camera');cam=bpy.data.objects.new('KW_REVIEW_camera',data);s.collection.objects.link(cam)
    s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.2
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.shading.type='SOLID';area.spaces.active.shading.color_type='MATERIAL'
                area.spaces.active.region_3d.view_location=(0,0,.9);area.spaces.active.region_3d.view_distance=2.8;area.spaces.active.region_3d.view_rotation=Quaternion((.7,.7,0,0)).normalized()
    return col
def render(name,view='front',lod=0):
    setup(name);cam=s.camera
    if lod:
        bpy.data.objects['DockWorker_'+name+'_LOD0'].hide_render=True
        bpy.data.objects['DockWorker_'+name+'_LOD1'].hide_render=False
    obj=bpy.data.objects['DockWorker_'+name+'_LOD0'];coords=[obj.matrix_world@Vector(v) for v in obj.bound_box]
    zlo=min(v.z for v in coords);zhi=max(v.z for v in coords);h=zhi-zlo;mid=(zlo+zhi)/2
    target=Vector((0,0,mid));cam.data.ortho_scale=h*1.20
    at={'front':(0,-4*h,mid),'back':(0,4*h,mid),'side':(4*h,0,mid),'three_quarter':(2*h,-4*h,mid+.5*h),'face':(.10*h,-3*h,zlo+.91*h)}[view]
    cam.location=at;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    if view=='face':target=Vector((0,0,zlo+.91*h));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.30*h
    suffix='_lod1' if lod else ''
    s.render.filepath=str(H/'review'/f'{name}_{view}{suffix}.png');bpy.ops.render.render(write_still=True)
    print('WORKER_RENDERED',name,view)
