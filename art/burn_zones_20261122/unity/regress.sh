#!/usr/bin/env bash
# The existing native checks the burn zones could break. regress.sh BUILD TAG [names...]
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
BUILD=${1:?build}; TAG=${2:?tag}; shift 2
EV=$R/unity/evidence/burn_zones/20261122/regress-$TAG; mkdir -p "$EV"
run() { bash "$H/native.sh" "$BUILD" "$TAG-$1" "$2" "${@:3}" | tail -4; echo "== $1 rc=${PIPESTATUS[0]}"; }
want() { [ ${#names[@]} = 0 ] || [[ " ${names[*]} " == *" $1 "* ]]; }
names=("$@")
want cityloop && run cityloop art/burn_zones_20261122/unity/run_cityloop.py ATHEN_OUT="$EV/cityloop"
want tutorial && { mkdir -p "$EV/tutorial"; run tutorial unity/tools/check_checkpoint.py ATHEN_CHECKPOINT_EVIDENCE="$EV/tutorial" ATHEN_CHECKPOINT_RECORD=0; }
want expanse && mkdir -p "$EV/expanse" && run expanse unity/tools/check_berms_expanse.py ATHEN_EXPANSE_EVIDENCE="$EV/expanse"
want gunners && run gunners unity/tools/check_gunner_separation.py ATHEN_GUNNER_EVIDENCE="$EV/gunners"
want enemies && run enemies unity/tools/check_next_level_enemies.py ATHEN_NEXTLEVEL_EVIDENCE="$EV/enemies"
want rifle && run rifle unity/tools/check_rifle_quest.py ATHEN_RIFLE_EVIDENCE="$EV/rifle"
if [ -n "${BASE_BUILD:-}" ] && want ab; then
  # a build name in this checkout, or an absolute build folder
  case $BASE_BUILD in /*) base=$BASE_BUILD/AthenHill.x86_64;; *) base=$R/unity/AthenHill/Builds/$BASE_BUILD/AthenHill.x86_64;; esac
  run ab unity/tools/check_showcase_ab.py ATHEN_BASE_EXE="$base" ATHEN_OUT="$EV/ab" AB_ROUNDS=3
fi
exit 0
