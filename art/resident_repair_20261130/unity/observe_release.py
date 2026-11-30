"""Independent scope/app/lock/watchdog closure check before the next operation."""
from pathlib import Path
import datetime,fcntl,json,subprocess,sys
out=Path(sys.argv[1]);scope,service=sys.argv[2:4]
units={u:subprocess.run(['systemctl','--user','show',u,'-p','ActiveState','--value'],capture_output=True,text=True).stdout.strip() for u in [scope,service]}
assert all(s in ['','inactive','failed'] for s in units.values()),units
apps=[]
for proc in Path('/proc').glob('[0-9]*'):
 try:exe=(proc/'exe').resolve(strict=True)
 except (OSError,RuntimeError):continue
 if exe.name in ['Unity','AthenHill.x86_64','blender']:apps.append(dict(pid=int(proc.name),exe=str(exe)))
assert not apps,apps
base=Path.home()/'.local/state/ward-programme';locks=[]
for name in ['blender-1.lock','unity.lock']:
 handle=(base/name).open('a');fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(handle)
watchdog=subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service']).returncode==0;assert watchdog
record=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),units=units,noHeavyApps=True,bothLocksAcquiredTogether=True,watchdogActive=watchdog)
(out/'release-observation.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
