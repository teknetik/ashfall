"""CPU material previews and geometry audit for the complete authored architecture."""
import ast,bpy,bmesh,json,math,sys,os
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[1];OUT=H/'review';OUT.mkdir(exist_ok=True)
U=lambda p:Vector((-p[0],-p[2],p[1]))
# Keep review within the owned Growers collection family.
for obj in list(bpy.data.objects):
 if obj.name.startswith('Review sun') or obj.name.startswith('Review camera') or obj.name.startswith('Plane'):bpy.data.objects.remove(obj,do_unlink=True)
for collection in bpy.data.collections:
 if not collection.name.startswith('GrowersDraft_'):collection.hide_render=True
source=R/'art/vanguard_hall_20260930/review_vanguard_hall.py';tree=ast.parse(source.read_text());keep=[]
for n in tree.body:
 if isinstance(n,ast.FunctionDef) and n.name in ['tex','mat_setup','simple']:keep.append(n)
 elif isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SPEC' for t in n.targets):keep.append(n)
env={'bpy':bpy,'Path':Path,'PH':R/'art/vanguard_hall_20260930/polyhaven','WG':R/'art/west_gate_20260926/polyhaven/textures'}
exec(compile(ast.Module(body=keep,type_ignores=[]),str(source),'exec'),env)
for m in bpy.data.materials:
 if m.name.startswith('GrowersPreview_'):continue
 if m.name in env['SPEC']:env['mat_setup'](m,env['SPEC'][m.name])
 elif m.name=='WS_CladTeal':env['mat_setup'](m,('painted_metal_shutter',2.,(.36,.53,.51),.3,.95,False))
 elif m.name in ['WS_Deck','TR_Timber','TR_TimberDark','TR_TimberFresh']:env['mat_setup'](m,('rough_wood',1.,(.45,.36,.23),.85,0,False))
 elif m.name=='WS_ContainerRust':env['mat_setup'](m,('rusty_metal_02',2.,(.54,.31,.20),.8,.8,False))
 elif m.name=='WG_Rubber':env['simple'](m,(.035,.035,.03),.95,0)
 elif m.name=='HY_Soil':env['simple'](m,(.08,.055,.025),.98,0)
 elif m.name=='WS_Glass':env['simple'](m,(.055,.09,.105),.24,.12)
 elif m.name.startswith('WS_Cloth'):env['simple'](m,{'WS_ClothBone':(.5,.43,.32),'WS_ClothMadder':(.34,.09,.05),'WS_ClothIndigo':(.06,.14,.18)}.get(m.name,(.4,.3,.2)),.92,0)
 else:env['simple'](m,(.11,.135,.14),.72,.5)
for col in bpy.data.collections:
 if col.name.startswith('GrowersDraft_') and '_LOD' in col.name:col.hide_render=col.name.endswith('1') or col.name.endswith('2')
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=20;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.render.threads_mode='FIXED';sc.render.threads=6
sc.render.resolution_x=1100;sc.render.resolution_y=730;sc.render.resolution_percentage=100;sc.view_settings.view_transform='AgX'
world=sc.world or bpy.data.worlds.new('Review sky');sc.world=world;world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.48,.6,.78,1);bg.inputs[1].default_value=.5
sun=bpy.data.objects.new('Review sun',bpy.data.lights.new('Review sun','SUN'));sc.collection.objects.link(sun);sun.data.energy=3;sun.data.angle=math.radians(2);sun.rotation_euler=U((.5,-.7,-.5)).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200,location=U((-10,-.03,60)));floor=bpy.context.view_layer.objects.active;m=bpy.data.materials.new('Review paving');env['simple'](m,(.38,.35,.28),.95);floor.data.materials.append(m)
cam=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Review camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=28;cam.data.clip_end=500;rendered=0
for name,pos,look in [('overview',(42,29,87),(-10,0,60)),('beds',(-22.5,1.7,58),(-30,1,60)),('cropclose',(-31,1.6,58.5),(-31,.7,61)),('channels',(-12,1.7,61),(-4,1.2,61)),('nursery',(-37,1.7,54),(-37,1.2,49.5)),('packing',(10,1.7,56),(10,1.7,61))]:
 if os.environ.get('GROWERS_REVIEW_VIEWS') and name not in os.environ['GROWERS_REVIEW_VIEWS'].split(','):continue
 cam.location=U(pos);cam.rotation_euler=(U(look)-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True);rendered+=1
# Gate finite coordinates, material slots, UV topology and nondegenerate faces at both LODs.
audit=[]
for col in bpy.data.collections:
 if not col.name.startswith('GrowersDraft_') or '_LOD' not in col.name:continue
 for o in col.objects:
  if o.type!='MESH':continue
  mesh=o.data;mesh.calc_loop_triangles();errors=[]
  if any(not math.isfinite(c) for v in mesh.vertices for c in v.co):errors.append('nonfinite vertex')
  if not mesh.uv_layers or len(mesh.uv_layers[0].data)!=len(mesh.loops):errors.append('UV topology')
  if any(p.material_index>=len(mesh.materials) for p in mesh.polygons):errors.append('material slot')
  if any(t.area<1e-12 for t in mesh.loop_triangles):errors.append('degenerate triangle')
  audit.append({'object':o.name,'triangles':len(mesh.loop_triangles),'errors':errors})
(H/'review/geometry-audit.json').write_text(json.dumps({'passed':all(not a['errors'] for a in audit),'objects':audit},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(H/'growers-lookdev.blend'))
print('RESULT '+json.dumps({'renders':rendered,'audited':len(audit),'passed':all(not a['errors'] for a in audit)}),flush=True)
