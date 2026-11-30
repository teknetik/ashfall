"""CPU-only real-key pacing; source/vehicle physics and interaction reaches are unchanged."""
import time,math,json,sys

def install(I):
    qa=I.qa
    original_command=qa.cmd
    def observed_frame():
        # File observation only; never submits a bridge command or advances game time.
        try:
            snapshot=qa.snap();return snapshot.get('frame')if isinstance(snapshot,dict)else None
        except (OSError,ValueError):return None
    def command(action,timeout=10,settle=.12,**kw):
        cold=action in ('goto','view','cameraYaw','cameraPitch','cameraBoom','time')
        readonly=action in ('vehicleState','settingsSnapshot','populationSnapshot','uiSnapshot')
        budget=max(timeout,90 if cold or readonly else 20)
        before=observed_frame();began=time.monotonic();error=None
        try:return original_command(action,timeout=budget,settle=settle,**kw)
        except BaseException as exc:
            error=type(exc).__name__;raise
        finally:
            row=dict(action=action,frameBefore=before,frameAfter=observed_frame(),wallDuration=time.monotonic()-began,bridgeTimeout=budget,errorType=error)
            # Logging must not replace a transport/physics assertion with a cleanup error.
            try:
                with (I.S.OUT/'cpu-bridge-latency.jsonl').open('a')as log:log.write(json.dumps(row)+'\n')
            except OSError as exc:print('CPU bridge latency log failed: '+repr(exc),file=sys.stderr)
    qa.cmd=command
    original_tap=qa.tap
    def tap(name,secs=.08,settle=.22):
        if name not in ('e','Escape'):return original_tap(name,secs,settle)
        qa.focus();frame=qa.snap()['frame'];qa.key(name,True)
        try:qa.wait(lambda:qa.snap()['frame']>frame,30,what='real key crosses native frame: '+name)
        finally:qa.key(name,False)
        time.sleep(settle)
    qa.tap=tap
    def hold(names,secs):
        keys=[names]if isinstance(names,str)else names
        qa.focus();frame=qa.snap()['frame'];began=time.monotonic()
        for key in keys:qa.key(key,True)
        try:qa.wait(lambda:qa.snap()['frame']>frame and time.monotonic()-began>=secs,30,what='held real keys cross native frame')
        finally:
            for key in reversed(keys):qa.key(key,False)
        released=qa.snap()['frame'];qa.wait(lambda:qa.snap()['frame']>released,30,what='released real key frame')
    qa.hold=hold
    def walk_to(x,z,tol=.8,timeout=25,run=False):
        # .6m waypoint tolerance is within the surveyed foot corridor. Interaction approaches
        # below terminate only on the game's actual prompt and retain its own reach checks.
        tolerance=max(.6,tol);began=time.monotonic();last=time.monotonic();best=float('inf')
        while time.monotonic()-began<min(180,max(60,timeout*6)):
            p=qa.pos();d=math.hypot(x-p[0],z-p[2])
            if d<=tolerance:return d
            if d<best-.04:best=d;last=time.monotonic()
            if time.monotonic()-last>40:raise TimeoutError('CPU foot waypoint stalled')
            qa.face(x,z);hold(['Shift_L','w']if run and d>4 else'w',min(.6,max(.12,d/5.5)))
        raise TimeoutError('CPU foot waypoint not reached: '+str((x,z,qa.pos())))
    qa.walk_to=walk_to

def attach(R):
    qa,I,K=R.qa,R.I,R.K
    def wait(predicate,label,seconds=8):
        began=time.monotonic();initial=R.state()['seconds'];last=None
        while time.monotonic()-began<min(180,max(40,seconds*10)):
            last=R.state()
            if predicate(last):return last
            if last['seconds']-initial>seconds:break
            time.sleep(.05)
        raise AssertionError((label,last))
    R.wait=wait
    def approach(point,label):
        expected=(label,)if isinstance(label,str)else label;began=time.monotonic()
        while time.monotonic()-began<150:
            qa.release_all();frame=qa.snap()['frame'];qa.wait(lambda:qa.snap()['frame']>frame,30,what='stationary approach snapshot')
            prompt=qa.snap()['interaction']['prompt']
            if any(text.casefold()in prompt.casefold()for text in expected):return
            qa.face(point[0],point[2]);qa.hold('w',.12)
        raise AssertionError(('real interaction prompt not reached',expected,qa.pos(),qa.snap()['interaction']))
    R.approach_prompt=approach
    K.wait_for=lambda predicate,label,timeout=8,**kw:wait(predicate,label,seconds=timeout)
    def brake():
        qa.release_all();qa.focus();qa.key('space',True)
        try:return wait(lambda s:abs(s['vehicle']['speedMps'])<.15,'Space stops truck within5simulation seconds',5)['vehicle']
        finally:qa.release_all()
    K.brake=brake
    def drive_to(target,reverse=False,timeout=60):
        began=time.monotonic();initial=R.state()['seconds'];held=set();last_progress=began;best=float('inf')
        def keys(wanted):
            wanted=set(wanted)
            for k in held-wanted:qa.key(k,False)
            for k in wanted-held:qa.key(k,True)
            held.clear();held.update(wanted)
        qa.release_all();qa.focus()
        try:
            while time.monotonic()-began<min(300,max(90,timeout*6)):
                s=R.safety('CPU-reverse'if reverse else'CPU-forward');v=s['vehicle'];p=v['position'];dx,dz=target[0]-p[0],target[2]-p[2];d=math.hypot(dx,dz)
                if d<best-.04:best=d;last_progress=time.monotonic()
                if time.monotonic()-last_progress>45:raise AssertionError('CPU vehicle control stalled')
                if s['seconds']-initial>timeout:raise AssertionError('CPU vehicle simulation-time budget expired')
                if d<=.4:keys(());brake();break
                yaw=math.degrees(math.atan2(v['forward'][0],v['forward'][2]));desired=math.degrees(math.atan2(dx,dz))+(180 if reverse else 0);error=(desired-yaw+180)%360-180
                if abs(error)>65:raise AssertionError(('CPU heading outside straight return envelope',error))
                speed=abs(v['speedMps']);goal=min(1.2,max(.35,d*.6));wanted=['space']if speed>goal+.15 else['s'if reverse else'w']
                if abs(error)>1.5:wanted.append('d'if(error>0)!=reverse else'a')
                keys(wanted);time.sleep(.03)
            else:raise AssertionError('CPU return control wall budget expired')
            s=R.safety('CPU-return-end');R.check(math.hypot(s['vehicle']['position'][0]-target[0],s['vehicle']['position'][2]-target[2])<.8,'real-key return endpoint reached',s['vehicle'])
            R.check(abs(s['vehicle']['speedMps'])<.2,'truck stopped at return endpoint',s['vehicle']);return s
        finally:qa.release_all()
    K.drive_to=drive_to
