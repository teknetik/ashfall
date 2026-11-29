#!/usr/bin/env bash
set -euo pipefail
TASK=/home/teknetik/code/ao2/art/karaveen_road_hauler_20261129
MODE=$1
remaining=$(python3 - <<'PY'
import json,time
from pathlib import Path
g=json.loads(Path.home().joinpath('.local/state/ward-programme/road-hauler-20261129/grant.json').read_text())
assert g['status']=='READY' and g['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
left=min(1200,int(g['endEpoch']-time.time())-12)
assert 30<left<=1200
print(left)
PY
)
unit="ward-hauler-$MODE-$(date -u +%Y%m%dT%H%M%S)"
scope="ward-blender-hauler-$MODE-$(date -u +%Y%m%dT%H%M%S).scope"
# The existing watchdog explicitly recognizes ward-blender-*.scope. The lock holder and app
# share that same scope. A detached service keeps the invocation independent of tool sessions;
# its stop-post closes only this owned scope, including on supervisor failure or deadline.
systemd-run --user --collect --no-block --unit="$unit" -p KillMode=control-group -p "RuntimeMaxSec=${remaining}s" -p TimeoutStopSec=5s -p "ExecStopPost=-/usr/bin/systemctl --user kill --signal=SIGKILL $scope" --setenv="RH_UNIT=$scope" \
 /usr/bin/systemd-run --user --scope --unit="$scope" -p OOMPolicy=kill -p "RuntimeMaxSec=${remaining}s" -p CPUQuota=400% -p MemoryMax=6G -p MemorySwapMax=1G bash "$TASK/source/job_supervisor.sh" "$MODE"
printf 'supervisor=%s.service app_and_locks=%s\n' "$unit" "$scope"
