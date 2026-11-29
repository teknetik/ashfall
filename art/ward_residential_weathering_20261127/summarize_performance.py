"""Summarize matched native runs; preserve all individual frame distributions."""
import json,statistics,csv
from pathlib import Path
R=Path(__file__).resolve().parents[2]
S=Path.home()/'.local/state/ward-programme/residential-weathering-20261127'
E=R/'unity/evidence/residential_weathering/20261127'
assert (S/'qualification.status').read_text().strip()=='stage=complete\nrc=0'
read=lambda name,file:json.loads((S/'native'/name/file).read_text())
pairs={}
for n in (1,2,3):
 b={(a['camera'],a['hour']):a['summary'] for a in read(f'baseline-{n}','matched-profiles.json')}
 for a in read(f'candidate-{n}','matched-profiles.json'):
  key=(a['camera'],a['hour']);pairs.setdefault(key,[]).append(dict(round=n,baseline=b[key],candidate=a['summary']))
rows=[]
for (camera,hour),runs in pairs.items():
 mean=lambda kind,key:round(statistics.mean(r[kind][key] for r in runs),3)
 rows.append(dict(camera=camera,hour=hour,rounds=len(runs),baselineMeanP50Ms=mean('baseline','p50Ms'),candidateMeanP50Ms=mean('candidate','p50Ms'),meanP50DeltaMs=round(mean('candidate','p50Ms')-mean('baseline','p50Ms'),3),baselineMeanFps=mean('baseline','averageFps'),candidateMeanFps=mean('candidate','averageFps'),runs=runs))
result=dict(baseline='accepted household-r3',candidate='residential accumulation-r3',cameraComparisons=rows,residentialWalk={k:read('moving-'+k,'moving-profile.json') for k in ('baseline','candidate')},existingCityWalk={k:read(k+'-2','matched-walk-profile.json') for k in ('baseline','candidate')},conditions='1920x1080 High, OpenGL Core, uncapped; private 3072MB streaming budget and stopped diagnostic scans; shared desktop GPU; no video during profiling')
result['acceptanceDirection']='Carl relaxed mandatory 60 FPS on 27 Nov: steady 30 FPS working floor, visual detail and frame pacing; retain all measurements'
if all((S/'native'/('focused-'+k)/'matched-profiles.json').exists() for k in ('baseline','candidate')):
 result['focusedDaylightRecheck']={k:read('focused-'+k,'matched-profiles.json') for k in ('baseline','candidate')}
if list(S.glob('telemetry*.csv')):
 data=[row for p in S.glob('telemetry*.csv') for row in csv.DictReader(p.open())]
 if data:result['telemetry']=dict(peakDriverWideVramMiB=max(float(r['gpu_used_MiB']) for r in data),minimumAvailableHostMemoryMiB=min(float(r['available_memory_MiB']) for r in data))
(E/'performance-summary.json').write_text(json.dumps(result,indent=1))
print(json.dumps(dict(cameras=[{k:v for k,v in r.items() if k!='runs'} for r in rows],residentialWalk=result['residentialWalk'],existingCityWalk=result['existingCityWalk'],telemetry=result.get('telemetry')),indent=1))
