#!/usr/bin/env bash
# Burn zones native job on the private display. native.sh BUILD TAG script.py [ENV=VALUE ...] [-- script args]
set -u
R=$(cd "$(dirname "$0")/../../.." && pwd); cd "$R"
W=$HOME/.local/state/ward-programme; . "$W/lib.sh"; . "$W/showcase-phase2-20261120/lib2.sh"
BUILD=${1:?build}; TAG=${2:?tag}; SCRIPT=${3:?script}; shift 3
EXE=$R/unity/AthenHill/Builds/$BUILD/AthenHill.x86_64
[ -x "$EXE" ] || { echo "no build $EXE"; exit 2; }
envs=(); while [ $# -gt 0 ] && [ "$1" != -- ]; do envs+=("$1"); shift; done; [ "${1:-}" = -- ] && shift
EV=$R/unity/evidence/burn_zones/20261122/native; mkdir -p "$EV"
wait_for_user_player "burnzones native $TAG"
[ -S /tmp/.X11-unix/X5 ] || bash unity/tools/qa_display.sh up >/dev/null || exit 91
exec 7>"$W/blender-1.lock"; flock -w 5400 7 || exit 92
exec 8>"$W/unity.lock"; flock -w 5400 8 || exit 92
wait_for_user_player "burnzones native $TAG (after the queue)"
# the checks start their player in its own scope: if this job is killed, stop the ones that both started after it began
# and run a build of this checkout (other sessions' players are never touched)
ours() {
  local u
  for u in $(systemctl --user list-units --type=scope --state=active --no-legend --plain 'ashfall-*' 2>/dev/null | awk '{print $1}'); do
    case "$(systemctl --user show "$u" -p Description --value 2>/dev/null)" in *" $R/unity/AthenHill/Builds/"*) echo "$u";; esac
  done
}
before=$(ours)
cleanup() {
  local u
  for u in $(ours); do
    case " $(echo $before) " in *" $u "*) ;; *) systemctl --user stop "$u" >/dev/null 2>&1;; esac
  done
}
trap cleanup EXIT
run_capped native 12G 1G timeout 2700 env -u WAYLAND_DISPLAY DISPLAY=:5 ATHEN_QA_MUTE=1 ATHEN_EXE="$EXE" "${envs[@]}" \
  uv run --offline --with python-xlib --with pillow python "$SCRIPT" "$@" 7>&- 8>&- > "$EV/$TAG.out" 2>&1
rc=$?
grep -aE '^(PASS|FAIL)|PASS -|FAIL -|passed|Traceback|Error:' "$EV/$TAG.out" | tail -80
echo "rc=$rc out=$EV/$TAG.out"; exit $rc
