"""Preserve qualified R14, apply the reviewed HUD patch, test and properly build."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'art/berms_journey_20261130'
EVIDENCE=ROOT/'unity/evidence/berms_journey/20261130'
STATE=Path.home()/'.local/state/ward-programme/berms-journey-20261130'
CANDIDATE=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
CHECKPOINT=STATE/'player-r14-before-hud'
PATCH=ROOT/'art/pip_companion_20261130/pip-status-stack.patch'
PATHS=['unity/AthenHill/Assets/AthenHill/Scripts/Berms/PipRadialMenu.cs',
       'unity/AthenHill/Assets/AthenHill/Resources/Interface/PipCompanion.uss',
       'unity/AthenHill/Assets/AthenHill/Scripts/Interface/Lattice/OcularHud.cs']

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def record(name,data):
    (EVIDENCE/name).write_text(json.dumps(data,indent=2)+'\n')

def verify_inputs(source):
    for row in source['modifiedAndAddedInputs']:
        path=ROOT/row['path']
        assert path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],row['path']

def unity(mode):
    before={p.name for p in STATE.glob('journey-'+mode+'-*')}
    env=os.environ.copy();env['ATHEN_JOURNEY_COMPACT_BUILD']='1'
    subprocess.run(['/usr/bin/python3',str(ART/'unity_job.py'),mode],cwd=ROOT,env=env,check=True)
    jobs=[p for p in STATE.glob('journey-'+mode+'-*') if p.name not in before]
    assert len(jobs)==1
    job=jobs[0]
    assert (job/'editor-exit').read_text().strip()==(job/'wrapper-exit').read_text().strip()=='0'
    return job

while not (EVIDENCE/'final-native-r14.json').exists():time.sleep(1)
assert json.loads((EVIDENCE/'final-native-r14.json').read_text())['passed']
for path in Path('/proc').glob('[0-9]*/exe'):
    try:name=path.resolve(strict=True).name
    except (OSError,RuntimeError):continue
    assert name not in ('Unity','AthenHill.x86_64','blender'),name
old=json.loads((ART/'candidate-source-r14-shared.json').read_text());verify_inputs(old)
assert not CHECKPOINT.exists()
subprocess.run(['cp','-a','--reflink=always',str(CANDIDATE),str(CHECKPOINT)],check=True)
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest
package=manifest(CANDIDATE);assert manifest(CHECKPOINT)['entries']==package['entries']
record('candidate-r14-package.json',package)
record('r14-checkpoint.json',dict(passed=True,path=str(CHECKPOINT),files=package['files'],bytes=package['bytes'],
    scope='Complete byte/mode/link comparison before applying the HUD correction.'))
backup=STATE/'source-r14-before-hud';backup.mkdir()
before={}
for relative in PATHS:
    path=ROOT/relative;before[relative]=sha(path)
    target=backup/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
shutil.copy2(ART/'candidate-source-r14-shared.json',backup/'candidate-source.json')
subprocess.run(['git','apply','--check',str(PATCH)],cwd=ROOT,check=True)
subprocess.run(['git','apply',str(PATCH)],cwd=ROOT,check=True)
scopes=['unity/AthenHill/Assets','unity/AthenHill/ProjectSettings','unity/AthenHill/Packages']
dirty=subprocess.check_output(['git','ls-files','-m','-o','--exclude-standard','-z','--',*scopes],cwd=ROOT)
paths=sorted({p.decode() for p in dirty.split(b'\0') if p})
expected={r['path'] for r in old['modifiedAndAddedInputs']}|set(PATHS)
assert set(paths)==expected
source=dict(old);source.update(revision='r15-shared-hud',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope='Reviewed three-file HUD spacing correction only from R14. Vehicle, gameplay, scene, data, motion, helper and all remaining inputs unchanged.')
source['modifiedAndAddedInputs']=[dict(path=p,bytes=(ROOT/p).stat().st_size,sha256=sha(ROOT/p)) for p in paths]
raw=json.dumps(source,indent=2)+'\n'
(ART/'candidate-source.json').write_text(raw);(ART/'candidate-source-r15-shared-hud.json').write_text(raw)
record('r14-r15-source-delta.json',dict(passed=True,changed=[dict(path=p,before=before[p],after=sha(ROOT/p)) for p in PATHS],
    unchangedPriorInputs=len(old['modifiedAndAddedInputs'])-2,newlyModifiedInputs=[PATHS[2]],inputs=len(paths)))
record('hud-r15-progress.json',dict(phase='patched_and_frozen',inputs=len(paths),sourceManifestSha256=sha(ART/'candidate-source.json')))
tests=unity('tests');test=ET.parse(tests/'tests.xml').getroot()
assert test.attrib['result']=='Passed' and test.attrib['passed']==test.attrib['total'] and int(test.attrib['total'])>=1174
assert test.attrib['failed']==test.attrib['skipped']=='0'
verify_inputs(source);record('hud-r15-progress.json',dict(phase='full_tests_passed',tests=tests.name,total=int(test.attrib['total'])))
build=unity('build');verify_inputs(source)
shutil.copy2(ROOT/'unity/AthenHill/Captures/linux-build.json',EVIDENCE/'linux-build-r15-result.json')
identity=dict(revision=source['revision'],sourceManifestSha256=sha(ART/'candidate-source.json'),buildJob=build.name,
    files=[dict(path=p,bytes=(CANDIDATE/p).stat().st_size,sha256=sha(CANDIDATE/p)) for p in
        ['AthenHill.x86_64','AthenHill_Data/Managed/AthenHill.Runtime.dll','AthenHill_Data/globalgamemanagers']],
    sourceInputsReverified=len(paths),helperSha256=sha(CANDIDATE/'AthenHill_Data/StreamingAssets/PipCompanion/pip_companion_bridge.py'))
(ART/'candidate-r15-identity.json').write_text(json.dumps(identity,indent=2)+'\n')
permitted=['System.Void AthenHill.OcularHud::.cctor()','System.Void AthenHill.OcularHud::KeepClear()',
           'System.Void AthenHill.PipRadialMenu::Bind()']
delta=subprocess.run(['/usr/bin/dotnet',str(STATE/'runtime-method-delta/NormalizedRuntimeDelta.dll'),
    str(CHECKPOINT/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),str(CANDIDATE/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),*permitted],capture_output=True,text=True)
(EVIDENCE/'runtime-method-delta-r14-r15.json').write_text(delta.stdout)
print(delta.stdout,flush=True);delta.check_returncode()
comparison=json.loads(delta.stdout)
assert comparison['addedFields']==['UnityEngine.UIElements.VisualElement AthenHill.OcularHud::pipStatus']
record('final-r15-driver.json',dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tests=tests.name,
    testCount=int(test.attrib['total']),build=build.name,identity='art/berms_journey_20261130/candidate-r15-identity.json'))
