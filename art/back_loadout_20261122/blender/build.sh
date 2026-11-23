#!/usr/bin/env bash
# Back loadout build (CPU only; every Blender step through the shared single slot, decimation capped by heavy.sh).
#   build.sh prep                      Rodin sources -> work/src/*.obj and the fit-density / module decimations
#   build.sh fit  ITEM [args]          fit_pack.py (webbing_belt first: the packs' hull includes it)
#   build.sh make ITEM LOD0_TRIS       decimate the fit to LOD0 and LOD1 (35 %), skin both, fix normals -> out/BL_ITEM[_LOD1].glb
#   build.sh modules                   out/BLM_*.glb
#   build.sh check                     check.json
# Nothing here writes outside art/back_loadout_20261122 or starts Unity.
set -eu -o pipefail
R=/home/teknetik/code/ao2-packs/art/back_loadout_20261122; BD=$R/blender; W=$R/work
B=~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh; HV=~/.local/state/ward-programme/heavy.sh
DEC=/home/teknetik/code/ao2/art/hero_base_20261120/armour/decimate.py          # read-only use of the armour tool
FIXN=/home/teknetik/code/ao2/art/field_vest_fix_20261122/fix_normals.py         # read-only use (normals in the fit pose)
F='BLOAD|DECIMATE|Error|Traceback|File "'
dec() { $HV uv run --offline --with pymeshlab python "$DEC" "$1" "$2" "$3" 2>&1 | grep -E "$F" || true; }
case "$1" in
  prep)
    "$B" "$BD/prep.py" 2>&1 | grep -E "$F" || true
    for i in field_backpack frame_pack warden_patrol_pack warden_assault_ruck; do dec $W/src/$i.obj $W/src/${i}_fitden.obj 50000; done
    dec $W/src/webbing_belt.obj $W/src/webbing_belt_fitden.obj 24000
    for i in belt_holster belt_med_pouch belt_cell_pouch molle_ifak_pouch molle_mag_pouch molle_utility_pouch pack_rifle_scabbard; do
      dec $W/src/$i.obj $W/src/${i}_lod0.obj 4000; dec $W/src/$i.obj $W/src/${i}_lod1.obj 1400; done ;;
  fit) shift; I=$1; shift; "$B" "$BD/fit_pack.py" -- "$I" "$@" 2>&1 | grep -E "$F" ;;
  make)   # make ITEM LOD0_TRIS [fit tag: fit (over armour, default) | bare]
    I=$2; N=$3; N1=$(( N * 35 / 100 )); T=${4:-fit}; S=""; [ "$T" = fit ] || S="_$T"
    dec $W/${I}_$T.obj $W/${I}_${T}_lod0.obj $N; dec $W/${I}_$T.obj $W/${I}_${T}_lod1.obj $N1
    "$B" "$BD/batch.py" -- "skin_pack.py $I fit=$T obj=${I}_${T}_lod0 out=BL_$I$S.glb" "skin_pack.py $I fit=$T obj=${I}_${T}_lod1 out=BL_$I${S}_LOD1.glb" 2>&1 | grep -E "$F"
    for f in BL_$I$S BL_$I${S}_LOD1; do
      $HV uv run --offline --with numpy --with pillow python -B "$FIXN" "$W/stage/$f.glb" "$R/out/$f.glb" 60 2>&1 | tail -2; done ;;
  modules) "$B" "$BD/modules.py" 2>&1 | grep -E "$F" ;;
  check) "$B" "$BD/check_bl.py" 2>&1 | grep -E "$F" ;;
esac
# makeall [item:LOD0_TRIS ...]: every pack in both variants + the belt (default), one Blender run for all skins
if [ "$1" = makeall ]; then
  J=(); shift; ALL="field_backpack:20000 frame_pack:22000 warden_patrol_pack:22000 warden_assault_ruck:24000 webbing_belt:7000"
  for spec in ${@:-$ALL}; do
    I=${spec%%:*}; N=${spec##*:}; N1=$(( N * 35 / 100 ))
    for T in fit bare; do
      [ -f $W/${I}_$T.obj ] || continue; S=""; [ "$T" = fit ] || S="_$T"
      dec $W/${I}_$T.obj $W/${I}_${T}_lod0.obj $N; dec $W/${I}_$T.obj $W/${I}_${T}_lod1.obj $N1
      J+=("skin_pack.py $I fit=$T obj=${I}_${T}_lod0 out=BL_$I$S.glb" "skin_pack.py $I fit=$T obj=${I}_${T}_lod1 out=BL_$I${S}_LOD1.glb")
    done
  done
  "$B" "$BD/batch.py" -- "${J[@]}" 2>&1 | grep -E "BLOAD (SKIN|BATCH)|Error|Traceback" | cut -c1-300 || true
  for j in "${J[@]}"; do f=$W/stage/$(echo "$j" | sed 's/.*out=//'); 
    $HV uv run --offline --with numpy --with pillow python -B "$FIXN" "$f" "$R/out/$(basename $f)" 60 2>&1 | tail -1; done
fi
