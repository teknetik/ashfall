#!/usr/bin/env bash
# Re-fit, optional decimation, skin, graft, normals -> carrier/work/TS_WardenCarrier_<tag>.glb (never armour/out, never unity/).
# Usage: build.sh fit [args] | build.sh make TAG TRIS|full
set -eu -o pipefail
R=$(cd "$(dirname "$0")/../../.." && pwd); C=$R/art/field_vest_fix_20261122/carrier; A=$R/art/hero_base_20261120/armour
B=~/.local/state/ward-programme/steady-hands-20261120/blender.sh; HV=~/.local/state/ward-programme/heavy.sh
F='ARMOUR|DECIMATE|GRAFT|Error|Traceback|File "'
mkdir -p "$C/work"
case "$1" in
  fit) shift; "$B" "$C/refit.py" -- fit "$@" 2>&1 | grep -E "$F" ;;
  make) TAG=$2; N=$3; OBJ=refit_fit
    if [ "$N" != full ]; then
      $HV uv run --offline --with pymeshlab python "$A/decimate.py" "$C/work/refit_fit.obj" "$C/work/refit_$TAG.obj" "$N" 2>&1 | grep -E "$F"
      OBJ=refit_$TAG
    fi
    "$B" "$C/refit.py" -- skin obj=$OBJ 2>&1 | grep -E "$F"
    python3 -B "$A/graft.py" "$C/work/stage.glb" "$A/ref_shipped/TS_WardenCarrier.glb" "$C/work/grafted.glb"
    $HV uv run --offline --with numpy --with pillow python -B "$C/../fix_normals.py" "$C/work/grafted.glb" "$C/work/TS_WardenCarrier_$TAG.glb" ;;
esac
