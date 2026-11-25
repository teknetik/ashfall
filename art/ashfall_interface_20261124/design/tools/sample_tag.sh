#!/usr/bin/env bash
# Sample the concept's PRIMARY tag (specimen/ref/c1_weapon.png): fill, edge, letter core, and the tag's ink box.
# Usage: bash tools/sample_tag.sh
set -euo pipefail
d="$(cd "$(dirname "$0")/.." && pwd)"
r="$d/specimen/ref/c1_weapon.png"
for p in "380,20" "383,33" "452,25" "377,25" "376,17" "460,30"; do
  echo "pixel $p: $(magick "$r" -format "%[hex:p{$p}]" info:)"
done
echo "tag box (edge threshold):"
magick "$r" -crop 96x30+368+10 +repage -fx "g>0.45 && r<0.6 ? 1 : 0" -trim -format "%wx%h+%X+%Y" info:
echo
echo "letter ink box (bright):"
magick "$r" -crop 80x18+376+16 +repage -colorspace gray -threshold 62% -trim -format "%wx%h+%X+%Y" info:
echo
echo "brightest letter pixel:"
magick "$r" -crop 70x12+384+19 +repage -colorspace gray -format "%[fx:maxima]" info:
echo
