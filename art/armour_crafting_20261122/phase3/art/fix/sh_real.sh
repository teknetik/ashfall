#!/usr/bin/env bash
# Torr's benches on the real Steady Hands fixtures and tools, end to end:  sh_real.sh   (after art.sh; re-runs its file steps)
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
[ $ok -ge 3 ] || { note "Unity never came free, nothing applied"; exit 90; }

# ---- files: the families, the code patch (offline; inside the Unity lock so no Editor sees half of it)
( flock -n 8 || exit 92
  python3 -B "$ART/validate.py" > "$EV/validate.out" 2>&1 || { cat "$EV/validate.out"; exit 3; }
  bash "$ART/install.sh" > "$EV/install.out" 2>&1 || { cat "$EV/install.out"; exit 4; }
  python3 -B "$H/apply.py" && python3 -B "$H/apply.py" --check \
  && python3 -B "$H/sh_real.py" && python3 -B "$H/sh_real.py" --check && python3 -B "$H/apply.py" --check \
  && python3 -B unity/tools/compile_check.py > "$EV/compile.out" 2>&1 ) 8>>"$W/unity.lock"
rc=$?; [ $rc = 0 ] || { tail -20 "$EV/compile.out" 2>/dev/null; note "validate/install/apply/compile FAILED rc=$rc"; exit 10; }
note "art patch in place; sh_real applied (mat places, Steady Hands sources and surfaces, tests); compiles"

# ---- Torr's bench prefabs on the art; the kit builder re-saves the Steady Hands stand-in meshes: they must not change
keep=$EV/before-vestpass; mkdir -p "$keep"
STEADY=("$A/Scenes/AthenHill.unity" "$A/Data/Assembly/SteadyHandsBench.prefab" "$A/Data/Assembly/SteadyHandsBenchStandIns.prefab" "$A/Data/Assembly/assembly_grip_stabilised_pistol.asset")
MESH=($(ls "$A"/Data/Assembly/Greybox/Meshes/*.asset 2>/dev/null))
# the real fixtures' and tools' clips are re-bound into Data/Assembly/Clips, which Brann's prefab uses too: they must come out the same
CLIPS=($(ls "$A"/Data/Assembly/Clips/fixtures__*.anim "$A"/Data/Assembly/Clips/tools__*.anim 2>/dev/null))
STEADY+=("${CLIPS[@]}")
for f in "${STEADY[@]}" "${MESH[@]}"; do cp --reflink=auto "$f" "$keep/$(basename "$f")"; done
"$GUARD" "$W/unity.sh" "$EV/vestpass.log" AthenHill.Editor.VestBenchPass20261122.RunBatch -nographics --steps surfaces,prefabs,selftest
grep -h '^VestBenchPass20261122\|Exception:' "$EV/vestpass.log" | cut -c1-1500 | tee "$EV/vestpass.summary"
bad=""
for f in "${STEADY[@]}"; do cmp -s "$f" "$keep/$(basename "$f")" || { bad="$bad $(basename "$f")"; cp "$keep/$(basename "$f")" "$f"; }; done
[ -z "$bad" ] || { note "the vest pass changed Steady Hands files ($bad); put back"; exit 30; }
meshes=""; for f in "${MESH[@]}"; do cmp -s "$f" "$keep/$(basename "$f")" || meshes="$meshes $(basename "$f")"; done
[ -z "$meshes" ] || note "greybox meshes re-saved with different bytes:$meshes (kept; check)"
grep -q '^VestBenchPass20261122 surfaces: ' "$EV/vestpass.summary" || { note "surfaces step FAILED"; exit 31; }
grep -q '"crackShown":false' "$EV/vestpass.log" && grep -q '"crackShown":true' "$EV/vestpass.log" || { note "prefabs step FAILED (no art report)"; exit 32; }
grep -q '^VestBenchPass20261122 selftest: {"failed":0,' "$EV/vestpass.summary" || { note "vest bench bot FAILED on the art"; exit 33; }
grep -o '"standIns":\[[^]]*\]' "$EV/vestpass.summary" | sort -u
note "Torr's benches rebuilt on Brann's fixtures and tools, bot plays both jobs: $(grep '^VestBenchPass20261122 selftest' "$EV/vestpass.summary" | cut -c1-200)"

# ---- the scene's two bench instances: a rebuilt prefab can drop their overrides (station, session, shared table).
# verify first; only if it fails, step 3's installer puts them back (it replaces what it made) and verifies again.
bash "$P3/step3/install.sh" verify > "$EV/bench-verify.out" 2>&1; rc=$?
if [ $rc != 0 ]; then
  note "Torr's bench instances did not verify after the rebuild (rc $rc): re-placing them with step 3's installer"
  bash "$P3/step3/install.sh" install > "$EV/bench-install.out" 2>&1 || { tail -25 "$EV/bench-install.out"; note "bench re-install FAILED"; exit 40; }
fi
note "Torr's benches verify in the scene"

# ---- Edit Mode (ArmourBenchArtTests read the rebuilt prefabs)
"$GUARD" bash "$S/seq.sh" tests armour-p3sh
SUM=$EV/editmode.summary; cp unity/evidence/steady_hands/20261120/editmode-armour-p3sh.summary "$SUM" && cat "$SUM"
grep -q '^editmode .* total [1-9]' "$SUM" || { note "Edit Mode gave no result"; exit 20; }
new=$(grep '^  FAILED' "$SUM" | grep -v 'AssemblyBenchTests.APartHeldInPlace' || true)
[ -z "$new" ] || { note "Edit Mode has new failures"; echo "$new"; exit 21; }
note "$(head -1 "$SUM") (only the known bench failure allowed; ArmourBenchArtTests and ArmourBenchSteadyHandsTests in)"

# ---- build and play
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
  bash "$S/native_check.sh" "armour-sh-$n" "$script" ATHEN_EXE="$EXE" "$@" || failed="$failed $n"; }
check vest     unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/vest" VEST_SCENARIO=job
check rough    unity/tools/check_vest_bench_native.py ATHEN_OUT="$EV/rough" VEST_SCENARIO=rough
check steady   unity/tools/check_steady_hands_bench.py ATHEN_OUT="$EV/steady" BENCH_REAL=1 BENCH_FULL=1
check armoury  unity/tools/check_armoury_native.py ATHEN_OUT="$EV/armoury"
[ -z "$failed" ] || { note "native FAILED:$failed"; exit 60; }
note "native on $NAME: vest job by mouse, Rough crack and repair, Steady Hands whole job, armoury pass (real fixtures and tools on Torr's benches)"
