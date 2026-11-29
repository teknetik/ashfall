"""Live Blender check of the actual four-influence runtime GLB under its own Rodin clips."""
import bpy,json,math,runpy
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent.parent
CLIPS={'idle':'human_000090','idle_alt':'human_000093','walk':'human_000089','carry_run':'human_000049'}
def load_runtime(name):
    tag='Karaveen worker '+name+' 20261128';col=bpy.data.collections.get(tag)
    if col:
        for o in list(col.all_objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(col)
    col=bpy.data.collections.new(tag);bpy.context.scene.collection.children.link(col)
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(H/'runtime'/name/'worker.glb'))
    new=list(set(bpy.data.objects)-before)
    for o in new:
        for c in list(o.users_collection):c.objects.unlink(o)
        col.objects.link(o)
        if o.type=='MESH' and not any(m.type=='ARMATURE' for m in o.modifiers):o.hide_render=True;o.hide_set(True)
    return next(o for o in new if o.type=='ARMATURE')
def set_clip(name,label):
    target=bpy.data.objects['DockWorker_'+name+'_Armature']
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(H/'rig'/name/'v1'/(CLIPS[label]+'.glb')))
    new=list(set(bpy.data.objects)-before)
    src=next(o for o in new if o.type=='ARMATURE' and o.animation_data and o.animation_data.action)
    action=src.animation_data.action;slot=src.animation_data.action_slot
    target.animation_data_create();target.animation_data.action=action
    if slot:target.animation_data.action_slot=slot
    for o in new:bpy.data.objects.remove(o,do_unlink=True)
    return action
def check(name):
    arm=load_runtime(name);obj=bpy.data.objects['DockWorker_'+name+'_LOD0'];far=bpy.data.objects['DockWorker_'+name+'_LOD1'];far.hide_render=True;far.hide_set(True)
    all_reports=[]
    for label in CLIPS:
        action=set_clip(name,label);f0,f1=action.frame_range
        states=[]
        for t in [0,.25,.5,.75,1.]:
            bpy.context.scene.frame_set(int(f0+(f1-f0)*t));bpy.context.view_layer.update()
            dep=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(dep);me=ev.to_mesh()
            vv=[ev.matrix_world@v.co for v in me.vertices]
            finite=all(all(math.isfinite(c) for c in v) for v in vv)
            lo=[min(v[i] for v in vv) for i in range(3)];hi=[max(v[i] for v in vv) for i in range(3)]
            ev.to_mesh_clear()
            states.append({'t':t,'frame':bpy.context.scene.frame_current,'finite':finite,'min':lo,'max':hi,'left_hand':list(arm.matrix_world@arm.pose.bones['LeftHand'].head),'right_hand':list(arm.matrix_world@arm.pose.bones['RightHand'].head)})
        all_reports.append({'clip':label,'frames':[f0,f1],'states':states,'passed':all(x['finite'] and x['max'][2]-x['min'][2]<2.5 for x in states)})
    report={'asset':name,'source':'actual runtime worker.glb re-imported, four skin influences','clips':all_reports,'passed':all(r['passed'] for r in all_reports),'limits':'Finite positions and plausible bounds, plus sampled visual poses; not exhaustive self-intersection or native hand-contact verification.'}
    (H/'review'/f'{name}-deformation-check.json').write_text(json.dumps(report,indent=2))
    print('WORKER_DEFORMATION_CHECK',name,report['passed'],len(all_reports)*5,'states')
    return report
def render_pose(name,label,t=.25,view='front'):
    action=set_clip(name,label);a,b=action.frame_range;bpy.context.scene.frame_set(int(a+(b-a)*t))
    rv=runpy.run_path(str(H/'source/review_workers.py'));rv['render'](name,view)
    p=H/'review'/f'{name}_{label}_{view}.png';bpy.data.images['Render Result'].save_render(str(p),scene=bpy.context.scene)
    print('POSE_REVIEW',p)
