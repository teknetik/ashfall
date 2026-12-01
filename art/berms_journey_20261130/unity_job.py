"""Serial, capped Dawn Unity jobs. Retains logs, source scene and incidental settings."""
from pathlib import Path
import datetime
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
STATE = Path.home() / '.local/state/ward-programme/berms-journey-20261130'
SHARED = STATE.parent
EDITOR = Path.home() / 'Unity/Hub/Editor/6000.6.0f1/Editor/Unity'
KEEP = ROOT / 'art/ward_integration_20261129/unity/keep_settings.py'

def memory_profile(mode):
    if mode=='build' and os.environ.get('ATHEN_JOURNEY_LOW_RESIDENT')=='1':return (17,17,19)
    if mode=='build' and os.environ.get('ATHEN_JOURNEY_SCRIPTS_ONLY')=='1':return (12,14,14)
    compact=mode=='build' and os.environ.get('ATHEN_JOURNEY_COMPACT_BUILD')=='1'
    return (18,19,19) if compact else (16,18,18) if mode!='build' else (20,21,20)

def heavy_processes():
    found = []
    for p in Path('/proc').glob('[0-9]*'):
        try:
            exe = (p / 'exe').resolve(strict=True)
            if exe.name in ('Unity', 'AthenHill.x86_64', 'blender'):
                found.append((p.name, str(exe), (p / 'cgroup').read_text()))
        except (OSError, RuntimeError):
            pass
    return found

def reclaim_unity_segments(run):
    if heavy_processes():
        return
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if (p/'exe').resolve(strict=True).name == 'Unity.DataStore':
                return
        except (OSError, RuntimeError):
            pass
    removed=[]
    for pattern in ('udsMem*','sem.udsMem*'):
        for p in Path('/dev/shm').glob(pattern):
            stat=p.stat()
            if stat.st_uid==os.getuid():
                removed.append(dict(name=p.name,apparentBytes=stat.st_size,physicalBytes=stat.st_blocks*512))
                p.unlink()
    (run/'retired-stale-unity-segments.json').write_text(json.dumps(removed,indent=2))

def main():
    mode = sys.argv[1]
    assert mode in ('survey', 'install', 'verify', 'finish', 'prepare', 'repair', 'navigation', 'receiving', 'bindings', 'tests', 'build')
    key = 'journey-' + mode + '-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')
    run = STATE / key
    run.mkdir(parents=True)
    high,maximum,available=memory_profile(mode)
    (run/'memory-profile.json').write_text(json.dumps(dict(highGiB=high,maxGiB=maximum,requiredAvailableGiB=available),indent=2)+'\n')
    scope = ('ward-build-' if mode == 'build' else 'ward-unity-') + key + '.scope'
    command = ['systemd-run', '--user', '--scope', '--unit=' + scope,
               '-p', 'OOMPolicy=kill', '-p', 'RuntimeMaxSec=2400s', '-p', 'CPUQuota=400%',
               '-p', 'MemoryHigh=' + str(high)+'G',
               '-p', 'MemoryMax=' + str(maximum)+'G',
               '-p', 'MemorySwapMax=' + ('5G' if mode=='build' and os.environ.get('ATHEN_JOURNEY_LOW_RESIDENT')=='1' else '3G' if mode == 'build' else '2G'),
               sys.executable, str(Path(__file__).resolve()), '--inside', mode, key, scope, *sys.argv[2:]]
    print(json.dumps({'run': str(run), 'scope': scope}), flush=True)
    try:
        result = subprocess.run(command)
        (run/'wrapper-exit').write_text(str(result.returncode))
    finally:
        subprocess.run(['systemctl', '--user', 'kill', '--signal=SIGKILL', scope], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([sys.executable, str(KEEP), 'restore', key], check=True)
    sys.exit(result.returncode)

def inside():
    mode, key, scope = sys.argv[2:5]
    run = STATE / key
    assert scope in Path('/proc/self/cgroup').read_text()
    locks = []
    for name in ('blender-1.lock', 'unity.lock'):
        h = (SHARED / name).open('a')
        fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
        locks.append(h)
    subprocess.run(['systemctl', '--user', 'is-active', '--quiet', 'ward-watchdog.service'], check=True)
    assert not heavy_processes(), 'A user or another programme owns Unity/player/Blender. Job deferred.'
    reclaim_unity_segments(run)
    with (run / 'compile.log').open('w') as log:
        subprocess.run(['python3', 'unity/tools/compile_check.py'], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    deadline=time.monotonic()+60
    while True:
        available = int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))
        if available >= memory_profile(mode)[2]*1048576:
            break
        assert time.monotonic()<deadline,'Insufficient free RAM for capped job.'
        time.sleep(2)
    subprocess.run([sys.executable, str(KEEP), 'save', key], check=True)
    watcher = subprocess.Popen([sys.executable, str(ROOT / 'art/ward_integration_20261129/source/watch_owned_job.py'), scope])
    args = [str(EDITOR), '-batchmode', '-nographics', '-job-worker-count', '1', '-desiredWorkerCount', '1',
            '-standbyWorkerCount', '0', '-idleWorkerShutdownDelay', '1000',
            '-memorysetup-bucket-allocator-block-size=8388608', '-memorysetup-bucket-allocator-block-count=1',
            '-memorysetup-profiler-bucket-allocator-block-size=8388608', '-memorysetup-profiler-bucket-allocator-block-count=1',
            '-projectPath', str(ROOT / 'unity/AthenHill'), '-logFile', str(run / 'Editor.log')]
    if mode == 'build':
        # Documented session-only import mode; avoid a second Editor process
        # retaining imported content alongside a full scene-data rebuild.
        args += ['-refreshImportMode', 'InProcess']
    if mode == 'tests':
        args += ['-runTests', '-testPlatform', 'EditMode', '-testResults', str(run / 'tests.xml')]
        if len(sys.argv) > 5:
            args += ['-testFilter', sys.argv[5]]
        args = ['/usr/bin/bwrap', '--bind', '/', '/', '--dev', '/dev', '--bind', '/dev/shm', '/dev/shm',
                '--tmpfs', '/sys/class/hidraw', '--tmpfs', '/sys/bus/hid/devices', '--die-with-parent', '--'] + args
    else:
        args += ['-quit', '-executeMethod', 'AthenHill.Editor.BermsJourneyPass20261130.BuildMemoryCapped' if mode == 'build'
                 else 'AthenHill.Editor.BermsJourneyPass20261130.RunBatch']
        if mode != 'build':
            args += ['--steps', 'finish,repair,verify' if mode=='finish' else 'finish,navigation' if mode=='prepare' else 'repair,navigation' if mode=='repair' else 'receiving,verify' if mode=='receiving' else 'bindings,verify' if mode=='bindings' else mode]
    env = os.environ.copy()
    env.update(MALLOC_ARENA_MAX='2', SDL_JOYSTICK_DISABLE_UDEV='1', SDL_HIDAPI_JOYSTICK_DISABLE_UDEV='1')
    pressure = subprocess.Popen([sys.executable, str(ROOT/'art/berms_journey_20261130/watch_build.py'), scope, str(run)]) if mode=='build' else None
    try:
        result = subprocess.run(['timeout', '-k', '5', '2300', *args], cwd=ROOT, env=env)
        (run / 'editor-exit').write_text(str(result.returncode))
    finally:
        if pressure:
            pressure.terminate()
            pressure.wait()
        watcher.terminate()
        watcher.wait()
        subprocess.run([sys.executable, str(KEEP), 'restore', key], check=True)
    sys.exit(result.returncode)

if __name__ == '__main__':
    inside() if sys.argv[1] == '--inside' else main()
