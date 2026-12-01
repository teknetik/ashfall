"""Promote the qualified whole player and verify actual installed-path gameplay."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'art/berms_journey_20261130'
OUT=ROOT/'unity/evidence/berms_journey/20261130'
NORMAL=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def write(path,value):path.write_text(json.dumps(value,indent=2)+'\n')

q=json.loads((OUT/'qualification.json').read_text())
assert q['passed'] and q['hudLayout'] and q['companion']['testedRevision']=='r17-shared-hud-pixel-gap'
assert not (OUT/'normal-promotion.json').exists()
for mode in ('prepare','install'):
    subprocess.run(['/usr/bin/python3',str(ART/'install_player.py'),mode],cwd=ROOT,check=True)
before={p.name for p in OUT.glob('native-smoke-*')}
env=os.environ.copy();env['ATHEN_JOURNEY_EXE']=str(NORMAL/'AthenHill.x86_64')
subprocess.run(['/usr/bin/python3',str(ART/'native_job.py'),'smoke'],cwd=ROOT,env=env,check=True)
jobs=[p for p in OUT.glob('native-smoke-*') if p.name not in before]
assert len(jobs)==1
job=jobs[0];report=json.loads((job/'report.json').read_text())
assert report['passed'] and len(report['checks'])>=13 and all(c['passed'] for c in report['checks'])
assert (job/'wrapper-exit').read_text().strip()=='0'
identity=json.loads((ROOT/q['build']['identity']).read_text())
runtime=next(r['sha256'] for r in identity['files'] if r['path'].endswith('/AthenHill.Runtime.dll'))
for row in report['closedLogs']:
    path=Path(row['file']);assert sha(path)==row['sha256'] and not row['errors']
    assert (path.parent/'observed-exit').read_text().strip()=='0'
    assert not re.search(r'\b[A-Za-z.]*Exception\b|Assertion failed|Fatal error|SIGSEGV|SIGABRT|out of memory|Shader error',path.read_text(errors='replace'),re.I)
    launch=json.loads((path.parent/'launch.json').read_text())
    assert Path(launch['args'][0])==NORMAL/'AthenHill.x86_64'
    assert launch['runtimeSha256']==runtime and launch['sourceManifestSha256']==q['sourceManifestSha256']
installed=manifest(NORMAL)
expected=json.loads((OUT/'normal-installed-package.json').read_text())
assert installed['entries']==expected['entries']
write(OUT/'normal-installed-package-after-smoke.json',installed)
source=json.loads((ART/'candidate-source.json').read_text())
for row in source['modifiedAndAddedInputs']:
    path=ROOT/row['path'];assert path.stat().st_size==row['bytes'] and sha(path)==row['sha256']
smoke=dict(passed=True,report=str((job/'report.json').relative_to(ROOT)),reportSha256=sha(job/'report.json'),
    wrapperExit=0,checks=len(report['checks']),closedLogs=len(report['closedLogs']),
    packageReverifiedFiles=installed['files'],runtimeSha256=runtime)
promotion=json.loads((OUT/'normal-promotion.json').read_text());promotion['installedSmoke']=smoke
promotion['deliveryPassed']=True
write(OUT/'normal-promotion.json',promotion)
q['installedSmoke']=smoke;q['pending']=[];q['deliveryPassed']=True
write(OUT/'qualification.json',q)
subprocess.run(['/usr/bin/python3',str(ART/'collect_evidence.py')],cwd=ROOT,check=True)
write(OUT/'final-delivery.json',dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    revision=source['revision'],sourceManifestSha256=q['sourceManifestSha256'],
    installed=str(NORMAL),files=installed['files'],bytes=installed['bytes'],runtimeSha256=runtime,
    fullTests=q['tests']['expectedCount'],installedSmoke=smoke,
    scope='Linked, explicitly bounded mission/vehicle and native companion/layout scopes; no uninterrupted live-patrol rescue claim.',
    commit=False,push=False,dayDeployment=False))
print('Whole player installed, actual installed-path native smoke passed, complete package reverified.',flush=True)
