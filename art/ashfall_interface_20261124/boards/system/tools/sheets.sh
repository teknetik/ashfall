#!/usr/bin/env bash
# Labelled contact sheets of the System boards (4 across, 3824 px wide, 8-bit RGB PNG, each kept under 25 MB so it
# can be sent to a phone): sheet-1 pause and Settings; sheet-2 the start menu, knock-down, photo mode, Credits and the
# 1280 x 720 renders.
set -euo pipefail
area=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system
p=$area/png
q=$area/png720
opts=(-tile 4x -geometry 940x529+8+8 -background '#0b0f10' -fill '#c8dcdf' -pointsize 22 -font /home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/design/fonts/SofiaSansSemiCondensed-Medium.ttf)
out=(-alpha off -depth 8 -define png:compression-level=9 -define png:compression-filter=5)
magick montage -label '%t' "${opts[@]}" \
  "$p/01-pause.png" "$p/02-pause-toggle.png" "$p/03-pause-berms.png" "$p/04-pause-larger.png" \
  "$p/05-settings-sound-menu.png" "$p/06-settings-sound-slider.png" "$p/06b-settings-sound-muted.png" "$p/07-settings-video.png" \
  "$p/08-settings-video-list.png" "$p/09-settings-video-changed.png" "$p/10-settings-video-preview.png" "$p/11-settings-video-vsync.png" \
  "$p/12-settings-controls-scale.png" "$p/13-settings-controls-keys.png" "$p/14-settings-controls-larger.png" "$p/P1-proposal-quit-confirm.png" \
  "${out[@]}" "PNG24:$area/sheet-1.png"
magick montage -label '%t' "${opts[@]}" \
  "$p/15-confirm-new-game.png" "$p/16-continue-summary.png" "$p/16b-continue-summary-order.png" "$p/16c-continue-summary-lead.png" \
  "$p/17-continue-unreadable.png" "$p/18-knockdown-day.png" "$p/19-knockdown-dusk.png" "$p/19b-knockdown-empty.png" \
  "$p/19c-knockdown-larger.png" "$p/20-photo-mode.png" "$p/21-photo-mode-dof-off.png" "$p/21b-photo-capture-selected.png" \
  "$p/21c-photo-failed.png" "$p/21d-photo-larger.png" "$p/22-credits.png" "$p/22b-credits-unavailable.png" \
  "$q/s720-01-pause.png" "$q/s720-07-settings-video.png" "$q/s720-11-settings-video-end.png" "$q/s720-20-photo-mode.png" \
  "$q/s720-22-credits.png" "$q/19c-knockdown-larger-720.png" \
  "${out[@]}" "PNG24:$area/sheet-2.png"
magick identify "$area/sheet-1.png" "$area/sheet-2.png"
ls -l "$area/sheet-1.png" "$area/sheet-2.png"
