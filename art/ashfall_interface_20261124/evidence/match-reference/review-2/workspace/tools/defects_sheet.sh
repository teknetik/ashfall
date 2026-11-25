#!/bin/bash
# One sheet of the defect crops (1080p captures, enlarged), labelled.
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
magick montage -background '#111' -fill '#ffd000' -pointsize 18 -geometry +8+8 -tile 2x \
  -label 'close box cut by the top-right chamfer (s5, x3)' "$D/1080-s5-closebox-x3.png" \
  -label 'footer Close cut by the bottom-right chamfer; card last row cut (s5, x3)' "$D/1080-s5-footer-right-x3.png" \
  -label 'figure: opaque statue, live raised-wrist pose, straight leaders, gloves leader in air (s5, x2)' "$D/1080-s5-figure-x2.png" \
  -label 'weapon card: small dark turning view under captions; leader routing (inv4b, x2)' "$D/1080-weapon-card-x2.png" \
  -label 'hotbar strip pictures (s5, x3)' "$D/1080-s5-strip-x3.png" \
  -label 'Equipment: skills note cut to a dotted strip; world through the column (inv4b, x3)' "$D/1080-equipment-note-x3.png" \
  "$D/defects-sheet.png"
echo "$D/defects-sheet.png"
