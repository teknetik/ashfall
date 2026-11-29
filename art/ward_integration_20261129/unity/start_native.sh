#!/usr/bin/env bash
set -euo pipefail
TASK=/home/teknetik/code/ao2/art/ward_integration_20261129
name=$1;script=$(realpath "$2");shift 2
key="native-$name-$(date -u +%Y%m%dT%H%M%S)"
remaining=$(python3 - <<'PY'
from pathlib import Path
import json,time
g=json.loads(Path.home().joinpath('.local/state/ward-programme/integration-20261129/grant.json').read_text());assert g.get('nativeAllowed',False) and g['status']=='READY' and g['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
left=min(1200,int(g['endEpoch']-time.time())-12);assert left>60;print(left)
PY
)
scope="ward-native-integration-$key.scope";unit="ward-integration-$key"
systemd-run --user --collect --no-block --unit="$unit" -p WorkingDirectory=/home/teknetik/code/ao2 -p KillMode=control-group -p "RuntimeMaxSec=${remaining}s" -p TimeoutStopSec=5s -p "ExecStopPost=-/usr/bin/systemctl --user kill --signal=SIGKILL $scope" --setenv="RH_UNIT=$scope" \
 /usr/bin/systemd-run --user --scope --unit="$scope" -p OOMPolicy=kill -p "RuntimeMaxSec=${remaining}s" -p CPUQuota=400% -p MemoryHigh=10G -p MemoryMax=12G -p MemorySwapMax=1G bash "$TASK/unity/native_supervisor.sh" "$key" "$script" "$@"
printf 'supervisor=%s.service app_and_locks=%s\n' "$unit" "$scope"
