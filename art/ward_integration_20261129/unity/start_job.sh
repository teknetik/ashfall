#!/usr/bin/env bash
set -euo pipefail
TASK=/home/teknetik/code/ao2/art/ward_integration_20261129
mode=$1;steps=${2:-verify};stamp=$(date -u +%Y%m%dT%H%M%S);key="$mode-$stamp"
python3 /home/teknetik/code/ao2/unity/tools/compile_check.py >"$TASK/review/compile-before-$key.log" 2>&1 || { cat "$TASK/review/compile-before-$key.log"; exit 90; }
remaining=$(python3 - <<'PY'
import json,time
from pathlib import Path
g=json.loads(Path.home().joinpath('.local/state/ward-programme/integration-20261129/grant.json').read_text());assert g['status']=='READY' and g['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
left=min(1800,int(g['endEpoch']-time.time())-12);assert left>60;print(left)
PY
)
prefix=ward-unity;case "$mode" in build|build-capped)prefix=ward-build;;esac
scope="$prefix-integration-$key.scope";unit="ward-integration-$key"
high=20G;maximum=22G;swap=3G
if [ "$mode" = build-capped ]; then high=15G;maximum=17G;swap=2G; fi
if [ "$mode" = r3 ] || [ "$mode" = population ] || { [ "$mode" = residents ] && [ "$steps" = verify ]; }; then high=12G;maximum=14G;swap=1G; fi
state=/home/teknetik/.local/state/ward-programme/integration-20261129
mkdir -p "$state/jobs"
# Freeze the shell file before launch: live edits cannot move Bash's read offset.
cp "$TASK/unity/job_supervisor.sh" "$state/jobs/$key-supervisor.sh"
systemd-run --user --collect --no-block --unit="$unit" -p WorkingDirectory=/home/teknetik/code/ao2 -p KillMode=control-group -p "RuntimeMaxSec=${remaining}s" -p TimeoutStopSec=5s -p "ExecStopPost=-/bin/bash $TASK/unity/job_cleanup.sh $scope $key" --setenv="RH_UNIT=$scope" --setenv="RH_R3_APPLY=${RH_R3_APPLY:-}" --setenv="RH_R3_REVIEW=${RH_R3_REVIEW:-}" \
 /usr/bin/systemd-run --user --scope --unit="$scope" -p OOMPolicy=kill -p "RuntimeMaxSec=${remaining}s" -p CPUQuota=400% -p "MemoryHigh=$high" -p "MemoryMax=$maximum" -p "MemorySwapMax=$swap" bash "$state/jobs/$key-supervisor.sh" "$mode" "$steps" "$key"
printf 'supervisor=%s.service app_and_locks=%s log=%s/jobs/%s.log\n' "$unit" "$scope" /home/teknetik/.local/state/ward-programme/integration-20261129 "$key"
