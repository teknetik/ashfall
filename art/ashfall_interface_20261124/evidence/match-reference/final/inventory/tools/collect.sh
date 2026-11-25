#!/bin/bash
# Copy the final frames (at most twenty) from the capture run and the check run into captures/, the contact sheet,
# and keep only the side-by-side pairs of rect/ (the rectified singles are rebuilt by rectify.sh).
#   bash collect.sh CAPTURE_RUN_DIR CHECK_RUN_DIR
set -e
T=$(cd "$(dirname "$0")" && pwd)
OUT=$(cd "$T/.." && pwd)
CAP=${1:?capture run}
CHK=${2:?check run}
mkdir -p "$OUT/captures"
for n in 1300-inv-weapon 1300-inv-weapon-more 1300-inv-consumable 2030-inv-weapon 2030-inv-weapon-more 2030-inv-consumable \
         1300-large-inv-weapon 1300-large-inv-consumable 1300-720-inv-weapon 1300-720-inv-consumable \
         1300-app-equipment 1300-app-implants 1300-app-stats 1300-app-craft; do
  cp "$CAP/$n.png" "$OUT/captures/"
  [ -f "$CAP/$n-anchor.json" ] && cp "$CAP/$n-anchor.json" "$OUT/captures/"
  [ -f "$CAP/$n-layout.json" ] && cp "$CAP/$n-layout.json" "$OUT/captures/"
done
for n in 1080-after-pointer 1080-equipment-column 1080-equipment-sidearm 720-weapon-card; do
  cp "$CHK/$n.png" "$OUT/captures/check-$n.png"
done
cp "$CAP/../contact.png" "$OUT/contact.png"
rm -f "$OUT"/rect/rect-*.png "$OUT"/rect/rect759-*.png
cp "$OUT/rect/pair-true-1300-inv-weapon.png" "$OUT/side-by-side-day.png"
cp "$OUT/rect/pair-true-2030-inv-weapon.png" "$OUT/side-by-side-night.png"
ls "$OUT/captures" | grep -c png
