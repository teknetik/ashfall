#!/usr/bin/env bash
# Walk-in Repairs (armour crafting phase 1):  install.sh install | verify | rollback        (read ../INSTALL.md first)
# Runs through the shared guard (no other Editor, tree compiles, ProjectSettings put back), holds the Unity lock for
# every copy and the run, in a capped scope. The scene, the replaced models, the record and the prefab are backed up
# inside the lock. Never starts while Carl's game runs.
set -u
SELF=$(readlink -f "$0"); U=$(dirname "$SELF"); H=$(dirname "$U"); R=$(cd "$H/../../.." && pwd); cd "$R" || exit 1
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120
P=unity/AthenHill; A=$P/Assets/AthenHill
NAME=WardArmouryPass20261122; SRC=$U/$NAME.cs.txt; DST=$A/Editor/$NAME.cs
BK=$U/rollback; EV=$R/unity/evidence/armour_crafting/20261122/repairs
FILES=(Art/WardShops/Models/Repairs_LOD0.glb Art/WardShops/Models/Repairs_LOD1.glb Art/WardShops/Models/repairs.json
       Prefabs/WardShops/Repairs.prefab)
SUMS=(cf7eb56efed59ba23692628499e88667dd64735bbb61d6cd10fda8766af8bf2b
      a4634e6a3875e3510c8d4443d1fc8dfbe052fc01b80e4906415cec9ca66fac08
      e6309cc69e8c177fcc301aabafba0d3a29991e63977362ca670c3518bf244d53
      aa879ddb49f7c3f0b660fbcad55d01dc8cc8aaf2813a075f51275fa335839afd)

STEP=${1:-}
case "$STEP" in
install) STEPS=models,install,verify ;;
verify|rollback) STEPS=$STEP ;;
*) sed -n 2,5p "$SELF"; exit 2 ;;
esac

if [ "${2:-}" != __locked ]; then
  . "$S/lib2.sh"; wait_for_user_player "armoury $STEP"
  exec "$R/art/npc_rebuild_20261122/unity/guard.sh" bash "$SELF" "$STEP" __locked
fi

. "$S/lib2.sh"
exec 8>>"$W/unity.lock"; flock -w 5400 8 || { echo "lock timeout"; exit 92; }
user_player_running && { echo "Carl started playing while this queued: nothing changed"; exit 93; }
mkdir -p "$EV" "$BK/first"
stamp=$(date +%H%M%S)

first_backup() {
  [ -e "$BK/first/.done" ] && return 0
  local i f
  for i in "${!FILES[@]}"; do
    echo "${SUMS[$i]}  $A/${FILES[$i]}" | sha256sum -c --quiet - || { echo "not the closed shop, no backup taken: ${FILES[$i]}"; return 1; }
  done
  for f in "${FILES[@]}"; do
    mkdir -p "$BK/first/$(dirname "$f")"
    cp --reflink=auto "$A/$f" "$BK/first/$f" || return 1
  done
  cp --reflink=auto "$A/Scenes/AthenHill.unity" "$BK/first/AthenHill.before.unity" || return 1
  touch "$BK/first/.done"
}

if [ "$STEP" = install ]; then
  python3 -B "$U/patch_street_layout.py" --check; c=$?
  [ $c -le 1 ] || { echo "layout.py is not in a state the patch knows"; exit 4; }
  for f in Repairs_LOD0.glb Repairs_LOD1.glb repairs.json; do
    [ -s "$H/staged/$f" ] || { echo "staged $f missing: run author_staged.py"; exit 4; }
  done
  first_backup || exit 4
fi
if [ "$STEP" = rollback ]; then
  [ -e "$BK/first/.done" ] || { echo "no backup"; exit 4; }
fi
if [ "$STEP" != verify ]; then
  cp --reflink=auto "$A/Scenes/AthenHill.unity" "$BK/scene-before-$STEP-$stamp.unity" || exit 4
fi

# The pass lives in art/ until now. A copy that does not compile is taken straight back out, so other builds still work.
if [ "$STEP" = install ] || [ ! -e "$DST" ]; then
  had=0
  if [ -e "$DST" ]; then had=1; cp "$DST" "$BK/$NAME-$stamp.cs.bak" || exit 4; fi
  cp "$SRC" "$DST" || exit 4
  if ! python3 -B unity/tools/compile_check.py > "$EV/compile-$stamp.log" 2>&1; then
    if [ $had = 1 ]; then cp "$BK/$NAME-$stamp.cs.bak" "$DST"; else rm -f "$DST"; fi
    echo "pass does not compile, taken out again: $EV/compile-$stamp.log"; exit 5
  fi
fi

if [ "$STEP" = rollback ]; then
  for f in "${FILES[@]}"; do cp --reflink=auto "$BK/first/$f" "$A/$f" || exit 4; done
fi

LOG=$EV/$STEP-$stamp.log
run_capped unity 17G 3G timeout 3000 /home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity -batchmode -nographics \
  -projectPath "$P" -executeMethod "AthenHill.Editor.$NAME.RunBatch" -logFile "$LOG" --steps "$STEPS" 8>&-
rc=$?
grep -h "^$NAME\|error CS\|Shader error" "$LOG" | sort -u | cut -c1-1800

# the layout source follows the saved scene, also when verify then found a problem
if [ "$STEP" = install ] && grep -q "^$NAME install: " "$LOG"; then python3 -B "$U/patch_street_layout.py" || rc=6; fi
if [ "$STEP" = rollback ] && [ $rc = 0 ]; then python3 -B "$U/patch_street_layout.py" --reverse || rc=6; fi

# exit 0 only with the step's own success line
last=${STEPS##*,}
if [ $rc = 0 ] && ! grep -q "^$NAME $last: " "$LOG"; then echo "no result line for $last"; rc=7; fi
echo "rc=$rc log=$LOG"
[ "$STEP" = verify ] || echo "scene backup=$BK/scene-before-$STEP-$stamp.unity"
exit $rc
