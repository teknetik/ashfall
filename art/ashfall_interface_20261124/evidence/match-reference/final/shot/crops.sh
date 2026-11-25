#!/usr/bin/env bash
# Crops for the refine-rig record (25 Nov 2026): run with the final check's run folder as $1. Nearest-neighbour
# enlargements, so pixels are seen as they are; concept 3 resampled to 1920 x 1080 for the same boxes.
set -eu
R="$1"
D="$(cd "$(dirname "$0")" && pwd)/crops"
C3="$(cd "$(dirname "$0")" && pwd)/../../../../concepts/concept-3-corrected-reference.png"
mkdir -p "$D"
c3=$D/c3-1920.png
magick "$C3" -resize '1920x1080!' "$c3"
crop() { magick "$1" -crop "$2" +repage -filter point -resize "$3" "$D/$4"; }
crop "$R/1300-02-tab-first.png" 460x310+1040+650 200% hand-day-x2.png
crop "$R/2030-02-tab-first.png" 460x310+1040+650 200% hand-night-x2.png
crop "$c3" 460x310+1040+650 200% hand-c3-x2.png
magick "$D/hand-c3-x2.png" "$D/hand-day-x2.png" "$D/hand-night-x2.png" +append "$D/hand-c3-day-night-x2.png"
crop "$R/1300-armoured-arm.png" 460x330+1040+660 200% glove-day-x2.png
crop "$R/2030-armoured-arm.png" 460x330+1040+660 200% glove-night-x2.png
magick "$D/glove-day-x2.png" "$D/glove-night-x2.png" +append "$D/glove-day-night-x2.png"
crop "$R/1300-02-tab-first.png" 500x300+200+760 200% elbow-day-x2.png
crop "$R/2030-02-tab-first.png" 500x300+200+760 200% elbow-night-x2.png
magick "$D/elbow-day-x2.png" "$D/elbow-night-x2.png" +append "$D/elbow-day-night-x2.png"
crop "$R/1300-02-tab-first.png" 280x150+870+580 300% fan-day-x3.png
crop "$R/2030-02-tab-first.png" 280x150+870+580 300% fan-night-x3.png
crop "$c3" 280x150+870+580 300% fan-c3-x3.png
magick "$D/fan-c3-x3.png" "$D/fan-day-x3.png" "$D/fan-night-x3.png" +append "$D/fan-c3-day-night-x3.png"
crop "$R/1300-02-tab-first.png" 240x160+1560+80 400% corner-tr-x4.png
crop "$R/1300-02-tab-first.png" 420x120+880+130 300% corner-tl-x3.png
crop "$R/1300-02-tab-first.png" 300x120+1500+560 300% corner-br-x3.png
crop "$R/1300-02-tab-first.png" 360x140+1040+520 300% wrist-device-x3.png
magick "$R/1300-21-open-012s.png" "$R/1300-22-open-030s.png" "$R/1300-23-open-045s.png" -crop 1000x620+760+100 +repage -resize 50% +append "$D/opening-012-030-045.png"
crop "$R/1300-18-tab-720-bare.png" 195x50+610+360 600% strip720-x6-nearest.png
ls "$D"
