"""Read only the exact private QA player's cgroup counters; no game commands."""
import json,os,signal,sys,time
from pathlib import Path
case=Path(sys.argv[1]).resolve();output=Path(sys.argv[2]);stopped=False

def stop(*_):
 global stopped
 stopped=True
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
with output.open('w') as out:
 while not stopped:
  try:
   launch=json.loads((case/'run/launch.json').read_text());pid=int(launch['pid']);proc=Path('/proc')/str(pid)
   args=proc.joinpath('cmdline').read_bytes().split(b'\0');i=args.index(b'--athen-qa');folder=Path(os.fsdecode(args[i+1])).resolve()
   if folder!=case/'run':raise ValueError('QA case mismatch')
   cg=proc.joinpath('cgroup').read_text().split('0::',1)[1].strip();root=Path('/sys/fs/cgroup')/cg.lstrip('/')
   row={'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'pid':pid,'cgroup':cg}
   for name in ['memory.current','memory.peak','memory.swap.current','memory.swap.peak','memory.events','memory.events.local','memory.max','memory.high','memory.swap.max']:
    try:
     value=(root/name).read_text().strip();row[name]={k:int(v) for k,v in (line.split() for line in value.splitlines())} if 'events' in name else (int(value) if value.isdigit() else value)
    except FileNotFoundError:pass
   out.write(json.dumps(row)+'\n');out.flush()
  except (OSError,ValueError,KeyError,json.JSONDecodeError):pass
  for _ in range(10):
   if stopped:break
   time.sleep(.1)
