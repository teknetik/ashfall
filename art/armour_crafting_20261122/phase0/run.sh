#!/usr/bin/env bash
# Phase 0, one step at a time through the shared locks:  run.sh apply | tests | build | native
# apply refuses while a Unity/native job holds the lock. build keeps the previous LinuxDevelopment beside it.
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
W=~/.local/state/ward-programme; S=$W/steady-hands-20261120
GUARD=$R/art/npc_rebuild_20261122/unity/guard.sh
EV=$R/unity/evidence/armour_crafting/20261122; mkdir -p "$EV"
B=unity/AthenHill/Builds
case "${1:-}" in
apply)
  exec 8>>"$W/unity.lock"; flock -n 8 || { echo "Unity lock held: not applying"; exit 92; }
  python3 -B "$H/apply.py" && python3 unity/tools/compile_check.py ;;
tests)
  "$GUARD" bash "$S/seq.sh" tests armour-p0; rc=$?
  cp "unity/evidence/steady_hands/20261120/editmode-armour-p0.summary" "$EV/" && cat "$EV/editmode-armour-p0.summary"
  exit $rc ;;
build)
  [ -e "$B/LinuxDevelopment-before-armour22" ] || cp -a --reflink=auto "$B/LinuxDevelopment" "$B/LinuxDevelopment-before-armour22"
  bash "$S/build_gated_tight.sh" sh-armour22 13 17 ;;
native)
  EXE=$R/$B/batch-sh-armour22/AthenHill.x86_64; NC=$S/native_check.sh
  mkdir -p "$EV/economy" "$EV/tutorial"
  "$NC" armour-economy unity/tools/check_armour_economy_native.py ATHEN_EXE="$EXE" ATHEN_OUT="$EV/economy"; a=$?
  "$NC" armour-cityloop unity/evidence/hill/20260930/run_cityloop.py ATHEN_EXE="$EXE" ATHEN_OUT="$EV/cityloop"; b=$?
  "$NC" armour-tutorial unity/tools/check_checkpoint.py ATHEN_EXE="$EXE" ATHEN_CHECKPOINT_EVIDENCE="$EV/tutorial" ATHEN_CHECKPOINT_RECORD=0; c=$?
  echo "economy rc=$a cityloop rc=$b tutorial rc=$c"; [ $((a+b+c)) = 0 ] ;;
*) sed -n 2,3p "$0"; exit 2 ;;
esac
