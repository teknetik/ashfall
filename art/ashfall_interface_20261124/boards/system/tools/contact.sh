#!/usr/bin/env bash
# Contact sheet of candidate backdrop frames (HUD-free lookbook captures from the native QA runs).
set -euo pipefail
src=/home/teknetik/code/ao2/unity/evidence/showcase_phase2/20261120/qa/final
out=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system/work/bg/contact.png
magick montage \
  "$src/lookbook-4/cam_lb_market-h13.00.png" "$src/lookbook-4/cam_lb_market-h20.50.png" \
  "$src/lookbook-3/cam_lb_avenue_east-h13.00.png" "$src/lookbook-3/cam_lb_avenue_west-h13.00.png" \
  "$src/lookbook-3/cam_lb_courtyard-h13.00.png" "$src/lookbook-4/cam_lb_hill_stair-h20.50.png" \
  "$src/lookbook-5/cam_lb_spawn_apron-h13.00.png" "$src/lookbook-5/cam_lb_spawn_apron-h20.50.png" \
  "$src/lookbook-2/cam_cb_conv-h20.50.png" "$src/lookbook-3/cam_cb_follow-h20.50.png" \
  -tile 4x -geometry 480x270+4+4 -label '%f' "$out"
echo "$out"
