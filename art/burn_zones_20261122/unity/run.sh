#!/usr/bin/env bash
# Burn zones Unity runner for this checkout (one job at a time, shared lock, memory capped, never while Carl plays a build).
#   run.sh tests TAG | steps TAG assets,install,verify | build NAME
set -u
H=$(cd "$(dirname "$0")/.." && pwd); R=$(cd "$H/../.." && pwd); cd "$R"
W=$HOME/.local/state/ward-programme; U=$HOME/Unity/Hub/Editor/6000.6.0f1/Editor/Unity
EV=$R/unity/evidence/burn_zones/20261122; mkdir -p "$EV"
. "$W/lib.sh"; . "$W/showcase-phase2-20261120/lib2.sh"
MODE=${1:?tests|steps|build}; TAG=${2:?tag}; STEPS=${3:-}
LOG=$EV/$MODE-$TAG.log
busy() { local d; for d in /proc/[0-9]*; do case "$(readlink "$d/exe" 2>/dev/null)" in */Editor/Unity) return 0;; esac; done; return 1; }
python3 unity/tools/compile_check.py >/dev/null || { echo "does not compile"; python3 unity/tools/compile_check.py | grep error | head; exit 90; }
pgrep -f 'ward-programme/watchdog.sh' >/dev/null || systemd-run --user --unit=ward-watchdog --collect bash "$W/watchdog.sh" >/dev/null 2>&1
wait_for_user_player "burnzones $MODE"
NEED=8; MAXSWAP=99
if [ "$MODE" = build ]; then
  # a build needs the room an agent's Blender job would take, and its own swap on top of the desktop's must stay
  # under the watchdog's 27 GB line (killed there 22 Nov 17:39). Lock order: blender, then unity.
  exec 7>"$W/blender-1.lock"; flock -w 5400 7 || { echo "blender slot timeout"; exit 92; }
  NEED=15; MAXSWAP=16; P2_HIGH=${P2_HIGH:-15G}; P2_SWAP=${P2_SWAP:-10G}
fi
exec 8>"$W/unity.lock"; flock -w 5400 8 || { echo "lock timeout"; exit 92; }
for i in $(seq 1 240); do
  avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
  swap=$(awk '/SwapTotal/{t=$2} /SwapFree/{f=$2} END{print int((t-f)/1048576)}' /proc/meminfo)
  ! busy && [ "$avail" -ge "$NEED" ] && [ "$swap" -le "$MAXSWAP" ] && break
  [ "$i" = 240 ] && { echo "never clear (available ${avail} GB, swap ${swap} GB)"; exit 93; }
  sleep 10
done
PS=unity/AthenHill/ProjectSettings/ProjectSettings.asset; URP=unity/AthenHill/Assets/Settings/UniversalRenderPipelineGlobalSettings.asset
keep=$(mktemp -d); cp "$PS" "$keep/ps"; cp "$URP" "$keep/urp"
case $MODE in
  tests) args=(-nographics -runTests -testPlatform EditMode -testResults "$EV/editmode-$TAG.xml");;
  steps) cp --reflink=auto unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity "$W/burnzones-20261122/scene-before-$TAG.unity"
         args=(-nographics -executeMethod "AthenHill.Editor.${PASS:-BurnZonesPass20261122}.RunBatch" --steps "$STEPS");;
  build) args=(-nographics -quit -job-worker-count 4 -executeMethod AthenHill.Editor.HudArtImporter.BuildDevelopment);;
  *) exit 2;;
esac
eval "$(declare -f run_capped | sed -e 's/^run_capped /run_high /' -e 's/-p MemoryMax=/-p MemoryHigh='"${P2_HIGH:-12G}"' -p MemoryMax=/')"
run_high unity "${P2_MAX:-20G}" "${P2_SWAP:-8G}" timeout 5400 "$U" -batchmode -projectPath unity/AthenHill -logFile "$LOG" "${args[@]}" 7>&- 8>&-
rc=$?
cmp -s "$keep/ps" "$PS" || { cp "$keep/ps" "$PS"; echo "put ProjectSettings back"; }
cmp -s "$keep/urp" "$URP" || { cp "$keep/urp" "$URP"; echo "put URP global settings back"; }
case $MODE in
  tests) python3 - "$EV/editmode-$TAG.xml" <<'P'
import sys, xml.etree.ElementTree as ET
try: r = ET.parse(sys.argv[1]).getroot()
except Exception as e: print('no results', e); sys.exit()
print('editmode', *[f"{k}={r.get(k)}" for k in ('result', 'total', 'passed', 'failed')])
for t in r.iter('test-case'):
    if t.get('result') == 'Failed':
        m = t.find('failure/message'); print('  FAILED', t.get('fullname'), ((m.text or '') if m is not None else '')[:400].replace('\n', ' '))
P
  ;;
  steps) grep -a '^\[BermsCables\]\|^\[WashCrane\]\|^\[BurnZones\]\|^[A-Za-z.]*Exception' "$LOG" | sort -u | head -90;;
  build) grep -a -E 'Build Finished, Result|BuildFailedException|City sources changed|Suspected crash in FXC' "$LOG" | head -3
         if grep -aq 'Result: Success' "$LOG"; then
           B=unity/AthenHill/Builds; rm -rf "$B/batch-$TAG.new"; cp -a --reflink=auto "$B/LinuxDevelopment" "$B/batch-$TAG.new"
           rm -rf "$B/batch-$TAG"; mv "$B/batch-$TAG.new" "$B/batch-$TAG"; echo "copy: $B/batch-$TAG"
         fi;;
esac
grep -a -E 'error CS|Shader error|Unable to parse' "$LOG" | sort -u | head -12
echo "rc=$rc log=$LOG"; [ "$rc" = 137 ] && { echo "killed:"; tail -1 "$W/watchdog.log"; }
exit $rc
