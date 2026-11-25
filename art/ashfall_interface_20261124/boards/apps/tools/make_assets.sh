#!/usr/bin/env bash
# Assets for the apps boards (ImageMagick only).
# 1. The Anchor survey look: a luminance ramp of the installer's survey pictures (the half-size copies the first
#    designer left in assets/, checked against A/Art/WorldMap/WorldMap_*.png: same aspect, 2 and 8 px per metre).
# 2. Backdrops: the 13:00 frame with the HUD closed (anchor-foundation) and a night frame (baseline), and a 17:00
#    new-game frame with the old HUD boxes patched out (for the boot, which hides the HUD).
set -euo pipefail
B=/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124
D=$B/boards/apps/assets
mkdir -p "$D"
magick -size 1x256 gradient:'#030b0c'-'#0a2427' \( -size 1x256 gradient:'#0a2427'-'#2f6c72' \) \( -size 1x256 gradient:'#2f6c72'-'#8fc9cd' \) -append -resize 1x256! "$D/clut.png"
for n in berms-1360 city-1024; do
  magick "$D/survey-$n.png" -colorspace gray -sigmoidal-contrast 4x55% "$D/clut.png" -clut "$D/survey-$n-anchor.png"
done
# backdrops: the old HUD's Field Notes box and buttons sit where the workspace goes; CityHud hides HUD groups under the
# projected surface (UpdateAnchorOcclusion), so they are patched out of the area behind the workspace.
magick "$B/evidence/anchor-foundation/1300-06-closed.png" \
  \( "$B/evidence/anchor-foundation/1300-06-closed.png" -crop 272x136+1350+18 +repage \) -geometry +1630+18 -composite \
  \( "$B/evidence/anchor-foundation/1300-06-closed.png" -crop 150x42+1076+420 +repage \) -geometry +1076+472 -composite \
  "$D/frame-day-1300.png"
magick "$B/evidence/baseline/11-hud-third-night.png" \
  \( "$B/evidence/baseline/11-hud-third-night.png" -crop 272x136+1350+18 +repage \) -geometry +1630+18 -composite \
  "$D/frame-night.png"
F=$B/evidence/main-menu/a7-started-new-game.png
magick "$F" \
  \( "$F" -crop 240x162+280+18 +repage \) -geometry +18+18 -composite \
  \( "$F" -crop 412x44+1180+14 +repage \) -geometry +754+14 -composite \
  \( "$F" -crop 104x20+912+100 +repage \) -geometry +910+64 -composite \
  \( "$F" -crop 274x124+1356+18 +repage \) -geometry +1630+18 -composite \
  \( "$F" -crop 290x84+330+978 +repage \) -geometry +18+978 -composite \
  \( "$F" -crop 456x60+1200+1004 +repage \) -geometry +732+1004 -composite \
  \( "$F" -crop 386x38+200+928 +repage \) -geometry +767+927 -composite \
  \( "$F" -crop 248x40+1672+960 +repage \) -geometry +1672+1022 -composite \
  \( "$F" -crop 188x42+300+201 +repage \) -geometry +689+201 -composite \
  \( "$F" -crop 142x46+1270+129 +repage \) -geometry +1065+129 -composite \
  \( "$F" -crop 178x30+872+230 +repage \) -geometry +871+169 -composite \
  \( "$F" -crop 124x24+1600+1054 +repage \) -geometry +1796+1054 -composite \
  "$D/frame-boot-1700.png"
# the scene behind the workspace, rectified to the workspace's 870 x 659 units (inverse of the composition-pass quad)
Q='922.2,81.2 0,0 1817.1,77.2 870,0 1759.5,758.4 870,659 896.4,695.7 0,659'
magick "$D/frame-day-1300.png" -virtual-pixel edge -define distort:viewport=870x659+0+0 -distort Perspective "$Q" +repage "$D/bg-day-rect.png"
magick "$D/frame-night.png" -virtual-pixel edge -define distort:viewport=870x659+0+0 -distort Perspective "$Q" +repage "$D/bg-night-rect.png"
echo done
