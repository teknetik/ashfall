"""One detached, capped Editor with in-scope lock ownership and user-player priority."""
import datetime
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path('/home/teknetik/code/ao2')
STATE=Path.home()/'.local/state/ward-programme/combined-20261130'
SHARED=STATE.parent
KEEP=ROOT/'art/ward_integration_20261129/unity/keep_settings.py'
EDITOR='/home/teknetik/Unity/Hub/Editor/6000.6.0f1/Editor/Unity'

def preflight(mode):
    grant=json.loads((STATE/'grant.json').read_text())
    assert grant['status']=='READY' and grant['bootId']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert grant['startEpoch']<=time.time()<grant['endEpoch']-30
    subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
    for proc in Path('/proc').glob('[0-9]*'):
        try:exe=(proc/'exe').resolve(strict=True)
        except (OSError,RuntimeError):continue
        assert exe.name not in ('Unity','AthenHill.x86_64','blender'),(proc.name,str(exe))
    available=int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')))
    assert available>=(20 if mode in ('build','tests') else 18)*1048576,available
    return min(1800,int(grant['endEpoch']-time.time())-12)

if sys.argv[1]=='cleanup':
    scope,key=sys.argv[2:]
    assert scope.startswith(('ward-unity-combined-','ward-build-combined-'))
    subprocess.run(['systemctl','--user','kill','--signal=SIGKILL',scope],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    locks=[]
    acquired=True
    for name in ('blender-1.lock','unity.lock'):
        handle=(SHARED/name).open('a')
        try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:acquired=False;handle.close();break
        locks.append(handle)
    removed=[]
    if acquired:
        subprocess.run(['python3',str(KEEP),'restore',key],check=True)
        occupied=False
        for proc in Path('/proc').glob('[0-9]*'):
            try:exe=(proc/'exe').resolve(strict=True)
            except (OSError,RuntimeError):continue
            if exe.name in ('Unity','Unity.DataStore','AthenHill.x86_64'):occupied=True
        if not occupied:
            # Same programme cleanup as the prior integration wrapper: Unity's
            # exited DataStore leaves user-owned sparse shared-memory segments.
            for pattern in ('udsMem*','sem.udsMem*'):
                for item in Path('/dev/shm').glob(pattern):
                    if item.stat().st_uid==os.getuid():
                        removed.append(dict(name=item.name,bytes=item.stat().st_size));item.unlink()
    (STATE/'jobs'/key/'closed.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':scope,'locksAcquiredTogether':acquired,'secondRestoreDeferredToAvoidForeignJob':not acquired,'removedStaleUnitySegments':removed}))
    sys.exit(0)

if sys.argv[1]=='dispatch':
    # Keep the service's main process outside the scope for its full lifetime.
    result=subprocess.run(sys.argv[2:])
    sys.exit(result.returncode)

if sys.argv[1]=='supervise':
    mode,key,scope=sys.argv[2:];run=STATE/'jobs'/key
    assert scope in Path('/proc/self/cgroup').read_text()
    locks=[]
    for name in ('blender-1.lock','unity.lock'):
        handle=(SHARED/name).open('a');fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(handle)
    limit=preflight(mode)
    subprocess.run(['python3',str(KEEP),'save',key],check=True)
    with (run/'compile.log').open('w') as log:
        subprocess.run(['python3','unity/tools/compile_check.py'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    if mode in ('build','tests'):
        consecutive=0;deadline=time.monotonic()+60
        while time.monotonic()<deadline:
            try:limit=preflight(mode);consecutive+=1
            except AssertionError as error:
                if len(error.args)!=1 or not isinstance(error.args[0],int):raise
                consecutive=0
            if consecutive==3:break
            time.sleep(2)
        assert consecutive==3,'Unchanged 20GiB build gate did not qualify after compile'
    limit=preflight(mode)
    watcher=subprocess.Popen(['python3',str(ROOT/'art/ward_integration_20261129/source/watch_owned_job.py'),scope])
    args=[EDITOR,'-batchmode','-nographics','-job-worker-count','1','-desiredWorkerCount','1','-standbyWorkerCount','0','-idleWorkerShutdownDelay','1000','-memorysetup-bucket-allocator-block-size=8388608','-memorysetup-bucket-allocator-block-count=1','-memorysetup-profiler-bucket-allocator-block-size=8388608','-memorysetup-profiler-bucket-allocator-block-count=1','-projectPath',str(ROOT/'unity/AthenHill'),'-logFile',str(run/'Editor.log')]
    if mode=='tests':
        args+=['-runTests','-testPlatform','EditMode','-testResults',str(run/'tests.xml')]
        args=['/usr/bin/bwrap','--bind','/','/','--dev','/dev','--bind','/dev/shm','/dev/shm','--tmpfs','/sys/class/hidraw','--tmpfs','/sys/bus/hid/devices','--die-with-parent','--']+args
    else:
        method='AthenHill.Editor.LinuxBuild.SerialDevelopment' if mode=='build' else 'AthenHill.Editor.CombinedPeople20261130.RunBatch'
        args+=['-quit','-executeMethod',method]
        if mode!='build':args+=['--steps',('import,prefabs,install,verify' if mode=='author' else 'install,verify' if mode=='finish' else mode)]
    env=os.environ.copy();env.update(MALLOC_ARENA_MAX='2',SDL_JOYSTICK_DISABLE_UDEV='1',SDL_HIDAPI_JOYSTICK_DISABLE_UDEV='1',RH_SOURCE_OWNER='01a226de-33fd-7c02-acf9-882cff213173')
    try:
        result=subprocess.run(['timeout','-k','4',str(limit)]+args,cwd=ROOT,env=env)
        (run/'editor-exit').write_text(str(result.returncode))
        group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
        (run/'resource-usage.json').write_text(json.dumps({name:(group/name).read_text() for name in ['memory.current','memory.peak','memory.swap.peak','memory.events'] if (group/name).exists()},indent=2))
    finally:
        watcher.terminate();watcher.wait()
        subprocess.run(['python3',str(KEEP),'restore',key],check=True)
    sys.exit(result.returncode)

mode=sys.argv[1];assert mode in ('tests','author','import','prefabs','install','verify','finish','build')
limit=preflight(mode);assert limit>60
key='combined-'+mode+'-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')
run=STATE/'jobs'/key;run.mkdir(parents=True)
frozen=run/'job.py';shutil.copy2(__file__,frozen)
prefix='ward-build' if mode=='build' else 'ward-unity';scope=prefix+'-combined-'+key+'.scope';service='ward-combined-'+key+'.service'
command=['systemd-run','--user','--no-block','--collect','--unit='+service,'-p','KillMode=control-group','-p',f'RuntimeMaxSec={limit}s','-p','TimeoutStopSec=5s','-p',f'ExecStopPost=-/usr/bin/python3 {frozen} cleanup {scope} {key}',
 '/usr/bin/python3',str(frozen),'dispatch','/usr/bin/systemd-run','--user','--scope','--unit='+scope,'-p','OOMPolicy=kill','-p',f'RuntimeMaxSec={limit}s','-p','TimeoutStopSec=5s','-p','CPUQuota=400%','-p','MemoryHigh='+('20G' if mode=='build' else '16G' if mode=='tests' else '14G'),'-p','MemoryMax='+('22G' if mode=='build' else '18G' if mode=='tests' else '16G'),'-p','MemorySwapMax='+('3G' if mode=='build' else '2G'),'/usr/bin/python3',str(frozen),'supervise',mode,key,scope]
subprocess.run(command,check=True)
print(json.dumps({'key':key,'scope':scope,'service':service,'run':str(run),'hardLimitSeconds':limit}))
