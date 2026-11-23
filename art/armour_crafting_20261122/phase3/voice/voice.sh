#!/usr/bin/env bash
# Phase 3 voice: apply (offline, idempotent), Edit Mode, build sh-armour25, native vest job (Torr's bench lines heard),
# Rough crack and repair, Steady Hands whole job (Brann's lines unchanged), range primer. Stops at the first failure.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120; P=$R/art/armour_crafting_20261122/PROGRESS.md
GUARD=$R/art/npc_rebuild_20261122/unity/guard.sh
EV=$R/unity/evidence/armour_crafting/20261123/voice; mkdir -p "$EV"
NAME=sh-armour25; EXE=$R/unity/AthenHill/Builds/batch-$NAME/AthenHill.x86_64
. "$S/lib2.sh"
set +e
note(){ echo "$(date +%H:%M:%S) $*"; echo "- $(date +%H:%M) phase 3 voice: $*" >> "$P"; }
quiet(){ local ok=0 end=$(( $(date +%s) + 28800 )); while [ "$(date +%s)" -lt "$end" ]; do if user_player_running; then ok=0; else ok=$((ok+1)); fi; [ $ok -ge 12 ] && return 0; sleep 10; done; return 1; }

python3 -B "$H/apply.py" && python3 -B "$H/apply.py" --check || { note "apply FAILED"; exit 10; }
python3 unity/tools/compile_check.py > "$EV/compile.out" 2>&1 || { tail "$EV/compile.out"; note "compile check FAILED"; exit 11; }

"$GUARD" bash "$S/seq.sh" tests armour-p3voice
SUM=$EV/editmode.summary; cp unity/evidence/steady_hands/20261120/editmode-armour-p3voice.summary "$SUM" && cat "$SUM"
grep -q '^editmode .* total [1-9]' "$SUM" || { note "Edit Mode gave no result"; exit 20; }
new=$(grep '^  FAILED' "$SUM" | grep -v 'AssemblyBenchTests.APartHeldInPlace' || true)
[ -z "$new" ] || { note "Edit Mode has new failures"; echo "$new"; exit 21; }
note "$(head -1 "$SUM") (only the known bench failure allowed; ArmourVoiceTests in)"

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
check(){ local n=$1 script=$2; shift 2; mkdir -p "$EV/$n"
  bash "$S/native_check.sh" "armour-voice-$n" "$script" ATHEN_EXE="$EXE" "$@" || failed="$failed $n"; }
check vest     unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/vest" VEST_SCENARIO=job
check rough    unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/rough" VEST_SCENARIO=rough
check steady   unity/tools/check_steady_hands_bench.py ATHEN_OUT="$EV/steady" BENCH_REAL=1 BENCH_FULL=1
check tutorial unity/tools/check_checkpoint.py ATHEN_CHECKPOINT_EVIDENCE="$EV/tutorial" ATHEN_CHECKPOINT_RECORD=0
[ -z "$failed" ] || { note "native FAILED:$failed"; exit 60; }
note "native: vest job with Torr's lines, Rough crack and repair, Steady Hands whole job, range primer pass"
