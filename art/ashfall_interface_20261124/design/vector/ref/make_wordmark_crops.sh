#!/usr/bin/env bash
# Letter-by-letter enlargements of the concept-1 wordmark (12x), for drawing.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
c1="$here/../../../concepts/concept-1-first-person-anchor.png"
crop() { magick "$c1" -crop "$1" +repage -filter Lanczos -resize 1200% "$here/$2"; }
crop 130x50+85+12 c1_wm_AS_x12.png
crop 130x50+190+12 c1_wm_SHF_x12.png
crop 130x50+270+12 c1_wm_FAL_x12.png
crop 110x50+320+12 c1_wm_LL_x12.png
# whole wordmark, nearest-neighbour 8x so pixel edges can be counted
magick "$c1" -crop 340x48+82+13 +repage -filter point -resize 800% "$here/c1_wordmark_point_x8.png"
echo done
