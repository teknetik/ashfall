#!/usr/bin/env bash
# Player caches are never seeded from another checkout (22 Nov 2026). Unity reused droid prefabs serialised for the
# main checkout's FeralDroid (no `organic` field) and the player read every later field 4 bytes out: a garbage array
# length in FeralDroid::rotors and 12 GB allocated in 9 seconds (found with loadstack.sh + whichclass.py).
# This script now only makes the next build a clean one, and frees DataStore's leaked shm segment.
set -u
R=$(cd "$(dirname "$0")/../../.." && pwd); D=$R/unity/AthenHill; W=$HOME/.local/state/ward-programme
case "$R" in /home/teknetik/code/ao2-burnzones) ;; *) echo "only for the burn zones checkout"; exit 2;; esac
exec 8>"$W/unity.lock"; flock -w 1800 8 || { echo "lock timeout"; exit 92; }
for p in /proc/[0-9]*; do
  case "$(readlink "$p/exe" 2>/dev/null)" in */Editor/Unity) echo "an Editor is running; nothing changed"; exit 3;; esac
done
for f in /dev/shm/udsMem*; do
  [ -O "$f" ] || continue
  n=$(basename "$f"); used=0
  for p in /proc/[0-9]*; do grep -qs "$n" "$p/maps" 2>/dev/null && { used=1; break; }; done
  [ $used = 0 ] && { rm -f "$f" "/dev/shm/sem.$n"* && echo "freed leaked $n"; }
done
for rel in Library/PlayerDataCache Library/BuildPlayerData Builds/LinuxDevelopment; do
  [ -d "$D/$rel" ] && rm -rf "$D/$rel" && echo "cleared $rel"
done
exit 0
