#!/usr/bin/env bash
# 1280 x 720 checks. Pause, Settings, Credits and photo mode have their own s720-* boards drawn with the small-window
# steps (render.sh scales them to 1280 x 720). The knock-down card at 720 is board 19c scaled: Ocular.uss gives
# .small-window the Larger Text layout (Ocular.uss:460-476) and 19c sits on a native Larger Text HUD frame, which is the
# small-window HUD in panel units. Continue is the 1080 render scaled (the start menu's own small-window rules,
# StartupMenu.uss, are not drawn here). Then 300 % crops of the smallest lettering at 720.
set -euo pipefail
area=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/system
q=$area/png720
mkdir -p "$q" "$area/work/crops720"
rm -f "$area"/work/crops720/*.png
for name in 16-continue-summary 19c-knockdown-larger; do
  magick "$area/png/$name.png" -resize 1280x720 "$q/$name-720.png"
done
c() { magick "$q/$1.png" -crop "$2" +repage -resize 300% "$area/work/crops720/$3.png"; }
c s720-01-pause 300x90+80+160 a-pause-location-commands
c s720-01-pause 330x150+500+215 b-pause-keys
c s720-01-pause 300x40+80+660 c-pause-hints
c s720-07-settings-video 330x110+95+130 d-settings-head-group
c s720-07-settings-video 360x70+95+480 e-settings-note
c s720-07-settings-video 330x50+95+550 f-settings-status
c s720-11-settings-video-end 330x80+95+455 g-settings-reason
c s720-20-photo-mode 300x110+860+155 h-photo-dim-rows
c s720-20-photo-mode 300x110+875+535 i-photo-hints
c 19c-knockdown-larger-720 320x200+935+190 m-knockdown-larger
c 16-continue-summary-720 270x90+60+285 k-continue
c s720-22-credits 330x110+80+75 l-credits
magick montage "$area"/work/crops720/*.png -tile 3x -geometry +6+6 -background '#222' "$area/work/crops720-sheet.png"
echo "$area/work/crops720-sheet.png"
