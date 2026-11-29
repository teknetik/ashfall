"""Retain each qualified native run separately; never reinterpret early default-budget runs."""
from pathlib import Path
import json,shutil,hashlib
R=Path(__file__).resolve().parents[2]
S=Path.home()/'.local/state/ward-programme/oasis-20261128'
E=R/'unity/evidence/oasis/20261128'
results=[]
for p in sorted((S/'native').iterdir()):
 if not p.is_dir() or not (p.name.startswith('candidate-r5-') or p.name.startswith('baseline-private-') or p.name=='baseline-night-walk' or p.name.startswith('installed-')):continue
 dest=E/'native'/p.name;dest.mkdir(parents=True,exist_ok=True)
 for f in p.glob('*.json'):shutil.copy2(f,dest/f.name)
 for f in [p/'run/Player.log',p/'run/settings.json',p/'run/memory.json',p/'run/set-active.json',p/'run/texture-streaming-full.json',p/'run/texture-streaming.jsonl']:
  if f.exists():shutil.copy2(f,dest/f.name)
 for f in (p/'run').glob('*.png'):shutil.copy2(f,dest/f.name)
 for pattern in ['*.mp4','*.png','Player.log','city-loop-output.txt','texture-streaming.jsonl']:
  for f in p.glob(pattern):shutil.copy2(f,dest/f.name)
 row={'name':p.name,'report':None,'probeBudgets':[]}
 if (p/'report.json').exists():
  d=json.loads((p/'report.json').read_text());row.update(passed=d.get('passed'),summary=d.get('summary'),exe=d.get('exe'),report=str((dest/'report.json').relative_to(E)))
 probe=p/'run/texture-streaming.jsonl'
 if not probe.exists():probe=p/'texture-streaming.jsonl'
 if probe.exists():
  records=[json.loads(x) for x in probe.read_text().splitlines() if x.strip()];row['probeBudgets']=sorted(set(x['global']['budgetMB'] for x in records));row['lastTextureCounters']=records[-1]['global']
 results.append(row)
for f in ['final-source-hashes.json','candidate-package.json','baseline-package.json']:
 if (S/f).exists():shutil.copy2(S/f,E/f)
profiles={}
for label,name in [('baselineDay','baseline-private-walk-refreshed'),('candidateDay','candidate-r5-walk'),('baselineNight','baseline-night-walk'),('candidateNight','candidate-r5-night-walk')]:
 p=S/'native'/name/'moving-profile.json'
 if p.exists():profiles[label]=json.loads(p.read_text())
comparisons={}
for period in ['Day','Night']:
 a=profiles.get('baseline'+period);b=profiles.get('candidate'+period)
 if a and b:comparisons[period.lower()]={'fpsBefore':a['averageFps'],'fpsAfter':b['averageFps'],'deltaP50Ms':round(b['p50Ms']-a['p50Ms'],3),'before':a,'after':b}
cityComparisons=[]
a=S/'native/baseline-private-city-refreshed/matched-profiles.json';b=S/'native/candidate-r5-city-profile/matched-profiles.json'
if a.exists() and b.exists():
 before=json.loads(a.read_text());after=json.loads(b.read_text())
 for x,y in zip(before,after):
  assert x['camera']==y['camera'] and x['hour']==y['hour']
  cityComparisons.append({'camera':x['camera'],'hour':x['hour'],'before':x['summary'],'after':y['summary'],'deltaP50Ms':round(y['summary']['p50Ms']-x['summary']['p50Ms'],3)})
summary={'cityComparisons':cityComparisons,'runs':results,'profiles':profiles,'comparisons':comparisons,'scope':'1920x1080 High/OpenGL; exact probe budgets retained per run; early wrong-variable/default-budget evidence is separate','gpuTimings':'unavailable'}
(E/'native-summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps({'runs':[{k:v for k,v in x.items() if k in ['name','passed','summary','probeBudgets']} for x in results],'comparisons':comparisons},indent=2))
