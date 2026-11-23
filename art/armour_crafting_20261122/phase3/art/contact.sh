#!/usr/bin/env bash
# phase3/art/contact.sh FAMILY [TAG]: one contact sheet per family from render.py's pictures (ImageMagick montage).
#   TAG: src_ (procedural materials, from the .blend; default) or glb_ (the baked GLB as Unity gets it).
# Writes <family>/review/<TAG>contact.png: the grid on top, the close views below it.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fam="$1"; tag="${2:-src_}"
R="$HERE/$fam/review"
montage "$R/${tag}"close_*.png -tile 3x -geometry 600x450+6+6 -background '#202020' "$R/${tag}closes.tmp.png"
magick "$R/${tag}grid.png" -resize 1812x "$R/${tag}grid.tmp.png"
magick "$R/${tag}grid.tmp.png" "$R/${tag}closes.tmp.png" -background '#202020' -gravity center -append \
  -gravity northwest -fill '#e0e0e0' -pointsize 28 -annotate +16+12 "$fam  ($tag)  armour phase 3 bench art, $(date +%F)" "$R/${tag}contact.png"
rm -f "$R/${tag}closes.tmp.png" "$R/${tag}grid.tmp.png"
echo "$R/${tag}contact.png"
