"""One private NVIDIA native QA job, sharing the programme's serial locks."""
from pathlib import Path
import datetime
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
BASE=Path.home()/'.local/state/ward-programme'
STATE=BASE/'berms-journey-20261130'
EXE=Path(os.environ.get('ATHEN_JOURNEY_EXE',str(ROOT/'unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64')))

def foreign(scope=None):
    for p in Path('/proc').glob('[0-9]*'):
        try:
            exe=(p/'exe').resolve(strict=True)
            if exe.name in ('Unity','blender','AthenHill.x86_64') and (scope is None or scope not in (p/'cgroup').read_text()):
                return dict(pid=int(p.name),exe=str(exe))
        except (OSError,RuntimeError):
            pass
    return None

if sys.argv[1]=='--inside':
    name,scope=sys.argv[2:4]
    assert scope in Path('/proc/self/cgroup').read_text()
    locks=[]
    for filename in ('blender-1.lock','unity.lock'):
        f=(BASE/filename).open('a');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(f)
    assert not foreign(scope),'A user/foreign heavy app owns the machine.'
    subprocess.run(['systemctl','--user','is-active','--quiet','ward-watchdog.service'],check=True)
    subprocess.run(['bash',str(BASE/'vehicle-delivery-20261128/ensure-display.sh')],cwd=ROOT,check=True)
    out=ROOT/'unity/evidence/berms_journey/20261130'/name;out.mkdir(parents=True,exist_ok=False)
    # Keep the exact input controller alongside each attempt, including failures.
    provenance=out/'qa-source';provenance.mkdir()
    sources={}
    for relative in ('art/berms_journey_20261130/native_job.py','art/berms_journey_20261130/native_checks.py',
        'art/berms_journey_20261130/west-drive-route.json','art/berms_journey_20261130/cleared-return-encounters.json',
        'art/berms_journey_20261130/observed-return-crossing.json','art/berms_journey_20261130/observed-shop-return.json','unity/tools/interface_qa.py',
        'unity/tools/showcase_qa.py','unity/tools/check_steady_hands_bench.py'):
        source=ROOT/relative
        if source.is_file():
            raw=source.read_bytes();(provenance/source.name).write_bytes(raw)
            sources[relative]=hashlib.sha256(raw).hexdigest()
    for key in ('ATHEN_JOURNEY_RETURN_SOURCE','ATHEN_JOURNEY_RETURN_POSE'):
        if os.environ.get(key):
            source=Path(os.environ[key]);raw=source.read_bytes()
            (provenance/('initial-'+key+'.json')).write_bytes(raw)
            sources['env:'+key]=hashlib.sha256(raw).hexdigest()
    (provenance/'sha256.json').write_text(json.dumps(sources,indent=2)+'\n')
    from unity_job import reclaim_unity_segments
    reclaim_unity_segments(out)
    env=os.environ.copy();env.pop('WAYLAND_DISPLAY',None)
    env.update(DISPLAY=':5',ATHEN_EXE=str(EXE),ATHEN_OUT=str(out),ATHEN_QA_MUTE='1',
        ATHEN_TEXSTREAM_PROBE='1',ATHEN_TEXSTREAM_BUDGET='3072',ATHEN_QA_STARTUP_MIP_LIMIT=os.environ.get('ATHEN_JOURNEY_STARTUP_MIP_LIMIT','1'),
        MALLOC_ARENA_MAX='2',PATH=str(BASE/'vehicle-delivery-20261128/bin')+':'+env['PATH'])
    with (out/'console.log').open('w') as log:
        child=subprocess.Popen([str(Path.home()/'.local/share/mise/shims/uv'),'run','--offline','--with','python-xlib','--with','pillow',
            'python',str(ROOT/'art/berms_journey_20261130/native_checks.py'),*sys.argv[4:]],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            with (out/'resources.jsonl').open('w') as metrics:
                group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::',1)[1].lstrip('/')
                while child.poll() is None:
                    other=foreign(scope)
                    if other:
                        (out/'user-priority-stop.json').write_text(json.dumps(other));child.terminate();raise RuntimeError('User or foreign heavy app appeared; stopping owned job.')
                    metrics.write(json.dumps({n:(group/n).read_text().strip() for n in ('memory.current','memory.peak','memory.swap.current','memory.events') if (group/n).exists()})+'\n');metrics.flush();time.sleep(2)
            rc=child.returncode
        finally:
            if child.poll() is None:child.terminate();child.wait(timeout=5)
    (out/'wrapper-exit').write_text(str(rc));raise SystemExit(rc)

mode=sys.argv[1];assert mode in ('visual','cargo','workshop','equipment','rescue','pip','pip_pickup','pip_field','pip_full','pip_return','pip_return_tail','smoke','crossing','crossing_return','range','rifle')
name='native-'+mode+'-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')
scope='ward-native-journey-'+name+'.scope'
assert EXE.is_file(),'Build the candidate first.'
cmd=['systemd-run','--user','--scope','--unit='+scope,'-p','OOMPolicy=kill','-p','MemoryHigh=12G','-p','MemoryMax=14G',
    '-p','MemorySwapMax=2G','-p','CPUQuota=600%','-p','RuntimeMaxSec='+('2400s' if mode in ('pip_full','pip_return') else '1800s'),sys.executable,str(Path(__file__).resolve()),'--inside',name,scope,mode]
print(json.dumps(dict(scope=scope,out=str(ROOT/'unity/evidence/berms_journey/20261130'/name))),flush=True)
try:
    rc=subprocess.run(cmd).returncode
finally:
    subprocess.run(['systemctl','--user','kill','--signal=SIGKILL',scope],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
raise SystemExit(rc)
