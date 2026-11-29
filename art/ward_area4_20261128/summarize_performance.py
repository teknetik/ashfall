"""Summarize matched raw timing distributions without dropping long frames."""
import csv,json,statistics
from pathlib import Path
R=Path(__file__).resolve().parents[2];S=Path.home()/'.local/state/ward-programme/area4-20261128';E=R/'unity/evidence/area4/20261128'
def read(case,name):return json.loads((S/'native'/case/name).read_text())
def distribution(case,file):
 f=read(case,file);dt=sorted(float(x['dt'])*1000 for x in f);n=len(dt)
 def q(p):return dt[min(n-1,int((n-1)*p))]
 cpu=sorted(float(x['cpuMs']) for x in f if x.get('cpuMs',0)>0)
 return dict(cpuMs=dict(mean=round(statistics.mean(cpu),3),p95=round(cpu[min(len(cpu)-1,int((len(cpu)-1)*.95))],3)) if cpu else 'unavailable',frames=n,seconds=round(sum(dt)/1000,3),averageFps=round(n/(sum(dt)/1000),2),p50Ms=round(q(.5),3),p95Ms=round(q(.95),3),p99Ms=round(q(.99),3),maxMs=round(max(dt),3),framesOver33_334=sum(x>33.334 for x in dt),framesOver50=sum(x>50 for x in dt),framesOver100=sum(x>100 for x in dt),framesOver200=sum(x>200 for x in dt),gpuMs='unavailable')
rows=[]
for camera in ['cam_hill','cam_avenue','cam_gate']:
 for hour,tag in [(13.,'1300'),(20.5,'2030')]:
  runs=[]
  for n in [1,2]:
   a=distribution('baseline-city-'+str(n),camera+'-'+tag+'-frames.json');b=distribution('candidate-city-'+str(n),camera+'-'+tag+'-frames.json');runs.append(dict(round=n,baseline=a,candidate=b,p50DeltaMs=round(b['p50Ms']-a['p50Ms'],3)))
  rows.append(dict(camera=camera,hour=hour,meanP50DeltaMs=round(statistics.mean(x['p50DeltaMs'] for x in runs),3),runs=runs))
walks={k:{'baseline':distribution('oldwalk-baseline-repeat',f),'candidate':distribution('oldwalk-candidate',f)} for k,f in [('city','matched-walk-frames.json'),('originalResidential','old-walk-frames.json')]}
for v in walks.values():v['p50DeltaMs']=round(v['candidate']['p50Ms']-v['baseline']['p50Ms'],3)
result=dict(baseline='cistern-r4',candidate='seedcourt-r2',conditions=json.loads((S/'hardware.json').read_text()),cameraComparisons=rows,isolatedMatchedWalks=walks,newAreaWalk=distribution('moving','moving-frames.json'),newAreaNightWalk=distribution('moving-night','moving-frames.json'),newAreaNightRepeat=distribution('moving-night-repeat','moving-frames.json'),focusedNightTurns=distribution('night-turns','turns-frames.json'),limits=['Area 4 initial isolated night traversal has a 22-frame >100ms cluster, max 228.40ms. Repeats do not erase it; cause remains unproven.','Area 3 initial combined-sequence candidate clusters: max 276.19/200.92ms, 22/24 frames over 100ms; isolated repeats did not reproduce or explain them. This sequence is not recertified by isolated Area 4 comparisons.','Inherited accumulation-r3 daylight hill cost 40.1 -> 30.3 FPS remains unresolved.','Private 3072MB QA residency is not the unchanged shipping budget; whole-city/default-budget High is not certified.','CPU/frame statistics are instrumented; GPU frame time unavailable; submitted triangles include shadow/depth/colour passes.'])
tele=[]
for p in S.glob('player-telemetry*.csv'):
 tele+=list(csv.DictReader(p.open()))
result['instrumentedPlayers']=dict(peakBytes=max(int(x['memory.peak']) for x in tele),swapPeakBytes=max(int(x['memory.swap.peak']) for x in tele),highEvents=max(int(x['high_events']) for x in tele),maxEvents=max(int(x['max_events']) for x in tele),oomEvents=max(int(x['oom_events']) for x in tele),oomKills=max(int(x['oom_kills']) for x in tele),minHostAvailableMiB=min(int(x['available_host_MiB']) for x in tele),memoryHighBytes=10737418240,memoryMaxBytes=12884901888,swapMaxBytes=1073741824,guards='Actual ward-native-player-* scopes; OOMPolicy=kill; outer harness memory is not player RSS')
case_names={}
for folder in (S/'native').iterdir():
 launch=folder/'run/launch.json'
 if launch.exists():case_names[str(json.loads(launch.read_text())['pid'])]=folder.name
per_case=[]
for scope in sorted({r['scope'] for r in tele}):
 rs=[r for r in tele if r['scope']==scope];case=case_names.get(scope.split('-')[3],scope)
 per_case.append(dict(case=case,scope=scope,peakBytes=max(int(r['memory.peak']) for r in rs),swapPeakBytes=max(int(r['memory.swap.peak']) for r in rs),highEvents=max(int(r['high_events']) for r in rs),maxEvents=max(int(r['max_events']) for r in rs),oomEvents=max(int(r['oom_events']) for r in rs),oomKills=max(int(r['oom_kills']) for r in rs)))
result['playerResourcesByCase']=per_case
qualified=[r for r in per_case if r['case'] not in ['oldwalk-baseline','connections-r1','captures-r1']]
result['instrumentedQualifiedPlayers']={k:max(r[k] for r in qualified) for k in ['peakBytes','swapPeakBytes','highEvents','maxEvents','oomEvents','oomKills']}
result['instrumentationCoverage']='First baseline camera run has no dedicated player-prefix samples. Legacy direct city/range child inherits the outer capped native scope and is not in the detached-player-prefix sampler. All-attempt maxima include retained rejected/aborted attempts; qualified-case maxima are separate.'
tele=[]
for p in S.glob('telemetry*.csv'):tele+=list(csv.DictReader(p.open()))
result['driverWidePeakVramMiB']=max(int(x['gpu_used_MiB']) for x in tele)
(E/'performance-summary.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='cameraComparisons'},indent=1));print('Camera p50 deltas:',[(r['camera'],r['hour'],r['meanP50DeltaMs']) for r in rows])
