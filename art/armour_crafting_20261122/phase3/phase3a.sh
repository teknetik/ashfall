#!/usr/bin/env bash
# Phase 3 steps 1-2 under the lock:  phase3a.sh   apply data/code, Edit Mode, greybox vest bench and bot, Steady Hands self-test.
# No scene write and no build. Stops at the first failure.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120; P=$H/../PROGRESS.md
GUARD=$R/art/npc_rebuild_20261122/unity/guard.sh
EV=$R/unity/evidence/armour_crafting/20261122/phase3; mkdir -p "$EV"
A=unity/AthenHill/Assets/AthenHill
set +e
note(){ echo "$(date +%H:%M:%S) $*"; echo "- $(date +%H:%M) phase 3a: $*" >> "$P"; }
busy(){
  pgrep -f '^bash [^ ]*art/[^ ]+/(install|phase[0-9a-z]*)\.sh' | grep -vx "$$" >/dev/null && return 0
  flock -n "$W/unity.lock" true || return 0
  local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) return 0;; esac; done
  return 1
}
ok=0; end=$(( $(date +%s) + 10800 ))
while [ "$(date +%s)" -lt "$end" ]; do if busy; then ok=0; else ok=$((ok+1)); fi; [ $ok -ge 3 ] && break; sleep 10; done
[ $ok -ge 3 ] || { note "Unity never came free, nothing applied"; exit 90; }

( flock -n 8 || exit 92
  # fix1 rewrites part of what apply.py wrote, so once fix1 checks clean apply.py is done and is not re-run
  { python3 -B "$H/fix1.py" --check >/dev/null 2>&1 || { python3 -B "$H/apply.py" && python3 -B "$H/apply.py" --check && python3 -B "$H/fix1.py"; }; } \
  && python3 -B "$H/fix1.py" --check \
  && python3 -B "$H/qa_saves.py" && python3 -B "$H/qa_saves.py" --check \
  && python3 -B "$H/data/make_data.py" --check \
  && cp "$H/unity/VestBenchPass20261122.cs.txt" "$A/Editor/VestBenchPass20261122.cs" \
  && python3 -B unity/tools/compile_check.py ) 8>>"$W/unity.lock" || { note "apply, data check or compile FAILED"; exit 10; }
note "data, code, QA saves and the vest bench pass applied; compiles"

"$GUARD" bash "$S/seq.sh" tests armour-p3a
SUM=$EV/editmode-armour-p3a.summary
cp unity/evidence/steady_hands/20261120/editmode-armour-p3a.summary "$SUM" && cat "$SUM"
grep -q '^editmode .* total [1-9]' "$SUM" || { note "Edit Mode gave no result"; exit 20; }
new=$(grep '^  FAILED' "$SUM" | grep -v 'AssemblyBenchTests.APartHeldInPlace' || true)
[ -z "$new" ] || { note "Edit Mode has new failures"; echo "$new"; exit 21; }
note "$(head -1 "$SUM") (only the known bench failure allowed)"

keep=$EV/before-vestpass; mkdir -p "$keep"
STEADY=("$A/Scenes/AthenHill.unity" "$A/Data/Assembly/SteadyHandsBench.prefab" "$A/Data/Assembly/SteadyHandsBenchStandIns.prefab" "$A/Data/Assembly/assembly_grip_stabilised_pistol.asset")
MESH=($(ls "$A"/Data/Assembly/Greybox/Meshes/*.asset 2>/dev/null))
for f in "${STEADY[@]}" "${MESH[@]}"; do cp --reflink=auto "$f" "$keep/$(basename "$f")"; done
"$GUARD" "$W/unity.sh" "$EV/vestpass.log" AthenHill.Editor.VestBenchPass20261122.RunBatch -nographics --steps greybox,recipes,prefabs,selftest
grep -h '^VestBenchPass20261122\|Exception:' "$EV/vestpass.log" | cut -c1-1500 | tee "$EV/vestpass.summary"
bad=""
for f in "${STEADY[@]}"; do cmp -s "$f" "$keep/$(basename "$f")" || { bad="$bad $(basename "$f")"; cp "$keep/$(basename "$f")" "$f"; }; done
[ -z "$bad" ] || { note "the vest pass changed Steady Hands files ($bad); put back"; exit 30; }
meshes=""; for f in "${MESH[@]}"; do cmp -s "$f" "$keep/$(basename "$f")" || meshes="$meshes $(basename "$f")"; done
[ -z "$meshes" ] || note "greybox meshes re-saved with different bytes:$meshes (kept; check)"
grep -q '^VestBenchPass20261122 selftest: {"failed":0,' "$EV/vestpass.summary" || { note "vest bench bot FAILED"; exit 31; }
note "vest bench built (greybox), bot plays the jobs: $(grep '^VestBenchPass20261122 selftest' "$EV/vestpass.summary" | cut -c1-300)"

for f in "${STEADY[@]}"; do cp --reflink=auto "$f" "$keep/$(basename "$f")"; done
"$GUARD" "$W/unity.sh" "$EV/steady-selftest.log" AthenHill.Editor.AssemblyBenchInstall20261120.RunBatch -nographics --steps sight,selftest
grep -h '^AssemblyBenchInstall20261120 \(sight\|selftest\):' "$EV/steady-selftest.log" | cut -c1-600 | tee "$EV/steady-selftest.summary"
for f in "${STEADY[@]}"; do cmp -s "$f" "$keep/$(basename "$f")" || cp "$keep/$(basename "$f")" "$f"; done
grep -q 'selftest: {"ok":true,"scenarios":17}' "$EV/steady-selftest.summary" || { note "Steady Hands self-test FAILED after the vest pass"; exit 32; }
python3 -I - "$R/unity/evidence/steady_hands/20261120/bench/sight-real-fixtures-grip-materials-pistol-servo-tools.json" <<'PY' || { note "Steady Hands sight check changed"; exit 33; }
import json,sys
d=json.load(open(sys.argv[1]));got=sorted(f["action"] for f in d["failures"]);print(got)
sys.exit(0 if got==["s1.pin:punch","s6.pin.r:flush"] else 1)
PY
note "Steady Hands self-test still ok (17), sight unchanged. Next: step 3, install the armour bench in Repairs"
