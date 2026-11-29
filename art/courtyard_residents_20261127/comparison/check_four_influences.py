"""Measure the effect of four normalized influences on Rodin's two rigs; raw files remain untouched."""
import ast,bpy,json,math,sys,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;OUT=H/'review'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'matched-rig-comparison.blend'))
tree=ast.parse((H/'review_rigs.py').read_text())
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),'review_rigs-functions','exec'))
models=[];report=[]
for person in ['mender','child_a']:
    group=bpy.data.objects[person+' rodin'];arm=next(o for o in group.children_recursive if o.type=='ARMATURE')
    meshes=[o for o in group.children_recursive if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
    m=dict(person=person,provider='rodin',group=group,arm=arm,meshes=meshes,basez=group.location.z,report={'poses':{}})
    before={}
    for name in ['standing','elbows','crouch','wave']:pose(m,name);before[name]=coords(meshes)
    changed=0;dropped=0
    for o in meshes:
        for v in o.data.vertices:
            w=sorted([(g.group,g.weight) for g in v.groups if g.weight>0],key=lambda x:-x[1])
            if len(w)<=4:continue
            total=sum(x[1] for x in w[:4]);changed+=1
            for idx,_ in w[4:]:o.vertex_groups[idx].remove([v.index]);dropped+=1
            for idx,value in w[:4]:o.vertex_groups[idx].add([v.index],value/total,'REPLACE')
        o.data.update()
    result={'person':person,'changed_vertices':changed,'dropped_influences':dropped,'poses':{}}
    for name in before:
        pose(m,name);delta=np.linalg.norm(coords(meshes)-before[name],axis=1)*1000
        result['poses'][name]={'rms_mm':float(np.sqrt(np.mean(delta**2))),'p99_mm':float(np.percentile(delta,99)),'max_mm':float(delta.max())}
    # Review-only derived export at the intended height, centered at X/Y zero, with the same detailed geometry.
    for p in arm.pose.bones:p.matrix_basis.identity()
    group.location.x=0;group.location.y=0;group.location.z=m['basez'];bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes+[arm,group]:o.select_set(True)
    bpy.context.view_layer.objects.active=arm
    path=H/'rodin'/person/'derived-four-influences.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',export_skins=True,export_animations=False,export_morph=False,export_yup=True,export_tangents=True,export_influence_nb=4)
    result['derived_export']=str(path.relative_to(H));report.append(result)
    group.location.x=-1.95 if person=='mender' else .65;models.append(m)
(OUT/'four-influence-check.json').write_text(json.dumps(report,indent=1))
# Existing Meshy models remain unchanged and provide the same view comparison.
for person in ['mender','child_a']:
    group=bpy.data.objects[person+' meshy'];arm=next(o for o in group.children_recursive if o.type=='ARMATURE')
    models.append(dict(person=person,provider='meshy',group=group,arm=arm,meshes=[o for o in group.children_recursive if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)],basez=group.location.z,report={'poses':{}}))
sc=bpy.context.scene;sc.camera.location=(4,-7,2.8);sc.camera.rotation_euler=(Vector((0,0,.85))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
for name in ['elbows','crouch']:
    for m in models:pose(m,name)
    sc.render.filepath=str(OUT/f'four_influence_{name}_threequarter.png');bpy.ops.render.render(write_still=True)
print('FOUR_INFLUENCES',json.dumps(report),flush=True)
