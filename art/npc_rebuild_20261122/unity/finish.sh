#!/usr/bin/env bash
# The last install round: Brann and Rell, arms, verify, player build. Each step waits its turn; stops at a failure.
cd "$(dirname "$0")/../../.."; H=art/npc_rebuild_20261122; U=$H/unity; P=~/.local/state/ward-programme/steady-hands-20261120
step() { local n=$1; shift; "$U/guard.sh" "$@" > "$U/logs/finish-$n.out" 2>&1; local rc=$?; echo "$(date +%T) $n rc=$rc"; [ $rc = 0 ] || exit 1; }
step install "$U/install.sh" build brann,rell
step arms "$U/arms_guarded.sh"
step verify "$U/install.sh" verify
step player env P2_MAX=20G "$P/build_to.sh" sh-npc22
echo FINISH DONE
