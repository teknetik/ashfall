"""Collect completed, immutable local qualification records without altering the player."""
import json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];S=Path.home()/'.local/state/ward-programme/next-area-20261127';E=R/'unity/evidence/next_area/20261127'
assert (S/'qualification.status').read_text().strip()=='stage=complete\nrc=0'
assert (S/'installed.status').read_text().strip()=='passed'
for source,target in [('native','native'),('passes','editor'),('build','build')]:
 (E/target).mkdir(exist_ok=True);subprocess.run(['cp','-a','--reflink=auto',str(S/source)+'/.',str(E/target)+'/'],check=True)
for p in S.glob('telemetry*.csv'):shutil.copy2(p,E/p.name)
for name in ['progress.log','qualification.status','installed.status','candidate-package.json','prepare-build.result','final-art-build.result','finish-count-build.result','qualification.result','review.result']:
 if (S/name).exists():shutil.copy2(S/name,E/name)
reports=[]
for p in sorted((S/'native').glob('*/report.json')):
 d=json.loads(p.read_text());reports.append(dict(case=p.parent.name,passed=d.get('passed'),checks=len(d.get('checks',[]))))
(E/'native-results.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports,indent=1))
