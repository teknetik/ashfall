"""Serial byte-verified local promotion only; no scene or game source mutation."""
import datetime, fcntl, hashlib, importlib.util, json, os, subprocess
from pathlib import Path
S=Path('/home/teknetik/.local/state/ward-programme/karaveen-20261128')
R=Path('/home/teknetik/code/ao2')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 locks=[]
 for name in ('blender-1.lock','unity.lock'):
  f=(S.parent/name).open('a+');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
 for d in Path('/proc').iterdir():
  if not d.name.isdigit():continue
  try: exe=Path(os.readlink(d/'exe')).name
  except OSError:continue
  if exe in ('Unity','blender','blender.bin','AthenHill.x86_64'):
   raise RuntimeError('Engine/player still alive: '+d.name+' '+exe)
 active=subprocess.run(['systemctl','--user','show','ward-district-r3b-freight-sparse.service','-p','ActiveState','--value'],text=True,capture_output=True).stdout.strip()
 if active not in ('inactive','failed',''):raise RuntimeError('Sparse service still active: '+active)
 for case in ('districts-r3b-freight-sparse-profile-13','districts-r3b-freight-sparse-profile-20p5'):
  for suffix in ('.rc','.health.rc'):assert (S/'native'/(case+suffix)).read_text().strip()=='0'
  report=json.loads((S/'native'/case/'report.json').read_text())
  assert report.get('finished') and len(report['checks'])==269 and all(c.get('passed') is True for c in report['checks'])
 final=R/'art/ward_city_expansion_20261128/profile-review/final84-profile-manifest.json'
 assert sha(final)=='47f619f5c3b06939671e023ace230e6d919c64ce4e9b8bb5462ca225a6420511'
 spec=importlib.util.spec_from_file_location('freeze',S/'verify-delivery-freeze.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 candidate=R/'unity/AthenHill/Builds/LinuxDevelopment';normal=candidate.parent/'batch-final-20261127';old=S/'installed-before-districts-r3b'
 out=S/'districts-r3b-promotion.json'
 assert not old.exists() and not out.exists() and candidate.is_dir() and normal.is_dir()
 assert candidate.stat().st_dev==normal.stat().st_dev==S.stat().st_dev
 frozen=json.loads((S/'districts-r3b-source-hashes.json').read_text());protected=json.loads((S/'protected-source.json').read_text())
 assert all((R/k).is_file() and sha(R/k)==h for k,h in frozen.items())
 excluded={'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'}
 assert all((R/k).is_file() and sha(R/k)==h for k,h in protected.items() if k not in excluded)
 for row in json.loads((S/'installed-qa-source-freeze.json').read_text())['sources']:
  assert sha(Path(row['path']))==row['sha256']==sha(Path(row['archived']))
 before=v.verify_package(candidate,S/'districts-r3b-pre-profile-package.json');print('candidate before',before['passed'],flush=True);assert before['passed']
 previous=v.verify_package(normal,S/'oasis-r5-pre-profile-package.json');print('old installed',previous['passed'],flush=True);assert previous['passed']
 normal.rename(old)
 try:candidate.rename(normal)
 except BaseException:
  old.rename(normal);raise
 post=v.verify_package(normal,S/'districts-r3b-pre-profile-package.json');print('installed after',post['passed'],flush=True)
 if not post['passed']:
  normal.rename(candidate);old.rename(normal);raise RuntimeError('Post promotion verification failed; rename rolled back')
 record=dict(createdUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),operation='atomic local directory renames; all package bytes preserved',status='promoted byte-identical qualified candidate; installed-path checks pending',installedRoot=str(normal),oldInstalledRoot=str(old),candidatePreviousRoot=str(candidate),sceneSha256=sha(R/'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'),sourceFreezeChecked=len(frozen),protectedChecked=len(protected)-len(excluded),intentionallyExcluded=sorted(excluded),candidateBefore=before,previousInstalled=previous,installedAfter=post,final84ManifestSha256=sha(final))
 with out.open('x') as f:json.dump(record,f,indent=2);f.write('\n')
 print(json.dumps(dict(out=str(out),installed=str(normal),previous=str(old),passed=True)))
if __name__=='__main__':main()
