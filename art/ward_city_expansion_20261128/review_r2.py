"""CPU source art/geometry review of the owned R2 room and north-edge assets."""
import ast,bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path('/home/teknetik/code/ao2');OUT=R/'art/ward_city_expansion_20261128/review-r2';OUT.mkdir(exist_ok=True)
source=R/'art/vanguard_hall_20260930/review_vanguard_hall.py';tree=ast.parse(source.read_text())
keep=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['tex','mat_setup','simple'] or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SPEC' for t in n.targets)]
env={'bpy':bpy,'Path':Path,'PH':R/'art/vanguard_hall_20260930/polyhaven','WG':R/'art/west_gate_20260926/polyhaven/textures'}
exec(compile(ast.Module(body=keep,type_ignores=[]),str(source),'exec'),env)
for mat in bpy.data.materials:
    if mat.name.startswith('GrowersPreview_'):continue
    if mat.name in env['SPEC']:env['mat_setup'](mat,env['SPEC'][mat.name])
    elif mat.name=='WS_CladTeal':env['mat_setup'](mat,('painted_metal_shutter',2.,(.36,.53,.51),.3,.95,False))
    elif mat.name=='WS_ContainerRust':env['mat_setup'](mat,('rusty_metal_02',2.,(.54,.31,.20),.8,.8,False))
    elif mat.name.startswith('WS_Cloth'):env['simple'](mat,(.4,.35,.26),.92,0)
    elif mat.name=='WS_Deck':env['simple'](mat,(.3,.23,.16),.9,0)
    else:env['simple'](mat,(.11,.135,.14),.72,.5)
    mat.use_backface_culling=True
for col in bpy.data.collections:
    if '_LOD' in col.name:col.hide_render=not col.name.endswith('0')
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=20;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4
sc.render.threads_mode='FIXED';sc.render.threads=6;sc.render.resolution_x=1100;sc.render.resolution_y=730;sc.render.resolution_percentage=100;sc.view_settings.view_transform='AgX'
world=sc.world or bpy.data.worlds.new('R2 review sky');sc.world=world;world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.48,.6,.78,1);bg.inputs[1].default_value=.5
U=lambda p:Vector((-p[0],-p[2],p[1]))
sun=bpy.data.objects.new('R2 Review sun',bpy.data.lights.new('R2 Review sun','SUN'));sc.collection.objects.link(sun);sun.data.energy=3;sun.data.angle=math.radians(2);sun.rotation_euler=U((.5,-.7,-.5)).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('R2 Review camera',bpy.data.cameras.new('R2 Review camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=28;cam.data.clip_end=500
for name,pos,look in [('packing-inside',(68.5,1.7,-18.5),(68.5,1.1,-24.8)),('stores-inside',(69,1.7,62.5),(62,1.1,62.5)),('harvest-inside',(10,1.7,60),(10,1,62.3)),('net-underside',(-18,1.7,67),(-18,3.2,68)),('shared-apron',(20,13,53),(-12,0,46))]:
    cam.location=U(pos);cam.rotation_euler=(U(look)-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
audit=[]
for col in bpy.data.collections:
    if '_LOD' not in col.name:continue
    for obj in col.objects:
        if obj.type!='MESH':continue
        m=obj.data;m.calc_loop_triangles();errors=[]
        if any(not math.isfinite(c) for v in m.vertices for c in v.co):errors.append('nonfinite')
        if not m.uv_layers or len(m.uv_layers[0].data)!=len(m.loops):errors.append('UV topology')
        if any(t.area<1e-12 for t in m.loop_triangles):errors.append('degenerate')
        if any(p.material_index>=len(m.materials) for p in m.polygons):errors.append('material slot')
        audit.append({'object':obj.name,'triangles':len(m.loop_triangles),'errors':errors})
report={'passed':all(not x['errors'] for x in audit),'objects':audit,'scope':'CPU source geometry/render only; Unity import/materials/native gameplay/performance remain unqualified'}
(OUT/'geometry-audit.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'r2-lookdev.blend'))
print('RESULT '+json.dumps({'renders':5,'audited':len(audit),'passed':report['passed']}))
