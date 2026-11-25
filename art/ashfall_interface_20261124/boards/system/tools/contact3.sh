#!/usr/bin/env bash
# Third contact sheet: Outer Berms lookbook frames at 13:00 and 20:50 (for the knock-down notice backdrop).
set -euo pipefail
src=/home/teknetik/code/ao2/unity/evidence/showcase_phase2/20261120/qa/final/lookbook-1
out=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system/work/bg/contact3.png
magick montage \
  "$src/cam_bv_long_gate-h13.00.png" "$src/cam_bv_long_gate-h20.50.png" \
  "$src/cam_bv_bx_gate_west-h13.00.png" "$src/cam_bv_bx_gate_west-h20.50.png" \
  "$src/cam_bv_caravan_derrick-h13.00.png" "$src/cam_bv_caravan_derrick-h20.50.png" \
  "$src/cam_bv_northgate_caravan-h13.00.png" "$src/cam_bv_northgate_caravan-h20.50.png" \
  -tile 4x -geometry 480x270+4+4 "$out"
echo "$out"
