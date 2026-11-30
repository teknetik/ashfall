"""Exchange a qualified combined player with the normal path and verify every file."""
from pathlib import Path
import ctypes
import datetime
import fcntl
import json
import os
import subprocess
import sys

ROOT=Path('/home/teknetik/code/ao2')
WARD=Path.home()/'.local/state/ward-programme'
REVIEW=ROOT/'unity/evidence/combined_delivery/20261130'
sys.path.insert(0,str(ROOT/'art/ward_integration_20261129/source'))
from player_manifest import manifest
candidate=ROOT/'unity/AthenHill/Builds/LinuxDevelopment'
normal=ROOT/'unity/AthenHill/Builds/batch-final-20261127'
def no_apps():
    for p in Path('/proc').glob('[0-9]*'):
        try:exe=(p/'exe').resolve(strict=True)
        except (OSError,RuntimeError):continue
        assert exe.name not in ('Unity','AthenHill.x86_64','blender'),(p.name,str(exe))
def exchange():
    libc=ctypes.CDLL(None,use_errno=True)
    fn=libc.renameat2;fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(candidate),-100,os.fsencode(normal),2):raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
    fd=os.open(normal.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
assert len(sys.argv)==2,'Expected passing combined resident native report'
result_path=Path(sys.argv[1]);result=json.loads(result_path.read_text())
assert result.get('passed') is True and not result.get('error') and not result.get('couldNot')
assert all(row['passed'] for row in result['checks'])
qualification=json.loads((result_path.parent/'qualification-exit.json').read_text())
assert qualification['exitCode']==0 and qualification['runtimeIssues']==0 and qualification['logs']>0
release=json.loads((result_path.parent/'release-observation.json').read_text())
assert release['noHeavyApps'] and release['bothLocksAcquiredTogether'] and release['watchdogActive']
tests=json.loads((REVIEW/'editmode-result.json').read_text());assert tests['passed'] and tests['editorExit']==0
expected=json.loads((REVIEW/'candidate-package.json').read_text())
previous=json.loads((REVIEW/'normal-before-package.json').read_text())
locks=[]
try:
    for name in ('blender-1.lock','unity.lock'):
        f=(WARD/name).open('a');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
    no_apps();subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
    assert manifest(normal)['entries']==previous['entries'],'Previous normal changed'
    recovery=WARD/'combined-20261130/recovery/resident-player-before'
    assert manifest(recovery)['entries']==previous['entries'],'Resident rollback changed'
    for path,record in [
        (WARD/'integration-20261129/recovery/r3-grip1-1838/player',ROOT/'unity/evidence/resident_repair/20261130/normal-before-package.json'),
        (WARD/'road-hauler-20261129/installed-ground-r5-before-hauler',ROOT/'unity/evidence/resident_repair/20261130/ground-rollback-package.json')]:
        assert manifest(path)['entries']==json.loads(record.read_text())['entries'],str(path)
    assert manifest(candidate)['entries']==expected['entries'],'Combined candidate changed'
    no_apps();exchange()
    try:
        installed=manifest(normal);assert installed['entries']==expected['entries'],'New normal differs'
        assert manifest(candidate)['entries']==previous['entries'],'Exchanged old normal differs'
    except BaseException:
        no_apps();exchange();raise
    (REVIEW/'normal-installed-package.json').write_text(json.dumps(installed,indent=2)+'\n')
    record=dict(passed=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),operation='Atomic renameat2 exchange, fsync, complete byte/mode/link verification before and after',installed=str(normal),files=installed['files'],bytes=installed['bytes'],previousNormalNowAt=str(candidate),residentRollback=str(recovery),extendedInstalledGameplay='PENDING: Pip, workshop and final normal smoke run against this exact installed package')
    (REVIEW/'normal-promotion.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))
finally:
    for f in reversed(locks):f.close()
