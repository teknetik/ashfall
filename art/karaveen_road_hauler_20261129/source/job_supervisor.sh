#!/usr/bin/env bash
# A detached, capped systemd service owns the locks and its entire child process group.
set -euo pipefail
TASK=/home/teknetik/code/ao2/art/karaveen_road_hauler_20261129
W=/home/teknetik/.local/state/ward-programme
MODE=$1
exec 7>"$W/blender-1.lock"; flock -w 1 7 || exit 92
exec 8>"$W/unity.lock"; flock -w 1 8 || exit 92
remaining=$(python3 - "$W/road-hauler-20261129/grant.json" <<'PY'
import json,sys,time
from pathlib import Path
g=json.load(open(sys.argv[1]))
assert g['status']=='READY' and g['ownerThread']=='01a226de-33fd-7c02-acf9-882cff213173'
assert g['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
left=min(1200,int(g['endEpoch']-time.time())-12)
assert 30<left<=1200
for p in Path('/proc').glob('[0-9]*'):
 try:exe=str((p/'exe').resolve(strict=True))
 except (OSError,RuntimeError):continue
 if exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):raise SystemExit('Heavy app/user player already running: '+str(p))
mem={k:int(v.split()[0]) for k,v in (l.split(':',1) for l in Path('/proc/meminfo').read_text().splitlines())}
assert mem['MemAvailable']>=6*1024*1024
print(left)
PY
)
systemctl --user is-active --quiet ward-watchdog.service || exit 93
export DISPLAY=:5 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
case "$MODE" in
 build) command=(bash "$TASK/source/build_pipeline.sh");;
 review) command=(/usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/review_batch.py");;
 render) command=(/usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/render_only.py");;
 compile) command=(python3 "$TASK/unity/compile_staged.py");;
 refine) command=(/usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/refine_r2.py");;
 pack) command=(/usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/pack_source.py");;
 checkpack) command=(/usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/check_packed_source.py");;
 axes) command=(/usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/correct_axes.py");;
 quick) command=(/usr/bin/blender --background "$TASK/road-hauler-r2.blend" --threads 4 --python "$TASK/source/quick_review.py");;
 *) exit 94;;
esac
printf '%s SERVICE_START unit=%s supervisor_pid=%s mode=%s timeout=%ss\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$$" "$MODE" "$remaining" >> "$TASK/review/session.log"
set +e
python3 "$TASK/source/watch_owned_job.py" "$RH_UNIT" 7>&- 8>&- &
watcher=$!
timeout --signal=TERM --kill-after=5 "$remaining" "${command[@]}" 7>&- 8>&- > "$TASK/review/service-$MODE.log" 2>&1
rc=$?
kill "$watcher" >/dev/null 2>&1
wait "$watcher" >/dev/null 2>&1
set -e
printf '%s SERVICE_CHILD_CLOSED unit=%s mode=%s rc=%s; supervisor releases both locks on exit\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$MODE" "$rc" >> "$TASK/review/session.log"
python3 - "$TASK" "$MODE" "$rc" "$$" <<'PY'
import sys,os,json,datetime
from pathlib import Path
root,mode,rc,supervisor=sys.argv[1:]
Path(root,'review','service-'+mode+'-exit.json').write_text(json.dumps({'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'unit':os.environ['RH_UNIT'],'supervisorPid':int(supervisor),'mode':mode,'childExitCode':int(rc),'note':'Independently verify unit/app absence and free locks after supervisor exits.'},indent=2))
PY
exit "$rc"
