"""Freeze integration-owned native adapters; creates no grant and launches no app."""
import ast
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path('/home/teknetik/code/ao2')
STATE = Path.home()/'.local/state/ward-programme'
DEST = STATE/'combined-20261130/native-v1'
assert not DEST.exists(), 'Native revisions are immutable'
OLD = STATE/'resident-repair-20261130/native-v3'
PIP = STATE/'first-robot/combined-pip-whole-qa-v1'
DEST.mkdir()
for name in json.loads((OLD/'scripts-sha256.json').read_text()):
    target=DEST/name;target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(OLD/name,target)
    target.chmod(target.stat().st_mode|0o200)
    if target.suffix in ('.py','.sh') or name=='bin/systemd-run':
        target.write_text(target.read_text().replace(str(OLD),str(DEST)).replace('resident-repair-20261130/native-v3','combined-20261130/native-v1'))
for name in ('start.sh','run.sh'):
    path=DEST/name
    text=path.read_text().replace('resident_repair/20261130','combined_delivery/20261130').replace('ward-resident-software','ward-combined-software').replace('ward-native-resident-software','ward-native-combined-software')
    if name=='start.sh':
        text=text.replace("min(1800,int(g['endEpoch']-t)-4)","min(g['caseMaxSeconds'],int(g['endEpoch']-t)-4)")
    path.write_text(text)
sources=json.loads((DEST/'baseline-sources.json').read_text())
(DEST/'baseline-sources.json').write_text(json.dumps({path:hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in sources},indent=2)+'\n')
# The dispatcher picks a frozen per-case adapter, never an arbitrary grant command.
shutil.move(DEST/'driver.py',DEST/'mule_driver.py')
(DEST/'driver.py').write_text('''import os
from pathlib import Path
import runpy
here=Path(__file__).resolve().parent
script=Path(os.environ['ATHEN_TEST_SCRIPT']).resolve()
adapter=here/'pip'/'native-driver.py' if script==here/'pip'/'check_pip_rescue.py' else here/'mule_driver.py'
runpy.run_path(str(adapter),run_name='__main__')
''')
(DEST/'pip').mkdir()
for name in ('check_pip_rescue.py','check_karaveen_vehicle.py','driving.py','return_steering.py','software_inputs.py','actual_window_capture.py'):
    shutil.copy2(PIP/name,DEST/'pip'/name)
driver=(STATE/'first-robot/native-r4-whole-rescue/native-driver.py').read_text()
driver=driver.replace('/home/teknetik/code/ao2-first-companion/unity/tools','/home/teknetik/code/ao2/unity/tools')
(DEST/'pip/native-driver.py').write_text(driver)
# interface_qa prepends the main tools path; the staged Mule module is already imported.
for path in DEST.rglob('*.py'):ast.parse(path.read_text(),filename=str(path))
manifest={str(p.relative_to(DEST)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(DEST.rglob('*')) if p.is_file()}
(DEST/'scripts-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'directory':str(DEST),'files':len(manifest),'manifestSha256':hashlib.sha256((DEST/'scripts-sha256.json').read_bytes()).hexdigest()}))
