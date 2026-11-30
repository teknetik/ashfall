"""Bind a freshly completed proper player to its committed combined source."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
import sys

ROOT=Path('/home/teknetik/code/ao2')
STATE=Path.home()/'.local/state/ward-programme/combined-20261130'
REVIEW=ROOT/'unity/evidence/combined_delivery/20261130'
run=STATE/'jobs'/sys.argv[1]
assert (run/'editor-exit').read_text().strip()=='0'
closed=json.loads((run/'closed.json').read_text());assert closed['locksAcquiredTogether']
report=ROOT/'unity/AthenHill/Captures/linux-build.json';build=json.loads(report.read_text())
assert build['result']=='Succeeded' and build['errors']==0
assert report.stat().st_mtime>(run/'compile.log').stat().st_mtime
scene=ROOT/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
audit=json.loads((REVIEW/'scene-delta.json').read_text())
assert audit['passed'] and digest(scene)==audit['afterSha256']
assert not subprocess.check_output(['git','diff','HEAD','--','unity/AthenHill/Assets','unity/AthenHill/Packages','unity/AthenHill/ProjectSettings'],cwd=ROOT), 'Build source differs from committed source'
candidate=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
files=['AthenHill.x86_64','UnityPlayer.so','AthenHill_Data/Managed/AthenHill.Runtime.dll','AthenHill_Data/level0','AthenHill_Data/sharedassets0.assets','AthenHill_Data/resources.assets','AthenHill_Data/globalgamemanagers','AthenHill_Data/globalgamemanagers.assets']
identity=dict(label='combined-pip-workshop-people-20261130',sourceCommit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),sceneSha256=digest(scene),buildReport=build,buildJob=run.name,editorExit=0,closed=closed,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),fingerprints={p:digest(candidate/p) for p in files})
(candidate/'BUILD-IDENTITY.json').write_text(json.dumps(identity,indent=2)+'\n')
(REVIEW/'candidate-identity.json').write_bytes((candidate/'BUILD-IDENTITY.json').read_bytes())
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest
m=manifest(candidate);(REVIEW/'candidate-package.json').write_text(json.dumps(m,indent=2)+'\n')
print(json.dumps(dict(files=m['files'],bytes=m['bytes'],sourceCommit=identity['sourceCommit'],sceneSha256=identity['sceneSha256'])))
