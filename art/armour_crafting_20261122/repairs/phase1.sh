#!/usr/bin/env bash
# Phase 1 end to end:  phase1.sh        stops at the first failure before the native checks, then runs all of those.
# Waits for other sessions' installs, the Unity lock and Carl's game. Never touches a player Carl started.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120; P=$H/../PROGRESS.md
GUARD=$R/art/npc_rebuild_20261122/unity/guard.sh
EV=$R/unity/evidence/armour_crafting/20261122/${ARMOURY_EV:-repairs}; mkdir -p "$EV"
NAME=${ARMOURY_BUILD:-sh-armoury22}; EXE=$R/unity/AthenHill/Builds/batch-$NAME/AthenHill.x86_64
. "$S/lib2.sh"
set +e
note(){ echo "$(date +%H:%M:%S) $*"; echo "- $(date +%H:%M) phase 1: $*" >> "$P"; }
busy(){
  pgrep -f '^bash [^ ]*art/[^ ]+/install\.sh' >/dev/null && return 0
  flock -n "$W/unity.lock" true || return 0
  local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) return 0;; esac; done
  return 1
}
quiet(){        # Carl's game closed for two minutes
  local ok=0 end=$(( $(date +%s) + 28800 ))
  while [ "$(date +%s)" -lt "$end" ]; do
    if user_player_running; then ok=0; else ok=$((ok+1)); fi
    [ $ok -ge 12 ] && return 0
    sleep 10
  done
  return 1
}

[ -x "unity/AthenHill/Builds/batch-${ARMOURY_BASE:-sh-armour22}/AthenHill.x86_64" ] || { note "A/B base build is missing, not starting"; exit 89; }
ok=0; end=$(( $(date +%s) + 10800 ))
while [ "$(date +%s)" -lt "$end" ]; do
  if busy; then ok=0; else ok=$((ok+1)); fi
  [ $ok -ge 3 ] && break
  sleep 10
done
[ $ok -ge 3 ] || { note "Unity never came free, nothing applied"; exit 90; }

( flock -n 8 || exit 92; python3 -B "$H/apply.py" && python3 -B unity/tools/compile_check.py ) 8>>"$W/unity.lock" \
  || { note "apply or compile FAILED"; exit 10; }
note "talk rule, label and QA references applied, compiles"

bash "$H/unity/install.sh" install || { note "install or verify FAILED (see repairs/install-*.log, verify.json)"; exit 20; }
note "installed in the scene, verify ok"

"$GUARD" bash "$S/seq.sh" tests armour-p1
SUM=$EV/editmode-armour-p1.summary
cp unity/evidence/steady_hands/20261120/editmode-armour-p1.summary "$SUM" && cat "$SUM"
grep -q '^editmode .* total [1-9]' "$SUM" || { note "Edit Mode gave no result"; exit 30; }
new=$(grep '^  FAILED' "$SUM" | grep -v 'AssemblyBenchTests.APartHeldInPlace' || true)
[ -z "$new" ] || { note "Edit Mode has new failures, not building"; echo "$new"; exit 31; }
note "$(head -1 "$SUM") (only the known bench failure allowed)"

built=0
for attempt in 1 2 3; do
  quiet || { note "the game stayed open 8 hours, not built"; exit 91; }
  bash "$S/build_gated_tight.sh" $NAME 13 17; rc=$?
  [ $rc = 0 ] && { built=1; break; }
  [ $rc = 137 ] || { note "build FAILED rc=$rc"; exit 40; }
  note "build killed (rc 137, attempt $attempt), waiting again"
done
[ $built = 1 ] || { note "build killed three times, stopping"; exit 41; }
note "built Builds/batch-$NAME"

failed=""
check(){        # check NAME SCRIPT [ENV...]
  local n=$1 script=$2; shift 2
  [ "$n" = cityloop ] || mkdir -p "$EV/$n"
  bash "$S/native_check.sh" "armoury-$n" "$script" ATHEN_EXE="$EXE" "$@" || failed="$failed $n"
}
check armoury  unity/tools/check_armoury_native.py ATHEN_OUT="$EV/armoury"
check cityloop unity/evidence/hill/20260930/run_cityloop.py ATHEN_OUT="$EV/cityloop"
check tutorial unity/tools/check_checkpoint.py ATHEN_CHECKPOINT_EVIDENCE="$EV/tutorial" ATHEN_CHECKPOINT_RECORD=0
check camera   unity/tools/check_showcase_camera.py ATHEN_OUT="$EV/camera"
check npc_life unity/tools/check_showcase_npc_life.py ATHEN_OUT="$EV/npc_life"
check ab       unity/tools/check_showcase_ab.py ATHEN_OUT="$EV/ab" AB_ROUNDS=3 \
               ATHEN_BASE_EXE="$R/unity/AthenHill/Builds/batch-${ARMOURY_BASE:-sh-armour22}/AthenHill.x86_64"
[ -z "$failed" ] || { note "native FAILED:$failed"; exit 50; }
note "native armoury, city loop, range primer, conversation camera, NPC life and A/B ran clean (read the A/B numbers)"
