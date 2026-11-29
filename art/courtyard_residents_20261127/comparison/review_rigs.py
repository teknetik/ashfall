"""Matched-direction joint poses for both raw provider rigs. No weight repair; comparison only."""
import bpy,json,math,sys,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[2]
OUT=H/'review';OUT.mkdir(exist_ok=True)
sys.path.append(str(R/'.claude/skills/scenario-blender-expert/scripts'));import bx_audit
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=12;sc.cycles.use_denoising=True
sc.cycles.max_bounces=3;sc.render.threads_mode='FIXED';sc.render.threads=6
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
world=bpy.data.worlds.new('Comparison studio');world.use_nodes=True;sc.world=world
world.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.75,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35
for pos,energy,size in [((2,-4,5),600,5),((-4,-1,3),300,4),((1,3,4),400,4)]:
    light=bpy.data.objects.new('Studio softbox',bpy.data.lights.new('Studio softbox','AREA'));sc.collection.objects.link(light)
    light.location=pos;light.data.energy=energy;light.data.shape='DISK';light.data.size=size
    light.rotation_euler=(Vector((0,0,.8))-light.location).to_track_quat('-Z','Y').to_euler()
floor_mat=bpy.data.materials.new('Neutral studio floor');floor_mat.diffuse_color=(.12,.14,.16,1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.01));bpy.context.object.data.materials.append(floor_mat)
cam=bpy.data.objects.new('Comparison camera',bpy.data.cameras.new('Comparison camera'));sc.collection.objects.link(cam);sc.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=5.3
cam.location=(0,-7,2.6);cam.rotation_euler=(Vector((0,0,.9))-cam.location).to_track_quat('-Z','Y').to_euler()
height={'mender':1.78,'child_a':1.23};models=[]

def coords(meshes):
    dg=bpy.context.evaluated_depsgraph_get();result=[]
    for o in meshes:
        e=o.evaluated_get(dg);m=e.to_mesh();v=np.array([e.matrix_world@v.co for v in m.vertices]);e.to_mesh_clear();result.append(v)
    return np.concatenate(result)

for x,(person,provider) in zip([-1.95,-.65,.65,1.95],[('mender','rodin'),('mender','meshy'),('child_a','rodin'),('child_a','meshy')]):
    before=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(H/provider/person/'rigged.glb'),merge_vertices=True,bone_heuristic='BLENDER')
    imported=list(set(sc.objects)-before);arm=next(o for o in imported if o.type=='ARMATURE');meshes=[o for o in imported if o.type=='MESH' and any(mod.type=='ARMATURE' for mod in o.modifiers)]
    for o in imported:o.animation_data_clear()
    for p in arm.pose.bones:p.matrix_basis.identity()
    bpy.context.view_layer.update();v=coords(meshes);low=float(v[:,2].min());rawheight=float(np.ptp(v[:,2]));scale=height[person]/rawheight
    group=bpy.data.objects.new(person+' '+provider,None);sc.collection.objects.link(group)
    for o in imported:
        if o.parent not in imported:o.parent=group
    group.scale=(scale,)*3;group.location=(x,0,-low*scale);bpy.context.view_layer.update()
    rest=coords(meshes);unweighted=0;maxweights=0
    for o in meshes:
        for vtx in o.data.vertices:
            weights=[g.weight for g in vtx.groups if g.weight>.00001]
            unweighted+=not weights;maxweights=max(maxweights,len(weights))
    bone_names=[b.name for b in arm.data.bones]
    # Apply the review's uniform scale consistently to the armature, mesh and parent. Raw GLBs stay untouched.
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes+[arm,group]:o.select_set(True)
    bpy.context.view_layer.objects.active=group
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bpy.context.view_layer.update()
    # Audit raw topology in bind pose after unit normalization, with no weight repair.
    gate=bx_audit.deliverable(meshes,profile='game',eps=.000001,tol=.001,gap=.003)
    (OUT/f'{person}_{provider}_delivery-audit.json').write_text(json.dumps(gate,indent=1,default=str))
    report={'person':person,'provider':provider,'raw_height_m':rawheight,'review_height_m':height[person],'uniform_scale':scale,'bones':len(bone_names),'bone_names':bone_names,'unweighted_vertices':unweighted,'max_influences':maxweights,'triangles':sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes),'delivery_audit_pass':gate['pass'],'delivery_errors':gate['errors'],'poses':{}}
    models.append(dict(person=person,provider=provider,arm=arm,meshes=meshes,group=group,basez=group.location.z,report=report,rest=rest))
    label=bpy.data.curves.new('Provider label','FONT');label.body=('ADULT' if person=='mender' else 'CHILD')+' / '+provider.upper();label.align_x='CENTER';label.size=.105;label.extrude=0
    ob=bpy.data.objects.new(label.body,label);sc.collection.objects.link(ob);ob.location=(x,0,2.05);ob.rotation_euler=(math.pi/2,0,0)

def direction(m,bone,child,target):
    arm=m['arm'];p=arm.pose.bones.get(bone);c=arm.pose.bones.get(child)
    if p is None or c is None:raise RuntimeError(f'{m["provider"]}: missing {bone}/{child}')
    current=(c.head-p.head).normalized();desired=(arm.matrix_world.inverted().to_3x3()@Vector(target)).normalized()
    rot=current.rotation_difference(desired).to_matrix().to_4x4();head=p.head.copy()
    p.matrix=Matrix.Translation(head)@rot@Matrix.Translation(-head)@p.matrix;bpy.context.view_layer.update()

def pose(m,name):
    arm=m['arm'];m['group'].location.z=m['basez']
    for p in arm.pose.bones:p.matrix_basis.identity()
    bpy.context.view_layer.update()
    for side in ['Left','Right']:
        s=1 if (arm.matrix_world@arm.pose.bones[side+'Arm'].head).x>m['group'].location.x else -1
        up=(s*.14,0,-1);fore=(s*.06,-.12,-1)
        if name=='elbows':up=(s*.28,-1,.05);fore=(s*.1,-.35,.95)
        if name=='wave' and side=='Left':up=(s*.6,0,.6);fore=(0,0,1)
        direction(m,side+'Arm',side+'ForeArm',up);direction(m,side+'ForeArm',side+'Hand',fore)
        if name=='crouch':
            direction(m,side+'UpLeg',side+'Leg',(s*.12,-.65,-.75));direction(m,side+'Leg',side+'Foot',(s*.05,.55,-.84))
            direction(m,side+'Foot',side+'ToeBase',(0,-1,0))
    v=coords(m['meshes']);m['group'].location.z-=float(v[:,2].min());bpy.context.view_layer.update()
    v=coords(m['meshes']);assert np.isfinite(v).all()
    m['report']['poses'][name]={'height_m':float(np.ptp(v[:,2])),'width_m':float(np.ptp(v[:,0])),'floor_alignment_m':float(m['group'].location.z-m['basez']),'finite':True}

for name in ['standing','elbows','crouch','wave']:
    for m in models:pose(m,name)
    sc.render.filepath=str(OUT/f'matched_{name}.png');bpy.ops.render.render(write_still=True)
for m in models:(OUT/f'{m["person"]}_{m["provider"]}.json').write_text(json.dumps(m['report'],indent=1,default=str))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'matched-rig-comparison.blend'))
print('MATCHED_REVIEW_DONE',flush=True)
