"""Record the new bounded-resident full-build profile and stop only its owned scope on pressure."""
from pathlib import Path
import json,subprocess,time,sys,datetime
scope,key=sys.argv[1:];assert scope.startswith('ward-build-integration-build-') and scope.endswith('.scope')
strict=scope.startswith('ward-build-integration-build-capped-')
cg=Path('/sys/fs/cgroup'+subprocess.check_output(['systemctl','--user','show',scope,'-p','ControlGroup','--value'],text=True).strip())
out=Path('/home/teknetik/code/ao2/art/ward_integration_20261129/review')/('memory-'+key+'.jsonl');strikes=0
with out.open('a',buffering=1) as f:
 while cg.exists():
  def number(name):
   try:return int((cg/name).read_text())
   except (OSError,ValueError):return None
  try:
   stat={k:int(v) for k,v in (line.split() for line in (cg/'memory.stat').read_text().splitlines())}
   events={k:int(v) for k,v in (line.split() for line in (cg/'memory.events').read_text().splitlines())}
   pressure=(cg/'memory.pressure').read_text();full=float(next(x.split('avg10=')[1].split()[0] for x in pressure.splitlines() if x.startswith('full ')))
   available=int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0]);strikes=strikes+1 if full>=20 else 0
  except OSError:break
  row={'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'current':number('memory.current'),'peak':number('memory.peak'),'swap':number('memory.swap.current'),'swapPeak':number('memory.swap.peak'),'anon':stat.get('anon'),'file':stat.get('file'),'shmem':stat.get('shmem'),'events':events,'fullAvg10':full,'availableKB':available,'profile':'capped-with-extra-stop' if strict else 'original-budget-observation; shared watchdog active'}
  stop=strict and (strikes>=5 or available<2*1024*1024)
  if stop:row['action']='TERM only owned low-budget build: sustained full memory pressure>=20pct or hostAvailable<2GiB'
  f.write(json.dumps(row)+'\n')
  if stop:subprocess.run(['systemctl','--user','kill','--signal=SIGTERM',scope],check=False);break
  time.sleep(1)
