#!/usr/bin/env bash
set -euo pipefail
scope=$1
key=$2
case "$scope" in ward-unity-hauler-*.scope|ward-build-hauler-*.scope);; *) exit 94;; esac
systemctl --user kill --signal=SIGKILL "$scope" >/dev/null 2>&1 || true
W=/home/teknetik/.local/state/ward-programme
exec 7>"$W/blender-1.lock"; flock -w 10 7 || exit 92
exec 8>"$W/unity.lock"; flock -w 10 8 || exit 92
python3 /home/teknetik/code/ao2/art/karaveen_road_hauler_20261129/unity/keep_settings.py restore "$key"
