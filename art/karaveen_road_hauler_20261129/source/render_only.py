import bpy,runpy,json,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent.parent
(ROOT/'review/batch-process.json').write_text(json.dumps({'pid':os.getpid(),'unit':os.environ.get('RH_UNIT'),'startedUtc':datetime.now(timezone.utc).isoformat(),'mode':'background CPU4 actual source/import render'},indent=2))
assert json.loads((ROOT/'review/export-check.json').read_text())['passed']
r=runpy.run_path(str(ROOT/'source/review_hauler.py'))
r['setup']('RH_SOURCE')
for view in ['reference_eye','cab_detail','power_detail']:r['render'](view,'RH_SOURCE')
r['setup']('RH_VERIFY_IMPORT');r['render']('reference_eye','RH_VERIFY_IMPORT')
bpy.context.window.scene=bpy.data.scenes['RH_SOURCE'];r['apply_pose'](r['pose'](1),1)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'road-hauler-r2.blend'))
print('RH_RENDER_ONLY_COMPLETE',flush=True)
