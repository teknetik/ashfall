"""Record build pressure; stop only this owned build before sustained host thrashing."""
from pathlib import Path
import datetime
import json
import os
import subprocess
import sys
import time

scope, folder = sys.argv[1], Path(sys.argv[2])
assert scope.startswith('ward-build-journey-build-') and scope.endswith('.scope')
cgroup = Path('/proc/self/cgroup').read_text().strip().split('::', 1)[1]
assert scope in cgroup
group = Path('/sys/fs/cgroup') / cgroup.lstrip('/')
low = stalled = 0
initial_high = None
quiet_limit=300 if os.environ.get('ATHEN_JOURNEY_LOW_RESIDENT')=='1' else 120
with (folder/'build-resources.jsonl').open('w') as output:
    while True:
        available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')))
        events = dict(line.split() for line in (group/'memory.events').read_text().splitlines())
        pressure = dict(part.split('=') for line in (group/'memory.pressure').read_text().splitlines() if line.startswith('full ') for part in line.split()[1:])
        high = int(events['high'])
        if initial_high is None: initial_high = high
        log = folder/'Editor.log'
        quiet = time.time()-log.stat().st_mtime if log.exists() else 0
        low = low+1 if available < 2*1024*1024 else 0
        stalled = stalled+1 if quiet>quiet_limit and float(pressure['avg10'])>15 and high-initial_high>10000 else 0
        row = dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), availableKiB=available,
                   memoryCurrent=(group/'memory.current').read_text().strip(),
                   swapCurrent=(group/'memory.swap.current').read_text().strip(), events=events,
                   fullPressure=pressure, quietSeconds=quiet)
        output.write(json.dumps(row)+'\n');output.flush()
        if low>=3 or stalled>=10:
            row.update(reason='less than 2 GiB host availability for three samples' if low>=3 else 'sustained reclaim pressure without build-log progress',
                       action='TERM the entire owned build scope', scope=scope)
            (folder/'memory-pressure-stop.json').write_text(json.dumps(row, indent=2)+'\n')
            subprocess.run(['systemctl','--user','kill','--signal=SIGTERM',scope], check=False)
            raise SystemExit(96)
        time.sleep(2)
