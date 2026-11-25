#!/usr/bin/env bash
# Round 3 (CHANGES-3.md): enlarged crops of what changed (the REVERT button's KeyCap, the bottom hint rows beside the
# accepted menu's) and of the boards the round-2 reviewer saw only at sheet scale (15-17, 20-22), into work/crops3/.
set -euo pipefail
area=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system
menu=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/menu/board.png
p=$area/png
o=$area/work/crops3
mkdir -p "$o"
rm -f "$o"/*.png
c() { magick "$1" -crop "$2" +repage -resize "$4" "$o/$3.png"; }
# item 3: the preview footer, REVERT with its Esc cap, KEEP CHANGES focused
c "$p/10-settings-video-preview.png" 420x60+560+830 a-revert-keycap 300%
c "$p/09-settings-video-changed.png" 420x60+540+830 a2-buttons-no-cap 300%
# item 4: the bottom rows, the built menu first; every crop the same window (x 120-600, y 990-1046)
c "$menu" 480x56+120+990 b0-menu-built 200%
c "$p/01-pause.png" 480x56+120+990 b1-pause 200%
c "$p/05-settings-sound-menu.png" 480x56+120+990 b2-settings 200%
c "$p/15-confirm-new-game.png" 480x56+120+990 b3-confirm 200%
c "$p/16-continue-summary.png" 480x56+120+990 b4-continue 200%
c "$p/22-credits.png" 480x56+120+990 b5-credits 200%
c "$p/P1-proposal-quit-confirm.png" 480x56+120+990 b6-proposal 200%
c "$p/04-pause-larger.png" 480x56+120+990 b7-pause-larger 200%
c "$p/14-settings-controls-larger.png" 480x56+120+990 b8-settings-larger 200%
magick "$o/b0-menu-built.png" "$o/b1-pause.png" "$o/b2-settings.png" "$o/b3-confirm.png" "$o/b4-continue.png" \
  "$o/b5-credits.png" "$o/b6-proposal.png" "$o/b7-pause-larger.png" "$o/b8-settings-larger.png" -background '#222' -splice 0x6 -append \
  "$o/b-rows-stacked.png"
# item 2: the boards seen at sheet scale only in round 2
c "$p/15-confirm-new-game.png" 520x560+100+150 c15 150%
c "$p/16-continue-summary.png" 520x420+100+150 c16 150%
c "$p/16b-continue-summary-order.png" 520x420+100+150 c16b 150%
c "$p/16c-continue-summary-lead.png" 520x420+100+150 c16c 150%
c "$p/17-continue-unreadable.png" 520x420+100+150 c17 150%
c "$p/20-photo-mode.png" 500x740+1410+76 c20 130%
c "$p/21-photo-mode-dof-off.png" 500x740+1410+76 c21 130%
c "$p/21b-photo-capture-selected.png" 500x740+1410+76 c21b 130%
c "$p/21c-photo-failed.png" 500x740+1410+76 c21c 130%
c "$p/21d-photo-larger.png" 620x900+1290+76 c21d 100%
c "$p/22-credits.png" 860x800+120+110 c22 100%
c "$p/22b-credits-unavailable.png" 860x200+120+110 c22b 150%
# the 720 hint rows (small-window: 28 high at bottom 48)
c "$area/png720/s720-07-settings-video.png" 330x50+75+655 d720-settings-hints 300%
c "$area/png720/s720-22-credits.png" 330x50+75+655 d720-credits-hints 300%
magick "$o/d720-settings-hints.png" "$o/d720-credits-hints.png" -background '#222' -splice 0x6 -append "$o/d720-rows.png"
# item 1: the owner's note on board 18 (furniture, not design)
c "$p/18-knockdown-day.png" 800x60+500+800 e-tags 150%
magick montage "$o/a-revert-keycap.png" "$o/b-rows-stacked.png" "$o/d720-rows.png" "$o/e-tags.png" -tile 1x -geometry +6+6 \
  -background '#222' "$area/work/crops3-sheet.png"
ls "$o"
