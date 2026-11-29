"""Collect immutable qualification records; retain failed attempts alongside final cases."""
from pathlib import Path
import json,subprocess,shutil
R=Path(__file__).resolve().parents[2];S=Path.home()/'.local/state/ward-programme/area4-20261128';E=R/'unity/evidence/area4/20261128'
cases=['connections','captures','area3-connections','area2-connections','households','original-connections','city-range','baseline-city-1','baseline-city-2','candidate-city-1','candidate-city-2','oldwalk-baseline-repeat','oldwalk-candidate','moving','moving-night','moving-night-repeat','night-turns','walkthrough','installed']
reports=[]
for p in sorted((S/'native').glob('*/report.json')):
 d=json.loads(p.read_text());reports.append(dict(case=p.parent.name,qualificationCase=p.parent.name in cases,passed=d.get('passed'),checks=len(d.get('checks',[]))))
assert set(cases)<={r['case'] for r in reports};assert all(r['passed'] for r in reports if r['qualificationCase'])
def reflink(source,target):
 subprocess.run(['cp','-a','--reflink=auto',str(source),str(target)],check=True);return str(target)
for source,target in [('native','native'),('passes','editor'),('build','build')]:
 shutil.copytree(S/source,E/target,dirs_exist_ok=True,copy_function=reflink,ignore=shutil.ignore_patterns('cookie','.Xauthority'))
for pattern in ['*telemetry*.csv','*.status','*build.out','inspect-native*.out','qualification.out','*peaks*.log','hardware.json','candidate*.json','progress.log']:
 for p in S.glob(pattern):shutil.copy2(p,E/p.name)
(E/'native-results.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports,indent=1))
