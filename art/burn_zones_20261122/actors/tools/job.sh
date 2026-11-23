#!/usr/bin/env bash
# One Blender job in the shared slot, survivable across 180 s shell limits: job.sh LABEL script.py [args...] starts it and
# waits up to 170 s; job.sh LABEL (alone) keeps waiting for it. Log: build/logs/LABEL.log, exit code: LABEL.rc
set -u
A="$(cd "$(dirname "$0")/.." && pwd)"; L="$A/build/logs"; mkdir -p "$L"; n="$1"; shift
if [ $# -gt 0 ]; then
  s="$1"; shift; rm -f "$L/$n.rc"
  setsid nohup bash -c '"$@"; echo $? > '"'$L/$n.rc'" _ \
    ~/.local/state/ward-programme/showcase-phase2-20261120/blender.sh "$A/tools/$s" -- "$@" > "$L/$n.log" 2>&1 < /dev/null &
fi
for _ in $(seq 1 85); do
  if [ -f "$L/$n.rc" ]; then echo "$n: exit $(cat "$L/$n.rc")"; grep -E "OK |Error|error:|Traceback" "$L/$n.log" | grep -v ALSOFT | head -5; exit; fi
  sleep 2
done
echo "$n: still running or waiting for the slot"
