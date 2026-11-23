#!/usr/bin/env bash
# Field Supply props (23 Nov 2026): printed labels, stencils and tags for the shop's stock and fittings, one 1024 x 1024
# RGBA atlas (ImageMagick, Noto Sans from art/hall_district_20260930/fonts). Cell rectangles (pixels, origin top left)
# are in labels.json, which fs_props.py reads to map each label quad. Run from anywhere; writes labels.png next to it.
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); F=$H/../../../hall_district_20260930/fonts
B=$F/NotoSans-Bold.ttf; K=$F/NotoSans-Black.ttf
T=$(mktemp -d -p "$H"); trap 'rm -rf "$T"' EXIT
cell() { magick -size "$1" xc:none "$T/$2.png"; }

# medkit lid plate: off-white printed plate, red cross, thin red keyline, small print (256 x 256)
magick -size 256x256 xc:none -fill '#d9d4c6' -draw 'roundrectangle 6,6 249,249 18,18' \
  -fill none -stroke '#8e1f17' -strokewidth 4 -draw 'roundrectangle 16,16 239,239 12,12' -stroke none \
  -fill '#a3221a' -draw 'rectangle 103,46 153,186' -draw 'rectangle 58,91 198,141' \
  -font "$B" -pointsize 17 -fill '#3a3430' -gravity south -annotate +0+28 'WARD AID POST' "$T/cross_lid.png"
# trauma plate (512 x 256): white panel, cross, TRAUMA
magick -size 512x256 xc:none -fill '#d6d1c2' -draw 'roundrectangle 6,6 505,249 16,16' \
  -fill '#a3221a' -draw 'rectangle 62,58 104,198' -draw 'rectangle 13,107 153,149' \
  -font "$K" -pointsize 62 -fill '#26231f' -gravity northwest -annotate +176+48 'TRAUMA' \
  -font "$B" -pointsize 22 -fill '#4a433c' -annotate +180+150 'TOURNIQUET · CLOT · SEAL' \
  -annotate +180+182 'WARD AID POST  LOT 07-31' "$T/trauma.png"
# electrical hazard triangle (256 x 256)
magick -size 256x256 xc:none -fill '#1d1b18' -draw 'polygon 128,10 248,236 8,236' \
  -fill '#d7a51c' -draw 'polygon 128,34 226,222 30,222' \
  -fill '#1d1b18' -draw 'polygon 138,82 98,160 126,160 112,206 160,130 132,130 150,82' "$T/hazard.png"
# medkit tag (512 x 128)
magick -size 512x128 xc:none -fill '#d8d2c2' -draw 'rectangle 4,10 507,117' \
  -fill '#a3221a' -draw 'rectangle 4,10 40,117' \
  -font "$K" -pointsize 40 -fill '#26231f' -gravity northwest -annotate +56+20 'FIELD MEDKIT' \
  -font "$B" -pointsize 20 -fill '#4a433c' -annotate +58+70 'DRESSINGS · SPLINT · STIMS  LOT 07-114' "$T/medkit_tag.png"
# surge pack tag (512 x 128): dark plate, cyan lettering
magick -size 512x128 xc:none -fill '#1b1e20' -draw 'rectangle 4,10 507,117' \
  -fill '#d7a51c' -draw 'rectangle 4,10 22,117' \
  -font "$K" -pointsize 40 -fill '#7fe3f0' -gravity northwest -annotate +38+20 'NANO SURGE' \
  -font "$B" -pointsize 20 -fill '#b9c4c6' -annotate +40+70 '2 × CELL · REGULATED · NODE 07' "$T/surge_tag.png"
# grid plate (512 x 128): engraved steel look
magick -size 512x128 xc:none -fill '#2b2d2e' -draw 'roundrectangle 4,8 507,119 8,8' \
  -font "$K" -pointsize 38 -fill '#d9d4c6' -gravity northwest -annotate +22+18 'WARD GRID  240 V' \
  -font "$B" -pointsize 21 -fill '#d7a51c' -annotate +24+70 'ISOLATE BEFORE WORK · CIRCUIT 11' "$T/grid_plate.png"
# cabinet stencil (512 x 128): white stencil on clear
magick -size 512x128 xc:none -font "$K" -pointsize 70 -fill '#d8d4c8' -gravity center -annotate +0+0 'MED · NANO' \
  -fill none -stroke none "$T/stencil_mednano.png"
# nano tag (256 x 128)
magick -size 256x128 xc:none -fill '#1b1e20' -draw 'rectangle 4,10 251,117' \
  -font "$K" -pointsize 34 -fill '#7fe3f0' -gravity northwest -annotate +14+22 'NANO CELL' \
  -font "$B" -pointsize 19 -fill '#b9c4c6' -annotate +16+66 'RECHARGE · 100' "$T/nano_tag.png"
# pack tags (256 x 128 each): buff card with a punched hole and a string mark
tag() { magick -size 256x128 xc:none -fill '#cdbf9c' -draw 'roundrectangle 4,6 251,121 10,10' \
  -fill '#3b342b' -draw 'circle 22,64 30,64' -fill none -stroke '#8a7a5a' -strokewidth 2 -draw 'roundrectangle 10,12 245,115 8,8' -stroke none \
  -font "$K" -pointsize "$3" -fill '#26231f' -gravity northwest -annotate +44+22 "$1" \
  -font "$B" -pointsize 19 -fill '#5a5045' -annotate +46+78 "$2" "$T/$4.png"; }
tag 'RUCKSACK' 'STITCHED CANVAS' 31 tag_rucksack
tag 'FRAME PACK' 'KARAVEEN' 28 tag_frame
tag 'LOAD CARRIER' "PORTER'S" 23 tag_carrier
tag 'CARGO RIG' 'COURIER' 31 tag_rig
tag 'BACKPACK' 'FIELD ISSUE' 31 tag_field
# keep locked (512 x 128): red enamel strip
magick -size 512x128 xc:none -fill '#7d1a14' -draw 'roundrectangle 6,28 505,99 10,10' \
  -font "$K" -pointsize 38 -fill '#e6dfcf' -gravity center -annotate +0+0 'KEEP LOCKED' "$T/keep_locked.png"

magick -size 1024x1024 xc:none \
  "$T/cross_lid.png" -geometry +0+0 -composite "$T/trauma.png" -geometry +256+0 -composite "$T/hazard.png" -geometry +768+0 -composite \
  "$T/medkit_tag.png" -geometry +0+256 -composite "$T/surge_tag.png" -geometry +512+256 -composite \
  "$T/grid_plate.png" -geometry +0+384 -composite "$T/stencil_mednano.png" -geometry +512+384 -composite \
  "$T/nano_tag.png" -geometry +0+512 -composite "$T/tag_rucksack.png" -geometry +256+512 -composite \
  "$T/tag_frame.png" -geometry +512+512 -composite "$T/tag_carrier.png" -geometry +768+512 -composite \
  "$T/tag_rig.png" -geometry +0+640 -composite "$T/tag_field.png" -geometry +256+640 -composite \
  "$T/keep_locked.png" -geometry +512+640 -composite \
  -define png:color-type=6 "$H/labels.png"
cat > "$H/labels.json" <<'EOF'
{"size": 1024,
 "cells": {"cross_lid": [0, 0, 256, 256], "trauma": [256, 0, 512, 256], "hazard": [768, 0, 256, 256],
           "medkit_tag": [0, 256, 512, 128], "surge_tag": [512, 256, 512, 128], "grid_plate": [0, 384, 512, 128],
           "stencil_mednano": [512, 384, 512, 128], "nano_tag": [0, 512, 256, 128], "tag_rucksack": [256, 512, 256, 128],
           "tag_frame": [512, 512, 256, 128], "tag_carrier": [768, 512, 256, 128], "tag_rig": [0, 640, 256, 128],
           "tag_field": [256, 640, 256, 128], "keep_locked": [512, 640, 512, 128]}}
EOF
echo "wrote $H/labels.png"
