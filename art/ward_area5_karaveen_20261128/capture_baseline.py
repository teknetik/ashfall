"""Capture inherited source only after explicit oasis release. No Unity jobs.

Package identity is inherited from the owner's verified manifest; its installed
bytes are rehashed here. Reflink copies retain exact scene/package recovery.
"""
import hashlib,json,re,shutil,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
W=Path.home()/'.local/state/ward-programme';S=W/'karaveen-20261128'
status=(R/'art/ward_city_expansion_20261128/wall-session-status.md').read_text()
assert re.search(r'Status:.*?COMPLETE\s*/\s*RELEASED',status),'Oasis ownership is not released'
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()=='codex/ward-residential-greybox'
S.mkdir(exist_ok=True)
assert not (S/'scene-before-karaveen.unity').exists(),'Baseline already captured; do not replace it'
scene=R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
subprocess.run(['cp','--reflink=auto',str(scene),str(S/'scene-before-karaveen.unity')],check=True)
names=set()
for programme,file in [('area4-20261128','protected-assets.json'),('area4-20261128','starting-dirty.json'),('oasis-20261128','final-source-hashes.json')]:
    p=W/programme/file
    if p.is_file():names.update(json.loads(p.read_text()))
for folder in ['unity/AthenHill/Assets/AthenHill/Scripts','unity/AthenHill/Assets/AthenHill/Editor','unity/AthenHill/ProjectSettings','unity/AthenHill/Packages']:
    names.update(str(p.relative_to(R)) for p in (R/folder).rglob('*') if p.is_file())
names.add(str(scene.relative_to(R)))
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hashes={name:digest(R/name) for name in sorted(names) if (R/name).is_file()}
(S/'protected-source.json').write_text(json.dumps(hashes,indent=2))
(S/'starting-status.txt').write_text(subprocess.check_output(['git','status','--short','--branch'],cwd=R,text=True))
shutil.copy2(R/'art/ward_city_expansion_20261128/wall-session-status.md',S/'oasis-release.md')
base=R/'unity/AthenHill/Builds/batch-final-20261127'
manifest={str(p.relative_to(base)):digest(p) for p in base.rglob('*') if p.is_file()}
(S/'baseline-package.json').write_text(json.dumps(manifest,indent=2))
subprocess.run(['cp','--reflink=auto','-a',str(base),str(S/'baseline-oasis-r5')],check=True)
(S/'baseline-identity.json').write_text(json.dumps({'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'sceneSha256':digest(scene),'protectedSourceCount':len(hashes),'packageFiles':len(manifest),'sourceOwnerRelease':str(S/'oasis-release.md'),'build':'oasis-r5'},indent=2))
print(json.dumps({'state':str(S),'protectedSource':len(hashes),'packageFiles':len(manifest),'sceneSha256':digest(scene)}))
