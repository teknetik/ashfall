#!/usr/bin/env bash
# install.sh install | verify | rollback   (the Wash scrapyard crane, collapsed)
set -eu
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../.." && pwd); cd "$R"
STEP=${1:?install|verify|rollback}; S=$STEP
if [ "$STEP" = install ]; then
  "$HOME/.local/state/ward-programme/heavy.sh" uv run --offline --with numpy --with pillow python "$H/collapse.py" > "$H/work/collapse.out"
  S=install,verify
fi
PASS=WashCranePass20261122 exec "$R/art/burn_zones_20261122/unity/run.sh" steps "crane-$STEP" "$S"
