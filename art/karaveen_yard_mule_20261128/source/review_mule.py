"""Small CPU-only review renders. Call setup(), then render(name) separately via MCP."""
import bpy, math
from pathlib import Path
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parent.parent
scene=bpy.context.scene
def setup():
    scene.frame_set(1)
    # CPU rendering shares the same bounded exclusive Blender window; no CUDA allocation.
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED';scene.render.threads=4
    scene.render.resolution_x=1100;scene.render.resolution_y=800;scene.render.resolution_percentage=100
    formats=[e.identifier for e in scene.render.image_settings.bl_rna.properties['file_format'].enum_items]
    scene.render.image_settings.file_format=next(x for x in formats if x=='PNG')
    scene.render.image_settings.color_mode='RGB';scene.render.film_transparent=False
    if scene.world is None:scene.world=bpy.data.worlds.new('YM_REVIEW_world')
    scene.world.color=(.20,.20,.20)
    scene.world.use_nodes=True
    bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.32,.35,.39,1);bg.inputs['Strength'].default_value=.5
    for n,at,power,size in [('key',(-3,-4,6),1000,5),('fill',(1,4,4),800,4),('rim',(4,-1,5),1100,3)]:
        name='YM_REVIEW_'+n;o=bpy.data.objects.get(name)
        if not o:
            data=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,data);scene.collection.objects.link(o)
        o.location=at;o.data.energy=power;o.data.shape='DISK';o.data.size=size
        o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler();o.hide_render=False
    if not bpy.data.objects.get('YM_REVIEW_floor'):
        from mathutils import Matrix
        me=bpy.data.meshes.new('YM_REVIEW_floor');me.from_pydata([(-200,-200,-.014),(200,-200,-.014),(200,200,-.014),(-200,200,-.014)],[],[(0,1,2,3)]);me.update()
        o=bpy.data.objects.new('YM_REVIEW_floor',me);scene.collection.objects.link(o)
        m=bpy.data.materials.new('YM_REVIEW_floor');m.diffuse_color=(.13,.14,.15,1);m.use_nodes=True
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.13,.14,.15,1);p.inputs['Roughness'].default_value=.87;me.materials.append(m)
    bpy.data.objects['YM_REVIEW_floor'].hide_render=False
    o=bpy.data.objects.get('YM_REVIEW_camera')
    if not o:
        d=bpy.data.cameras.new('YM_REVIEW_camera');o=bpy.data.objects.new('YM_REVIEW_camera',d);scene.collection.objects.link(o)
    scene.camera=o;o.hide_render=False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.shading.type='SOLID';area.spaces.active.shading.color_type='MATERIAL'
                area.spaces.active.region_3d.view_location=(0,0,1)
                area.spaces.active.region_3d.view_distance=5.6
                area.spaces.active.region_3d.view_rotation=Quaternion((.83,.32,-.18,-.42)).normalized()
    for name in ['Cube','Light','Camera']:
        o=bpy.data.objects.get(name)
        if o and o.name in bpy.context.view_layer.objects:o.hide_set(True)
    print('YM_REVIEW_READY CPU4 samples12')

VIEWS={
 'front_three_quarter':((-4.3,-5.2,3.0),(0,0,1.05),5.0,1),
 'rear_three_quarter':((4.3,5.2,2.8),(.15,0,1.0),5.0,1),
 'left':((0,-6,1.08),(0,0,1.08),4.0,1),
 'front':((-6,0,1.05),(0,0,1.05),3.1,1),
 'top':((0,0,7),(0,0,0),4.0,1),
 'service':((-3.6,-4.8,3.7),(-.20,0,1.20),4.4,101),
 'battery_service':((4.1,3.7,2.7),(.75,0,.95),4.7,101),
 'suspension':((-2.4,-2.7,1.2),(-1.02,-.52,.58),1.65,21),
 'operator':((-1.7,-2.5,2.8),(-.15,0,1.35),2.4,1),
}
def render(name):
    at,target,scale,frame=VIEWS[name];scene.frame_set(frame)
    o=scene.camera;o.location=at;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    o.data.type='ORTHO';o.data.ortho_scale=scale
    scene.render.filepath=str(ROOT/'review'/f'{name}.png')
    bpy.ops.render.render(write_still=True)
    print('YM_RENDERED',name,scene.render.filepath)

def demo_frames(start=0,end=25):
    folder=ROOT/'review/demo-frames';folder.mkdir(exist_ok=True)
    scene.render.resolution_x=720;scene.render.resolution_y=520;scene.cycles.samples=8
    # Suspension demonstration on workshop stands: drooping tyres must not cut into the floor.
    root=bpy.data.objects['YM_ROOT'];root.location.z=.12
    stands=[]
    for x in [-.5,.5]:
        name='YM_REVIEW_stand_'+str(x);stand=bpy.data.objects.get(name)
        if not stand:
            bpy.ops.mesh.primitive_cube_add(size=1,location=(x,0,.25))
            stand=bpy.context.object;stand.name=name;stand.dimensions=(.19,.86,.50)
            stand.data.materials.append(bpy.data.materials.get('YM_steel'))
        stand.hide_render=False;stands.append(stand)
    o=scene.camera;o.location=(-2.9,-5.2,3.1)
    o.rotation_euler=(Vector((.25,0,1.1))-o.location).to_track_quat('-Z','Y').to_euler()
    o.data.type='ORTHO';o.data.ortho_scale=5.5
    for i,f in list(enumerate(range(1,122,5)))[start:end]:
        scene.frame_set(f);scene.render.filepath=str(folder/f'{i:03d}.png');bpy.ops.render.render(write_still=True)
    root.location.z=0.;scene.frame_set(1)
    for stand in stands:stand.hide_render=True
    print('YM_DEMO_FRAMES_COMPLETE',start,end,folder)

if __name__=='__main__':setup()
