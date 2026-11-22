#!/usr/bin/env bash
# Ward clutter (SimReady props + sandbag swap):  install.sh install | verify | rollback
# Waits for any other Editor, holds the shared Unity lock, backs the scene up inside the lock, puts back the define
# Unity drops from ProjectSettings on batch runs.
set -u
H=$(cd "$(dirname "$0")/.." && pwd); R=$(cd "$H/../.." && pwd); cd "$R"
A=unity/AthenHill/Assets/AthenHill; W=~/.local/state/ward-programme
EV=$R/unity/evidence/ward_clutter/20261122; mkdir -p "$EV" "$H/rollback"
STEP=${1:?install|verify|rollback}; case $STEP in install) S=assets,install,verify;; verify|rollback) S=$STEP;; *) exit 2;; esac
if [ "$STEP" = install ]; then
  (cd "$H" && python3 -B prepare.py) || exit 1
  mkdir -p "$A/Art/WardClutter/Models"
  for k in $(cd "$H" && python3 -B -c 'from picks import PICKS; print(" ".join(PICKS))'); do
    cmp -s "$H/build/$k/$k.glb" "$A/Art/WardClutter/Models/$k.glb" || cp "$H/build/$k/$k.glb" "$A/Art/WardClutter/Models/$k.glb" || exit 1
  done
  for k in A B; do
    f=$R/art/sandbag_rework_20261122/build/SR_Barrier$k.glb
    cmp -s "$f" "$A/Art/WardClutter/Models/SR_Barrier$k.glb" || cp "$f" "$A/Art/WardClutter/Models/" || exit 1
  done
fi
busy() { local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) return 0;; esac; done; return 1; }
for i in $(seq 1 240); do ! busy && python3 unity/tools/compile_check.py >/dev/null 2>&1 && break; [ "$i" = 240 ] && { echo "Editor/compile never clear"; exit 90; }; sleep 5; done
PS=unity/AthenHill/ProjectSettings/ProjectSettings.asset
exec 8>"$W/unity.lock"; flock -w 5400 8 || { echo "lock timeout"; exit 92; }
stamp=$(date +%H%M%S); before=$(mktemp); cp "$PS" "$before"
cp --reflink=auto "$A/Scenes/AthenHill.unity" "$H/rollback/scene-before-$STEP-$stamp.unity"
. "$W/lib.sh"
LOG=$EV/$STEP-$stamp.log
run_capped unity 17G 3G timeout 3000 /home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity -batchmode -nographics \
  -projectPath unity/AthenHill -executeMethod AthenHill.Editor.WardClutterPass20261122.RunBatch -logFile "$LOG" --steps "$S" 8>&-
rc=$?
if ! cmp -s "$before" "$PS"; then
  other=$(diff "$before" "$PS" | grep '^[<>]' | grep -v 'SENTIS_ANALYTICS_ENABLED\|^> *Standalone: ')
  [ -z "$other" ] && { cp "$before" "$PS"; echo "restored dropped define"; } || { echo "ProjectSettings changed:"; echo "$other"; }
fi
rm -f "$before"
grep -h '^WardClutterPass20261122\|error CS\|^[A-Za-z.]*Exception:' "$LOG" | sort -u | cut -c1-1500
echo "rc=$rc log=$LOG scene-backup=$H/rollback/scene-before-$STEP-$stamp.unity"
exit $rc
