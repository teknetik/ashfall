"""Fresh, isolated editable source construction. No render/UI display buffer or Unity writes.
The saved source is reopened by a separate guarded review process before mechanical/export QA.
"""
import bpy,runpy,os,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parent.parent
(ROOT/'review/build-process.json').write_text(json.dumps({'pid':os.getpid(),'unit':os.environ.get('RH_UNIT'),'startedUtc':datetime.now(timezone.utc).isoformat(),'mode':'background CPU4 source build'},indent=2))
runpy.run_path(str(ROOT/'source/build_hauler.py'),run_name='__main__')
runpy.run_path(str(ROOT/'source/rig_hauler.py'),run_name='__main__')
print('RH_SOURCE_SAVED_FOR_FRESH_REOPEN',bpy.data.filepath,flush=True)
