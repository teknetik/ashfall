#!/usr/bin/env bash
# install.sh install | verify | rollback   (the four floating Berms cable props, grounded)
set -eu
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../.." && pwd); cd "$R"
STEP=${1:?install|verify|rollback}; S=$STEP
mkdir -p "$H/work"
if [ "$STEP" = install ]; then
  "$HOME/.local/state/ward-programme/heavy.sh" uv run --offline --with numpy --with pillow python "$H/ground_cables.py" > "$H/work/ground.out"
  S=install,verify
fi
PASS=BermsCablesPass20261122 exec "$R/art/burn_zones_20261122/unity/run.sh" steps "cables-$STEP" "$S"
