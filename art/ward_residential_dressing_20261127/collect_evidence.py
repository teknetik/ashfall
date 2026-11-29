"""Keep household-native evidence separate from the accepted unpopulated block."""
import hashlib,json,shutil,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]
S=Path.home()/'.local/state/ward-programme/residential-dressing-20261127'
E=R/'unity/evidence/residential_dressing/20261127'
def copy(src,dst):
 if src.is_file():dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
for src in (S/'passes').glob('*.log'):copy(src,E/'editor'/src.name)
for src in (S/'build').glob('*'):
 if src.is_file() and src.suffix!='.log':copy(src,E/'build'/src.name)
for src in S.glob('*review.log'):copy(src,E/'blender'/src.name)
for source in sorted((S/'native').iterdir()):
 if source.is_file() and source.suffix=='.out':copy(source,E/'native'/source.name)
 elif source.is_dir():
  for p in source.rglob('*'):
   if p.is_file() and (p.suffix in ['.json','.log','.mp4'] or (p.suffix in ['.png','.jpg'] and source.name in ['household-r1','household-r2','household-r3','installed-household-r3','installed-household-r3-after-reboot','installed-household-r3-final','installed-household-r3-headroom','installed-household-r3-display-reset','keyboard-baseline-household','keyboard-baseline-household-water'])):
    copy(p,E/'native'/source.name/p.relative_to(source))
for name in ['qualification-household-r3.status','progress.log','telemetry-household-r3.csv','telemetry-household-r3-rest.csv']:copy(S/name,E/name)
paths=[R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity',R/'art/ward_residential_greybox_20261127/author_residential.py']
paths+=[R/'unity/AthenHill/Assets/AthenHill/Editor'/n for n in ['WardResidentialGreybox20261127.cs','WardResidentialDressing20261127.cs','CourtyardResidents20261127.cs','WardNpcInstall.cs','WardWalkerInstall.cs']]
paths+=[R/'unity/tools'/n for n in ['check_residential_greybox.py','check_residential_dressing.py','check_residential_city_range.py','check_residential_city_loop.py','check_residential_keyboard_probe.py']]
for folder in ['art/ward_residential_dressing_20261127','art/courtyard_residents_20261127','unity/AthenHill/Assets/AthenHill/Art/ResidentialDressing20261127','unity/AthenHill/Assets/AthenHill/Art/CourtyardResidents20261127','unity/AthenHill/Assets/AthenHill/Prefabs/CourtyardResidents20261127']:
 paths+=sorted((R/folder).rglob('*'))
paths+=list((R/'unity/AthenHill/Assets/AthenHill/Art/ResidentialGreybox20261127/Meshes').glob('*'))
paths+=list((R/'unity/AthenHill/Assets/AthenHill/Art/ResidentialGreybox20261127').glob('ResidentialFinish.prefab*'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
 return h.hexdigest()
manifest={'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'branch':subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip(),'workingTreeBuild':True,'files':{str(p.relative_to(R)):sha(p) for p in paths if p.is_file() and '__pycache__' not in p.parts}}
(E/'build').mkdir(parents=True,exist_ok=True);(E/'build/source-manifest.json').write_text(json.dumps(manifest,indent=1))
initial={line[3:] for line in (S/'initial-status.txt').read_text().splitlines() if len(line)>3}
current={line[3:] for line in subprocess.check_output(['git','status','--short'],cwd=R,text=True).splitlines() if len(line)>3}
(E/'build/preservation.json').write_text(json.dumps({'preexistingStatusEntriesDisappeared':sorted(initial-current)},indent=1))
previous=json.loads((R/'unity/evidence/residential_greybox/20261127/build/source-manifest.json').read_text())['files']
protected={k:v for k,v in previous.items() if '/ResidentialGreybox20261127/Models/' in k or ('/ResidentialGreybox20261127/Meshes/' in k and k.endswith('.meta')) or k.endswith('/ResidentialGreybox20261127/ResidentialFinish.prefab.meta')}
changed=[k for k,v in protected.items() if sha(R/k)!=v]
assert not changed,changed
originalAuthor=sha(R/'art/ward_residential_dressing_20261127/original-author.py')==previous['art/ward_residential_greybox_20261127/author_residential.py']
assert originalAuthor
(E/'build/base-provenance.json').write_text(json.dumps(dict(protectedPathsChecked=len(protected),changed=changed,originalAuthorMatchesAcceptedSource=originalAuthor,sourceGlbs='unchanged',derivedMeshGuids='unchanged',finishPrefabGuid='unchanged'),indent=1))
print('Collected',E)
