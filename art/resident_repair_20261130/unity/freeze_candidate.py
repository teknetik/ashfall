"""Freeze a complete, clean proper-build candidate for native acceptance."""
from pathlib import Path
import datetime,hashlib,json,subprocess,sys
ROOT=Path('/home/teknetik/code/ao2');STATE=Path.home()/'.local/state/ward-programme/resident-repair-20261130'
REVIEW=ROOT/'unity/evidence/resident_repair/20261130'
run=STATE/'jobs'/sys.argv[1]
assert (run/'editor-exit').read_text().strip()=='0'
closed=json.loads((run/'closed.json').read_text());assert closed['locksAcquiredTogether']
report=ROOT/'unity/AthenHill/Captures/linux-build.json';r=json.loads(report.read_text())
assert r['result']=='Succeeded' and r['errors']==0
assert report.stat().st_mtime>(run/'compile.log').stat().st_mtime
candidate=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
files=['AthenHill.x86_64','AthenHill_Data/Managed/AthenHill.Runtime.dll','AthenHill_Data/level0','AthenHill_Data/sharedassets0.assets']
def digest(path):
 with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
scene=ROOT/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
assert digest(scene)=='b710beeeeca3b6ccc05bffa91a22537cbe798d8cabad74a4889f1ff95c83dc5c'
identity=dict(label='resident-repair-20261130',sourceCommit='506ad16296b16a13681d44bd175d4902f36c1881',sceneSha256=digest(scene),buildReport=r,buildJob=run.name,editorExit=0,closed=closed,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),fingerprints={p:digest(candidate/p) for p in files})
(candidate/'BUILD-IDENTITY.json').write_text(json.dumps(identity,indent=2)+'\n')
(REVIEW/'candidate-identity.json').write_bytes((candidate/'BUILD-IDENTITY.json').read_bytes())
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest
m=manifest(candidate);(REVIEW/'candidate-package.json').write_text(json.dumps(m,indent=2)+'\n')
print(json.dumps(dict(files=m['files'],bytes=m['bytes'],identity=identity),indent=2))
