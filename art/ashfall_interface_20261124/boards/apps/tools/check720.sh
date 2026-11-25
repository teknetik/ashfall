#!/usr/bin/env bash
# 1280 x 720 checks, round 2: the in-context frames scaled to 720p (every pixel value is two thirds of 1080p, SHOT-v2
# section 3.4; the workspace at (607, 97) - (1169, 450)), then 300 % crops of the smallest lettering on the workspace:
# the header and bar (far top-left, 0.58 px per unit), the footer hints (bottom right, 0.67), a body column.
# The first start's log at 720p too.
set -euo pipefail
P=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/png
mkdir -p "$P/check"
for n in ctx-map-day ctx-map-night ctx-journal-day ctx-journal-night ctx-assistant-day ctx-assistant-night boot-2-complete; do
  magick "$P/$n.png" -filter Triangle -resize 1280x720 "$P/check/$n-720.png"
done
for n in ctx-map-day ctx-journal-night ctx-assistant-day; do
  magick "$P/check/$n-720.png" -crop 380x75+600+80 +repage -filter point -resize 300% "$P/check/$n-720-header-x3.png"
  magick "$P/check/$n-720.png" -crop 400x40+760+415 +repage -filter point -resize 300% "$P/check/$n-720-footer-x3.png"
  magick "$P/check/$n-720.png" -crop 300x190+870+165 +repage -filter point -resize 300% "$P/check/$n-720-body-x3.png"
done
magick "$P/check/boot-2-complete-720.png" -crop 330x210+800+290 +repage -filter point -resize 300% "$P/check/boot-2-complete-720-log-x3.png"
# 1080p crops of the smallest lettering on the in-context boards (far top-left of the workspace)
magick "$P/ctx-map-day.png" -crop 520x150+905+120 +repage -filter point -resize 200% "$P/check/ctx-map-day-1080-header-x2.png"
magick "$P/ctx-journal-day.png" -crop 420x200+930+330 +repage -filter point -resize 200% "$P/check/ctx-journal-day-1080-list-x2.png"
echo checks
