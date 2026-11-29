import bpy,runpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
images=[i for i in bpy.data.images if i.source=='FILE' and i.size[0]>0]
missing=[i.name for i in images if not i.packed_file]
if missing:raise RuntimeError(('Fresh reopen has unpacked images',missing))
runpy.run_path(str(ROOT/'source/check_hauler.py'),run_name='__main__')
report=json.loads((ROOT/'review/mechanical-check.json').read_text())
if not report['passed']:raise RuntimeError('Packed-source mechanics failed')
p=ROOT/'review/packed-source.json';r=json.loads(p.read_text());r.update(freshReopenPassed=True,packedImagesReopened=len(images),sourceGeometryUnchanged=True);p.write_text(json.dumps(r,indent=2))
print('RH_PACKED_REOPEN_PASS',len(images),flush=True)
