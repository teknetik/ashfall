#!/usr/bin/env bash
# Load a build to the menu by itself and sample what its scope holds. loadprobe.sh BUILD_PATH TAG [seconds]
set -u
R=$(cd "$(dirname "$0")/../../.." && pwd); cd "$R"
W=$HOME/.local/state/ward-programme; . "$W/lib.sh"; . "$W/showcase-phase2-20261120/lib2.sh"
EXE=${1:?player}; TAG=${2:?tag}; SECS=${3:-80}
O=$R/unity/evidence/burn_zones/20261122/loadprobe-$TAG-$(date +%H%M%S); mkdir -p "$O/save"
wait_for_user_player "loadprobe"
exec 7>"$W/blender-1.lock"; flock -w 1800 7 || exit 92
exec 8>"$W/unity.lock"; flock -w 1800 8 || exit 92
ATHEN_QA_MUTE=1 uv run --offline --with python-xlib --with pillow python - "$O" <<'P'
import sys, json, base64
from pathlib import Path
R = Path('.').resolve()
sys.path[:0] = [str(R / 'unity/tools'), str(R / 'unity/evidence/gameplay-v2/20260930-reqa2')]
import check_inventory_redesign as c
v = json.loads((R / 'unity/evidence/courtyard/20260908/after-native/settings.json').read_text())['video']; v['antiAliasing'] = 32
e = base64.b64encode(json.dumps(v).encode()).decode()
for a, b in (('unknown', 'unknown'), ('Free Column', 'Athen Hill')):
    f = Path(sys.argv[1]) / 'config/unity3d' / a / b; f.mkdir(parents=True)
    assert c.QA_MUTE_PREF, 'mute preference missing'
    (f / 'prefs').write_text('<?xml version="1.0" encoding="utf-8"?><unity_prefs version_major="1" version_minor="1"><pref name="AthenHill.Settings.v1.QA.Video" type="string">' + e + '</pref>' + c.QA_MUTE_PREF + '</unity_prefs>')
P
[ $? = 0 ] || { echo "no muted prefs; not launching"; exit 1; }
U=ward-native-probe-$$
env -u WAYLAND_DISPLAY DISPLAY=:5 XDG_CONFIG_HOME="$O/config" systemd-run --user --scope -q --expand-environment=no --unit="$U" \
  -p OOMPolicy=kill -p MemoryMax=9G -p MemorySwapMax=0 timeout "$SECS" \
  "$EXE" -force-glcore -screen-width 1920 -screen-height 1080 -screen-fullscreen 0 -logFile "$O/Player.log" \
  --athen-qa "$O" --athen-qa-background --athen-save-dir "$O/save" 7>&- 8>&- > "$O/scope.log" 2>&1 &
J=$!; CG=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/$U.scope
trap 'systemctl --user kill --signal=SIGKILL "$U.scope" >/dev/null 2>&1' EXIT
t=0
while kill -0 $J 2>/dev/null && [ $t -lt $((SECS + 10)) ]; do
  [ -d "$CG" ] && awk -v t=$t -v l="$(wc -l < "$O/Player.log" 2>/dev/null || echo 0)" \
    '$1=="anon"{a=$2}$1=="file"{f=$2}$1=="shmem"{s=$2}$1=="kernel"{k=$2}$1=="file_mapped"{m=$2} END{printf "t=%3d anon=%6d file=%6d mapped=%6d shmem=%6d kernel=%6d log=%d\n",t,a/1048576,f/1048576,m/1048576,s/1048576,k/1048576,l}' "$CG/memory.stat" 2>/dev/null | tee -a "$O/samples.txt"
  sleep 3; t=$((t + 3))
done
echo "vram at end $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
echo "evidence $O"
