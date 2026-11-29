"""Bake evaluated mechanics, consolidate fixed geometry per parent, roundtrip GLB.
Source .blend keeps every editable part and live control. No Unity import is implied.
"""
import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
ROOT=Path(__file__).resolve().parent.parent
SOURCE=bpy.data.scenes['RH_SOURCE']
COL=bpy.data.collections['Road Hauler 02']
ROOTOBJ=bpy.data.objects['RH_ROOT']
CONTRACT=json.loads((ROOT/'review/rig-contract.json').read_text())['controls']
KEYS=[1,31,61,91,121,151,181]

def pose(frame):
    stages=[]
    neutral={n:v['default'] for n,v in CONTRACT.items()}
    for f in KEYS:
        p=dict(neutral)
        if f in [31,61]:
            p['steering']=-1 if f==31 else 1
            for i,key in enumerate(['FL','FR','ML','MR','RL','RR']):
                p['travel_'+key]=(.09 if i%2==0 else -.09)*(1 if f==31 else -1)
                p['spin_'+key]=.5 if f==31 else 1.
            p['throttle']=.8
        if f==121:
            for n in ['door_left','door_right','service_left','service_right','tailgate']:p[n]=1.
            p['brake']=1.
        if f==151:
            for n in ['cab_tilt','power_out','tank_lift','service_left','service_right']:p[n]=1.
        stages.append((f,p))
    for (a,p),(b,q) in zip(stages,stages[1:]):
        if a<=frame<=b:
            t=(frame-a)/(b-a)
            return {n:p[n]*(1-t)+q[n]*t for n in CONTRACT}
    return neutral

def apply_pose(values,frame=1):
    SOURCE.frame_set(frame)
    for n,v in values.items():ROOTOBJ[n]=v
    ROOTOBJ.update_tag()
    for o in COL.objects:o.update_tag()
    bpy.context.view_layer.update()

def bounds(objects):
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o in objects if o.type=='MESH' for c in o.bound_box]
    return {'min':[min(v[i] for v in pts) for i in range(3)],'max':[max(v[i] for v in pts) for i in range(3)]}

def main():
    bpy.context.window.scene=SOURCE
    if bpy.data.scenes.get('RH_EXPORT'):raise RuntimeError('Export scene already exists; preserve revision, reopen source-only file before retry')
    old=list(COL.objects)
    keep=[o for o in old if o.type=='EMPTY' or o.constraints or (o.animation_data and o.animation_data.drivers)]
    frames=sorted(set(list(range(1,182,3))+KEYS))
    samples={o.name:[] for o in keep};expected={}
    for f in frames:
        apply_pose(pose(f),f)
        dg=bpy.context.evaluated_depsgraph_get()
        for o in keep:
            evaluated=o.evaluated_get(dg)
            world=evaluated.matrix_world.copy()
            parentworld=o.parent.evaluated_get(dg).matrix_world if o.parent else Matrix.Identity(4)
            loc,rot,scale=(parentworld.inverted()@world).decompose()
            samples[o.name].append((f,tuple(loc),tuple(rot),tuple(scale)))
            if f in KEYS and (o.type=='EMPTY' and o.get('component_id') or o.constraints):
                expected.setdefault(f,{})[o.name]={'location':list(world.translation),'rotation':list(world.to_quaternion()),'scale':list(world.to_scale())}
    apply_pose(pose(1));source_bounds=bounds(old)
    out=bpy.data.scenes.new('RH_EXPORT');bpy.context.window.scene=out
    out.render.fps=30;out.frame_start=1;out.frame_end=181
    mapping={}
    for o in keep:
        n=o.copy();n.data=o.data.copy() if o.type=='MESH' else None;n.animation_data_clear()
        for c in list(n.constraints):n.constraints.remove(c)
        out.collection.objects.link(n);n.name='RH_EXPORT_'+o.name;n['source_node_id']=o.name;mapping[o.name]=n
    for o in keep:
        n=mapping[o.name];n.parent=mapping.get(o.parent.name) if o.parent else None;n.matrix_parent_inverse=Matrix.Identity(4);n.rotation_mode='QUATERNION'
        seq=samples[o.name];first=seq[0][1:]
        n.location=first[0];n.rotation_quaternion=first[1];n.scale=first[2]
        animated=any(any(abs(a-b)>1e-6 for aa,bb in zip(first,s[1:]) for a,b in zip(aa,bb)) for s in seq[1:])
        if animated:
            for f,l,r,s in seq:
                n.location=l;n.rotation_quaternion=r;n.scale=s
                for path in ['location','rotation_quaternion','scale']:n.keyframe_insert(data_path=path,frame=f)
            n.animation_data.action.name='RH_mechanism_'+o.name
    groups={}
    for o in old:
        if o.type=='MESH' and o not in keep:
            glazing=all(m and (m.get('surface_role')=='glazing' or m.name.startswith('RH_glass')) for m in o.data.materials)
            groups.setdefault((o.parent.name,glazing),[]).append(o)
    for (parentname,glazing),objects in groups.items():
        inv=bpy.data.objects[parentname].matrix_world.inverted();verts=[];faces=[];materials=[];matids=[];smooth=[];uvs=[]
        for o in objects:
            xf=inv@o.matrix_world;offset=len(verts);verts.extend(xf@v.co for v in o.data.vertices)
            slots=[]
            for m in o.data.materials:
                if m not in materials:materials.append(m)
                slots.append(materials.index(m))
            uv=o.data.uv_layers.active
            for p in o.data.polygons:
                faces.append(tuple(offset+i for i in p.vertices));matids.append(slots[p.material_index]);smooth.append(p.use_smooth)
                uvs.extend(tuple(uv.data[i].uv) for i in p.loop_indices)
        batchname='RH_BATCH_'+parentname+('_GLASS' if glazing else '')
        me=bpy.data.meshes.new(batchname);me.from_pydata(verts,[],faces);me.update()
        for m in materials:me.materials.append(m)
        uv=me.uv_layers.new(name='UVMap')
        for d,xy in zip(uv.data,uvs):d.uv=xy
        for p,mi,sm in zip(me.polygons,matids,smooth):p.material_index=mi;p.use_smooth=sm
        n=bpy.data.objects.new(batchname,me);out.collection.objects.link(n);n.parent=mapping[parentname];n['source_parts']=len(objects);n['component_id']=bpy.data.objects[parentname].get('component_id',parentname);n['glazing']=glazing
    out.frame_set(1);bpy.context.view_layer.update();export_bounds=bounds(out.objects)
    bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=next(o for o in out.objects if o.type=='MESH')
    props=bpy.ops.export_scene.gltf.get_rna_type().properties
    kwargs={'filepath':str(ROOT/'export/road-hauler-r2.glb'),'use_selection':True,'use_active_scene':True,'export_extras':True,'export_animations':True,'export_yup':True,'export_force_sampling':True,'export_frame_range':True,'export_frame_step':1,'export_animation_name':'RH_mechanism_demo','export_nla_strips_merged_animation_name':'RH_mechanism_demo','export_anim_scene_split_object':False}
    kwargs={k:v for k,v in kwargs.items() if k in props}
    for field,want in [('export_format','GLB'),('export_animation_mode','SCENE'),('export_materials','EXPORT')]:
        if field not in props:continue
        allowed=[e.identifier for e in props[field].enum_items]
        if not allowed:
            import io_scene_gltf2
            definition=io_scene_gltf2.ExportGLTF2_Base.__annotations__[field].keywords['items'];items=definition(None,bpy.context) if callable(definition) else definition
            allowed=[item[0] for item in items]
        if want not in allowed:raise RuntimeError((field,want,allowed))
        kwargs[field]=want
    result=bpy.ops.export_scene.gltf(**kwargs)
    if 'FINISHED' not in result:raise RuntimeError('Export failed')
    imported_scene=bpy.data.scenes.new('RH_VERIFY_IMPORT');bpy.context.window.scene=imported_scene;imported_scene.render.fps=30
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'export/road-hauler-r2.glb'));imported_scene.frame_set(1);bpy.context.view_layer.update()
    actual=bounds(imported_scene.objects);err=max(abs(export_bounds[k][i]-actual[k][i]) for k in ['min','max'] for i in range(3))
    poses=[]
    for f,targets in expected.items():
        imported_scene.frame_set(f);bpy.context.view_layer.update()
        for name,want in targets.items():
            found=[o for o in imported_scene.objects if o.get('source_node_id')==name]
            if len(found)!=1:raise RuntimeError(('Ambiguous imported joint',name,[o.name for o in found]))
            m=found[0].matrix_world;angle=m.to_quaternion().rotation_difference(Quaternion(want['rotation'])).angle
            poses.append({'frame':f,'node':name,'translation_m':(m.translation-Vector(want['location'])).length,'rotation_rad':min(angle,abs(2*math.pi-angle)),'scale_error':(m.to_scale()-Vector(want['scale'])).length})
    meshes=[o for o in imported_scene.objects if o.type=='MESH']
    for o in meshes:o.data.calc_loop_triangles()
    report={'source_bounds':source_bounds,'export_bounds':export_bounds,'reimport_bounds':actual,'bound_error_m':err,'pose_checks':poses,'max_translation_m':max(p['translation_m'] for p in poses),'max_rotation_rad':max(p['rotation_rad'] for p in poses),'max_scale_error':max(p['scale_error'] for p in poses),'nodes':len(imported_scene.objects),'meshes':len(meshes),'triangles':sum(len(o.data.loop_triangles) for o in meshes),'animated_nodes':sum(bool(o.animation_data and o.animation_data.action) for o in imported_scene.objects),'export_options':kwargs,'source_controls_linked_action':False,'limitations':'Discrete transform/bounds roundtrip only; native driving/material/performance qualification pending.'}
    report['passed']=err<.002 and report['max_translation_m']<.003 and report['max_rotation_rad']<.003 and report['max_scale_error']<.002 and report['animated_nodes']>0
    (ROOT/'review/export-check.json').write_text(json.dumps(report,indent=2))
    imported_scene.frame_set(1);bpy.context.window.scene=SOURCE;apply_pose(pose(1))
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
    print('RH_EXPORT',json.dumps({k:report[k] for k in ['passed','nodes','meshes','triangles','bound_error_m','max_translation_m','max_rotation_rad','max_scale_error','animated_nodes']}),flush=True)
    if not report['passed']:raise RuntimeError('Roundtrip failed; retain report')

if __name__=='__main__':main()
