#!/usr/bin/env bash
# Phase 0 end to end, stopping at the first failure:  go.sh
# Waits for other sessions' batches and the Unity lock, then run.sh apply, tests, build, native.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; P=$H/../PROGRESS.md
say(){ echo "$(date +%H:%M:%S) $*"; }
note(){ say "$*"; echo "- $(date +%H:%M) phase 0: $*" >> "$P"; }
busy(){
  pgrep -f '^(timeout [0-9]+ )?bash (-c bash )?art/[^ ]+/(native_batch|install|gate)\.sh' >/dev/null && return 0
  flock -n "$W/unity.lock" true || return 0
  local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity|*/AthenHill.x86_64) return 0;; esac; done
  return 1
}
say "waiting for the machine"
end=$(( $(date +%s) + 7200 )); ok=0
while [ "$(date +%s)" -lt "$end" ]; do
  if busy; then ok=0; else ok=$((ok+1)); fi
  [ $ok -ge 3 ] && break
  sleep 10
done
[ $ok -ge 3 ] || { note "machine never came free, nothing applied"; exit 90; }

bash "$H/run.sh" apply || { note "apply or compile FAILED"; exit 10; }
note "applied, compiles"

bash "$H/run.sh" tests
S=unity/evidence/armour_crafting/20261122/editmode-armour-p0.summary
grep -q '^editmode .* total [1-9]' "$S" || { note "Edit Mode gave no result"; exit 20; }
new=$(grep '^  FAILED' "$S" | grep -v 'AssemblyBenchTests.APartHeldInPlace' || true)
[ -z "$new" ] || { note "Edit Mode has new failures, not building"; echo "$new"; exit 21; }
note "$(head -1 "$S") (only the known bench failure allowed)"

bash "$H/run.sh" build || { note "build FAILED"; exit 30; }
note "built Builds/batch-sh-armour22"

bash "$H/run.sh" native || { note "a native check FAILED"; exit 40; }
note "native economy, city loop and range primer pass"
