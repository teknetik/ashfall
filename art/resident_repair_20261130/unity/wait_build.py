"""One bounded, no-lock headroom wait, followed by at most one normal build launcher call."""
import datetime
import json
from pathlib import Path
import subprocess
import time

ROOT=Path('/home/teknetik/code/ao2')
STATE=Path.home()/'.local/state/ward-programme/resident-repair-20261130'
booking=json.loads((STATE/'grant.json').read_text())
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
deadline=min(time.time()+600,booking['endEpoch']-600)
receipt=STATE/('build-wait-'+datetime.datetime.now(datetime.timezone.utc).strftime('%H%M%S')+'.jsonl')
count=0
with receipt.open('x',buffering=1) as log:
    def write(event,**values):log.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),event=event,**values))+'\n')
    write('waiting',cutoffEpoch=deadline)
    while time.time()<deadline:
        current=json.loads((STATE/'grant.json').read_text())
        assert current==booking and current['status']=='READY' and current['bootId']==boot
        subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
        for p in Path('/proc').glob('[0-9]*'):
            try:exe=(p/'exe').resolve(strict=True)
            except (OSError,RuntimeError):continue
            assert exe.name not in ('Unity','AthenHill.x86_64','blender'),('User/foreign app has priority',p.name,str(exe))
        available=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))
        count=count+1 if available>=20971520 else 0
        write('sample',availableKiB=available,consecutive=count)
        if count==3:
            subprocess.run(['git','diff','--quiet','--','unity/AthenHill/Assets'],cwd=ROOT,check=True)
            write('one-launcher-call')
            result=subprocess.run(['python3',str(ROOT/'art/resident_repair_20261130/unity/job.py'),'build'],cwd=ROOT)
            write('launcher-return',code=result.returncode)
            raise SystemExit(result.returncode)
        time.sleep(2)
    write('expired-without-launch')
