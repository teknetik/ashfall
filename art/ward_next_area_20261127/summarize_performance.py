"""Record matched distributions and walking cost; retain raw frames and inherited limits."""
import json,statistics,csv
from pathlib import Path
R=Path(__file__).resolve().parents[2];S=Path.home()/'.local/state/ward-programme/next-area-20261127';E=R/'unity/evidence/next_area/20261127'
assert (S/'qualification.status').read_text().strip()=='stage=complete\nrc=0'
def read(case,file):return json.loads((S/'native'/case/file).read_text())
pairs={}
for n in [1,2]:
 b={(x['camera'],x['hour']):x['summary'] for x in read('baseline-'+str(n),'matched-profiles.json')}
 for x in read('candidate-'+str(n),'matched-profiles.json'):
  key=(x['camera'],x['hour']);pairs.setdefault(key,[]).append(dict(round=n,baseline=b[key],candidate=x['summary']))
rows=[]
for (camera,hour),runs in pairs.items():
 mean=lambda kind,key:round(statistics.mean(x[kind][key] for x in runs),3)
 rows.append(dict(camera=camera,hour=hour,rounds=len(runs),baselineMeanFps=mean('baseline','averageFps'),candidateMeanFps=mean('candidate','averageFps'),baselineMeanP50Ms=mean('baseline','p50Ms'),candidateMeanP50Ms=mean('candidate','p50Ms'),meanP50DeltaMs=round(mean('candidate','p50Ms')-mean('baseline','p50Ms'),3),runs=runs))
result=dict(baseline='accumulation-r3',candidate='repaircourt-r3',cameraComparisons=rows,
 existingCityWalk={k:read(k+'-1','matched-walk-profile.json') for k in ['baseline','candidate']},
 originalResidentialWalk={k:read('old-block-moving-'+k,'moving-profile.json') for k in ['baseline','candidate']},
 newAreaWalk=read('new-area-moving','moving-profile.json'),
 conditions='RTX 3060 12GB / i9-10850K, driver 615.78.08; 1920x1080 High, render scale 1.0, OpenGL Core, uncapped. Private 3072MB mip-residency override; diagnostic scans stopped; shared desktop; no video during profile samples.',
 acceptanceDirection='Steady 30 FPS working floor, aim higher; visual detail, responsiveness and pacing. Raw averages, p50/p95/p99/max and hitches remain visible. No whole-city/default-residency-budget qualification is inferred.',
 inheritedLimit='Accumulation-r3 earlier daylight hill recheck was 40.1 -> 30.3 FPS versus household-r3. These comparisons start from accumulation-r3; they do not erase that earlier unresolved cost.')
data=[row for p in S.glob('telemetry*.csv') for row in csv.DictReader(p.open())]
if data:result['telemetry']=dict(peakDriverWideVramMiB=max(float(x['gpu_used_MiB']) for x in data),minimumAvailableHostMemoryMiB=min(float(x['available_memory_MiB']) for x in data))
(E/'performance-summary.json').write_text(json.dumps(result,indent=1))
print(json.dumps({k:v for k,v in result.items() if k!='cameraComparisons'},indent=1))
print(json.dumps([{k:v for k,v in x.items() if k!='runs'} for x in rows],indent=1))
