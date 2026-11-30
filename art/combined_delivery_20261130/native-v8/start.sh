#!/usr/bin/env bash
set -euo pipefail
here=/home/teknetik/.local/state/ward-programme/combined-20261130/native-v8
name=$1
script=$(realpath "$2")
[[ "$name" =~ ^[a-z0-9-]+$ ]]
read -r rest high maximum swap quota exe < <(python - "$here/grant.json" <<'PY'
from pathlib import Path
import json,time,sys
g=json.loads(Path(sys.argv[1]).read_text()); assert g['status']=='READY'
t=time.time();assert g["startEpoch"]<=t<g["endEpoch"]-20
print(min(g['caseMaxSeconds'],int(g['endEpoch']-t)-4),g['memoryHighGiB'],g['memoryMaxGiB'],g['swapGiB'],g['cpuQuota'],g['exe'])
PY
)
stamp=$(date -u +%Y%m%dT%H%M%S)
unit=ward-combined-software-$name-$stamp
scope=ward-native-combined-software-$name-$stamp.scope
out=/home/teknetik/code/ao2/unity/evidence/combined_delivery/20261130/native-$name-$stamp
systemd-run --user --unit="$unit" --collect --no-block -p KillMode=control-group -p "RuntimeMaxSec=${rest}s" -p TimeoutStopSec=4s -p "ExecStopPost=-/usr/bin/systemctl --user kill --signal=SIGKILL $scope" \
  /usr/bin/python3 "$here/dispatch.py" /usr/bin/systemd-run --user --scope --unit="$scope" -p OOMPolicy=kill -p CPUQuota="${quota}%" -p MemoryHigh="${high}G" -p MemoryMax="${maximum}G" -p MemorySwapMax="${swap}G" -p "RuntimeMaxSec=${rest}s" \
  /usr/bin/env "RH_UNIT=$scope" "ATHEN_EXE=$exe" "ATHEN_TEST_SCRIPT=$script" "ATHEN_OUT=$out" MALLOC_ARENA_MAX=2 python "$here/supervise.py"
echo "$scope $out"
