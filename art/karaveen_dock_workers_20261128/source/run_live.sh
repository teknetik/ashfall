#!/usr/bin/env bash
set -u
TASK=/home/teknetik/code/ao2/art/karaveen_dock_workers_20261128
. /home/teknetik/.local/state/ward-programme/karaveen-20261128/env.sh
S="$TASK/review"
exec 7>"$W/blender-1.lock"
flock -w 30 7 || exit 92
exec 8>"$W/unity.lock"
flock -w 30 8 || exit 92
if user_player_running; then echo 'Carl owns the GPU; deferring.';exit 94;fi
wait_gate 6 22 1 || exit 93
# Use the same existing private display as the district; do not restart its server.
export DISPLAY=:5
run_capped blender 6G 1G timeout 1200 /usr/bin/blender --factory-startup --python "$TASK/source/open_blender.py" 7>&- 8>&- > "$TASK/review/blender-workers-live.log" 2>&1
rc=$?
echo "Blender window exit=$rc" >> "$TASK/review/session.log"
exit "$rc"
