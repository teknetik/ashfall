"""Near/far LOD pairs under their own rig's clips; CPU renders and independent per-LOD delivery gates."""
import bpy,json,math,sys,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;OUT=H/'production-review/runtime';OUT.mkdir(parents=True,exist_ok=True)
sys.path.append(str(H.parents[1]/'.claude/skills/scenario-blender-expert/scripts'));import bx_audit
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=30
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=10;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.threads_mode='FIXED';sc.render.threads=6;sc.render.resolution_x=2000;sc.render.resolution_y=700;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';world=bpy.data.worlds.new('Runtime review');world.use_nodes=True;sc.world=world
world.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.75,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35
for pos,energy,size in [((2,-4,5),600,5),((-4,-1,3),300,4),((1,3,4),400,4)]:
    light=bpy.data.objects.new('Softbox',bpy.data.lights.new('Softbox','AREA'));sc.collection.objects.link(light);light.location=pos
    light.data.energy=energy;light.data.size=size;light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.01));mat=bpy.data.materials.new('Floor');mat.diffuse_color=(.12,.14,.16,1);bpy.context.object.data.materials.append(mat)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=10.4
cam.location=(0,-8,2.4);cam.rotation_euler=(Vector((0,0,.95))-cam.location).to_track_quat('-Z','Y').to_euler()
people={'grower':(1.67,'rest'),'mender':(1.78,'rest'),'child_a':(1.23,'play'),'child_b':(1.37,'play')};models=[];reports=[]
def points(ob):
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=np.array([e.matrix_world@v.co for v in m.vertices]);e.to_mesh_clear();return v
for index,(name,(height,extra)) in enumerate(people.items()):
    actions={}
    for clip in ['idle','walk',extra]:
        before=set(sc.objects);old_images=set(bpy.data.images)
        # Blender needs the source skin to reconstruct an armature; the engine uses the stripped copies.
        bpy.ops.import_scene.gltf(filepath=str(H/'runtime'/name/'input'/(clip+'.glb')),bone_heuristic='BLENDER');objects=set(sc.objects)-before
        arm=next(o for o in objects if o.type=='ARMATURE');act=arm.animation_data.action;act.use_fake_user=True;actions[clip]=(act,arm.animation_data.action_slot)
        for o in objects:bpy.data.objects.remove(o,do_unlink=True)
        for image in set(bpy.data.images)-old_images:bpy.data.images.remove(image,do_unlink=True)
    for lod in [0,1]:
        before=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(H/'runtime'/name/'rigged_fixed.glb'),merge_vertices=True,bone_heuristic='BLENDER');objects=list(set(sc.objects)-before)
        arm=next(o for o in objects if o.type=='ARMATURE');meshes=[o for o in objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
        selected=next(o for o in meshes if o.name.startswith('char1_lod1')==bool(lod));arm.data.pose_position='REST';bpy.context.view_layer.update()
        gate=bx_audit.deliverable([selected],profile='game',eps=.000001,tol=.001,gap=.003)
        (OUT/f'{name}_lod{lod}_audit.json').write_text(json.dumps(gate,indent=1,default=str))
        tri=sum(len(p.vertices)-2 for p in selected.data.polygons);assert tri<(10000 if lod else 80000),(name,lod,tri)
        v=points(selected);lo=float(v[:,2].min());scale=height/float(np.ptp(v[:,2]));x=-4.2+(index*2+lod)*1.2
        group=bpy.data.objects.new(name+' LOD'+str(lod),None);sc.collection.objects.link(group)
        for o in objects:
            if o.parent not in objects:o.parent=group
            if o.type=='MESH':o.hide_render=o is not selected
        group.scale=(scale,)*3;group.location=(x,0,-lo*scale);arm.data.pose_position='POSE'
        models.append(dict(name=name,lod=lod,arm=arm,mesh=selected,group=group,actions=actions,extra=extra,basez=group.location.z))
        reports.append(dict(name=name,lod=lod,triangles=tri,height=height,gate_pass=gate['pass'],errors=gate['errors']))
        text=bpy.data.curves.new('Label','FONT');text.body=name+' / LOD'+str(lod);text.align_x='CENTER';text.size=.12
        ob=bpy.data.objects.new(text.body,text);sc.collection.objects.link(ob);ob.location=(x,0,2.05);ob.rotation_euler=(math.pi/2,0,0)
for label,phase in [('idle',.0),('walk',.25),('activity',.35)]:
    # All source clips use 30 fps. Choose the phase per action, then freeze each action at that point.
    for m in models:
        act,slot=m['actions'][m['extra'] if label=='activity' else label];start,end=act.frame_range;t=start+(end-start)*phase
        m['arm'].animation_data_create();m['arm'].animation_data.action=act;m['arm'].animation_data.action_slot=slot
        sc.frame_set(int(t),subframe=t-int(t));bpy.context.view_layer.update()
        frozen={p.name:p.matrix_basis.copy() for p in m['arm'].pose.bones}
        m['arm'].animation_data.action=None
        for p in m['arm'].pose.bones:p.matrix_basis=frozen[p.name]
        bpy.context.view_layer.update()
        m['group'].location.z=m['basez'];bpy.context.view_layer.update();m['group'].location.z-=float(points(m['mesh'])[:,2].min())
    bpy.context.view_layer.update();sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
(OUT/'review.json').write_text(json.dumps(reports,indent=1));bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'runtime-residents.blend'))
print('RUNTIME_REVIEW',json.dumps(reports),flush=True)
