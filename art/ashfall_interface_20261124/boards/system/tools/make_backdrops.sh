#!/usr/bin/env bash
# Backdrops for the system boards. Native lookbook captures of 20 Nov 2026 (build batch-p2-final, in the main
# checkout's unity/evidence; the worktree holds no November frames). Those captures carry the old HUD in the corners,
# along the bottom and a world mark near the top, so each backdrop is the HUD-free middle of the frame (1080 x 608 from
# x 370, y 90: clear of the compass, the corner panels, the prompt and the hotbar) scaled 1.78x to 1920 x 1080. They
# are softer than a native frame; they are there to judge contrast, not detail.
set -euo pipefail
src=/home/teknetik/code/ao2/unity/evidence/showcase_phase2/20261120/qa/final
out=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system/assets
mkdir -p "$out"
rm -f "$out"/*.jpg
crop() { magick "$1" -crop 1080x608+370+90 +repage -resize 1920x1080! -quality 92 "$out/$2"; echo "$out/$2"; }
crop "$src/lookbook-3/cam_lb_courtyard-h13.00.png" ward-courtyard-1300.jpg
crop "$src/lookbook-3/cam_lb_courtyard-h20.50.png" ward-courtyard-2050.jpg
crop "$src/lookbook-2/cam_bv_scrapper_waystation-h13.00.png" berms-waystation-1300.jpg
crop "$src/lookbook-2/cam_bv_scrapper_waystation-h20.50.png" berms-waystation-2050.jpg
crop "$src/lookbook-2/cam_cb_conv-h13.00.png" ward-conv-1300.jpg
crop "$src/lookbook-3/cam_cb_follow-h20.50.png" ward-follow-2050.jpg
