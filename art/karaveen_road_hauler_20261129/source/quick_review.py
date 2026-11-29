import bpy,runpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
bpy.context.window.scene=bpy.data.scenes['RH_SOURCE']
runpy.run_path(str(ROOT/'source/check_hauler.py'),run_name='__main__')
if not json.loads((ROOT/'review/mechanical-check.json').read_text())['passed']:raise RuntimeError('Reopened mechanical/steering geometry failed')
for scene in list(bpy.data.scenes):
    if scene.name in ['RH_EXPORT','RH_VERIFY_IMPORT']:
        for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.scenes.remove(scene)
runpy.run_path(str(ROOT/'source/export_hauler.py'),run_name='__main__')
r=runpy.run_path(str(ROOT/'source/review_hauler.py'))
for scene in ['RH_SOURCE','RH_VERIFY_IMPORT']:r['setup'](scene);r['render']('front_three_quarter',scene)
bpy.context.window.scene=bpy.data.scenes['RH_SOURCE'];r['apply_pose'](r['pose'](1),1)
runpy.run_path(str(ROOT/'source/pack_source.py'),run_name='__main__')
print('RH_QUICK_REVIEW_COMPLETE',flush=True)
