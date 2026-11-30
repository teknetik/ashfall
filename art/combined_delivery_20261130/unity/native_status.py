"""Compact file-only observation of one native case; submits no game commands."""
import json
from pathlib import Path
import sys

out=Path(sys.argv[1]);record={'output':out.name}
def read(path):
    try:return json.loads(path.read_text())
    except (OSError,ValueError):return None
report=read(out/'report.json')
if report:
    checks=report.get('checks',[])
    record.update(passed=report.get('passed'),checks=len(checks),passedChecks=sum(bool(c.get('passed')) for c in checks),recentChecks=[dict(check=c.get('check',c.get('label')),passed=c.get('passed')) for c in checks[-3:]],error=report.get('error'))
    record['drivingStops']=sum(c.get('passed') and c.get('check')=='loaded route target reached by real driving' for c in checks)
for name in ('snapshot.json','population.json','vehicle-state.json'):
    paths=[p for p in out.rglob(name) if 'earned-save-history' not in p.parts]
    if not paths:continue
    p=max(paths,key=lambda p:p.stat().st_mtime);data=read(p)
    if not data:continue
    if name=='snapshot.json':record.update(frame=data.get('frame'),cityState=data.get('session',{}).get('state'),player=data.get('player',{}).get('position'))
    elif name=='population.json':record.update(population=data.get('actual'),walking=sum(bool(r.get('walking')) for r in data.get('residents',[])),requestedArrivals=sum(bool(r.get('AtRequestedDestination')) for r in data.get('residents',[])))
    else:
        v=data.get('vehicle',{});pip=data.get('robotRescue') or {}
        if '-hauler-' in out.name:
            v=next((v for v in data.get('vehicles',[]) if v.get('id')=='road_hauler_02'),v)
        record.update(vehicleFrame=data.get('frame'),vehicle=dict(id=v.get('id'),position=v.get('position'),speed=v.get('speedMps'),occupied=v.get('occupied'),grounded=v.get('groundedWheelCount')),pip={k:pip[k] for k in ('heard','stable','robotInBed','carried','repaired','linked') if k in pip})
for name in ('qualification-exit.json','job-exit.json'):
    data=read(out/name)
    if data:record[name]=data
print(json.dumps(record))
