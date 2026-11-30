"""Atomic normal-path exchange after exact candidate, installed and rollback verification."""
from pathlib import Path
import ctypes,datetime,fcntl,json,os,subprocess,sys
sys.path.insert(0,str(Path('/home/teknetik/code/ao2/art/ward_integration_20261129/source')))
from player_manifest import manifest
ROOT=Path('/home/teknetik/code/ao2')
REVIEW=ROOT/'unity/evidence/resident_repair/20261130'
WARD=Path.home()/'.local/state/ward-programme'
CANDIDATE=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
NORMAL=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
ROLLBACK=WARD/'road-hauler-20261129/installed-ground-r5-before-hauler'

def no_apps():
 for p in Path('/proc').glob('[0-9]*'):
  try:exe=str((p/'exe').resolve(strict=True))
  except (OSError,RuntimeError):continue
  if exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):raise RuntimeError(f'Heavy app/user player active: {p.name} {exe}')

def exchange():
 libc=ctypes.CDLL(None,use_errno=True)
 fn=libc.renameat2;fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
 if fn(-100,os.fsencode(CANDIDATE),-100,os.fsencode(NORMAL),2):raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
 fd=os.open(NORMAL.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)

def main():
 assert len(sys.argv)==3,'Expected candidate manifest and passing resident native report'
 expected=json.loads(Path(sys.argv[1]).read_text())
 for name in sys.argv[2:]:
  result=json.loads(Path(name).read_text());assert result.get('passed') is True and not result.get('error'),name
  qualification=json.loads((Path(name).parent/'qualification-exit.json').read_text());assert qualification['exitCode']==0 and qualification['runtimeIssues']==0 and qualification['logs']>0
  closure=json.loads((Path(name).parent/'release-observation.json').read_text());assert closure['noHeavyApps'] and closure['bothLocksAcquiredTogether'] and closure['watchdogActive']
  assert all(x['passed'] for x in result['checks']),name
  assert not result.get('couldNot'),name
 locks=[]
 try:
  for name in ['blender-1.lock','unity.lock']:
   f=(WARD/name).open('w');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
  no_apps();assert subprocess.check_output(['systemctl','--user','is-active','ward-watchdog.service'],text=True).strip()=='active'
  ground=json.loads((REVIEW/'ground-rollback-package.json').read_text())
  normal_before=json.loads((REVIEW/'normal-before-package.json').read_text())
  before=manifest(NORMAL);assert before['entries']==normal_before['entries'],'Installed prior package changed'
  grip=manifest(WARD/'integration-20261129/recovery/r3-grip1-1838/player');assert grip['entries']==normal_before['entries'],'Required grip1 checkpoint changed'
  rollback=manifest(ROLLBACK);assert rollback['entries']==ground['entries'],'Required full ground rollback changed'
  candidate=manifest(CANDIDATE);assert candidate['entries']==expected['entries'],'Candidate package changed'
  no_apps();exchange()
  try:
   installed=manifest(NORMAL);assert installed['entries']==expected['entries'],'Installed new package differs'
   retired=manifest(CANDIDATE);assert retired['entries']==normal_before['entries'],'Exchanged old normal differs'
  except BaseException:
   no_apps();exchange();raise
  (REVIEW/'normal-installed-package.json').write_text(json.dumps(installed,indent=2)+'\n')
  record={'passed':True,'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'operation':'renameat2 RENAME_EXCHANGE; fsync parent; complete byte/mode/link checks before/after','installed':str(NORMAL),'files':installed['files'],'bytes':installed['bytes'],'previousNormalNowAt':str(CANDIDATE),'requiredFullGroundRollback':str(ROLLBACK),'qualifyingResidents':sys.argv[2],'installedSmoke':'PENDING; preserve exchanged old normal and full rollback until it passes'}
  (REVIEW/'normal-promotion.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
 finally:
  for f in reversed(locks):f.close()
if __name__=='__main__':main()
