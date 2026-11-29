#!/usr/bin/env bash
set -euo pipefail
R=/home/teknetik/code/ao2
TASK=$R/art/ward_integration_20261129
W=/home/teknetik/.local/state/ward-programme
S=$W/integration-20261129
U=/home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity
mode=$1;steps=$2;key=$3
export WARD_JOB_MODE="$mode" WARD_JOB_STEPS="$steps"
cd "$R"
exec 7>"$W/blender-1.lock"; flock -w 1 7 || exit 92
exec 8>"$W/unity.lock"; flock -w 1 8 || exit 92
remaining=$(python3 - "$S/grant.json" <<'PY'
from pathlib import Path
import json,time,sys
g=json.load(open(sys.argv[1]));assert g['status']=='READY' and g['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
left=min(1800,int(g['endEpoch']-time.time())-12);assert left>60
for p in Path('/proc').glob('[0-9]*'):
 try:exe=str((p/'exe').resolve(strict=True))
 except (OSError,RuntimeError):continue
 if exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):raise SystemExit('Heavy app/user player already running: '+str(p))
jobmode=__import__('os').environ.get('WARD_JOB_MODE');jobsteps=__import__('os').environ.get('WARD_JOB_STEPS')
light=jobmode in ('r3','population') or (jobmode=='residents' and jobsteps=='verify')
minimum_kb=int((19.5 if jobmode=='build-capped' else 16 if light else 20)*1024*1024)
# A full build may wait for genuine headroom, without starting an Editor.
wait_seconds=max(0,min(600,int(g['endEpoch']-time.time())-420)) if jobmode in ('build','build-capped') else 30
for attempt in range(max(1,wait_seconds)):
 for proc in Path('/proc').glob('[0-9]*'):
  try:exe=str((proc/'exe').resolve(strict=True))
  except (OSError,RuntimeError):continue
  if exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):raise SystemExit('Heavy app/user player appeared during preflight '+str(proc))
 mem={k:int(v.split()[0]) for k,v in (l.split(':',1) for l in Path('/proc/meminfo').read_text().splitlines())}
 if mem['MemAvailable']>=minimum_kb:break
 time.sleep(1)
assert mem['MemAvailable']>=minimum_kb,('Insufficient available memory',minimum_kb,mem['MemAvailable'])
for p in Path('/proc').glob('[0-9]*'):
 try:exe=str((p/'exe').resolve(strict=True))
 except (OSError,RuntimeError):continue
 if exe.endswith(('/Editor/Unity','/AthenHill.x86_64','/blender')):raise SystemExit('Heavy app/user player appeared during memory gate: '+str(p))
left=min(1800,int(g['endEpoch']-time.time())-12);assert left>60
print(left)
PY
)
systemctl --user is-active --quiet ward-watchdog.service || exit 93
python3 "$TASK/unity/keep_settings.py" save "$key"
mkdir -p "$S/jobs" /home/teknetik/.cache/rh-build
export SDL_JOYSTICK_DISABLE_UDEV=1 SDL_HIDAPI_JOYSTICK_DISABLE_UDEV=1
export MALLOC_ARENA_MAX=2 TMPDIR=/home/teknetik/.cache/rh-build RH_SOURCE_OWNER=01a226de-33fd-7c02-acf9-882cff213173
flags=(-batchmode -nographics -quit -job-worker-count 1 -desiredWorkerCount 1 -standbyWorkerCount 0 -idleWorkerShutdownDelay 1000 -memorysetup-bucket-allocator-block-size=8388608 -memorysetup-bucket-allocator-block-count=1 -memorysetup-profiler-bucket-allocator-block-size=8388608 -memorysetup-profiler-bucket-allocator-block-count=1 -projectPath "$R/unity/AthenHill" -logFile "$S/jobs/$key.log")
case "$mode" in
 r3) case "$steps" in RoadHaulerR3Upgrade.ApplyBatch|RoadHaulerR3Upgrade.VerifyBatch|RoadHaulerSuspensionRepair20261129.ApplyBatch|RoadHaulerSuspensionRepair20261129.VerifyBatch|RoadHaulerSteeringReachRepair20261129.ApplyBatch|RoadHaulerSteeringReachRepair20261129.VerifyBatch);; *) exit 94;; esac; args=(-executeMethod "$steps");;
 pass) args=(-executeMethod RoadHaulerAuthor20261129.RunBatch --steps "$steps");;
 population) case "$steps" in export,verify|verify);; *) exit 94;; esac; args=(-executeMethod AthenHill.Editor.WardPopulation20261129.RunBatch --steps "$steps");;
 tests) clean=(); for flag in "${flags[@]}"; do [ "$flag" = -quit ] || clean+=("$flag"); done; flags=("${clean[@]}"); args=(-runTests -testPlatform EditMode -testResults "$TASK/review/focused-tests-$key.xml");;
 build|build-capped) args=(-executeMethod AthenHill.Editor.LinuxBuild.SerialDevelopment);;
 residents) args=(-executeMethod AthenHill.Editor.WardPopulationDelivery20261129.RunBatch --steps "$steps" --population "${WARD_BUILD_POPULATION:-50}");;
 *) exit 94;;
esac
printf '%s UNITY_START unit=%s supervisor=%s mode=%s steps=%s timeout=%ss\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$$" "$mode" "$steps" "$remaining" >> "$TASK/review/session.log"
python3 "$TASK/source/watch_owned_job.py" "$RH_UNIT" 7>&- 8>&- &
watcher=$!
memwatch=
if [ "$mode" = build-capped ] || [ "$mode" = build ]; then python3 "$TASK/unity/watch_build_memory.py" "$RH_UNIT" "$key" 7>&- 8>&- & memwatch=$!; fi
set +e
timeout --signal=TERM --kill-after=5 "$remaining" "$U" "${flags[@]}" "${args[@]}" 7>&- 8>&-
rc=$?
kill "$watcher" ${memwatch:-} >/dev/null 2>&1; wait "$watcher" ${memwatch:-} >/dev/null 2>&1
set -e
python3 "$TASK/unity/keep_settings.py" restore "$key"
printf '%s UNITY_CLOSED unit=%s rc=%s\n' "$(date -u --iso-8601=seconds)" "$RH_UNIT" "$rc" >> "$TASK/review/session.log"
python3 - "$TASK" "$key" "$rc" <<'PY'
import json,sys,datetime,os
from pathlib import Path
root,key,rc=sys.argv[1:]
Path(root,'review','unity-'+key+'-exit.json').write_text(json.dumps({'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'unit':os.environ['RH_UNIT'],'key':key,'childExitCode':int(rc)},indent=2))
PY
exit "$rc"
