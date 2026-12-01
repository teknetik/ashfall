"""Index every native attempt without rewriting or discarding the original reports."""
from pathlib import Path
import hashlib
import json
import math
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'unity/evidence/berms_journey/20261130'
ERROR=re.compile(r'\b[A-Za-z.]*Exception\b|Assertion failed|Fatal error|SIGSEGV|SIGABRT|out of memory|Shader error',re.I)
records=[]
for folder in sorted(OUT.glob('native-*')):
    if not folder.is_dir():continue
    report=folder/'report.json'
    result=json.loads(report.read_text()) if report.exists() else {}
    logs=[]
    for path in sorted(folder.rglob('Player.log')):
        raw=path.read_bytes();exit_path=path.parent/'observed-exit'
        logs.append(dict(path=str(path.relative_to(ROOT)),sha256=hashlib.sha256(raw).hexdigest(),
            exit=exit_path.read_text().strip() if exit_path.exists() else None,
            errors=[line for line in raw.decode(errors='replace').splitlines() if ERROR.search(line)]))
    checks=result.get('checks',[])
    actual_rifle=any(c['check']=='the entire rifle barrel was manufactured with real bench input' for c in checks)
    diagnostic=bool(result.get('uiDiagnostics')) and not actual_rifle
    drive=folder/'drive-samples.json';samples=json.loads(drive.read_text()) if drive.exists() else []
    phases={}
    for index,sample in enumerate(samples):
        phase=sample['phase'];p=phases.setdefault(phase,dict(samples=0,metres=0,minWheels=99,minClearance=999,missingClearanceSamples=0,overlapSamples=0))
        p['samples']+=1;p['minWheels']=min(p['minWheels'],sample['wheels'])
        if sample['clearance'] is None:p['missingClearanceSamples']+=1
        else:p['minClearance']=min(p['minClearance'],sample['clearance'])
        p['overlapSamples']+=bool(sample['overlaps'])
        if index and samples[index-1]['phase']==phase:
            old=samples[index-1]['position'];new=sample['position'];p['metres']+=math.hypot(new[0]-old[0],new[2]-old[2])
    wrapper=folder/'wrapper-exit'
    records.append(dict(attempt=folder.name,report=str(report.relative_to(ROOT)) if report.exists() else None,
        passed=result.get('passed',False),summary=result.get('summary',f'{sum(c["passed"] for c in checks)}/{len(checks)}'),
        diagnosticOnly=diagnostic,wrapperExit=wrapper.read_text().strip() if wrapper.exists() else None,
        closedLogs=logs,drive=phases,failedChecks=[c for c in checks if not c['passed']]))
(OUT/'native-attempts.json').write_text(json.dumps(records,indent=2)+'\n')
for row in records:print(row['attempt'],row['summary'],'diagnostic' if row['diagnosticOnly'] else '',row['passed'])
