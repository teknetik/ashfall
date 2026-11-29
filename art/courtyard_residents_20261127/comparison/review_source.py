"""Inspect original Rodin mesh candidates before either rigging service; originals stay intact."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parents[1]
VERSION='v2' if '--v2' in sys.argv else 'v1'
OUT=H/('production-review/v2' if VERSION=='v2' else 'comparison/source-review');OUT.mkdir(parents=True,exist_ok=True)
HEIGHT={'mender':1.78,'child_a':1.23,'grower':1.67,'child_b':1.37}
names=[a for a in sys.argv[sys.argv.index('--')+1:] if a!='--v2']
for name in names:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(H/f'rodin/{name}/{VERSION}/model.glb'),merge_vertices=True)
    objects=list(bpy.context.scene.objects);meshes=[o for o in objects if o.type=='MESH']
    bpy.context.view_layer.update()
    points=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    low=min(p.z for p in points);high=max(p.z for p in points);scale=HEIGHT[name]/(high-low)
    group=bpy.data.objects.new('Review uniform scale',None);bpy.context.scene.collection.objects.link(group)
    for o in objects:
        if o.parent is None:o.parent=group
    group.scale=(scale,)*3;group.location.z=-low*scale;bpy.context.view_layer.update()
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=12;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3;sc.render.threads_mode='FIXED';sc.render.threads=6
    sc.render.resolution_x=700;sc.render.resolution_y=800;sc.render.resolution_percentage=100
    sc.view_settings.view_transform='AgX'
    world=bpy.data.worlds.new('Soft grey studio');world.use_nodes=True;sc.world=world
    world.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.75,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.45
    for pos,energy,size in [((2,-3,4),450,4),((-3,-1,2),200,3),((1,3,3),300,3)]:
        light=bpy.data.objects.new('Softbox',bpy.data.lights.new('Softbox','AREA'));sc.collection.objects.link(light)
        light.location=pos;light.data.energy=energy;light.data.shape='DISK';light.data.size=size
        light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=200);floor=bpy.context.object
    mat=bpy.data.materials.new('Studio ground');mat.diffuse_color=(.14,.16,.18,1);floor.data.materials.append(mat)
    cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam
    cam.data.type='ORTHO';cam.data.ortho_scale=HEIGHT[name]*1.2
    for label,pos in [('front',(0,-5,HEIGHT[name]*.57)),('back',(2,5,HEIGHT[name]*.57))]:
        cam.location=pos;cam.rotation_euler=(Vector((0,0,HEIGHT[name]*.5))-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(OUT/f'{name}_{label}.png');bpy.ops.render.render(write_still=True)
    report={'source':f'rodin/{name}/{VERSION}/model.glb','triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),'meshes':len(meshes),'source_height':high-low,'review_height':HEIGHT[name],'uniform_scale':scale,'materials':[m.name for o in meshes for m in o.data.materials]}
    (OUT/f'{name}.json').write_text(json.dumps(report,indent=1));print('SOURCE_REVIEW',json.dumps(report),flush=True)
