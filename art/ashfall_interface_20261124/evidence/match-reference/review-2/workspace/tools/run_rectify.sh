#!/bin/bash
# Rectify every frame the review uses (see rectify_review.py).
set -e
T=$(dirname "$0")
OUT=$(cd "$T/.." && pwd)/rect
S5=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/shot-check3/run
INV=$(cd "$T/../../../inventory/captures" && pwd)
uv run --offline --with pillow python "$T/rectify_review.py" "$OUT" \
  s5-1300-tab="$S5/1300-02-tab-first.png" \
  s5-2030-tab="$S5/2030-02-tab-first.png" \
  s5-720-tab="$S5/1300-18-tab-720-bare.png" \
  inv-1300-weapon="$INV/1300-inv-weapon.png@$INV/1300-inv-weapon-anchor.json" \
  inv-1300-consumable="$INV/1300-inv-consumable.png@$INV/1300-inv-consumable-anchor.json" \
  inv-2030-weapon="$INV/2030-inv-weapon.png@$INV/2030-inv-weapon-anchor.json" \
  inv-2030-consumable="$INV/2030-inv-consumable.png@$INV/2030-inv-consumable-anchor.json" \
  inv-1300-large-weapon="$INV/1300-large-inv-weapon.png@$INV/1300-large-inv-weapon-anchor.json" \
  inv-720-weapon="$INV/1300-720-inv-weapon.png@$INV/1300-720-inv-weapon-anchor.json" \
  inv-720-consumable="$INV/1300-720-inv-consumable.png@$INV/1300-720-inv-consumable-anchor.json"
