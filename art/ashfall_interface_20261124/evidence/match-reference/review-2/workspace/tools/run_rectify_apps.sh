#!/bin/bash
# Rectify the other eight applications (inv4b captures) and the four the shot5 check captured.
set -e
T=$(dirname "$0")
OUT=$(cd "$T/.." && pwd)/rect
S5=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/shot-check3/run
INV=$(cd "$T/../../../inventory/captures" && pwd)
ARGS=()
for a in equipment implants stats craft map journal diagnostics assistant; do
  ARGS+=("app-$a=$INV/1300-app-$a.png@$INV/1300-app-$a-anchor.json")
done
ARGS+=("s5-diagnostics=$S5/1300-07-lattice.png" "s5-journal=$S5/1300-08-journal.png" "s5-map=$S5/1300-09-map.png" "s5-assistant=$S5/1300-10-slate.png")
uv run --offline --with pillow python "$T/rectify_review.py" "$OUT" "${ARGS[@]}"
