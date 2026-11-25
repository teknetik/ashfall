#!/bin/bash
# Rectify the final inventory frames beside concept 1 with the review's tool (review-2/workspace/tools/rectify_review.py):
# ours at its true aspect (870 x 563 units -> 1000 x 647), concept 1 at its own (1000 x 759); pair-true-NAME.png puts
# them side by side at the same panel width. Corners come from each frame's anchor json (capture script).
#   bash rectify.sh RUN_DIR
set -e
T=$(cd "$(dirname "$0")" && pwd)
RUN=${1:?run folder}
OUT=$(cd "$T/.." && pwd)/rect
TOOL=$(cd "$T/../../../review-2/workspace/tools" && pwd)/rectify_review.py
args=()
for n in 1300-inv-weapon 2030-inv-weapon 1300-inv-consumable 2030-inv-consumable 1300-inv-weapon-more 1300-large-inv-weapon 1300-large-inv-consumable 1300-720-inv-weapon 1300-720-inv-consumable 1300-app-equipment 1300-app-implants 1300-app-craft; do
  if [ -f "$RUN/$n.png" ]; then args+=("$n=$RUN/$n.png@$RUN/$n-anchor.json"); fi
done
uv run --offline --with pillow python "$TOOL" "$OUT" "${args[@]}"
