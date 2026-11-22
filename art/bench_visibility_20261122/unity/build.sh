#!/usr/bin/env bash
# The player for this pass, once the Editor and the compile are free.   build.sh NAME (sh-...)
set -u
R=$(cd "$(dirname "$0")/../../.." && pwd); cd "$R"
for _ in $(seq 1 240); do
  busy=0; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) busy=1;; esac; done
  [ $busy = 0 ] && python3 unity/tools/compile_check.py >/dev/null 2>&1 && exec env P2_MAX=20G bash ~/.local/state/ward-programme/steady-hands-20261120/build_to.sh "${1:?name}"
  sleep 5
done
echo "the Editor or the compile never came free"; exit 90
