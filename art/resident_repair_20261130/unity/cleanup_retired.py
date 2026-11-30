"""Retire only the exchanged old player after the installed native smoke passes."""
from pathlib import Path
import datetime,fcntl,json,shutil,subprocess,sys
ROOT=Path('/home/teknetik/code/ao2');REVIEW=ROOT/'unity/evidence/resident_repair/20261130';BASE=Path.home()/'.local/state/ward-programme'
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest
smoke=Path(sys.argv[1]);r=json.loads((smoke/'report.json').read_text());assert r['passed'] and all(x['passed'] for x in r['checks'])
q=json.loads((smoke/'qualification-exit.json').read_text());assert q['exitCode']==0 and q['runtimeIssues']==0 and q['logs']>0
c=json.loads((smoke/'release-observation.json').read_text());assert c['noHeavyApps'] and c['bothLocksAcquiredTogether']
locks=[]
for n in ['blender-1.lock','unity.lock']:
 h=(BASE/n).open('a');fcntl.flock(h,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(h)
def no_apps():
 for p in Path('/proc').glob('[0-9]*'):
  try:e=(p/'exe').resolve(strict=True)
  except (OSError,RuntimeError):continue
  assert e.name not in ['Unity','AthenHill.x86_64','blender'],(p,e)
no_apps();subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
old=ROOT/'unity/AthenHill/Builds/LinuxDevelopment';normal=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
assert old.is_dir() and not old.is_symlink()
before=json.loads((REVIEW/'normal-before-package.json').read_text());expected=json.loads((REVIEW/'candidate-package.json').read_text())
assert manifest(old)['entries']==before['entries'],'Retired path is not exactly the old normal player'
assert manifest(BASE/'integration-20261129/recovery/r3-grip1-1838/player')['entries']==before['entries'],'Required complete grip1 checkpoint changed'
installed=manifest(normal);assert installed['entries']==expected['entries'],'Installed new player changed'
no_apps();free_before=shutil.disk_usage(old.parent).free;shutil.rmtree(old);free_after=shutil.disk_usage(normal.parent).free
record=dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),removedOnly=str(old),removedLogicalBytes=before['bytes'],measuredFreeByteChange=free_after-free_before,requiredGrip1CheckpointKept=True,requiredGroundRollbackKept=True,installedFiles=installed['files'],installedBytes=installed['bytes'],installedSmoke=str(smoke))
(REVIEW/'cleanup-retired-player.json').write_text(json.dumps(record,indent=2)+'\n');(REVIEW/'final-normal-package.json').write_text(json.dumps(installed,indent=2)+'\n');print(json.dumps(record,indent=2))
