#!/usr/bin/env bash
# Overnight round on one build: install + build, every burn-zone phase, the regressions, then the cost A/B against the
# same tree with the burn zones toggled off. overnight.sh NAME
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); cd "$R"
NAME=${1:?build name}; EV=$R/unity/evidence/burn_zones/20261122
echo "## ship $(date +%T)"; bash $H/ship.sh $NAME 2>&1 | tail -3
[ -x unity/AthenHill/Builds/batch-$NAME/AthenHill.x86_64 ] || { echo "no build"; exit 3; }
E2=$EV/check-$NAME-$(date +%H%M%S); echo "## burn $E2 $(date +%T)"
bash $H/native.sh batch-$NAME $NAME-all unity/tools/check_burn_zones.py ATHEN_BURN_EVIDENCE=$E2 ATHEN_BURN_ONLY=salvage,hazards,stakes,threats,look | grep -aE "^FAIL|BURN ZONES|rc="
echo "## regress $(date +%T)"; bash $H/regress.sh batch-$NAME $NAME cityloop tutorial expanse gunners enemies rifle 2>&1 | grep -aE "^FAIL|== |PASS -|FAIL -"
echo "## zones off build $(date +%T)"
bash $H/run.sh steps off-$NAME toggle:off 2>&1 | tail -2
bash $H/run.sh build ${NAME}off 2>&1 | tail -3
echo "## zones back on $(date +%T)"
bash $H/run.sh steps on-$NAME toggle:on,verify 2>&1 | tail -3
if [ -x unity/AthenHill/Builds/batch-${NAME}off/AthenHill.x86_64 ]; then
  echo "## ab $(date +%T)"
  bash $H/native.sh batch-$NAME $NAME-ab unity/tools/check_showcase_ab.py ATHEN_BASE_EXE=$R/unity/AthenHill/Builds/batch-${NAME}off/AthenHill.x86_64 \
    ATHEN_OUT=$EV/ab-$NAME AB_ROUNDS=3 AB_SPOTS=bz_cinderline_gate_side@255,bz_bloomworks_trail_side@239 | grep -aE "^AB|FAIL|rc="
fi
echo "## overnight finished $(date +%T)"
