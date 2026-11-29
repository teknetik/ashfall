"""Record matched distributions and walking cost; retain raw frames and inherited limits."""
import json,statistics,csv
from pathlib import Path
R=Path(__file__).resolve().parents[2];S=Path.home()/'.local/state/ward-programme/area3-20261128';E=R/'unity/evidence/area3/20261128'
assert (S/'qualification.status').read_text().strip()=='stage=complete\nrc=0'
def read(case,file):return json.loads((S/'native'/case/file).read_text())
pairs={}
for n in [1,2]:
 b={(x['camera'],x['hour']):x['summary'] for x in read('baseline-city-'+str(n),'matched-profiles.json')}
 for x in read('candidate-city-'+str(n),'matched-profiles.json'):
  key=(x['camera'],x['hour']);pairs.setdefault(key,[]).append(dict(round=n,baseline=b[key],candidate=x['summary']))
rows=[]
for (camera,hour),runs in pairs.items():
 mean=lambda kind,key:round(statistics.mean(x[kind][key] for x in runs),3)
 rows.append(dict(camera=camera,hour=hour,rounds=len(runs),baselineMeanFps=mean('baseline','averageFps'),candidateMeanFps=mean('candidate','averageFps'),baselineMeanP50Ms=mean('baseline','p50Ms'),candidateMeanP50Ms=mean('candidate','p50Ms'),meanP50DeltaMs=round(mean('candidate','p50Ms')-mean('baseline','p50Ms'),3),runs=runs))
result=dict(baseline='repaircourt-r3',candidate='cistern-r4',cameraComparisons=rows,
 repeatedResidentialWalk={k:read('citywalk-repeat-'+k,'old-walk-profile.json') for k in ['baseline','candidate']},
 repeatedExistingCityWalk={k:read('citywalk-repeat-'+k,'matched-walk-profile.json') for k in ['baseline','candidate']},
 existingCityWalk={k:read(k+'-city-1','matched-walk-profile.json') for k in ['baseline','candidate']},
 originalResidentialWalk={k:read(k+'-city-2','old-walk-profile.json') for k in ['baseline','candidate']},
 newAreaWalk=read('moving','moving-profile.json'),
 newAreaNightWalk=read('moving-night','moving-profile.json'),
 conditions='RTX 3060 12GB / i9-10850K, driver 615.78.08; 1920x1080 High, render scale 1.0, OpenGL Core, uncapped. Private 3072MB mip-residency override; diagnostic scans stopped; shared desktop; no video during profile samples.',
 acceptanceDirection='Steady 30 FPS working floor, aim higher; visual detail, responsiveness and pacing. Raw averages, p50/p95/p99/max and hitches remain visible. No whole-city/default-residency-budget qualification is inferred.',
 inheritedLimit='Accumulation-r3 earlier daylight hill recheck was 40.1 -> 30.3 FPS versus household-r3. These comparisons start from repaircourt-r3; they do not erase that earlier unresolved cost.')
# The first standalone sampler ended during source work: do not mistake it for native coverage.
jobLines=(S.parent/'jobs.log').read_text().splitlines();start=max(i for i,l in enumerate(jobLines) if 'build-cistern-r4.log' in l);jobLines=jobLines[start:]
(S/'resource-peaks-r4.log').write_text('\n'.join(jobLines)+'\n')
import re
peaks=[int(m[1]) for l in jobLines if 'native ' in l and (m:=re.search(r'vram_sys_peak=\s*(\d+)M',l))]
result['telemetry']={'peakRecordedNativeDriverWideVramMiB':max(peaks),'coverage':'Native job sampler after r4 build; separate early telemetry.csv ends during source work and is not native coverage','outerMemorySampler':'Harness-only for legacy detached launches; not player RSS'}
rows=list(csv.DictReader((S/'player-telemetry.csv').open()))
result['instrumentedPlayerScopes']={'scope':'Isolated repeats and later runs only; earlier legacy scope details retained separately','peakBytes':max(int(r['memory.peak']) for r in rows),'swapPeakBytes':max(int(r['memory.swap.peak']) for r in rows),'highEvents':max(int(r['high_events']) for r in rows),'maxEvents':max(int(r['max_events']) for r in rows),'oomKills':max(int(r['oom_kills']) for r in rows),'minimumAvailableHostMiB':min(int(r['available_host_MiB']) for r in rows),'memoryMaxBytes':12884901888,'memoryHighBytes':10737418240,'swapMaxBytes':1073741824}
result['hitchInvestigation']={'record':'HITCH-REVIEW.md','initialCityCandidateMaxMs':276.19,'initialResidentialCandidateMaxMs':200.92,'isolatedRepeatFramesOver100Ms':0,'cause':'Unproven; not reproduced in isolated warmed repeats; retain combined-sequence limit'}
(E/'performance-summary.json').write_text(json.dumps(result,indent=1))
print(json.dumps({k:v for k,v in result.items() if k!='cameraComparisons'},indent=1))
print(json.dumps([{k:v for k,v in x.items() if k!='runs'} for x in rows],indent=1))
