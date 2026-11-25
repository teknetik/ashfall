#!/usr/bin/env bash
# Screenshot one HTML board with headless Chromium on the CPU, one render at a time.
# The game is being built and run beside the board work, so renders share a lock and stay off the GPU.
# Usage: shoot.sh BOARD.html OUT.png [WIDTH] [HEIGHT]      (default 1920 1080)
set -euo pipefail
html="$(realpath "$1")"
out="$(realpath -m "$2")"
w="${3:-1920}"
h="${4:-1080}"
state=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124
mkdir -p "$state/chromium-boards" "$(dirname "$out")"
flock "$state/render.lock" chromium --headless=new --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=1 --user-data-dir="$state/chromium-boards" \
  --window-size="$w","$h" --screenshot="$out" "file://$html" 2>/dev/null
echo "wrote $out"
