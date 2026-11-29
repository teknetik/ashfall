#!/usr/bin/env bash
set -eu
TASK=/home/teknetik/code/ao2/art/karaveen_road_hauler_20261129
W=/home/teknetik/.local/state/ward-programme
S=$W/road-hauler-20261129
mkdir -p "$S"
# A grant file is written only after an explicit fresh peer READY; no stale implicit lease.
remaining=$(python3 - "$S/grant.json" <<'PY'
import sys,json,time
from pathlib import Path
g=json.load(open(sys.argv[1]))
assert g['status']=='READY' and g['ownerThread']=='01a226de-33fd-7c02-acf9-882cff213173'
assert g['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'Grant belongs to another boot'
seconds=int(g['endEpoch']-time.time())-12
assert 30<seconds<=1200
print(seconds)
PY
)
exec 7>"$W/blender-1.lock"
flock -w 1 7 || exit 92
exec 8>"$W/unity.lock"
flock -w 1 8 || exit 92
python3 - <<'PY'
from pathlib import Path
for p in Path('/proc').glob('[0-9]*'):
 try: exe=str((p/'exe').resolve(strict=True))
 except (OSError,RuntimeError):continue
 if exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):
  raise SystemExit('A heavy app or Carl player is already running; defer: '+str(p))
mem={k:int(v.split()[0]) for k,v in (l.split(':',1) for l in Path('/proc/meminfo').read_text().splitlines())}
assert mem['MemAvailable']>=6*1024*1024,'Less than6GiB available'
PY
systemctl --user is-active --quiet ward-watchdog.service || { echo 'Existing watchdog is not active; defer';exit 93; }
export DISPLAY=:5
export RH_UNIT="ward-hauler-cpu-$(date -u +%Y%m%dT%H%M%S)"
printf '%s START unit=%s wrapper_pid=%s timeout=%ss cap=6G+1G CPU4\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$$" "$remaining" >> "$TASK/review/session.log"
set +e
systemd-run --user --scope -q --expand-environment=no --unit="$RH_UNIT" -p OOMPolicy=kill -p CPUQuota=400% -p MemoryMax=6G -p MemorySwapMax=1G timeout --signal=TERM --kill-after=10 "$remaining" /usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/review_batch.py" 7>&- 8>&- > "$TASK/review/background-render.log" 2>&1
rc=$?
set -e
systemctl --user kill --signal=SIGKILL "$RH_UNIT.scope" >/dev/null 2>&1 || true
printf '%s CLOSED unit=%s rc=%s; wrapper releases both locks on exit\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$rc" >> "$TASK/review/session.log"
exit "$rc"
