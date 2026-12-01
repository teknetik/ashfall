"""Serialize the final full-suite handover, proper build and binary review."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'art/berms_journey_20261130'
EVIDENCE=ROOT/'unity/evidence/berms_journey/20261130'
STATE=Path.home()/'.local/state/ward-programme/berms-journey-20261130'
TEST=STATE/'journey-tests-20261201T012439'

def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def verify_inputs():
    source=json.loads((ART/'candidate-source.json').read_text())
    assert source['revision']=='r14-shared'
    for row in source['modifiedAndAddedInputs']:
        path=ROOT/row['path']
        assert path.stat().st_size==row['bytes'] and digest(path)==row['sha256'],row['path']
    return len(source['modifiedAndAddedInputs'])

while subprocess.run(['systemctl','--user','is-active','--quiet','ward-journey-tests-r14-20261201T0126.service']).returncode==0:
    time.sleep(1)
assert (TEST/'editor-exit').read_text().strip()==(TEST/'wrapper-exit').read_text().strip()=='0'
tests=ET.parse(TEST/'tests.xml').getroot()
assert tests.attrib['result']=='Passed' and tests.attrib['total']==tests.attrib['passed']=='1174'
assert tests.attrib['failed']==tests.attrib['skipped']=='0'
verify_inputs()
before={p.name for p in STATE.glob('journey-build-*')}
environment=os.environ.copy();environment['ATHEN_JOURNEY_COMPACT_BUILD']='1'
subprocess.run(['/usr/bin/python3',str(ART/'unity_job.py'),'build'],cwd=ROOT,env=environment,check=True)
jobs=[p for p in STATE.glob('journey-build-*') if p.name not in before]
assert len(jobs)==1
job=jobs[0]
assert (job/'editor-exit').read_text().strip()==(job/'wrapper-exit').read_text().strip()=='0'
candidate=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
files=[]
for relative in ['AthenHill.x86_64','AthenHill_Data/Managed/AthenHill.Runtime.dll','AthenHill_Data/globalgamemanagers']:
    path=candidate/relative
    files.append(dict(path=relative,bytes=path.stat().st_size,sha256=digest(path)))
identity=dict(revision='r14-shared',sourceManifestSha256=digest(ART/'candidate-source.json'),
    files=files,buildJob=job.name,sourceInputsReverified=verify_inputs(),
    helperSha256=digest(candidate/'AthenHill_Data/StreamingAssets/PipCompanion/pip_companion_bridge.py'))
(ART/'candidate-r14-identity.json').write_text(json.dumps(identity,indent=2)+'\n')
retained=Path.home()/'.local/state/ward-programme/pip-companion-20261130/player-r13-final'
review=subprocess.run(['/usr/bin/dotnet',str(STATE/'runtime-method-delta/RuntimeMethodDelta.dll'),
    str(retained/'AthenHill_Data/Managed/AthenHill.Runtime.dll'),
    str(candidate/'AthenHill_Data/Managed/AthenHill.Runtime.dll')],capture_output=True,text=True)
(EVIDENCE/'runtime-method-delta-r13-r14.json').write_text(review.stdout)
print(review.stdout,flush=True);review.check_returncode()
result=dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    tests=TEST.name,build=job.name,identity=str((ART/'candidate-r14-identity.json').relative_to(ROOT)))
(EVIDENCE/'final-r14-driver.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result),flush=True)
