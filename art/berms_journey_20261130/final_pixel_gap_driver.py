"""Freeze the R17 pixel reserve, properly build, review IL, then run the full suite."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'art/berms_journey_20261130'
EVIDENCE=ROOT/'unity/evidence/berms_journey/20261130'
STATE=Path.home()/'.local/state/ward-programme/berms-journey-20261130'
PLAYER=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
CHANGED='unity/AthenHill/Assets/AthenHill/Scripts/Interface/Lattice/OcularHud.cs'

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def record(name,value):
    (EVIDENCE/name).write_text(json.dumps(value,indent=2)+'\n')

def verify(source):
    for row in source['modifiedAndAddedInputs']:
        path=ROOT/row['path']
        assert path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],row['path']

def unity(mode):
    before={p.name for p in STATE.glob('journey-'+mode+'-*')}
    env=os.environ.copy()
    env.pop('ATHEN_JOURNEY_SCRIPTS_ONLY',None)
    env['ATHEN_JOURNEY_LOW_RESIDENT']='1'
    subprocess.run(['/usr/bin/python3',str(ART/'unity_job.py'),mode],cwd=ROOT,env=env,check=True)
    jobs=[p for p in STATE.glob('journey-'+mode+'-*') if p.name not in before]
    assert len(jobs)==1
    job=jobs[0]
    assert (job/'editor-exit').read_text().strip()==(job/'wrapper-exit').read_text().strip()=='0'
    return job

for p in Path('/proc').glob('[0-9]*/exe'):
    try:name=p.resolve(strict=True).name
    except (OSError,RuntimeError):continue
    assert name not in ('Unity','AthenHill.x86_64','blender'),name
old=json.loads((ART/'candidate-source-r16-shared-hud-code.json').read_text())
paths=sorted(row['path'] for row in old['modifiedAndAddedInputs'])
scopes=['unity/AthenHill/Assets','unity/AthenHill/ProjectSettings','unity/AthenHill/Packages']
dirty=subprocess.check_output(['git','ls-files','-m','-o','--exclude-standard','-z','--',*scopes],cwd=ROOT)
assert {p.decode() for p in dirty.split(b'\0') if p}==set(paths)
for row in old['modifiedAndAddedInputs']:
    if row['path']!=CHANGED:assert sha(ROOT/row['path'])==row['sha256'],row['path']
source=dict(old)
source.update(revision='r17-shared-hud-pixel-gap',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope='R16 plus one physical pixel reserved in the visible Pip left HUD stack; all other source and non-code inputs unchanged.')
source['modifiedAndAddedInputs']=[dict(path=p,bytes=(ROOT/p).stat().st_size,sha256=sha(ROOT/p)) for p in paths]
raw=json.dumps(source,indent=2)+'\n'
(ART/'candidate-source.json').write_text(raw)
(ART/'candidate-source-r17-shared-hud-pixel-gap.json').write_text(raw)
before=next(r['sha256'] for r in old['modifiedAndAddedInputs'] if r['path']==CHANGED)
record('r16-r17-source-delta.json',dict(passed=True,changed=[dict(path=CHANGED,before=before,after=sha(ROOT/CHANGED))],
    unchangedInputs=len(paths)-1,inputs=len(paths),allNonCodeInputsIdenticalToR16=True))
baseline=json.loads((ART/'candidate-source-r14-shared.json').read_text())
baseline_by_path={r['path']:r for r in baseline['modifiedAndAddedInputs']}
changes=[dict(path=r['path'],before=baseline_by_path.get(r['path'],{}).get('sha256'),after=r['sha256'])
    for r in source['modifiedAndAddedInputs'] if baseline_by_path.get(r['path'])!=r]
assert {r['path'] for r in changes}=={
    'unity/AthenHill/Assets/AthenHill/Editor/BermsJourneyPass20261130.cs',
    'unity/AthenHill/Assets/AthenHill/Scripts/Berms/PipRadialMenu.cs',CHANGED}
assert all(r['path'].endswith('.cs') for r in changes)
record('r14-r17-source-delta.json',dict(passed=True,changed=changes,unchangedPriorInputs=181,
    newlyModifiedInputs=[CHANGED],inputs=len(paths),allNonCodeInputsIdenticalToR14=True))
record('hud-r17-progress.json',dict(phase='frozen',inputs=len(paths),sourceManifestSha256=sha(ART/'candidate-source.json')))
build=unity('build');verify(source)
shutil.copy2(ROOT/'unity/AthenHill/Captures/linux-build.json',EVIDENCE/'linux-build-r17-result.json')
result=json.loads((EVIDENCE/'linux-build-r17-result.json').read_text())
assert result['result']=='Succeeded' and result['errors']==0
identity=dict(revision=source['revision'],sourceManifestSha256=sha(ART/'candidate-source.json'),buildJob=build.name,
    files=[dict(path=p,bytes=(PLAYER/p).stat().st_size,sha256=sha(PLAYER/p)) for p in
        ['AthenHill.x86_64','AthenHill_Data/Managed/AthenHill.Runtime.dll','AthenHill_Data/globalgamemanagers']],
    sourceInputsReverified=len(paths),helperSha256=sha(PLAYER/'AthenHill_Data/StreamingAssets/PipCompanion/pip_companion_bridge.py'),
    buildMode='Proper Unity Development build;17GiB resident/5GiB swap bounded scope;no forced scripts-only')
(ART/'candidate-r17-identity.json').write_text(json.dumps(identity,indent=2)+'\n')
comparisons=[('r16-r17',STATE/'source-and-identities-r16-before-gap/player-identities',
    ['System.Void AthenHill.OcularHud::KeepClear()']),
    ('r14-r17',STATE/'player-r14-before-hud',[
        'System.Void AthenHill.OcularHud::.cctor()', 'System.Void AthenHill.OcularHud::KeepClear()',
        'System.Void AthenHill.PipRadialMenu::Bind()'])]
for tag,previous,permitted in comparisons:
    delta=subprocess.run(['/usr/bin/dotnet',str(STATE/'runtime-method-delta/NormalizedRuntimeDelta.dll'),
        str(previous/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),str(PLAYER/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),
        *permitted],capture_output=True,text=True)
    (EVIDENCE/('runtime-method-delta-'+tag+'.json')).write_text(delta.stdout)
    (EVIDENCE/('runtime-method-delta-'+tag+'.stderr')).write_text(delta.stderr)
    delta.check_returncode();review=json.loads(delta.stdout)
    assert review['passed'] and set(review['changed'])==set(permitted)
    assert review['addedFields']==([] if tag=='r16-r17' else ['UnityEngine.UIElements.VisualElement AthenHill.OcularHud::pipStatus'])
record('hud-r17-progress.json',dict(phase='proper_build_and_binary_review_passed',build=build.name,identity=identity))
tests=unity('tests');test=ET.parse(tests/'tests.xml').getroot()
assert test.attrib['result']=='Passed' and test.attrib['passed']==test.attrib['total']=='1174'
assert test.attrib['failed']==test.attrib['skipped']=='0'
verify(source)
record('final-r17-driver.json',dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tests=tests.name,
    testCount=int(test.attrib['total']),build=build.name,identity='art/berms_journey_20261130/candidate-r17-identity.json',
    pending=['final_native_companion_and_layout','whole_player_install_and_normal_path_smoke']))
print('R17 proper build, binary reviews and 1174 full tests passed.',flush=True)
