"""Consolidate fixed pieces per assembly, bake real transforms, export and re-import GLB.
Source remains separate in its .blend. No Blender drivers required in the portable file.
"""
import bpy,json,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parent.parent
SCENE=bpy.context.scene
OWN=bpy.data.collections['Karaveen Yard Mule 20261128']

def bounds(objects):
    bpy.context.view_layer.update()
    vs=[o.matrix_world@Vector(c) for o in objects if o.type=='MESH' for c in o.bound_box]
    return {'min':[min(v[i] for v in vs) for i in range(3)],'max':[max(v[i] for v in vs) for i in range(3)]}

def main():
    # Retry only this isolated asset's derivative scenes; preserve the authored source scene.
    for scene in list(bpy.data.scenes):
        if scene!=SCENE and scene.name.startswith(('YM_EXPORT','YM_VERIFY_IMPORT')):
            for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.scenes.remove(scene)
    SCENE.frame_set(1);bpy.context.view_layer.update()
    old_objects=list(OWN.all_objects)
    keep=[o for o in old_objects if o.type=='EMPTY' or (o.animation_data and o.animation_data.drivers)]
    frames=sorted(set(list(range(1,122,3))+[21,41,61,81,101,111,121]))
    samples={o.name:[] for o in keep}
    pose_expected={}
    for f in frames:
        SCENE.frame_set(f);bpy.context.view_layer.update()
        for o in keep:
            loc,rot,scale=o.matrix_basis.decompose()
            samples[o.name].append((f,tuple(loc),tuple(rot),tuple(scale)))
        if f in [1,21,41,81,101]:
            pose_expected[f]={o.get('component_id'):{'location':list(o.matrix_world.translation),'rotation':list(o.matrix_world.to_quaternion()),'scale':list(o.matrix_world.to_scale())} for o in keep if o.type=='EMPTY' and o.get('component_id') in ['nose_service','power_cassette','tailgate','upright_FL','wheel_FL','upright_FR','wheel_FR','upright_RL','wheel_RL','upright_RR','wheel_RR']}
    SCENE.frame_set(1);bpy.context.view_layer.update()
    expected=bounds(old_objects)
    outscene=bpy.data.scenes.new('YM_EXPORT')
    bpy.context.window.scene=outscene
    outscene.frame_start=1;outscene.frame_end=121;outscene.render.fps=30
    mapping={}
    # Empties carry IDs, actual joint axes, mount sockets; special moving meshes stay independent.
    for o in keep:
        n=o.copy();n.data=o.data.copy() if o.type=='MESH' else None;n.animation_data_clear()
        outscene.collection.objects.link(n);n.name='EXPORT_'+o.name;mapping[o.name]=n
    for o in keep:
        n=mapping[o.name]
        n.parent=mapping.get(o.parent.name) if o.parent else None
        n.matrix_parent_inverse=o.matrix_parent_inverse.copy();n.matrix_basis=o.matrix_basis.copy()
        n.rotation_mode='QUATERNION'
        # Baking every driven object is inexpensive; unchanging nodes do not need channels.
        seq=samples[o.name]
        n.location=seq[0][1];n.rotation_quaternion=seq[0][2];n.scale=seq[0][3]
        first=seq[0][1:]
        animated=any(any(abs(a-b)>1e-6 for aa,bb in zip(first,s[1:]) for a,b in zip(aa,bb)) for s in seq[1:])
        if animated:
            for f,loc,rot,scale in seq:
                n.location=loc;n.rotation_quaternion=rot;n.scale=scale
                for path in ['location','rotation_quaternion','scale']:n.keyframe_insert(data_path=path,frame=f)
            n.animation_data.action.name='YM_mechanism_demo_'+o.name
    # Bake all ordinary source geometry into the local frame of its actual moving parent.
    groups={}
    for o in old_objects:
        if o.type=='MESH' and o not in keep:groups.setdefault(o.parent.name,[]).append(o)
    for parent_name,objects in groups.items():
        parent=mapping[parent_name]
        src_parent=bpy.data.objects[parent_name]
        inv=src_parent.matrix_world.inverted()
        verts=[];faces=[];matidx=[];materials=[];smooth=[]
        for o in objects:
            xf=inv@o.matrix_world;offset=len(verts)
            verts.extend([xf@v.co for v in o.data.vertices])
            localm=[]
            for m in o.data.materials:
                if m not in materials:materials.append(m)
                localm.append(materials.index(m))
            for p in o.data.polygons:
                faces.append(tuple(offset+i for i in p.vertices));matidx.append(localm[p.material_index]);smooth.append(p.use_smooth)
        me=bpy.data.meshes.new('EXPORT_GEOMETRY_'+parent_name);me.from_pydata(verts,[],faces);me.update()
        for m in materials:me.materials.append(m)
        uv=me.uv_layers.new(name='UVMap');li=0
        for o in objects:
            srcuv=o.data.uv_layers.active
            for srcp in o.data.polygons:
                for src_li in srcp.loop_indices:uv.data[li].uv=srcuv.data[src_li].uv;li+=1
        for p,m,s in zip(me.polygons,matidx,smooth):p.material_index=m;p.use_smooth=s
        n=bpy.data.objects.new('EXPORT_MESH_'+parent_name,me);outscene.collection.objects.link(n);n.parent=parent
        n['component_id']=src_parent.get('component_id',parent_name);n['source_parts']=len(objects)
    outscene.frame_set(1);bpy.context.view_layer.update()
    for o in outscene.objects:o.select_set(True)
    bpy.context.view_layer.objects.active=next(o for o in outscene.objects if o.type=='MESH')
    props=bpy.ops.export_scene.gltf.get_rna_type().properties
    kwargs={'filepath':str(ROOT/'export/yard-mule-r1.glb'),'use_selection':True,'export_extras':True,'export_animations':True,'export_yup':True,'export_force_sampling':True,'export_frame_range':True,'export_frame_step':1,'export_animation_name':'YM_mechanism_demo','export_nla_strips_merged_animation_name':'YM_mechanism_demo','export_anim_scene_split_object':False}
    kwargs={k:v for k,v in kwargs.items() if k in props}
    for field,want in [('export_format','GLB'),('export_animation_mode','SCENE'),('export_materials','EXPORT')]:
        if field in props:
            allowed=[e.identifier for e in props[field].enum_items]
            if not allowed:
                import io_scene_gltf2
                definition=io_scene_gltf2.ExportGLTF2_Base.__annotations__[field].keywords['items']
                items=definition(None,bpy.context) if callable(definition) else definition
                allowed=[item[0] for item in items]
            if want not in allowed:raise RuntimeError(f'{field} missing {want}: {allowed}')
            kwargs[field]=want
    result=bpy.ops.export_scene.gltf(**kwargs)
    if 'FINISHED' not in result:raise RuntimeError('GLB export failed')
    original_export_objects=list(outscene.objects)
    export_bounds=bounds(original_export_objects)
    verify=bpy.data.scenes.new('YM_VERIFY_IMPORT');bpy.context.window.scene=verify
    verify.render.fps=outscene.render.fps
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'export/yard-mule-r1.glb'))
    # Scene-mode exporter preserves frame/30 timestamps; re-import uses the same 30fps clock.
    verify.frame_set(1);bpy.context.view_layer.update()
    imported=list(verify.objects);actual=bounds(imported)
    err=max(abs(export_bounds[k][i]-actual[k][i]) for k in ['min','max'] for i in range(3))
    me=[o for o in imported if o.type=='MESH']
    for o in me:o.data.calc_loop_triangles()
    actions=[o.animation_data.action for o in imported if o.animation_data and o.animation_data.action]
    pose_errors=[]
    for f,targets in pose_expected.items():
        verify.frame_set(f);bpy.context.view_layer.update()
        for cid,pose in targets.items():
            found=[o for o in imported if o.type=='EMPTY' and o.get('component_id')==cid]
            if len(found)!=1:raise RuntimeError(f'Missing/ambiguous imported node {cid}')
            from mathutils import Quaternion
            matrix=found[0].matrix_world
            delta=(matrix.translation-Vector(pose['location'])).length
            angle=matrix.to_quaternion().rotation_difference(Quaternion(pose['rotation'])).angle
            angle=min(angle,abs(2*math.pi-angle))
            scale=(matrix.to_scale()-Vector(pose['scale'])).length
            pose_errors.append({'frame':f,'component':cid,'translation_error_m':delta,'rotation_error_rad':angle,'scale_error':scale})
    motion_error=max(x['translation_error_m'] for x in pose_errors)
    rotation_error=max(x['rotation_error_rad'] for x in pose_errors)
    scale_error=max(x['scale_error'] for x in pose_errors)
    verify.frame_set(1)
    report={'expected_bounds':expected,'export_bounds':export_bounds,'reimport_bounds':actual,'bound_error_m':err,'export_objects':len(original_export_objects),'reimport_objects':len(imported),'reimport_meshes':len(me),'reimport_triangles':sum(len(o.data.loop_triangles) for o in me),'animated_nodes':len(actions),'pose_checks':pose_errors,'max_pose_translation_error_m':motion_error,'max_pose_rotation_error_rad':rotation_error,'max_pose_scale_error':scale_error,'frames':frames,'export_options':kwargs,'passed':err<.002 and len(actions)>0 and motion_error<.003 and rotation_error<.003 and scale_error<.001,'limitations':'Reimport geometry, bounds, animation presence and selected joint transforms checked. Unity driving, repair gameplay, LODs, material performance and native integration are not tested.'}
    report['timeline']={'fps':30,'source_first_frame':1,'reimport_first_frame':1,'duration_seconds':4,'note':'Scene export preserves frame/30 timestamps, so re-import must also use30fps.'}
    (ROOT/'review/export-check.json').write_text(json.dumps(report,indent=2))
    manifest=json.loads((ROOT/'export/parts.json').read_text())
    manifest['export_meshes']=len(me);manifest['export_nodes']=len(imported)
    manifest['rig_controls']=json.loads((ROOT/'review/rig-contract.json').read_text())
    manifest['export_check']='../review/export-check.json'
    (ROOT/'export/parts.json').write_text(json.dumps(manifest,indent=2))
    # Leave the imported file available for one independent review render, source scene active afterwards.
    bpy.context.window.scene=SCENE;SCENE.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'yard-mule-r1.blend'))
    print('YM_EXPORT_CHECK',json.dumps({k:report[k] for k in ['passed','bound_error_m','max_pose_translation_error_m','max_pose_rotation_error_rad','max_pose_scale_error','reimport_objects','reimport_meshes','reimport_triangles','animated_nodes']}))
    if not report['passed']:raise RuntimeError('GLB roundtrip verification failed')

if __name__=='__main__':main()
