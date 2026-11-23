#!/usr/bin/env bash
# review.sh GLB_DIR OUTDIR [views=a,b]: render review_props.py, then mirror each frame back to the game's handedness
set -eu; H=$(cd "$(dirname "$0")" && pwd)
bash ~/.local/state/ward-programme/blender.sh "$H/review_props.py" -- "$1/FieldSupply_LOD0.glb" "$2" "${@:3}" 2>&1 | grep -E "^view|Error|Traceback|error" || true
# (no flip: the kit's U() reflection and Unity's left-handed frame cancel, so Blender frames read as in the game)
