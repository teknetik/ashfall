#!/usr/bin/env bash
# The DOM of one board after its script ran (trade.js #measure writes text rectangles into <pre id="rects">).
# Same lock and browser profile as ../../tools/shoot.sh, so it is still one browser at a time on the CPU.
# Usage: dumpdom.sh BOARD.html OUT.html
set -euo pipefail
html="$(realpath "$1")"
out="$(realpath -m "$2")"
state=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124
mkdir -p "$state/chromium-boards" "$(dirname "$out")"
flock "$state/render.lock" chromium --headless=new --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=1 --user-data-dir="$state/chromium-boards" --window-size=1920,1080 \
  --virtual-time-budget=4000 --dump-dom "file://$html#measure" > "$out" 2>/dev/null
echo "wrote $out"
