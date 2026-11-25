#!/usr/bin/env bash
# Second contact sheet: night-readability lookbook frames (checking which are HUD-free).
set -euo pipefail
src=/home/teknetik/code/ao2/unity/evidence/night-readability/20261119
out=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system/work/bg/contact2.png
magick montage \
  "$src/after-s1/cam_avenue-h13.00.png" "$src/after-s1/cam_hill-h13.00.png" \
  "$src/after-s1/cam_gate-h13.00.png" "$src/after-s1/cam_courtyard-h13.00.png" \
  "$src/tC-s1/cam_avenue-h20.50.png" "$src/tC-s1/cam_hill-h20.50.png" \
  "$src/tC-s1/cam_gate-h20.50.png" "$src/tC-s1/cam_courtyard-h20.50.png" \
  -tile 4x -geometry 480x270+4+4 "$out"
echo "$out"
