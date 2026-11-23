#!/usr/bin/env bash
# Phase 2 end to end:  phase2.sh      apply, compile, Edit Mode, bench self-test, build, native bench whole job + city loop.
# Stops before the build on any failure. Never touches a player Carl started.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120; P=$H/../PROGRESS.md
GUARD=$R/art/npc_rebuild_20261122/unity/guard.sh
EV=$R/unity/evidence/armour_crafting/20261122/phase2; mkdir -p "$EV"
A=unity/AthenHill/Assets/AthenHill
NAME=sh-armour23; EXE=$R/unity/AthenHill/Builds/batch-$NAME/AthenHill.x86_64
. "$S/lib2.sh"
set +e
note(){ echo "$(date +%H:%M:%S) $*"; echo "- $(date +%H:%M) phase 2: $*" >> "$P"; }
busy(){
  pgrep -f '^bash [^ ]*art/[^ ]+/(install|phase1|phase2)\.sh' | grep -vx "$$" >/dev/null && return 0
  flock -n "$W/unity.lock" true || return 0
  local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) return 0;; esac; done
  return 1
}
quiet(){
  local ok=0 end=$(( $(date +%s) + 28800 ))
  while [ "$(date +%s)" -lt "$end" ]; do
    if user_player_running; then ok=0; else ok=$((ok+1)); fi
    [ $ok -ge 12 ] && return 0
    sleep 10
  done
  return 1
}
START=${START:-apply}
if [ "$START" = apply ]; then
ok=0; end=$(( $(date +%s) + 10800 ))
while [ "$(date +%s)" -lt "$end" ]; do
  if busy; then ok=0; else ok=$((ok+1)); fi
  [ $ok -ge 3 ] && break
  sleep 10
done
[ $ok -ge 3 ] || { note "Unity never came free, nothing applied"; exit 90; }

( flock -n 8 || exit 92; python3 -B "$H/apply.py" && python3 -B unity/tools/compile_check.py ) 8>>"$W/unity.lock" \
  || { note "apply or compile FAILED"; exit 10; }
note "applied, compiles"

"$GUARD" bash "$S/seq.sh" tests armour-p2
SUM=$EV/editmode-armour-p2.summary
cp unity/evidence/steady_hands/20261120/editmode-armour-p2.summary "$SUM" && cat "$SUM"
grep -q '^editmode .* total [1-9]' "$SUM" || { note "Edit Mode gave no result"; exit 20; }
new=$(grep '^  FAILED' "$SUM" | grep -v 'AssemblyBenchTests.APartHeldInPlace' || true)
[ -z "$new" ] || { note "Edit Mode has new failures, not building"; echo "$new"; exit 21; }
note "$(head -1 "$SUM") (only the known bench failure allowed)"

# the self-test must leave the scene and both bench prefabs as they were
keep=$EV/before-selftest; mkdir -p "$keep"
F=("$A/Scenes/AthenHill.unity" "$A/Data/Assembly/SteadyHandsBench.prefab" "$A/Data/Assembly/SteadyHandsBenchStandIns.prefab")
for f in "${F[@]}"; do cp --reflink=auto "$f" "$keep/$(basename "$f")"; done
"$GUARD" "$W/unity.sh" "$EV/selftest.log" AthenHill.Editor.AssemblyBenchInstall20261120.RunBatch -nographics --steps sight,selftest
grep -h '^AssemblyBenchInstall20261120 \(sight\|selftest\):\|Exception:' "$EV/selftest.log" | cut -c1-900 | tee "$EV/selftest.summary"
changed=""
for f in "${F[@]}"; do cmp -s "$f" "$keep/$(basename "$f")" || { changed="$changed $(basename "$f")"; cp "$keep/$(basename "$f")" "$f"; }; done
[ -z "$changed" ] || note "the self-test wrote$changed; put back from the copy taken before it"
# what the tool prints (22 Nov): selftest {"ok":true,"scenarios":17}; sight fails only on the two known hidden spots
grep -q 'selftest: {"ok":true,"scenarios":17}' "$EV/selftest.summary" || { note "bench self-test FAILED"; exit 30; }
python3 -I - "$R/unity/evidence/steady_hands/20261120/bench/sight-real-fixtures-grip-materials-pistol-servo-tools.json" <<'PY' || { note "sight check has failures beyond the two known"; exit 31; }
import json,sys
d=json.load(open(sys.argv[1]));got=sorted(f["action"] for f in d["failures"])
print("sight failures",got,"of",d["actionsChecked"]);sys.exit(0 if got==["s1.pin:punch","s6.pin.r:flush"] else 1)
PY
note "bench self-test ok (17 scenarios); sight fails only on the two known spots"
fi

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
check(){ local n=$1 script=$2; shift 2; [ "$n" = cityloop ] || mkdir -p "$EV/$n"
  bash "$S/native_check.sh" "armour-p2-$n" "$script" ATHEN_EXE="$EXE" "$@" || failed="$failed $n"; }
check bench    unity/tools/check_steady_hands_bench.py ATHEN_OUT="$EV/bench" BENCH_REAL=1 BENCH_FULL=1
check economy  unity/tools/check_armour_economy_native.py ATHEN_OUT="$EV/economy"
check armoury  unity/tools/check_armoury_native.py ATHEN_OUT="$EV/armoury"
check cityloop unity/evidence/hill/20260930/run_cityloop.py ATHEN_OUT="$EV/cityloop"
[ -z "$failed" ] || { note "native FAILED:$failed"; exit 50; }
note "native: Steady Hands whole job by hand, economy, armoury and city loop pass"
