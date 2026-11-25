#!/usr/bin/env bash
# Load one HTML page in headless Chromium (CPU, behind the same lock as shoot.sh) and print the DOM after scripts ran.
# Usage: dumpdom.sh PAGE.html > OUT.html
set -euo pipefail
html="$(realpath "$1")"
state=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124
mkdir -p "$state/chromium-boards"
flock "$state/render.lock" chromium --headless=new --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=1 --user-data-dir="$state/chromium-boards" \
  --window-size=1920,1080 --virtual-time-budget=4000 --dump-dom "file://$html" 2>/dev/null
