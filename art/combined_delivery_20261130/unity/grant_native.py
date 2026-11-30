"""Publish one bounded integration-owned functional test after fresh host checks."""
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path('/home/teknetik/code/ao2')
WARD=Path.home()/'.local/state/ward-programme'
revision=os.environ.get('COMBINED_NATIVE_REVISION','native-v5')
assert revision in ('native-v5','native-v6','native-v7','native-v8','native-v9')
HERE=WARD/'combined-20261130'/revision
case=sys.argv[1];minutes=int(sys.argv[2]);exe=Path(sys.argv[3]).resolve()
assert 1<=minutes<=80 and exe.name=='AthenHill.x86_64'
assert exe.parent in (ROOT/'unity/AthenHill/Builds/LinuxDevelopment',ROOT/'unity/AthenHill/Builds/batch-final-20261127')
scripts={
    'residents':ROOT/'art/combined_delivery_20261130/unity/check_residents.py',
    'installed':ROOT/'art/combined_delivery_20261130/unity/check_installed.py',
    'pip':HERE/'pip/check_pip_rescue.py',
    'pip-shop':HERE/'pip/check_pip_rescue.py',
    'hauler':HERE/'hauler/check_road_hauler.py',
    'craft':HERE/'workshop/combined_workshop.py',
    'manual-drive':HERE/'workshop/combined_workshop.py',
    'fixture-drive':HERE/'workshop/combined_workshop.py',
}
script=scripts[case];assert script.is_file()
for p in Path('/proc').glob('[0-9]*'):
    try:app=(p/'exe').resolve(strict=True)
    except (OSError,RuntimeError):continue
    assert app.name not in ('Unity','AthenHill.x86_64','blender'),(p.name,str(app))
subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
available=int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0]);assert available>=18*1048576,available
locks=[]
for name in ('blender-1.lock','unity.lock'):
    f=(WARD/name).open('a');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
identity=json.loads((exe.parent/'BUILD-IDENTITY.json').read_text())
expected=ROOT/'unity/evidence/combined_delivery/20261130/candidate-identity.json'
assert (exe.parent/'BUILD-IDENTITY.json').read_bytes()==expected.read_bytes()
assert identity['label']=='combined-pip-workshop-people-20261130'
(HERE/'candidate-identity.json').write_bytes(expected.read_bytes())
environment={};extra={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if case in ('craft','manual-drive','fixture-drive'):
    binding=dict(executable=str(exe),runtimeSha256=identity['fingerprints']['AthenHill_Data/Managed/AthenHill.Runtime.dll'],rendererContains='llvmpipe',video=dict(width=640,height=360,windowMode=0,renderPercent=50,textureLimit=2,antiAliasing=1,shadows=0,postProcessing=False,vSync=False),effective=dict(renderScale=.5,msaa=1,textureLimit=2,shadowDistance=0,postProcessing=False))
    binding_path=HERE/('binding-'+case+'-'+str(time.time_ns())+'.json')
    binding_path.write_text(json.dumps(binding,indent=2)+'\n');extra[str(binding_path)]=sha(binding_path)
    environment.update(MULE_WORKSHOP_CASE=case,MULE_WORKSHOP_BINDING=str(binding_path))
    if case!='craft':
        earned=Path(sys.argv[4]).resolve();receipt=json.loads(earned.read_text())
        for p in [earned,earned.parent/receipt['saveFile'],earned.parent/receipt['reportFile']]:extra[str(p)]=sha(p)
        environment['MULE_WORKSHOP_EARNED']=str(earned)
now=time.time()
grant=dict(status='READY',ownerThread='01a226cb-00ce-71b3-b34d-665728b28bec',bootId=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),startEpoch=now,endEpoch=now+minutes*60+5,caseMaxSeconds=minutes*60,memoryHighGiB=14,memoryMaxGiB=16,swapGiB=2,cpuQuota=400,startRamGiB=18,exe=str(exe),scripts=[str(script)],testScriptSha256=sha(script),fingerprints=identity['fingerprints'],purpose='One combined '+case+' functional case; private Mesa profile, no performance claim; no retry or inferred extension',environment=environment,extraFiles=extra)
tmp=HERE/'grant.tmp';tmp.write_text(json.dumps(grant,indent=2)+'\n');os.replace(tmp,HERE/'grant.json')
for f in reversed(locks):f.close()
print(json.dumps(dict(case=case,grant=str(HERE/'grant.json'),script=str(script),endUtc=datetime.datetime.fromtimestamp(grant['endEpoch'],datetime.timezone.utc).isoformat())))
