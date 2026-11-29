"""Stop only our entire scoped job if a user/foreign heavy app appears. Never touch that other app."""
from pathlib import Path
import sys,time,json,subprocess,datetime
scope=sys.argv[1]
root=Path(__file__).resolve().parent.parent
while True:
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            exe=str((proc/'exe').resolve(strict=True))
            if not exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):continue
            if scope in (proc/'cgroup').read_text():continue
        except (OSError,RuntimeError):continue
        report={'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':scope,'foreignPid':int(proc.name),'executable':exe,'action':'TERM only the owned integration scope; never the foreign app'}
        with (root/'review/user-priority-stops.jsonl').open('a') as f:f.write(json.dumps(report)+'\n')
        subprocess.run(['systemctl','--user','kill','--signal=SIGTERM',scope],check=False)
        raise SystemExit(95)
    time.sleep(3)
