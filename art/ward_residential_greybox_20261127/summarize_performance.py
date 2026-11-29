"""Summarize matched native measurements; leave all raw runs and counters intact."""
import csv,json,statistics
from pathlib import Path
S=Path.home()/'.local/state/ward-programme/residential-greybox-20261127'
E=Path(__file__).resolve().parents[2]/'unity/evidence/residential_greybox/20261127'
rows={}
for r in (1,2,3):
 for kind in ('baseline','candidate'):
  p=S/'native'/f'{kind}-art-{r}'/'matched-profiles.json'
  if not p.exists():raise SystemExit('Missing matched run: '+str(p))
  for x in json.loads(p.read_text()):rows.setdefault((x['camera'],x['hour']),{}).setdefault(kind,[]).append(x['summary'])
summary=[]
for (camera,hour),x in sorted(rows.items()):
 b,a=x['baseline'],x['candidate']
 summary.append(dict(camera=camera,hour=hour,rounds=len(a),baselineMeanFps=round(statistics.mean(y['averageFps'] for y in b),2),candidateMeanFps=round(statistics.mean(y['averageFps'] for y in a),2),baselineMeanP50Ms=round(statistics.mean(y['p50Ms'] for y in b),3),candidateMeanP50Ms=round(statistics.mean(y['p50Ms'] for y in a),3),meanP50DeltaMs=round(statistics.mean(y['p50Ms'] for y in a)-statistics.mean(y['p50Ms'] for y in b),3),baseline=b,candidate=a))
walk={k:json.loads((S/'native'/f'{k}-art-2'/'matched-walk-profile.json').read_text()) for k in ('baseline','candidate')}
new=json.loads((S/'native'/'moving-warmed-art-v5'/'moving-profile.json').read_text())
telemetry=[]
for name in ['telemetry-v5.csv','telemetry-final.csv']:
 telemetry+=list(csv.DictReader((S/name).open()))
report={'scope':'Native 1920x1080, High, render100, mip limit0, private 3072MB streaming budget, probe scans disabled before profiling; desktop shares GPU','cameraComparisons':summary,'existingCityWalk':walk,'newResidentialWalk':new,'firstResidentialWalk':json.loads((S/'native/moving-art-v5/moving-profile.json').read_text()),'hostTelemetry':{'peakDriverVramMiB':max(int(t['gpu_used_MiB']) for t in telemetry),'minimumAvailableRamMiB':min(int(t['available_memory_MiB']) for t in telemetry),'includesDesktop':True},'gpuTime':'unavailable in this OpenGL recorder; no zero-cost claim','newWalkBefore':'No equivalent before route: the terrace did not exist in the baseline'}
(E/'performance-summary.json').write_text(json.dumps(report,indent=2))
lines=['| Camera | Hour | Rounds | Baseline FPS | Candidate FPS | p50 delta ms |','| --- | --- | ---: | ---: | ---: | ---: |']
for x in summary:lines.append(f"| {x['camera']} | {x['hour']} | {x['rounds']} | {x['baselineMeanFps']} | {x['candidateMeanFps']} | {x['meanP50DeltaMs']:+.3f} |")
(E/'performance-table.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'cameras':len(summary),'walk':walk,'new':new,'host':report['hostTelemetry']},indent=1))
