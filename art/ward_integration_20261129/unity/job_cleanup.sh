#!/usr/bin/env bash
set -euo pipefail
scope=$1
key=$2
case "$scope" in ward-unity-integration-*.scope|ward-build-integration-*.scope);; *) exit 94;; esac
systemctl --user kill --signal=SIGKILL "$scope" >/dev/null 2>&1 || true
W=/home/teknetik/.local/state/ward-programme
exec 7>"$W/blender-1.lock"; flock -w 10 7 || exit 92
exec 8>"$W/unity.lock"; flock -w 10 8 || exit 92
python3 /home/teknetik/code/ao2/art/ward_integration_20261129/unity/keep_settings.py restore "$key"

# Unity's sparse shared-memory cache survives crashed/exited jobs. Remove only its
# owned transient segments, after proving no Editor/DataStore process remains.
python3 - <<'PYCLEAN'
from pathlib import Path
import os
for p in Path('/proc').glob('[0-9]*'):
 try:e=str((p/'exe').resolve(strict=True))
 except (OSError,RuntimeError):continue
 if e.endswith(('/Editor/Unity','/Unity.DataStore')):raise SystemExit(0)
for pattern in ['udsMem*','sem.udsMem*']:
 for p in Path('/dev/shm').glob(pattern):
  if p.stat().st_uid==os.getuid():p.unlink()
PYCLEAN
