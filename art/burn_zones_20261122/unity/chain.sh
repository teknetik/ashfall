#!/usr/bin/env bash
# One queue entry after another: crane, burn zones, tests, build. chain.sh BUILD
set -u
cd "$(dirname "$0")/../../.."
NAME=${1:?build name}; R=art/burn_zones_20261122/unity/run.sh
f() { grep --line-buffered -v 'UnityConnectServices' | grep --line-buffered -v '^    "' | cut -c1-300; }
echo "## crane"; art/wash_crane_20261122/install.sh install 2>&1 | f; crane=${PIPESTATUS[0]}
echo "## cables"; art/berms_cables_20261122/install.sh install 2>&1 | f; cables=${PIPESTATUS[0]}
echo "## burn zones"; bash $R steps "install-$NAME" assets,install,verify 2>&1 | f; steps=${PIPESTATUS[0]}
echo "## tests"; bash $R tests "$NAME" 2>&1 | f
echo "## build"; bash $R build "$NAME" 2>&1 | f; build=${PIPESTATUS[0]}
echo "## chain finished crane=$crane cables=$cables steps=$steps build=$build"
exit $build
