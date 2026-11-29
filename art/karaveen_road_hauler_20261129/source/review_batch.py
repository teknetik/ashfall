"""CPU-only derivative export/render after closing the live authoring app.
Avoids the known UI Cycles display-buffer crash; no new geometry is authored here.
"""
import bpy,runpy,os,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent.parent
(ROOT/'review/batch-process.json').write_text(json.dumps({'pid':os.getpid(),'unit':os.environ.get('RH_UNIT'),'startedUtc':datetime.now(timezone.utc).isoformat(),'mode':'background CPU4'},indent=2))
source=bpy.data.scenes['RH_SOURCE'];bpy.context.window.scene=source
runpy.run_path(str(ROOT/'source/check_hauler.py'),run_name='__main__')
if not json.loads((ROOT/'review/mechanical-check.json').read_text())['passed']:
    raise RuntimeError('Fresh reopened R2 mechanics failed; retain evidence before repair')
for scene in list(bpy.data.scenes):
    if scene.name in ['RH_EXPORT','RH_VERIFY_IMPORT']:
        for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.scenes.remove(scene)
runpy.run_path(str(ROOT/'source/export_hauler.py'),run_name='__main__')
review=runpy.run_path(str(ROOT/'source/review_hauler.py'))
review['setup']('RH_SOURCE')
for view,frame in [('front_three_quarter',1),('left',1),('reference_eye',1),('cargo_detail',1),('cab_service',151)]:
    review['render'](view,'RH_SOURCE',frame)
review['setup']('RH_VERIFY_IMPORT');review['render']('front_three_quarter','RH_VERIFY_IMPORT')
bpy.context.window.scene=source
review['apply_pose'](review['pose'](1),1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
print('RH_BACKGROUND_COMPLETE',flush=True)
