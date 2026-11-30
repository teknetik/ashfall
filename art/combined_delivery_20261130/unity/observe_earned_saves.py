"""Read-only retention of game-produced private saves and adjacent native telemetry.

Nothing is written back to the player. Copies are diagnostic candidates, not
automatically accepted continuation fixtures; a completed verb must be reviewed.
"""
import datetime
import hashlib
import json
from pathlib import Path
import signal
import sys
import time

out=Path(sys.argv[1]).resolve();deadline=float(sys.argv[2])
assert '/unity/evidence/combined_delivery/20261130/' in str(out)
history=out/'earned-save-history';history.mkdir(parents=True,exist_ok=True)
seen={};running=True
def stop(*_):
    global running
    running=False
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
while running and time.time()<deadline:
    for path in out.rglob('ward-save.json'):
        if history in path.parents:continue
        try:
            payload=path.read_bytes();record=json.loads(payload)
            if record.get('version')!=4:continue
            digest=hashlib.sha256(payload).hexdigest()
            if seen.get(str(path))==digest:continue
            seen[str(path)]=digest
            stamp=str(time.time_ns());folder=history/(stamp+'-'+digest[:12]);folder.mkdir()
            (folder/'ward-save.json').write_bytes(payload)
            copied={}
            for name in ('vehicle-state.json','snapshot.json'):
                matches=[p for p in out.rglob(name) if history not in p.parents]
                if matches:
                    latest=max(matches,key=lambda p:p.stat().st_mtime)
                    data=latest.read_bytes();json.loads(data)
                    (folder/name).write_bytes(data)
                    copied[name]=dict(source=str(latest),mtime=latest.stat().st_mtime,sha256=hashlib.sha256(data).hexdigest())
            receipt=dict(observedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=str(path),saveSha256=digest,sourceMtime=path.stat().st_mtime,adjacentTelemetry=copied,scope='Unmodified game-produced private save; no completed-verb qualification inferred')
            (folder/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
        except (OSError,ValueError):continue
    time.sleep(1)
(history/'observer-closed.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sources=len(seen),readOnlyGame=True))+'\n')
