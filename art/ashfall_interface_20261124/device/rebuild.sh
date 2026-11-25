#!/usr/bin/env bash
# Rebuild the Anchor device from scratch: fit, model (LOD0 and LOD1), screen textures, bake, review renders, export,
# attach data, checks, sheets. About 30 minutes. Blender runs one job at a time through the programme's wrapper.
# The export overwrites AnchorDevice_LOD0.glb, which tools/install_device.py copies into the game: run this only when
# the result is meant to replace the installed device, and look at the renders before trusting it.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
B=/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/blender.sh
AUDIT="$D/../../../.claude/skills/scenario-blender-expert/scripts/bx_audit.py"
python3 "$D/arm_fit.py"
"$B" "$D/build_device.py"
"$B" "$D/dump_uv.py"   # before the bake, while the file still knows which faces are hidden
uv run --with pillow --with numpy python "$D/make_screen.py"
"$B" "$D/bake_textures.py" -- 2048 8 4096
"$B" "$D/render_review.py" -- all anchor
uv run --with pillow --with numpy python "$D/bloom.py" "$D/renders/anchor_firstperson.png" \
  "$D/renders/anchor_firstperson_armoured.png" "$D/renders/anchor_onarm_close.png" \
  "$D/renders/anchor_onarm_close_armoured.png"
"$B" "$D/render_clay.py" -- 0 beauty,close,radial
"$B" "$D/export_device.py"
python3 "$D/attach_data.py"
"$B" "$D/render_glb_check.py"
"$B" "$D/diag_zfight.py"
"$B" "$AUDIT" -- --deliverable --import "$D/AnchorDevice_LOD0.glb" --profile game --json "$D/work/audit_lod0.json"
"$D/make_sheets.sh"
