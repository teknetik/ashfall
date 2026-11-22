#!/usr/bin/env bash
# Native batch for the clutter pass, one job at a time through the shared wrapper.   native_batch.sh BUILD TAG steps...
set -u
R=$(cd "$(dirname "$0")/../../.." && pwd); cd "$R"
NC=~/.local/state/ward-programme/steady-hands-20261120/native_check.sh
B=$1; TAG=$2; shift 2
EXE=$R/unity/AthenHill/Builds/$B/AthenHill.x86_64; BASE=$R/unity/AthenHill/Builds/batch-sh-npc22/AthenHill.x86_64
Q=$R/unity/evidence/ward_clutter/20261122/native/$TAG; mkdir -p "$Q"
for s in "$@"; do
  O=$Q/$s; [ -e "$O" ] && mv "$O" "$O.old-$(date +%H%M%S)"
  n=clutter-$TAG-$s
  case $s in
    cityloop) $NC $n unity/evidence/hill/20260930/run_cityloop.py ATHEN_EXE=$EXE ATHEN_OUT=$O ;;
    tutorial) mkdir -p "$O"; $NC $n unity/tools/check_checkpoint.py ATHEN_EXE=$EXE ATHEN_CHECKPOINT_EVIDENCE=$O ATHEN_CHECKPOINT_RECORD=0 ;;
    rifle) $NC $n unity/tools/check_rifle_quest.py ATHEN_EXE=$EXE ATHEN_RIFLE_EVIDENCE=$O ;;
    expanse) mkdir -p "$O"; $NC $n unity/tools/check_berms_expanse.py ATHEN_EXE=$EXE ATHEN_EXPANSE_EVIDENCE=$O ;;
    gunners*) $NC $n unity/tools/check_gunner_separation.py ATHEN_EXE=$EXE ATHEN_GUNNER_EVIDENCE=$O ;;
    enemies*) $NC $n unity/tools/check_next_level_enemies.py ATHEN_EXE=$EXE ATHEN_NEXTLEVEL_EVIDENCE=$O ;;
    npc_life) $NC $n unity/tools/check_showcase_npc_life.py ATHEN_EXE=$EXE ATHEN_OUT=$O ;;
    barrels) $NC $n unity/tools/check_gate_barrels.py ATHEN_EXE=$EXE ATHEN_OUT=$O ;;
    ab) $NC $n unity/tools/check_showcase_ab.py ATHEN_BASE_EXE=$BASE ATHEN_EXE=$EXE ATHEN_OUT=$O AB_ROUNDS=3 ;;
    *) echo "unknown step $s"; continue ;;
  esac
  echo "$(date +%H:%M:%S) $s rc=$?" | tee -a "$Q/batch.log"
done
