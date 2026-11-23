#!/usr/bin/env bash
# Torr's armour bench and the proof post (armour phase 3 step 3):  install.sh install | verify | rollback   (README.md first)
# Runs through the shared guard (no other Editor, tree compiles, ProjectSettings put back), holds the Unity lock for
# every copy and the run, in a capped scope. The scene and state.json are backed up inside the lock. Never starts while
# Carl's game runs. Needs runtime.py applied (and compiled into the tree) first: the pass sets fields it adds.
set -u
SELF=$(readlink -f "$0"); U=$(dirname "$SELF"); R=$(cd "$U/../../../.." && pwd); cd "$R" || exit 1
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120
P=unity/AthenHill; A=$P/Assets/AthenHill
NAME=ArmourBenchInstall20261123; SRC=$U/$NAME.cs.txt; DST=$A/Editor/$NAME.cs
BK=$U/rollback; EV=$R/unity/evidence/armour_crafting/20261123/bench

STEP=${1:-}
case "$STEP" in
install) STEPS=install,verify ;;
verify|rollback) STEPS=$STEP ;;
*) sed -n 2,5p "$SELF"; exit 2 ;;
esac

if [ "${2:-}" != __locked ]; then
  . "$S/lib2.sh"; wait_for_user_player "armour bench $STEP"
  exec "$R/art/npc_rebuild_20261122/unity/guard.sh" bash "$SELF" "$STEP" __locked
fi

. "$S/lib2.sh"
exec 8>>"$W/unity.lock"; flock -w 5400 8 || { echo "lock timeout"; exit 92; }
user_player_running && { echo "Carl started playing while this queued: nothing changed"; exit 93; }
mkdir -p "$EV" "$BK/first"
stamp=$(date +%H%M%S)

# the multi-bench runtime (opener chain, recipe gate, secondary sessions, tutor and look bound to Brann's station)
python3 -B "$U/runtime.py" --check > /dev/null; c=$?
[ $c = 0 ] || { echo "runtime.py is not applied (or not in a state it knows, rc $c): apply it and run the Edit Mode tests first"; exit 4; }

if [ "$STEP" = install ] && [ ! -e "$BK/first/.done" ]; then
  cp --reflink=auto "$A/Scenes/AthenHill.unity" "$BK/first/AthenHill.before.unity" || exit 4
  touch "$BK/first/.done"
fi
if [ "$STEP" != verify ]; then
  cp --reflink=auto "$A/Scenes/AthenHill.unity" "$BK/scene-before-$STEP-$stamp.unity" || exit 4
  [ -e "$U/state.json" ] && { cp "$U/state.json" "$BK/state-before-$STEP-$stamp.json" || exit 4; }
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

LOG=$EV/$STEP-$stamp.log
run_capped unity 17G 3G timeout 3000 /home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity -batchmode -nographics \
  -projectPath "$P" -executeMethod "AthenHill.Editor.$NAME.RunBatch" -logFile "$LOG" --steps "$STEPS" 8>&-
rc=$?
grep -h "^$NAME\|error CS\|Shader error" "$LOG" | sort -u | cut -c1-1800

# exit 0 only with the step's own success line
last=${STEPS##*,}
if [ $rc = 0 ] && ! grep -q "^$NAME $last: " "$LOG"; then echo "no result line for $last"; rc=7; fi
echo "rc=$rc log=$LOG"
[ "$STEP" = verify ] || echo "scene backup=$BK/scene-before-$STEP-$stamp.unity"
exit $rc
