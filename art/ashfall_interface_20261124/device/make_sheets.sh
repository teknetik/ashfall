#!/usr/bin/env bash
# Contact sheet of the review set, and the first-person render under concept 1 for a like-for-like look.
set -eu
D="$(cd "$(dirname "$0")" && pwd)"
R="$D/renders"
C1="$D/../concepts/concept-1-first-person-anchor.png"
magick montage "$R/anchor_beauty.png" "$R/anchor_close.png" "$R/anchor_top.png" \
  "$R/anchor_side.png" "$R/anchor_end.png" "$R/glb_lod0_lod1.png" \
  "$R/anchor_firstperson.png" "$R/anchor_onarm_close.png" "$R/anchor_firstperson_armoured.png" \
  -tile 3x3 -geometry 640x360+6+6 -background '#202020' -quality 90 "$R/anchor_sheet.jpg"
magick "$C1" -resize 1280x "$R/_c1.png"
magick "$R/_c1.png" "$R/anchor_firstperson.png" -append "$R/compare_concept1_firstperson.png"
rm "$R/_c1.png"
echo "sheets written"
