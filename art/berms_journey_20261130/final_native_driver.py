"""Run the whole isolated return and cargo regression after the city diagnostic."""
from pathlib import Path
import datetime
import json
import os
import subprocess
import time

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'art/berms_journey_20261130'
EVIDENCE=ROOT/'unity/evidence/berms_journey/20261130'
DIAGNOSTIC=Path(os.environ.get('ATHEN_JOURNEY_DIAGNOSTIC',str(EVIDENCE/'native-pip_return_tail-20261201T014813')))
DIAGNOSTIC_UNIT=os.environ.get('ATHEN_JOURNEY_DIAGNOSTIC_UNIT','ward-journey-city-r14-20261201T0150.service')

while subprocess.run(['systemctl','--user','is-active','--quiet',DIAGNOSTIC_UNIT]).returncode==0:
    time.sleep(1)
assert (DIAGNOSTIC/'wrapper-exit').read_text().strip()=='0'
assert json.loads((DIAGNOSTIC/'report.json').read_text())['passed']
environment=os.environ.copy()
for key in ('ATHEN_JOURNEY_RETURN_CITY_ONLY','ATHEN_JOURNEY_RETURN_SHOP_ONLY','ATHEN_JOURNEY_RETURN_SOURCE','ATHEN_JOURNEY_RETURN_POSE'):
    environment.pop(key,None)
cases={}
for mode in ('pip_return','cargo'):
    before={p.name for p in EVIDENCE.glob('native-'+mode+'-*')}
    subprocess.run(['/usr/bin/python3',str(ART/'native_job.py'),mode],cwd=ROOT,env=environment,check=True)
    after=[p for p in EVIDENCE.glob('native-'+mode+'-*') if p.name not in before]
    assert len(after)==1
    folder=after[0]
    report=json.loads((folder/'report.json').read_text())
    assert report['passed'] and all(c['passed'] for c in report['checks'])
    assert (folder/'wrapper-exit').read_text().strip()=='0'
    cases[mode]=str((folder/'report.json').relative_to(ROOT))
    print(json.dumps(dict(completed=mode,report=cases[mode],summary=report.get('summary'))),flush=True)
(EVIDENCE/'final-native-r14.json').write_text(json.dumps(dict(passed=True,
    utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),cases=cases),indent=2)+'\n')
