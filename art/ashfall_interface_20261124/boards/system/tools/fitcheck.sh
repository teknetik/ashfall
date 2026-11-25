#!/usr/bin/env bash
# Dumps each board's DOM after its script ran and prints the fit report: single-line lettering that overflows its box,
# and the smallest font size of any visible text (boards are 1920 x 1080 panel units). Same lock as shoot.sh.
set -euo pipefail
area=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system
state=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124
mkdir -p "$state/chromium-boards"
if [ "$#" -eq 0 ]; then
  set -- $(cd "$area/html" && ls *.html | sed 's/\.html$//')
fi
for name in "$@"; do
  report=$(flock "$state/render.lock" chromium --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
    --user-data-dir="$state/chromium-boards" --window-size=1920,1080 --virtual-time-budget=4000 --dump-dom \
    "file://$area/html/$name.html" 2>/dev/null | python3 -I "$area/tools/fitparse.py")
  echo "$name $report"
done
