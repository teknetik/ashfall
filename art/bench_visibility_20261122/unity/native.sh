#!/usr/bin/env bash
# One native check of this pass, once no Editor is running.   native.sh TAG SCRIPT BUILD [ENV=VALUE ...]
set -u
R=$(cd "$(dirname "$0")/../../.." && pwd); cd "$R"
TAG=$1; SCRIPT=$2; BUILD=$3; shift 3
for _ in $(seq 1 240); do
  busy=0; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) busy=1;; esac; done
  [ $busy = 0 ] && exec bash ~/.local/state/ward-programme/steady-hands-20261120/native_check.sh "bench-vis-$TAG" "$SCRIPT" "ATHEN_EXE=$R/unity/AthenHill/Builds/$BUILD/AthenHill.x86_64" "ATHEN_OUT=$R/unity/evidence/bench_visibility/20261122/$TAG" "$@"
  sleep 5
done
echo "the Editor never came free"; exit 90
