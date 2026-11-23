#!/usr/bin/env bash
# Resume of sh_real.sh from the build (the steps before it passed at 06:23): build sh-armour27 with 5 attempts, then the natives.
#   install + apply.py (idempotent, as art.sh), sh_real.py (layout real variants on the mats, VestBenchPass sources and
#   dressing for fixtures/tools, ArmourBenchSteadyHandsTests), compile check, VestBenchPass surfaces+prefabs+selftest with
#   Brann's shared assets guarded (scene, prefabs, recipe, re-bound clips), Torr's benches re-placed only if they no longer
#   verify, Edit Mode, build sh-armour27, natives vest / rough / steady / armoury. Stops at the first failure.
set -u
H=$(cd "$(dirname "$0")" && pwd); ART=$(dirname "$H"); P3=$(dirname "$ART"); R=$(cd "$H/../../../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120; P=$R/art/armour_crafting_20261122/PROGRESS.md
GUARD=$R/art/npc_rebuild_20261122/unity/guard.sh
EV=$R/unity/evidence/armour_crafting/20261123/shreal; mkdir -p "$EV"
A=unity/AthenHill/Assets/AthenHill
NAME=sh-armour27; EXE=$R/unity/AthenHill/Builds/batch-$NAME/AthenHill.x86_64
. "$S/lib2.sh"
set +e
note(){ echo "$(date +%H:%M:%S) $*"; echo "- $(date +%H:%M) phase 3 SH fixtures: $*" >> "$P"; }
busy(){
  pgrep -f '^bash [^ ]*art/[^ ]+/(install|phase[0-9a-z]*|step[0-9]+|voice|art|sh_real)\.sh' | grep -vx "$$" >/dev/null && return 0
  flock -n "$W/unity.lock" true || return 0
  local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) return 0;; esac; done
  return 1
}
quiet(){ local ok=0 end=$(( $(date +%s) + 28800 )); while [ "$(date +%s)" -lt "$end" ]; do if user_player_running; then ok=0; else ok=$((ok+1)); fi; [ $ok -ge 12 ] && return 0; sleep 10; done; return 1; }
ok=0; end=$(( $(date +%s) + 10800 ))
while [ "$(date +%s)" -lt "$end" ]; do if busy; then ok=0; else ok=$((ok+1)); fi; [ $ok -ge 3 ] && break; sleep 10; done
built=0
for attempt in 1 2 3 4 5; do
  quiet || { note "the game stayed open 8 hours, not built"; exit 91; }
  bash "$S/build_gated_tight.sh" $NAME 13 17; rc=$?
  [ $rc = 0 ] && { built=1; break; }
  [ $rc = 137 ] || { note "build FAILED rc=$rc"; exit 50; }
  note "build killed (rc 137, attempt $attempt), waiting again"
done
[ $built = 1 ] || { note "build killed five times"; exit 51; }
note "built Builds/batch-$NAME"

failed=""
check(){ local n=$1 script=$2; shift 2; mkdir -p "$EV/$n"
  bash "$S/native_check.sh" "armour-sh-$n" "$script" ATHEN_EXE="$EXE" "$@" || failed="$failed $n"; }
check vest     unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/vest" VEST_SCENARIO=job
check rough    unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/rough" VEST_SCENARIO=rough
check steady   unity/tools/check_steady_hands_bench.py ATHEN_OUT="$EV/steady" BENCH_REAL=1 BENCH_FULL=1
check armoury  unity/tools/check_armoury_native.py ATHEN_OUT="$EV/armoury"
[ -z "$failed" ] || { note "native FAILED:$failed"; exit 60; }
note "native on $NAME: vest job by mouse, Rough crack and repair, Steady Hands whole job, armoury pass (real fixtures and tools on Torr's benches)"
