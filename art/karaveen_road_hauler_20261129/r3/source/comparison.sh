#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
regular=/usr/share/fonts/liberation/LiberationSans-Regular.ttf
bold=/usr/share/fonts/liberation/LiberationSans-Bold.ttf
magick -size 1720x1195 xc:'#eae4d9' \
    -font "$bold" -fill '#252723' -pointsize 38 -annotate +34+61 '02   ROAD HAULER' \
    -font "$regular" -pointsize 22 -annotate +442+59 'KARAVEEN   /   GOODS TRANSPORT' \
    \( review/road-hauler-concept.jpg -resize 1410x378 \) -geometry +155+82 -composite \
    -font "$regular" -pointsize 23 -annotate +155+488 'Original concept   /   middle row' \
    \( ../review/source/front_three_quarter-f1.png -resize 812x522 \) -geometry +32+523 -composite \
    \( review/source/front_three_quarter-f1.png -resize 812x522 \) -geometry +876+523 -composite \
    -font "$bold" -pointsize 30 -annotate +32+1100 'Before   /   R2' -annotate +876+1100 'After   /   R3' \
    -font "$regular" -pointsize 22 -annotate +32+1140 'Packed source, neutral pose' \
    -annotate +876+1140 'Matched camera, lighting and pose' -quality 94 road-hauler-comparison.jpg
