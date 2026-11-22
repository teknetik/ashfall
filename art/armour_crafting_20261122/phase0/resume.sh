#!/usr/bin/env bash
# Phase 0 after apply + tests: build and native checks, only while Carl is not playing.  resume.sh
# The watchdog kills a build that shares the machine with Carl's game (15:30, 22 Nov), so this waits until the game has
# been closed for two minutes, and goes back to waiting if a build is killed (rc 137). Carl's game is never touched.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; P=$H/../PROGRESS.md
. "$W/steady-hands-20261120/lib2.sh"
set +e
note(){ echo "$(date +%H:%M:%S) $*"; echo "- $(date +%H:%M) phase 0: $*" >> "$P"; }
quiet(){
  local ok=0 end=$(( $(date +%s) + 28800 ))
  while [ "$(date +%s)" -lt "$end" ]; do
    if user_player_running; then ok=0; else ok=$((ok+1)); fi
    [ $ok -ge 12 ] && return 0
    sleep 10
  done
  return 1
}
python3 -B "$H/apply.py" --check > /dev/null || { note "patch no longer fully applied, not building"; exit 11; }
built=0
for attempt in 1 2 3; do
  quiet || { note "the game stayed open 8 hours, not built"; exit 91; }
  bash "$H/run.sh" build; rc=$?
  [ $rc = 0 ] && { built=1; break; }
  [ $rc = 137 ] || { note "build FAILED rc=$rc"; exit 30; }
  note "build killed (rc 137, attempt $attempt), waiting again"
done
[ $built = 1 ] || { note "build killed three times, stopping"; exit 31; }
note "built Builds/batch-sh-armour22"
bash "$H/run.sh" native || { note "a native check FAILED"; exit 40; }
note "native economy, city loop and range primer pass"
