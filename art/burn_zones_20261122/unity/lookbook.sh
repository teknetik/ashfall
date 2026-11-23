#!/usr/bin/env bash
# Lookbook of the burn-zone review cameras, six to a launch. lookbook.sh BUILD TAG [hours]
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
BUILD=${1:?build}; TAG=${2:?tag}; HOURS_=${3:-13,20.5}
EV=$R/unity/evidence/burn_zones/20261122/lookbook-$TAG; mkdir -p "$EV"
cams=(cinder_from_gate cinder_entry cinder_line cinder_hall cinder_gantry cinder_seep cinder_stack cinder_west
      bloom_from_trail bloom_entry bloom_vat bloom_core bloom_catwalk bloom_tanks bloom_cut bloom_camp)
rc=0
for ((i=0; i<${#cams[@]}; i+=6)); do
  part=("${cams[@]:i:6}"); list=$(printf 'cam_bz_%s,' "${part[@]}")
  bash "$H/native.sh" "$BUILD" "lookbook-$TAG-$i" unity/tools/lookbook.py -- "$EV/part$i" --cams "${list%,}" --hours "$HOURS_" --exe "$R/unity/AthenHill/Builds/$BUILD/AthenHill.x86_64" --profile 6 || rc=$?
done
exit $rc
