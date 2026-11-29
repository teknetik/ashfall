"""Retire only named generated players after installed gameplay/population acceptance."""
from pathlib import Path
import datetime,fcntl,hashlib,json,os,shutil,subprocess,sys
from player_manifest import manifest
ROOT=Path('/home/teknetik/code/ao2');REVIEW=ROOT/'art/ward_integration_20261129/review'
WARD=Path.home()/'.local/state/ward-programme';STATE=WARD/'integration-20261129';RECOVERY=STATE/'recovery'
NORMAL=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
ROLLBACK=WARD/'road-hauler-20261129/installed-ground-r5-before-hauler'
TARGETS=[
 (ROOT/'unity/AthenHill/Builds/LinuxDevelopment',REVIEW/'ground-rollback-package.json','Exchanged old normal; exact duplicate of retained full ground rollback'),
 (RECOVERY/'before-hauler-r3-1539/player',RECOVERY/'before-hauler-r3-1539/r2-player-manifest.json','Superseded R2 candidate; unique source/art checkpoint beside it is retained'),
 (RECOVERY/'r3-full-1651/player',RECOVERY/'r3-full-1651/package-manifest.json','Pre-suspension R3 candidate; failed native evidence and source/Git remain'),
 (RECOVERY/'r3-suspension1-1736/player',RECOVERY/'r3-suspension1-1736/package-manifest.json','Pre-grip R3 candidate; source/Git, exact prior manifest and failure traces remain'),
 (RECOVERY/'failed-low-budget-164038',None,'Failed partial generated build; build/pressure evidence remains')]

def no_apps():
 for p in Path('/proc').glob('[0-9]*'):
  try:exe=str((p/'exe').resolve(strict=True))
  except (OSError,RuntimeError):continue
  if exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):raise RuntimeError(f'User/heavy app active: {p.name} {exe}')

def main():
 assert len(sys.argv)==3,'Original report and independently completed vehicle/log review required'
 smoke=json.loads(Path(sys.argv[1]).read_text());review=json.loads(Path(sys.argv[2]).read_text())
 assert not smoke.get('error') and len(smoke['checks'])==82 and all(c['passed']for c in smoke['checks'])
 assert review['vehicleBehaviorChecks']['passed']==review['vehicleBehaviorChecks']['total']==82
 assert review['playerLogCheck']['passed'] and review['playerLogCheck']['runtimeExceptions']==0
 log=Path(sys.argv[1]).parent/'run/Player.log'
 assert hashlib.file_digest(log.open('rb'),'sha256').hexdigest()==review['playerLogCheck']['sha256']
 assert Path(review['executable']).resolve()==(NORMAL/'AthenHill.x86_64').resolve()
 assert review['driving']['minSupportedWheels']==4 and review['driving']['bodyOverlaps']==0
 assert review['population']['actual']==review['population']['uniqueRoots']==50 and review['population']['residentsOverFiveMetres']==29
 # This deliberately DOES NOT mark the additional finite-worker observation passed.
 # Its deadline/incomplete states remain in the original report and review.
 locks=[];record={'status':'VERIFYING','atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'installedSmoke':sys.argv[1],'independentVehicleLogReview':sys.argv[2],'acceptanceScope':'Original82 gameplay gates plus independently replayed final log predicate; extra workerempty-return gate remains incomplete and is NOT converted to pass. Currentnormalvehicles/source/package qualify these obsoletegeneratedbinary retirements; fullGroundrollback andcurrentgripcheckpoint stay.','protected':[str(NORMAL),str(ROLLBACK),str(RECOVERY/'r3-grip1-1838'), 'all unique source/art/reference/evidence/saves and Git refs'],'retired':[],'freeBytesBefore':shutil.disk_usage(ROOT).free}
 output=REVIEW/'final-redundant-player-retirement.json'
 def save():output.write_text(json.dumps(record,indent=2)+'\n')
 try:
  for name in ['blender-1.lock','unity.lock']:
   f=(WARD/name).open('w');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
  no_apps();assert subprocess.check_output(['systemctl','--user','is-active','ward-watchdog.service'],text=True).strip()=='active'
  for p,expected in [(NORMAL,REVIEW/'normal-installed-package.json'),(ROLLBACK,REVIEW/'ground-rollback-package.json')]:
   current=manifest(p);assert current['entries']==json.loads(expected.read_text())['entries'],str(p)
  save();plans=[]
  for index,(target,expected,reason)in enumerate(TARGETS):
   assert target.is_dir() and not target.is_symlink() and target!=NORMAL and target!=ROLLBACK
   assert not (target/'Assets').exists() and not (target/'.git').exists()
   assert (target/'AthenHill.x86_64').is_file() and (target/'AthenHill_Data').is_dir()
   current=manifest(target)
   if expected:assert current['entries']==json.loads(expected.read_text())['entries'],str(target)
   stored=REVIEW/f'retired-player-{index}-manifest.json';stored.write_text(json.dumps(current,indent=2)+'\n');plans.append((target,reason,current,stored))
  # All replacement, rollback and retirement manifests pass before the first deletion.
  no_apps();record['status']='RETIRING';save()
  for target,reason,current,stored in plans:
   no_apps();shutil.rmtree(target)
   fd=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(fd)
   finally:os.close(fd)
   record['retired'].append({'path':str(target),'reason':reason,'files':current['files'],'logicalBytes':current['bytes'],'completeManifest':str(stored.relative_to(ROOT))});save()
  record.update(status='COMPLETE',finishedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),logicalBytesRetired=sum(x['logicalBytes']for x in record['retired']),freeBytesAfter=shutil.disk_usage(ROOT).free)
  record['observedFreeBytesIncrease']=record['freeBytesAfter']-record['freeBytesBefore'];save();print(json.dumps(record,indent=2))
 finally:
  for f in reversed(locks):f.close()
if __name__=='__main__':main()
