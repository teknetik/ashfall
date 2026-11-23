#!/usr/bin/env bash
# Phase 3 step 3 end to end:  step3.sh     runtime patch, Edit Mode, Steady Hands self-test, install Torr's bench, build,
# native vest job + rough/repair + Steady Hands whole job + regression. Stops before the build on any failure.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120; P=$R/art/armour_crafting_20261122/PROGRESS.md
GUARD=$R/art/npc_rebuild_20261122/unity/guard.sh
EV=$R/unity/evidence/armour_crafting/20261123/step3; mkdir -p "$EV"
A=unity/AthenHill/Assets/AthenHill
NAME=sh-armour24; EXE=$R/unity/AthenHill/Builds/batch-$NAME/AthenHill.x86_64
. "$S/lib2.sh"
set +e
note(){ echo "$(date +%H:%M:%S) $*"; echo "- $(date +%H:%M) phase 3 step 3: $*" >> "$P"; }
busy(){
  pgrep -f '^bash [^ ]*art/[^ ]+/(install|phase[0-9a-z]*|step[0-9]+)\.sh' | grep -vx "$$" >/dev/null && return 0
  flock -n "$W/unity.lock" true || return 0
  local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) return 0;; esac; done
  return 1
}
quiet(){ local ok=0 end=$(( $(date +%s) + 28800 )); while [ "$(date +%s)" -lt "$end" ]; do if user_player_running; then ok=0; else ok=$((ok+1)); fi; [ $ok -ge 12 ] && return 0; sleep 10; done; return 1; }
ok=0; end=$(( $(date +%s) + 10800 ))
while [ "$(date +%s)" -lt "$end" ]; do if busy; then ok=0; else ok=$((ok+1)); fi; [ $ok -ge 3 ] && break; sleep 10; done
[ $ok -ge 3 ] || { note "Unity never came free, nothing applied"; exit 90; }

( flock -n 8 || exit 92
  python3 -B "$H/runtime.py" && python3 -B "$H/runtime.py" --check \
  && cp "$H/check_vest_bench_native.py" unity/tools/check_vest_bench_native.py \
  && python3 -B unity/tools/compile_check.py ) 8>>"$W/unity.lock" || { note "runtime patch or compile FAILED"; exit 10; }
note "runtime patch (more than one bench) applied; compiles"

"$GUARD" bash "$S/seq.sh" tests armour-p3s3
SUM=$EV/editmode.summary; cp unity/evidence/steady_hands/20261120/editmode-armour-p3s3.summary "$SUM" && cat "$SUM"
grep -q '^editmode .* total [1-9]' "$SUM" || { note "Edit Mode gave no result"; exit 20; }
new=$(grep '^  FAILED' "$SUM" | grep -v 'AssemblyBenchTests.APartHeldInPlace' || true)
[ -z "$new" ] || { note "Edit Mode has new failures"; echo "$new"; exit 21; }
note "$(head -1 "$SUM") (only the known bench failure allowed)"

keep=$EV/before-selftest; mkdir -p "$keep"
F=("$A/Scenes/AthenHill.unity" "$A/Data/Assembly/SteadyHandsBench.prefab" "$A/Data/Assembly/SteadyHandsBenchStandIns.prefab")
for f in "${F[@]}"; do cp --reflink=auto "$f" "$keep/$(basename "$f")"; done
"$GUARD" "$W/unity.sh" "$EV/steady-selftest.log" AthenHill.Editor.AssemblyBenchInstall20261120.RunBatch -nographics --steps sight,selftest
for f in "${F[@]}"; do cmp -s "$f" "$keep/$(basename "$f")" || cp "$keep/$(basename "$f")" "$f"; done
grep -q '^AssemblyBenchInstall20261120 selftest: {"ok":true,"scenarios":17}' "$EV/steady-selftest.log" || { note "Steady Hands self-test FAILED"; exit 30; }
python3 -I - "$R/unity/evidence/steady_hands/20261120/bench/sight-real-fixtures-grip-materials-pistol-servo-tools.json" <<'PY' || { note "Steady Hands sight changed"; exit 31; }
import json,sys
d=json.load(open(sys.argv[1]));got=sorted(f["action"] for f in d["failures"]);print(got);sys.exit(0 if got==["s1.pin:punch","s6.pin.r:flush"] else 1)
PY
note "Steady Hands self-test ok (17), sight the known two"

bash "$H/install.sh" install > "$EV/install.out" 2>&1; rc=$?
tail -25 "$EV/install.out"
[ $rc = 0 ] || { note "bench install/verify FAILED rc=$rc (step3/install.out; scene backup in step3/rollback)"; exit 40; }
note "Torr's armour bench and the proof post installed; verify ok"

built=0
for attempt in 1 2 3; do
  quiet || { note "the game stayed open 8 hours, not built"; exit 91; }
  bash "$S/build_gated_tight.sh" $NAME 13 17; rc=$?
  [ $rc = 0 ] && { built=1; break; }
  [ $rc = 137 ] || { note "build FAILED rc=$rc"; exit 50; }
  note "build killed (rc 137, attempt $attempt), waiting again"
done
[ $built = 1 ] || { note "build killed three times"; exit 51; }
note "built Builds/batch-$NAME"

failed=""
check(){ local n=$1 script=$2; shift 2; [ "$n" = cityloop ] || mkdir -p "$EV/$n"
  bash "$S/native_check.sh" "armour-s3-$n" "$script" ATHEN_EXE="$EXE" "$@" || failed="$failed $n"; }
check vest     unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/vest" VEST_SCENARIO=job
check rough    unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/rough" VEST_SCENARIO=rough
check steady   unity/tools/check_steady_hands_bench.py ATHEN_OUT="$EV/steady" BENCH_REAL=1 BENCH_FULL=1
check economy  unity/tools/check_armour_economy_native.py ATHEN_OUT="$EV/economy"
check armoury  unity/tools/check_armoury_native.py ATHEN_OUT="$EV/armoury"
check cityloop unity/evidence/hill/20260930/run_cityloop.py ATHEN_OUT="$EV/cityloop"
check tutorial unity/tools/check_checkpoint.py ATHEN_CHECKPOINT_EVIDENCE="$EV/tutorial" ATHEN_CHECKPOINT_RECORD=0
[ -z "$failed" ] || { note "native FAILED:$failed"; exit 60; }
note "native: vest job by mouse, Rough crack and repair, Steady Hands whole job, economy, armoury, city loop, range primer pass"
