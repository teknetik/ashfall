"""Run run(name) through LIVE Blender MCP under root's exclusive capped GPU/Blender window.
Imports only the selected worker, preserves the52 Rodin joints and original source, makes60k/8k LODs.
No scene reset and no Unity/Assets writes. This file is staged until actually executed and reviewed.
"""
import bpy,json,sys,math,bmesh
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent
def tris(o):o.data.calc_loop_triangles();return len(o.data.loop_triangles)
def enum_items(field):
    props=bpy.ops.export_scene.gltf.get_rna_type().properties
    if field not in props:return []
    allowed=[i.identifier for i in props[field].enum_items]
    if not allowed:
        import io_scene_gltf2
        p=io_scene_gltf2.ExportGLTF2_Base.__annotations__[field].keywords['items']
        allowed=[i[0] for i in (p(None,bpy.context) if callable(p) else p)]
    return allowed
def run(name,target=50000,far=7000):
    tag='Ward person '+name+' 20261130'
    old=bpy.data.collections.get(tag)
    if old:
        for o in list(old.all_objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(old)
    col=bpy.data.collections.new(tag);bpy.context.scene.collection.children.link(col)
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(H/name/'rigged.glb'),merge_vertices=True)
    imported=list(set(bpy.context.scene.objects)-before)
    for o in imported:
        for c in list(o.users_collection):c.objects.unlink(o)
        col.objects.link(o)
    arms=[o for o in imported if o.type=='ARMATURE'];assert len(arms)==1
    arm=arms[0]
    # glTF importer creates an80-triangle Icosphere for bone display. It is not character geometry.
    meshes=[o for o in imported if o.type=='MESH' and any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers)];assert meshes
    for o in imported:
        if o.type=='MESH' and o not in meshes:o.hide_render=True;o.hide_set(True)
    for o in imported:o.animation_data_clear()
    for pb in arm.pose.bones:pb.matrix_basis.identity()
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:o.select_set(True)
    ch=max(meshes,key=lambda o:len(o.data.vertices));bpy.context.view_layer.objects.active=ch
    if len(meshes)>1:bpy.ops.object.join()
    # Remove stale imported split normals before reduction; regenerate them on the reduced surface.
    try:bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except (AttributeError,RuntimeError):pass
    bm=bmesh.new();bm.from_mesh(ch.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001);bm.to_mesh(ch.data);bm.free()
    ch.name='char1';arm.name='Armature'
    aliases={'Neck':'neck','Spine':'Spine02','Spine1':'Spine01','Spine2':'Spine'}
    for bone in list(arm.data.bones):
        if bone.name in aliases:
            old=bone.name
            if ch.vertex_groups.get(old): ch.vertex_groups[old].name=aliases[old]
            bone.name=aliases[old]
    joints=set(b.name for b in arm.data.bones)
    assert set(['Hips','Head','LeftHand','RightHand','LeftArm','RightArm','LeftForeArm','RightForeArm'])<=joints
    bpy.context.view_layer.update()
    names={g.index:g.name for g in ch.vertex_groups}
    def guard(n):return 1. if n=='Head' else .8 if 'Hand' in n else .4 if n=='Neck' else 0.
    weights={v.index:sum(g.weight*guard(names.get(g.group,'')) for g in v.groups) for v in ch.data.vertices}
    hard=sum(len(f.vertices)-2 for f in ch.data.polygons if all(weights[i]>=.99999 for i in f.vertices))
    assert target>hard+5000,('Protected head leaves no usable body budget',hard,target)
    lod1=ch.copy();lod1.data=ch.data.copy();lod1.name='char1_lod1';col.objects.link(lod1)
    rec={'source_triangles':tris(ch),'protected_head_triangles':hard,'bones':len(arm.data.bones),'bone_names':sorted(joints),'armature_name':arm.name,'lods':{}}
    for obj,budget,coarse in [(ch,target,False),(lod1,far,True)]:
        bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
        group=obj.vertex_groups.new(name='runtime_detail_guard')
        for v in obj.data.vertices:
            w=sum(g.weight*guard(names.get(g.group,'')) for g in v.groups)
            if w>.04:group.add([v.index],min(.80,w) if coarse else w,'REPLACE')
        d=obj.modifiers.new('Runtime LOD','DECIMATE');d.ratio=min(1.,budget/tris(obj));d.use_collapse_triangulate=True
        d.vertex_group=group.name;d.invert_vertex_group=True;d.vertex_group_factor=1. if coarse else 6.
        while obj.modifiers[0]!=d:bpy.ops.object.modifier_move_up(modifier=d.name)
        bpy.ops.object.modifier_apply(modifier=d.name)
        if obj.vertex_groups.get('runtime_detail_guard'):obj.vertex_groups.remove(obj.vertex_groups['runtime_detail_guard'])
        for f in obj.data.polygons:f.use_smooth=True
        rec['lods'][obj.name]=tris(obj)
    bpy.context.view_layer.update()
    co=[ch.matrix_world@Vector(v) for v in ch.bound_box]
    lo=[min(v[i] for v in co) for i in range(3)];hi=[max(v[i] for v in co) for i in range(3)]
    rec['blender_bounds']={'min':lo,'max':hi};rec['source_height_m']=hi[2]-lo[2]
    rec['intended_height_m']=next(p['height'] for p in json.loads((H/'people.json').read_text()) if p['id']==name)
    rec['unity_uniform_scale']=rec['intended_height_m']/rec['source_height_m']
    rec['unity_ground_offset_m']=-lo[2]*rec['unity_uniform_scale']
    for o in imported:
        if o.type not in ['MESH','ARMATURE']:o['worker_id']=name
    bpy.ops.object.select_all(action='DESELECT')
    for o in [arm,ch,lod1]:o.select_set(True)
    bpy.context.view_layer.objects.active=arm
    # Keep the delivered 4K sources intact and resize only imported runtime images.
    for material in ch.data.materials:
        if material and material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type=='TEX_IMAGE' and node.image:
                    size=2048 if node.image.colorspace_settings.name=='sRGB' else 1024
                    if node.image.size[0]>size:
                        node.image.scale(size,size)
                        node.image.pack()
    out=H/'runtime'/name;out.mkdir(parents=True,exist_ok=True)
    props=bpy.ops.export_scene.gltf.get_rna_type().properties
    kw={'filepath':str(out/'rigged_fixed.glb'),'use_selection':True,'export_skins':True,'export_animations':False,'export_morph':False,'export_yup':True,'export_tangents':True,'export_influence_nb':4,'export_all_influences':False,'export_extras':True}
    kw={k:v for k,v in kw.items() if k in props}
    assert 'GLB' in enum_items('export_format');kw['export_format']='GLB'
    bpy.ops.export_scene.gltf(**kw)
    rec['export_options']=kw;rec['status']='geometry exported; visual QA and clip bind checks required'
    (out/'build.json').write_text(json.dumps(rec,indent=2))
    bpy.data.libraries.write(str(out/'source.blend'),{col},fake_user=True)
    lod1.hide_set(True);lod1.hide_render=True
    print('WORKER_RUNTIME_STAGED',name,json.dumps({k:rec[k] for k in ['source_triangles','bones','lods','source_height_m','unity_uniform_scale']}))
    return rec
