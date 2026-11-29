"""Collect this programme's native records without touching user saves or source builds."""
import hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
S=Path.home()/'.local/state/ward-programme/residential-greybox-20261127'
E=ROOT/'unity/evidence/residential_greybox/20261127'

def copy(src,dst):
    if src.is_file():dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)

for src in (S/'passes').glob('*.log'):copy(src,E/'editor'/src.name)
for src in (S/'build').glob('build-art-v*.*'):
    if src.suffix!='.log':copy(src,E/'build'/src.name)
for name in ['connections-v2','room-v2','moving-v2','moving-v3','walk-v1']+[p.name for p in (S/'native').glob('*art*') if p.is_dir()]:
    source=S/'native'/name
    for rel in ['report.json','matched-profiles.json','matched-walk-profile.json','moving-profile.json','moving-frames.json','walkthrough.mp4','range-report.json','city-report.json','city-loop.json','environment.json','Player.log','profile-settings.json','settings.json','memory.json','texture-streaming-full.json','run/environment.json','run/launch.json','run/Player.log','run/settings.json','run/profile-settings.json','run/memory.json','run/texture-streaming-full.json','run/set-active.json']:
        copy(source/rel,E/'native'/name/rel)
    for p in source.glob('*-frames.json'):copy(p,E/'native'/name/p.name)
    for p in source.glob('**/*report*.json'):copy(p,E/'native'/name/p.relative_to(source))
    if name.startswith(('capture-art','room-art','connections-art','installed-art')):
        for p in (source/'run').glob('*.png'):copy(p,E/'native'/name/p.name)
    copy(S/'native'/(name+'.out'),E/'native'/(name+'.out'))
for name in ['qualification-art.status','qualification-art-v3.status','qualification-art-v4.status','qualification-art-v5.status','qualification-final.status','progress.log','telemetry.csv','telemetry-v3.csv','telemetry-v4.csv','telemetry-v5.csv','telemetry-final.csv'] :copy(S/name,E/name)
paths=[ROOT/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity',ROOT/'unity/AthenHill/Assets/AthenHill/Editor/WardResidentialGreybox20261127.cs',ROOT/'unity/tools/check_residential_greybox.py',ROOT/'unity/tools/check_residential_city_range.py']
paths+=sorted((ROOT/'art/ward_residential_greybox_20261127').glob('*.py'))
paths+=sorted((ROOT/'unity/AthenHill/Assets/AthenHill/Art/ResidentialGreybox20261127').rglob('*'))
manifest={'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),'working_tree_build':True,'files':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}}
(E/'build/source-manifest.json').write_text(json.dumps(manifest,indent=1))
initial={line[3:] for line in (S/'initial-status.txt').read_text().splitlines() if len(line)>3}
current={line[3:] for line in subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True).splitlines() if len(line)>3}
(E/'build/preservation.json').write_text(json.dumps({'preexisting_status_entries_disappeared':sorted(initial-current)},indent=1))
print('Collected',E)
