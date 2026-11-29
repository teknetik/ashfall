"""Three alternating pairs against the accepted empty residential block."""
import csv,json,statistics
from pathlib import Path
S=Path.home()/'.local/state/ward-programme/residential-dressing-20261127';E=Path(__file__).resolve().parents[2]/'unity/evidence/residential_dressing/20261127'
rows={}
for r in (1,2,3):
 for kind in ('baseline','candidate'):
  for x in json.loads((S/'native'/f'{kind}-household-{r}'/'matched-profiles.json').read_text()):
   rows.setdefault((x['camera'],x['hour']),{}).setdefault(kind,[]).append(x['summary'])
summary=[]
for (camera,hour),v in sorted(rows.items()):
 b,a=v['baseline'],v['candidate'];mean=lambda group,key:statistics.mean(x[key] for x in group)
 summary.append(dict(camera=camera,hour=hour,rounds=len(a),baselineMeanFps=mean(b,'averageFps'),candidateMeanFps=mean(a,'averageFps'),meanP50DeltaMs=mean(a,'p50Ms')-mean(b,'p50Ms'),baseline=b,candidate=a))
walk={k:json.loads((S/'native'/f'{k}-household-2'/'matched-walk-profile.json').read_text()) for k in ('baseline','candidate')}
block={k:json.loads((S/'native'/f'moving-{k}-household'/'moving-profile.json').read_text()) for k in ('baseline','candidate')}
telemetry=[row for path in sorted(S.glob('telemetry-household-r3*.csv')) for row in csv.DictReader(path.open())]
report=dict(scope='1920x1080 High, OpenGL, private 3072MB streaming budget with diagnostic scans disabled; desktop shares GPU; baseline is accepted art-v5 residential block',cameraComparisons=summary,existingCityWalk=walk,residentialWalk=block,hostTelemetry=dict(peakDriverVramMiB=max(int(t['gpu_used_MiB']) for t in telemetry),minimumAvailableRamMiB=min(int(t['available_memory_MiB']) for t in telemetry),includesDesktop=True),gpuTime='unavailable in OpenGL recorder')
(E/'performance-summary.json').write_text(json.dumps(report,indent=2))
lines=['| Camera | Hour | Baseline FPS | Candidate FPS | Mean p50 delta ms |','| --- | ---: | ---: | ---: | ---: |']
for x in summary:lines.append(f"| {x['camera']} | {x['hour']} | {x['baselineMeanFps']:.1f} | {x['candidateMeanFps']:.1f} | {x['meanP50DeltaMs']:+.3f} |")
(E/'performance-table.md').write_text('\n'.join(lines)+'\n');print(json.dumps(report,indent=1))
