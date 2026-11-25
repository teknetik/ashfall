#!/usr/bin/env bash
# Round 2: enlarged crops of what changed (focus bars, locks, reason lines, hints, the knock-down notice plate) at 1080,
# into work/crops2/ and one sheet work/crops2-sheet.png.
set -euo pipefail
area=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system
p=$area/png
o=$area/work/crops2
mkdir -p "$o"
rm -f "$o"/*.png
c() { magick "$p/$1.png" -crop "$2" +repage -resize "$4" "$o/$3.png"; }
c 04-pause-larger 760x420+120+330 a-pause-larger-commands 100%
c 04-pause-larger 720x470+750+330 b-pause-larger-keys 100%
c 08-settings-video-list 520x330+150+480 c-list-open-focus 150%
c 12-settings-controls-scale 520x330+150+480 d-scale-list 150%
c 14-settings-controls-larger 860x300+140+120 e-larger-head-rows 100%
c 05-settings-sound-menu 300x60+800+120 f-close-focused 250%
c 09-settings-video-changed 520x70+460+830 g-buttons-apply-focused 200%
c 17-continue-unreadable 420x150+110+400 h-continue-unreadable 200%
c 15-confirm-new-game 420x330+110+380 i-confirm-new-game 150%
c 21d-photo-larger 620x560+1290+80 j-photo-larger 100%
c 21b-photo-capture-selected 480x120+1420+490 k-capture-selected 200%
c 02-pause-toggle 470x140+110+500 l-pause-toggle-focus 200%
c 03-pause-berms 470x140+110+380 m-pause-berms-focus 200%
c 06b-settings-sound-muted 840x80+128+810 n-muted-info 150%
c 18-knockdown-day 420x400+1480+290 o-knockdown-day 150%
c 22-credits 860x80+128+120 p-credits-head 150%
magick montage "$o"/*.png -tile 3x -geometry +6+6 -background '#222' "$area/work/crops2-sheet.png"
echo "$area/work/crops2-sheet.png"
