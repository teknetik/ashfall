#!/usr/bin/env bash
# Install what the agents have exported, then build. ship.sh BUILD
set -u
cd "$(dirname "$0")/../../.."
NAME=${1:?build name}; R=art/burn_zones_20261122/unity/run.sh
f() { grep --line-buffered -v 'UnityConnectServices' | grep --line-buffered -v '^    "' | cut -c1-300; }
echo "## burn zones"; bash $R steps "install-$NAME" assets,install,verify 2>&1 | f; steps=${PIPESTATUS[0]}
echo "## build"; bash $R build "$NAME" 2>&1 | f; build=${PIPESTATUS[0]}
load=skipped
if [ "$build" = 0 ]; then echo "## load check"; bash art/burn_zones_20261122/unity/loadprobe.sh "$PWD/unity/AthenHill/Builds/batch-$NAME/AthenHill.x86_64" "$NAME" 45; load=$?; fi
echo "## ship finished steps=$steps build=$build load=$load"
exit $build
