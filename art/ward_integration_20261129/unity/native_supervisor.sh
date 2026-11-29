#!/usr/bin/env bash
set -euo pipefail
R=/home/teknetik/code/ao2
TASK=$R/art/ward_integration_20261129
W=/home/teknetik/.local/state/ward-programme
key=$1;script=$2;shift 2
OUT=$R/unity/evidence/integration/20261129/$key
mkdir -p "$OUT"
exec 7>"$W/blender-1.lock";flock -w 1 7 || exit 92
exec 8>"$W/unity.lock";flock -w 1 8 || exit 92
remaining=$(python3 - <<'PY'
from pathlib import Path
import json,time,subprocess
p=Path.home()/'.local/state/ward-programme/integration-20261129/grant.json';g=json.loads(p.read_text());assert g.get('nativeAllowed',False) and g['status']=='READY' and g['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
left=min(1200,int(g['endEpoch']-time.time())-12);assert left>60
for p in Path('/proc').glob('[0-9]*'):
 try:e=str((p/'exe').resolve(strict=True))
 except (OSError,RuntimeError):continue
 if e.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):raise SystemExit('Foreign app/user player present '+str(p))
assert int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])>=14*1024*1024
gpu=subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True).strip().splitlines();assert len(gpu)==1 and int(gpu[0])>=8700,('Require8700MiB free VRAM for this private native run',gpu)
print(left)
PY
)
systemctl --user is-active --quiet ward-watchdog.service || exit 93
# This helper owns only :6/WARDHAULER. Never reset :5 or any existing display.
bash "$R/art/karaveen_road_hauler_20261129/unity/qa_display.sh" up 7>&- 8>&- >"$OUT/display.log" 2>&1
DISPLAY=:6 /home/teknetik/.local/share/mise/installs/uv/latest/.mise-bins/uv run --offline --with python-xlib python -c 'from Xlib.display import Display; d=Display(); d.sync(); d.close()'
EXE=${ATHEN_EXE:-$R/unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64}
[ -x "$EXE" ] || exit 94
printf '%s NATIVE_START unit=%s supervisor=%s out=%s timeout=%s\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$$" "$OUT" "$remaining" >>"$TASK/review/session.log"
python3 "$TASK/source/watch_owned_job.py" "$RH_UNIT" 7>&- 8>&- & watcher=$!
python3 "$TASK/unity/watch_native_gpu.py" "$RH_UNIT" "$OUT" 7>&- 8>&- & gpuwatch=$!
set +e
timeout --signal=TERM --kill-after=5 "$remaining" env -u WAYLAND_DISPLAY PATH="$TASK/unity/native-bin:$PATH" DISPLAY=:6 ATHEN_QA_MUTE=1 ATHEN_EXE="$EXE" ATHEN_OUT="$OUT" ATHEN_CHECKPOINT_EVIDENCE="$OUT" ATHEN_CHECKPOINT_RECORD=0 ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=1024 ATHEN_QA_STARTUP_MIP_LIMIT=2 KGR_QA_TEXTURE_LIMIT=2 WARD_QA_RENDER_PERCENT=67 ATHEN_TEST_SCRIPT="$script" "$@" /home/teknetik/.local/share/mise/installs/uv/latest/.mise-bins/uv run --offline --with python-xlib --with pillow python "$TASK/unity/qa_driver.py" 7>&- 8>&- >"$OUT/console.log" 2>&1
rc=$?
python3 /home/teknetik/.local/state/ward-programme/vehicle-delivery-20261128/cleanup_qa.py "$EXE" "$OUT" 7>&- 8>&-
kill "$watcher" "$gpuwatch" >/dev/null 2>&1;wait "$watcher" "$gpuwatch" >/dev/null 2>&1
set -e
printf '%s NATIVE_CLOSED unit=%s rc=%s\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$rc" >>"$TASK/review/session.log"
printf '{"unit":"%s","exitCode":%s}\n' "$RH_UNIT" "$rc" >"$OUT/exit.json"
exit "$rc"
