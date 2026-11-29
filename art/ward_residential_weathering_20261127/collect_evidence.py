"""Collect this asset iteration without relabelling the earlier household evidence."""
import hashlib,json,shutil,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]
S=Path.home()/'.local/state/ward-programme/residential-weathering-20261127'
E=R/'unity/evidence/residential_weathering/20261127'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def copy(p,d):
 if p.is_file():d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
for directory,target in [('passes','editor'),('build','build'),('native','native')]:
 for p in (S/directory).rglob('*'):
  if p.is_file() and p.suffix in ('.log','.out','.json','.revision','.dirty','.result','.png','.mp4'):
   copy(p,E/target/p.relative_to(S/directory))
for n in ('progress.log','qualification.status'):copy(S/n,E/n)
for p in S.glob('telemetry*.csv'):copy(p,E/p.name)
paths=[R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity',R/'unity/AthenHill/Assets/AthenHill/Editor/WardResidentialWeathering20261127.cs',R/'unity/tools/check_residential_weathering.py']
paths += [R/'unity/tools'/n for n in ('check_residential_dressing.py','check_residential_greybox.py','check_residential_city_range.py','check_residential_city_loop.py')]
paths += [R/'unity/tools/check_residential_weathering_profile.py']
for n in ('art/ward_residential_weathering_20261127','unity/AthenHill/Assets/AthenHill/Art/ResidentialWeathering20261127'):
 paths+=list((R/n).rglob('*'))
manifest=dict(head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch=subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip(),workingTreeBuild=True,files={str(p.relative_to(R)):sha(p) for p in paths if p.is_file() and '__pycache__' not in p.parts})
(E/'build').mkdir(parents=True,exist_ok=True)
(E/'build/source-manifest.json').write_text(json.dumps(manifest,indent=1))
old=json.loads((R/'unity/evidence/residential_dressing/20261127/build/source-manifest.json').read_text())['files']
protected={k:v for k,v in old.items() if any(s in k for s in ('Assets/AthenHill/Art/ResidentialDressing20261127/','Assets/AthenHill/Art/CourtyardResidents20261127/','Assets/AthenHill/Prefabs/CourtyardResidents20261127/','Assets/AthenHill/Art/ResidentialGreybox20261127/'))}
changed=[k for k,v in protected.items() if not (R/k).is_file() or sha(R/k)!=v]
assert not changed,changed
initial={s[3:] for s in (S/'initial-status.txt').read_text().splitlines() if len(s)>3}
current={s[3:] for s in subprocess.check_output(['git','status','--short'],cwd=R,text=True).splitlines() if len(s)>3}
(E/'build/preservation.json').write_text(json.dumps(dict(preexistingStatusEntriesDisappeared=sorted(initial-current),protectedExistingAssetPaths=len(protected),changed=changed),indent=1))
print('Collected',E)
