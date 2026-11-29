"""CPU Cycles material and scale review; render quality is not native-game acceptance."""
import ast,bpy,json,math,sys
from pathlib import Path
from mathutils import Vector

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OUT=HERE/'review';OUT.mkdir(exist_ok=True)
U=lambda p:Vector((-p[0],-p[2],p[1]))

def main():
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'residential-finish.blend'))
    # Append the separately authored balcony/textile collection onto the changed architecture.
    with bpy.data.libraries.load(str(HERE/'domestic.blend'),link=False) as (src,dst):
        dst.collections=[n for n in src.collections if n.startswith('Domestic_LOD')]
    for collection in dst.collections:bpy.context.scene.collection.children.link(collection)
    # Reuse the hall's known material preview mapping without executing its render driver.
    source=ROOT/'art/vanguard_hall_20260930/review_vanguard_hall.py'
    tree=ast.parse(source.read_text())
    keep=[]
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in ['tex','mat_setup','simple']:keep.append(node)
        elif isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SPEC' for t in node.targets):keep.append(node)
    env={'bpy':bpy,'Path':Path,'PH':ROOT/'art/vanguard_hall_20260930/polyhaven','WG':ROOT/'art/west_gate_20260926/polyhaven/textures'}
    exec(compile(ast.Module(body=keep,type_ignores=[]),str(source),'exec'),env)
    for m in bpy.data.materials:
        if m.name in env['SPEC']:env['mat_setup'](m,env['SPEC'][m.name])
        elif m.name=='WS_CladTeal':env['mat_setup'](m,('painted_metal_shutter',2.0,(.36,.53,.51),.3,.95,False))
        elif m.name=='WS_Glass':env['simple'](m,(.055,.09,.105),.24,.12)
        elif m.name=='WS_ClearGlass':
            env['simple'](m,(.15,.22,.23),.15,0)
            bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Transmission Weight'].default_value=.8
        elif m.name=='VH_Brass':env['simple'](m,(.42,.29,.12),.42,1)
        elif m.name.startswith('WS_Cloth'):
            color={'WS_ClothBone':(.62,.56,.43),'WS_ClothMadder':(.34,.075,.045),'WS_ClothIndigo':(.075,.12,.20),'WS_ClothOchre':(.46,.28,.095)}
            env['simple'](m,color.get(m.name,(.4,.35,.27)),.95,0)
        else:env['simple'](m,(.11,.135,.14),.72,.5)
    for c in bpy.data.collections:
        if c.name.startswith(('Residential_LOD','Domestic_LOD')):c.hide_render=not c.name.endswith('LOD0')
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4
    sc.render.threads_mode='FIXED';sc.render.threads=6
    sc.render.resolution_x=1000;sc.render.resolution_y=700;sc.render.resolution_percentage=100
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    world=sc.world or bpy.data.worlds.new('Residential review sky');sc.world=world;world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.48,.60,.78,1);world.node_tree.nodes['Background'].inputs[1].default_value=.45
    sun=bpy.data.objects.new('Review sun',bpy.data.lights.new('Review sun','SUN'));sc.collection.objects.link(sun)
    sun.data.energy=3;sun.data.angle=math.radians(2);sun.rotation_euler=U((.5,-.7,-.5)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=200,location=U((0,-2.45,-60)))
    floor=bpy.context.object;floor.name='Review landscape';m=bpy.data.materials.new('Review ground');env['simple'](m,(.38,.31,.22),.95);floor.data.materials.append(m)
    # A 1.8 m figure made from connected solids, separate from the exported building.
    fm=bpy.data.materials.new('Review figure');env['simple'](fm,(.1,.16,.19),.7)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.22,depth=1.45,location=U((-9,.725,-62)))
    figure=bpy.context.object;figure.name='1.8 m scale figure body';figure.data.materials.append(fm)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.175,location=U((-9,1.625,-62)))
    bpy.context.object.data.materials.append(fm)
    # Review ground covers the terrace only; it never goes into the exported GLB.
    bpy.ops.mesh.primitive_cube_add(size=1,location=U((-7,-1.2,-65.5)))
    terrace=bpy.context.object;terrace.dimensions=(46,41,2.4);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    terrace.data.materials.append(m)
    cam=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Review camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=28;cam.data.clip_end=500
    views=[('court',(-9,2.1,-52),(-9,4.6,-71)),('west_balcony',(-11.2,3.6,-55.8),(-15.5,3.75,-60.75)),('east_balcony',(-8,3.1,-65),(-2.2,3.7,-69.75))]
    for name,pos,look in ([] if '--audit-only' in sys.argv else views):
        cam.location=U(pos);cam.rotation_euler=(U(look)-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'residential-lookdev.blend'))
    # Geometry gates operate on each authored assembly with its intended ground datum.
    sys.path.append(str(ROOT/'.claude/skills/scenario-blender-expert/scripts'))
    import bx_audit
    sys.path.insert(0,str(HERE));from stable_audit import install
    install(bx_audit)
    objs=[o for name in ['Residential_LOD0','Domestic_LOD0'] for o in bpy.data.collections[name].objects if o.type=='MESH']
    audit={o.name:bx_audit.audit(o) for o in objs}
    (OUT/'mesh-audit.json').write_text(json.dumps(audit,indent=1,default=str))
    # Disconnected trim/windows are mounted facade components; report assembly checks separately.
    delivery=bx_audit.deliverable(objs,profile='game',eps=.00001,tol=.002,gap=.02,ground=-2.4)
    (OUT/'delivery-audit.json').write_text(json.dumps(delivery,indent=1,default=str))
    objs1=[o for name in ['Residential_LOD1','Domestic_LOD1'] for o in bpy.data.collections[name].objects if o.type=='MESH']
    delivery1=bx_audit.deliverable(objs1,profile='game',eps=.00001,tol=.002,gap=.02,ground=-2.4)
    (OUT/'delivery-audit-lod1.json').write_text(json.dumps(delivery1,indent=1,default=str))
    print('RESULT '+json.dumps({'renders':len(views),'delivery_pass':delivery.get('pass'),'errors':len(delivery.get('errors',[]))}),flush=True)

if __name__=='__main__':main()
