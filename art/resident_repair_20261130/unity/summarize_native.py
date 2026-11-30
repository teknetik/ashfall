"""Independent observed-frame acceptance metrics from the unchanged native trace."""
from pathlib import Path
import json,math,sys
out=Path(sys.argv[1]);report=json.loads((out/'report.json').read_text());qualification=json.loads((out/'qualification-exit.json').read_text())
assert report.get('passed') is True and all(c['passed'] for c in report['checks'])
assert qualification==dict(exitCode=0,logs=1,runtimeIssues=0),qualification
setup=json.loads((out/'traffic-setup.json').read_text());ids={r['identity'] for r in setup['assignments']};assert len(ids)==8
commands=[json.loads(s) for s in (out/'run/command-observation.jsonl').read_text().splitlines()]
setupFrame=next(c['frameAfter'] for c in commands if c['action']=='residentTrafficReview')
rows=[json.loads(s) for s in (out/'resident-observations.jsonl').read_text().splitlines()]
gaits={r['identity']:[] for r in rows[0]['census']['residents']}
for row in rows:
 if row['frame']>=setupFrame:continue
 for r in row['census']['residents']:
  if r['walking'] and r['motionSpeed']>.1 and r['animationPlaying'] and r['leftFoot'] and r['rightFoot']:gaits[r['identity']].append(r)
spans=[]
for identity,samples in gaits.items():
 assert len(samples)>=3
 span={f:max(math.dist(a[f],b[f]) for a in samples for b in samples) for f in ['leftFoot','rightFoot']}
 travel=max(a['Travelled'] for a in samples)-min(a['Travelled'] for a in samples)
 assert min(span.values())>.035 and travel>.6
 spans.append(dict(identity=identity,footSpans=span,travel=travel,samples=len(samples)))
traffic=[r for r in rows if r['frame']>=setupFrame];minimum=float('inf');penetration=0;furthest=0
for row in traffic:
 actors=[r for r in row['census']['residents'] if r['identity'] in ids];assert len(actors)==8
 minimum=min(minimum,min(math.dist(a['position'],b['position']) for i,a in enumerate(actors) for b in actors[i+1:]))
 penetration=max(penetration,max(a['vehiclePenetration'] for a in actors))
 furthest=max(furthest,max(math.dist(a['position'],setup['vehiclePosition']) for a in actors))
final=[r for r in traffic[-1]['census']['residents'] if r['identity'] in ids]
assert all(r['AtRequestedDestination'] for r in final) and minimum>=.5 and penetration<.005
result=dict(passed=True,source=json.loads((out/'inherited-build-label.json').read_text())['sourceCommit'],scope='Observed native snapshots; no all-rendered-frame or hardware-performance claim',gaits=spans,traffic=dict(actors=8,observations=len(traffic),firstFrame=traffic[0]['frame'],lastFrame=traffic[-1]['frame'],allReached=True,minimumPersonalDistance=minimum,maxVehiclePenetration=penetration,maximumDistanceFromParkedMule=furthest,finalPositions={r['identity']:r['position'] for r in final}),renderer=report['environment'],runtimeLogReview=qualification)
(out/'acceptance-metrics.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['traffic'],indent=2))
