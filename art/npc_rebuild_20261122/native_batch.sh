#!/usr/bin/env bash
# NPC rebuild native batch on batch-sh-npc22, one job at a time through the shared wrapper. native_batch.sh [steps...]
set -u; R=/home/teknetik/code/ao2; NC=~/.local/state/ward-programme/steady-hands-20261120/native_check.sh; cd "$R"
EXE=$R/unity/AthenHill/Builds/batch-sh-npc22/AthenHill.x86_64
BASE=$R/unity/AthenHill/Builds/batch-sh-playtest22b/AthenHill.x86_64
Q=$R/unity/evidence/npc_rebuild/20261122/${TAG:-final}; mkdir -p "$Q"
say(){ echo "$(date +%H:%M:%S) $*" | tee -a "$Q/batch.log"; }
for s in ${*:-review camera cityloop tutorial linnvoice npc_life home walkers ab}; do
  [ "$s" = cityloop ] || mkdir -p "$Q/$s"   # the city loop makes its own folder
  case $s in
    review)    $NC npc22-$s unity/tools/capture_npc_rebuild_native.py ATHEN_EXE=$EXE ATHEN_OUT=$Q/$s ;;
    walkers)   $NC npc22-$s unity/tools/capture_npc_walkers_native.py ATHEN_EXE=$EXE ATHEN_OUT=$Q/$s ;;
    cityloop)  $NC npc22-$s unity/evidence/hill/20260930/run_cityloop.py ATHEN_EXE=$EXE ATHEN_OUT=$Q/$s ;;
    tutorial)  $NC npc22-$s unity/tools/check_checkpoint.py ATHEN_EXE=$EXE ATHEN_CHECKPOINT_EVIDENCE=$Q/$s ATHEN_CHECKPOINT_RECORD=0 ;;
    linnvoice) $NC npc22-$s unity/tools/check_linn_voice_native.py ATHEN_EXE=$EXE ATHEN_OUT=$Q/$s ;;
    npc_life|camera) $NC npc22-$s unity/tools/check_showcase_$s.py ATHEN_EXE=$EXE ATHEN_OUT=$Q/$s ;;
    home)      $NC npc22-$s unity/tools/check_home_journal_native.py ATHEN_EXE=$EXE ATHEN_OUT=$Q/$s ;;
    ab)        $NC npc22-$s unity/tools/check_showcase_ab.py ATHEN_BASE_EXE=$BASE ATHEN_EXE=$EXE ATHEN_OUT=$Q/$s AB_ROUNDS=3 ;;
  esac
  say "$s rc=$?"
done
say "batch done"
