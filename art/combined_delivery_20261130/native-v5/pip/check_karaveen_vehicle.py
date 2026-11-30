"""Native Yard Mule QA. Run only through the scene owner's capped native wrapper.

No game/harness is imported until main(). MULE_PHASE=mission|profile|resume|capture,
MULE_HOUR=13|20.5. MULE_CAPTURE=1 records optional original PNGs; MULE_VIDEO=1
also records the native player window. Both default off. Capture runs never start
the performance profiler; use a separate capture-disabled run for frame evidence.
Every cargo/driving verb uses real keyboard input. The bridge
only observes or chooses the initial setup landmark. Current telemetry must match
the explicit schema below; missing safety fields fail instead of being assumed.
"""
from contextlib import suppress
from driving import WalkingPaceDriver
from return_steering import ReturnSteering

import hashlib
import json
import math
import os
from pathlib import Path
import time

I = S = qa = ok = None
HOUR = float(os.environ.get('MULE_HOUR', '13'))
PHASE = os.environ.get('MULE_PHASE', 'mission')
SETUP = os.environ.get('MULE_SETUP_LANDMARK', 'km_dispatch')
STATE_COMMAND = os.environ.get('MULE_STATE_COMMAND', 'vehicleState')
STATE_FILE = os.environ.get('MULE_STATE_FILE', 'vehicle-state.json')
LOADED_BIDIRECTIONAL = os.environ.get('MULE_LOADED_BIDIRECTIONAL','1') == '1'
CAPTURE = os.environ.get('MULE_CAPTURE','0') == '1'
SOFTWARE_INPUT = os.environ.get('MULE_QA_SOFTWARE_INPUT') == '1'
# A software-rendered frame can take longer than a whole handoff on hardware.
WALL_TIME = 5 if SOFTWARE_INPUT else 1
VIDEO = os.environ.get('MULE_VIDEO','0') == '1'
DISPATCH_POSITION = [83.5,0,12]
OUTBOUND_WAYPOINTS = [[80,0,22],[80,0,28],[80,0,48]]
RESUME_GATE_ROUTE = [[43,0,0],[54,0,0],[80,0,0]]
# Source pallet centres are X77.6; Continue must stay west before approaching
# their authored west-side handoff points, rather than crossing the pallet row.
RESUME_SOURCE_ROUTE = [[76.55,0,0],[76.55,0,11.8]]
RESUME_RECEIVING_ROUTE = [[80,0,28],[80,0,36],[78,0,36],[78,0,48]]
TRACE = []
ANIMATION_TRACE = []
WORKER_TRACE = {}
VOICE_TRACE = []
VOICE_EVENTS = []
VOICE_EVENT_IDS = set()
VOICE_MANIFEST = None
VOICE_MANIFEST_SHA256 = 'b5be34e0fba0313ddf8119c1ddd515a814bfef54146902d5644ef0be68c1cc37'
VOICE_KEYS = {'accepted','loaded','arrival','paid','cancel','recover','contact_fail'}
CAPTURES = {}
VIDEO_PROCESS = VIDEO_LOG = None
VIDEO_SEGMENT = 0


def load_voice_contract():
    global VOICE_MANIFEST
    root=Path(__file__).resolve().parents[2]
    path=root/'art/karaveen_freight_voice_20261128/manifest.json';payload=path.read_bytes()
    require(hashlib.sha256(payload).hexdigest()==VOICE_MANIFEST_SHA256,'voice transcript manifest matches the fixed source contract')
    manifest=json.loads(payload);lines=manifest['lines']
    require(len(lines)==7 and {line['key'] for line in lines}==VOICE_KEYS,'exactly seven source mission voice lines')
    assets=root/'unity/AthenHill/Assets/AthenHill/Art/KaraveenVehicles20261128/Audio/MissionVoices'
    for line in lines:
        import wave
        wav=assets/(line['key']+'.wav')
        require(wav.is_file() and hashlib.sha256(wav.read_bytes()).hexdigest()==line['wav_sha256'],
                'source voice WAV binding hash: '+line['key'],str(wav))
        with wave.open(str(wav),'rb') as audio:
            line['_binding']=dict(clipName=line['key'],clipSamples=audio.getnframes(),clipFrequency=audio.getframerate(),clipChannels=audio.getnchannels())
    VOICE_MANIFEST={line['key']:line for line in lines}
    transcript=[dict(key=line['key'],text=line['text']) for line in lines]
    S.report['missionVoiceContract']=dict(manifestSha256=VOICE_MANIFEST_SHA256,
        transcriptSha256=hashlib.sha256(json.dumps(transcript,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),
        lines=transcript,audioSourceBindingCount=7,sourceWavHashes={line['key']:line['wav_sha256'] for line in lines},
        expectedNativeBindings={line['key']:line['_binding'] for line in lines})


def observe_voice(state):
    if VOICE_MANIFEST is None:return
    value=state['mission'].get('voice')
    if not isinstance(value,dict):raise AssertionError('mission voice observation is missing')
    lines=value.get('lineKeys')
    if not isinstance(lines,list) or len(lines)!=7 or {line.get('key') for line in lines}!=VOICE_KEYS:
        raise AssertionError('mission must bind exactly seven voice keys: '+str(lines))
    for line in lines:
        if line.get('hasClip') is not True or line.get('text')!=VOICE_MANIFEST[line['key']]['text']:
            raise AssertionError('voice clip or exact transcript mismatch: '+str(line))
        expected=VOICE_MANIFEST[line['key']]['_binding']
        if any(line.get(field)!=value for field,value in expected.items()):
            raise AssertionError('native voice clip binding differs from the fixed source WAV: '+str(dict(actual=line,expected=expected)))
    source_fields={'sourcePresent':True,'sourceEnabled':True,'sourceActive':True,'sourcePlayOnAwake':False,'sourceLoop':False,
                   'effectsBusPresent':True,'mixerMatchesEffectsBus':True}
    if any(value.get(field) is not expected for field,expected in source_fields.items()) or value.get('sourceSpatialBlend')!=0:
        raise AssertionError('mission voice source binding/configuration is invalid: '+str(value))
    if value.get('sourcePlaying'):
        if value.get('captionAllowsPlayback') is not True or not value.get('currentTag') or value.get('captionTag')!=value['currentTag']:
            raise AssertionError('mission voice plays without its own currently eligible caption: '+str(value))
        if value.get('currentKey') not in VOICE_KEYS or value.get('clip')!=value['currentKey']:
            raise AssertionError('playing mission clip does not match the voiced line key: '+str(value))
    run=str(qa.RUN)
    VOICE_TRACE.append(dict(run=run,hostSeconds=time.monotonic(),frame=state.get('frame'),voice=value))
    events=value.get('events')
    if not isinstance(events,list):raise AssertionError('voice observation lacks durable event history')
    for event in events:
        if not isinstance(event.get('serial'),int) or event.get('event') not in ('queued','played','completed') or event.get('key') not in VOICE_KEYS or not event.get('tag'):
            raise AssertionError('mission voice event schema is incomplete: '+str(event))
        if event.get('clipName')!=event['key']:
            raise AssertionError('mission voice event uses the wrong clip: '+str(event))
        if event['event']=='played' and (event.get('captionShowing') is not True or event.get('captionTag')!=event['tag']):
            raise AssertionError('mission voice started without its own visible caption: '+str(event))
        identity=(run,event.get('serial'),event.get('event'),event.get('tag'))
        if identity not in VOICE_EVENT_IDS:
            VOICE_EVENT_IDS.add(identity);VOICE_EVENTS.append(dict(run=run,**event))


def voice_events(key,event):
    return [row for row in VOICE_EVENTS if row.get('key')==key and row.get('event')==event]


def wait_voice_played(key,timeout=20):
    wait_for(lambda state:bool(voice_events(key,'queued')) and bool(voice_events(key,'played')),
             key+' voice actually starts under its own caption',timeout=timeout)
    queued=voice_events(key,'queued');played=voice_events(key,'played')
    require(any(p.get('tag')==q.get('tag') and p['run']==q['run'] for p in played for q in queued),
            key+' audio playback matches the queued caption tag',dict(queued=queued,played=played))


def repeat_receipt_without_voice():
    approach_station('receiver');read_state()
    before={kind:len(voice_events('paid',kind)) for kind in ('queued','played')}
    qa.tap('e');time.sleep(.3);read_state()
    require(before=={kind:len(voice_events('paid',kind)) for kind in before},
            'repeated receipt E queues or starts no additional paid voice',before)


def capture_once(name,state=None,**meta):
    """Request the next native frame without waiting for settling or PNG encoding."""
    if not CAPTURE or name in CAPTURES:return
    if VIDEO_PROCESS is not None and VIDEO_PROCESS.poll() is not None:
        S.report.setdefault('mediaWarnings',[]).append('video encoder stopped before '+name)
    requested=I.snap_now(name)
    row=dict(name=name,requestedHostSeconds=requested,source='native Unity capture; settle0',
             timing='observed state precedes the requested render frame; inspect video for continuous motion',**meta)
    if state is not None:row.update(observedFrame=state.get('frame'),observedSeconds=state.get('seconds'),observation=state)
    CAPTURES[name]=row


def finish_captures():
    if not CAPTURE:return
    from PIL import Image
    for name,row in CAPTURES.items():
        if 'captured' in row:continue
        try:
            path=I.wait_png(name,timeout=10)
            with Image.open(path) as image:row['size']=list(image.size)
            row.update(file=str(path),captured=True,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        except Exception as error:
            row.update(captured=False,error=str(error))
        S.report.setdefault('manifest',[]).append(row)
    (S.OUT/'vehicle-capture-manifest.json').write_text(json.dumps(list(CAPTURES.values()),indent=2))
    S.report['captureSummary']=dict(requested=len(CAPTURES),captured=sum(row.get('captured') is True for row in CAPTURES.values()),
                                    complete=bool(CAPTURES) and all(row.get('captured') is True for row in CAPTURES.values()),
                                    performanceQualification=False)
    S.save_report()


def start_video():
    global VIDEO_PROCESS,VIDEO_LOG,VIDEO_SEGMENT
    if not CAPTURE or not VIDEO:return
    import shutil
    import subprocess
    if not shutil.which('ffmpeg'):raise RuntimeError('MULE_VIDEO=1 requires installed ffmpeg')
    VIDEO_SEGMENT+=1
    path=S.OUT/('yard-mule-native-%02d.mp4'%VIDEO_SEGMENT)
    VIDEO_LOG=(S.OUT/('yard-mule-video-%02d.log'%VIDEO_SEGMENT)).open('w')
    command=['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20',
             '-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-t','600',
             '-c:v','libx264','-preset','ultrafast','-crf','23','-threads','2',
             '-pix_fmt','yuv420p',str(path)]
    VIDEO_PROCESS=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=VIDEO_LOG)
    S.report.setdefault('videos',[]).append(dict(file=str(path),source='original native player window via X11',
                                               startedHostMonotonic=time.monotonic(),
                                               startedUTC=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
                                               timingReference='encoder launch returned; first encoded frame latency unmeasured',
                                               fps=20,audio=False,maxSeconds=600,performanceQualification=False))


def stop_video():
    global VIDEO_PROCESS,VIDEO_LOG
    if VIDEO_PROCESS is None:return
    import subprocess
    try:
        try:VIDEO_PROCESS.communicate(b'q\n',timeout=10)
        except (subprocess.TimeoutExpired,BrokenPipeError):
            VIDEO_PROCESS.terminate()
            try:VIDEO_PROCESS.wait(timeout=5)
            except subprocess.TimeoutExpired:VIDEO_PROCESS.kill();VIDEO_PROCESS.wait(timeout=5)
        S.report['videos'][-1]['exitCode']=VIDEO_PROCESS.returncode
        S.report['videos'][-1]['completed']=VIDEO_PROCESS.returncode==0
    finally:
        VIDEO_LOG.close();VIDEO_PROCESS=VIDEO_LOG=None


def capture_workers():
    if not CAPTURE:return
    camera=S.snap()['camera'];qa.view('cam_mule_workers')
    try:
        capture_once('workers-yard-wide',read_state())
        end=time.monotonic()+18
        while time.monotonic()<end:
            state=read_state()
            for index,w in enumerate(state.get('workers',[])):
                if w['stage'] in ('CarryToA','CarryToB','LowerA','LowerB'):
                    phase='carry' if w['stage'].startswith('Carry') else 'place'
                    capture_once('worker-%d-%s'%(index+1,phase),state,worker=w['worker'],stage=w['stage'])
            if all('worker-%d-%s'%(i+1,phase) in CAPTURES for i in range(len(state.get('workers',[]))) for phase in ('carry','place')):break
            time.sleep(.1)
    finally:
        qa.view('follow');qa.yaw(camera['yaw']);qa.pitch(camera['pitch'])


def require(value, label, detail=None):
    if not ok(bool(value), label, detail):
        raise AssertionError(label)


def read_state():
    qa.cmd(STATE_COMMAND)
    state = qa.read(STATE_FILE)
    if not isinstance(state.get('vehicle'), dict) or not isinstance(state.get('mission'), dict):
        raise AssertionError('vehicleState must provide vehicle and mission objects')
    observe_voice(state)
    for worker in state.get('workers', []):
        name=worker.get('worker')
        if not name:
            raise AssertionError('worker observation lacks stable worker name')
        WORKER_TRACE.setdefault(name,[]).append(dict(worker,hostSeconds=time.monotonic()))
    return state


def vehicle(state=None):
    return (state or read_state())['vehicle']


def mission(state=None):
    return (state or read_state())['mission']


def credits():
    return int(S.snap()['session']['credits'])


def wait_for(predicate, label, timeout=5):
    end = time.monotonic()+timeout*WALL_TIME
    last = None
    while time.monotonic() < end:
        last = read_state()
        if predicate(last):
            return last
        time.sleep(.08)
    require(False, label, last)


def prompt_contains(text):
    qa.wait(lambda: text.lower() in S.snap()['interaction']['prompt'].lower(), 5, what=text+' interaction prompt')


def interact(text, predicate, label):
    prompt_contains(text)
    qa.tap('e')
    result = wait_for(predicate, label)
    require(True, label, result['mission'])
    return result


def animation_idle(state):
    m=state['mission'];a=m.get('animation')
    if not isinstance(a,dict) or not isinstance(a.get('busy'),bool) or not isinstance(m.get('handlingCargo'),bool):
        raise AssertionError('mission must expose animation.busy and handlingCargo')
    if a['busy'] != m['handlingCargo']:
        raise AssertionError('cargo Busy and mission handling state disagree')
    return not a['busy']


def await_hands_free():
    return wait_for(animation_idle,'cargo handling animation finishes before moving or interacting',timeout=8)


def check_hand_errors(data,label,tolerance=.08):
    for key in ('leftHandError','rightHandError'):
        value=data.get(key)
        if not isinstance(value,(int,float)) or not math.isfinite(value) or not 0 <= value <= tolerance:
            raise AssertionError(label+' '+key+' exceeds '+str(tolerance)+'m: '+str(data))


def cargo_interact(text,predicate,label,clip):
    """E starts a real clip; the logical carry flag alone is not a completed handoff."""
    before=await_hands_free()['mission']['animation'];contacts=before['contacts']
    require(before.get('authoredClips') is True,'all five authored player cargo clips are bound',before)
    prompt_contains(text);qa.tap('e');samples=[];deadline=time.monotonic()+8*WALL_TIME;verified_contact=False
    if CAPTURE:
        camera=S.snap()['camera'];qa.yaw(camera['yaw']+55);qa.pitch(12)
    while time.monotonic()<deadline:
        state=read_state();a=state['mission']['animation'];samples.append(dict(a))
        ANIMATION_TRACE.append(dict(label=label,animation=a,hostSeconds=time.monotonic()))
        if a.get('busy'):
            if a.get('progress',0)<.4:capture_once(clip+'-reach',state,clip=clip,phase=a.get('phase'))
            if a.get('contacts',contacts)>contacts:capture_once(clip+'-contact',state,clip=clip,phase=a.get('phase'))
        if a.get('authoredClips') is not True:
            raise AssertionError('authored cargo animation binding disappeared')
        if a.get('contacts',contacts)>contacts and not verified_contact:
            event=a.get('lastContact')
            require(isinstance(event,dict) and event.get('count')==contacts+1 and event.get('verified') is True,
                    label+' records verified physical contact at counter increment',event)
            require(isinstance(event.get('poseWeight'),(int,float)) and math.isfinite(event['poseWeight']) and event['poseWeight']>=.98,
                    label+' reaches full contact pose before parenting/release',event)
            check_hand_errors(event,label+' actual contact event')
            require(event.get('sampleVersion',0)>0,label+' contact uses a sampled late hand pose',event)
            expected_kind='pickup' if clip in ('pickup_low','unload_bed') else 'placement'
            require(event.get('kind')==expected_kind,label+' contact records the correct handoff direction',event)
            ANIMATION_TRACE.append(dict(label=label+'-verified-contact',contact=event,hostSeconds=time.monotonic()))
            verified_contact=True
        if animation_idle(state) and predicate(state) and a['contacts']==contacts+1:
            break
        time.sleep(.06)
    else:
        require(False,label+' completes its contact and animation',samples)
    require(any(a.get('busy') and a.get('clip')==clip for a in samples),label+' plays authored '+clip,samples)
    require(state['mission']['animation']['contacts']==contacts+1,label+' has exactly one hand contact/release',samples)
    require(verified_contact,label+' physical contact event was checked')
    require(predicate(state),label,state['mission'])
    if state['mission']['carriedIndex']>=0:
        # Allow the full-weight carry solver a frame after the clip restores locomotion.
        time.sleep(.12);state=read_state();check_hand_errors(state['mission']['animation'],label+' held-crate contact')
        capture_once('player-carrying-provision',state,clip=state['mission']['animation'].get('clip'))
    return state


def point(name, state=None):
    """Mission points are actual installer-authored coordinates, not hardcoded teleports."""
    m = mission(state);points = m.get('points') or {}
    alias={'loading':'loadingPoint','reset':'cancelPost'}.get(name,name)
    value = points.get(name) or m.get(alias)
    if isinstance(value, dict):
        value = value.get('position')
    if not isinstance(value, list) or len(value) != 3:
        raise AssertionError('missing mission.points.'+name)
    return value


def walk_to(point3, tolerance=.25, *, shop_return=False):
    await_hands_free()
    v=vehicle();require(not v['occupied'], 'walking requested only outside vehicle')
    p=qa.pos();f=v['forward'];length=math.hypot(f[0],f[2]);fx,fz=f[0]/length,f[2]/length
    def local(at):
        dx,dz=at[0]-v['position'][0],at[2]-v['position'][2]
        return dx*fz-dz*fx,dx*fx+dz*fz
    start,goal=local(p),local(point3)
    def crosses_chassis(a,b):
        low,high=0.,1.
        for axis,extent in ((0,1.10),(1,2.05)):
            delta=b[axis]-a[axis]
            if abs(delta)<1e-8:
                if abs(a[axis])>extent:return False
                continue
            near,far=sorted(((-extent-a[axis])/delta,(extent-a[axis])/delta))
            low,high=max(low,near),min(high,far)
            if low>high:return False
        return high>=0 and low<=1
    def leg(x,z,tol):
        # The inherited helper's minimum .12s W pulse moves ~.4m. Refine with shorter real
        # key pulses so a <=1.05m handoff is achievable without widening the reach contract.
        qa.walk_to(x,z,tol=tol if SOFTWARE_INPUT else max(.35,tol),timeout=40,run=False)
        end=time.monotonic()+8*WALL_TIME
        while time.monotonic()<end:
            # Snapshot cadence is .1s: the immediate post-pulse position can still describe
            # held W. Release first and require a fresh, stationary snapshot before deciding
            # whether the precise approach is complete or sending the next short pulse.
            qa.release_all();released_frame=S.snap()['frame'];time.sleep(.22)
            qa.wait(lambda:S.snap()['frame']>released_frame and S.snap()['player']['speed']<=.05,
                    3,what='released-W stationary fine-approach snapshot')
            actual=qa.pos();distance=math.hypot(actual[0]-x,actual[2]-z)
            if distance<=tol:return
            qa.face(x,z);qa.hold('w',max(.025,min(.08,distance/3.4*.55)))
        raise TimeoutError('fine foot approach stalled: '+str(dict(target=[x,z],actual=qa.pos(),tolerance=tol)))
    if crosses_chassis(start,goal):
        # Walk around the rear rather than requesting a straight path through a loaded chassis.
        source_side=-1 if start[0]<0 else 1
        goal_side=-1 if goal[0]<0 else 1
        if abs(start[0])<.3:source_side=goal_side
        # At Second Shift the wider rear corner is inside the other parked truck.
        side, rear = (1.30, -2.10) if shop_return else (1.85, -2.55)
        route=[(source_side*side,rear)]
        if source_side!=goal_side:route.append((goal_side*side,rear))
        for x,z in route:
            waypoint=[v['position'][0]+fz*x+fx*z,point3[1],v['position'][2]-fx*x+fz*z]
            leg(waypoint[0],waypoint[2],.16)
    leg(point3[0],point3[2],tolerance)
    qa.release_all()
    time.sleep(.22)
    p = qa.pos()
    require(math.hypot(p[0]-point3[0],p[2]-point3[2]) <= tolerance+.1,
            'real-input foot approach reached', dict(target=point3,position=p))


def approach_station(name, state=None):
    data = state or read_state()
    p = point(name, data)
    if name == 'receiver':
        # The receipt post is east of the receiving pallets. A direct west-side
        # approach enters their colliders after unloading; go around a row end.
        approach = [p[0]+1.2,0,p[2]]
        slots = [slot('receiverSlots',index,data)['position'] for index in range(3)]
        row_x = sum(position[0] for position in slots)/len(slots)
        start = qa.pos()
        if start[0] < row_x:
            ends = (min(position[2] for position in slots)-.9,
                    max(position[2] for position in slots)+.9)
            end_z = min(ends,key=lambda z:abs(start[2]-z))
            walk_to([start[0],0,end_z])
            walk_to([approach[0],0,end_z])
        walk_to(approach)
        qa.face(p[0],p[2])
        return
    # Root may expose an exact supported side approach; otherwise remain west of the marker.
    approach = mission(data).get('points',{}).get(name+'Approach')
    if isinstance(approach, dict):
        approach = approach.get('position')
    walk_to(approach or [p[0]-1.2,0,p[2]])
    qa.face(p[0],p[2])


def slot(name,index,state=None):
    values=mission(state).get(name)
    if not isinstance(values,list):
        raise AssertionError('missing authored mission.'+name)
    found=next((p for p in values if p.get('index')==index),None)
    if not found or any(not isinstance(found.get(k),list) or len(found[k])!=3 for k in ('position','approachPosition')):
        raise AssertionError('missing slot/approach '+name+' '+str(index))
    return found


def approach_slot(name,index, *, shop_return=False):
    data=read_state();target=slot(name,index,data);p=target['position'];approach=target['approachPosition']
    if name in ('sourceSlots','receiverSlots'):
        positions=[slot(name,i,data)['position'] for i in range(3)]
        row_x=sum(position[0] for position in positions)/len(positions)
        start=qa.pos()
        if start[0]>row_x and approach[0]<row_x:
            # Empty pallets still collide, and delivered crates obstruct the row.
            # Reach its east corridor before crossing around the nearest end.
            east_x=row_x+1.05
            ends=(min(position[2] for position in positions)-.9,
                  max(position[2] for position in positions)+.9)
            end_z=min(ends,key=lambda z:abs(start[2]-z))
            for waypoint in ([east_x,0,start[2]],[east_x,0,end_z],[approach[0],0,end_z]):
                walk_to(waypoint,tolerance=.16)
    walk_to(approach,tolerance=.08,shop_return=shop_return)
    qa.face(p[0],p[2]);qa.wait(lambda:S.snap()['player']['grounded'],4,what='grounded handoff approach')
    actual=qa.pos();distance=math.hypot(actual[0]-p[0],actual[2]-p[2])
    require(distance<=1.05,'crate-slot approach stays within1.05m handoff reach',dict(slot=name,index=index,target=p,approach=approach,actual=actual,distance=distance))
    return target


def brake():
    end = time.monotonic()+5*WALL_TIME
    qa.release_all();qa.focus();qa.key('space',True)
    try:
        while time.monotonic() < end:
            v = vehicle()
            if abs(v['speedMps']) < .15:return v
            time.sleep(.10)
        require(False, 'brake stops vehicle within five seconds', vehicle())
    finally:qa.release_all()


def validate_telemetry(state):
    v = state['vehicle']
    required = ['position','forward','speedMps','occupied','groundedWheelCount','wheels','clearance']
    require(all(k in v for k in required),'vehicle telemetry schema present',list(v))
    require(len(v['wheels']) == 4,'four physical wheel observations present',v['wheels'])
    require('minUnderbodyClearance' in v['clearance'] and 'bodyOverlapPaths' in v['clearance'],
            'clearance and overlap telemetry present',v['clearance'])
    require(isinstance(state['mission'].get('animation'),dict),'cargo animation observations present',state['mission'])
    require(state['mission']['animation'].get('authoredClips') is True,'actual authored cargo clips are installed',state['mission']['animation'])
    for name in ('sourceSlots','cargoSockets','receiverSlots'):
        for index in range(3):slot(name,index,state)
    require(len(state.get('workers',[]))>=2,'two dock workers observed',state.get('workers'))


def safety_sample(label, state):
    v = state['vehicle'];p=v['position'];c=v['clearance']
    sample=dict(label=label,hostSeconds=time.monotonic(),vehicle=v,mission=state['mission'])
    TRACE.append(sample)
    if not v['occupied']:
        raise AssertionError('driver left vehicle during measured route')
    if v['groundedWheelCount']<2:
        raise AssertionError('fewer than two tyres support the vehicle: '+str(v['wheels']))
    for wheel in v['wheels']:
        if wheel['grounded'] and (wheel.get('contactNormal') is None or wheel['contactNormal'][1]<.65):
            raise AssertionError('wheel support normal is unsafe: '+str(wheel))
    if p[1] < -.35 or p[1] > 2:
        raise AssertionError('vehicle left flat-route height envelope: '+str(p))
    if c['bodyOverlapPaths']:
        raise AssertionError('body intersects obstacle: '+str(c['bodyOverlapPaths']))
    if c['minUnderbodyClearance'] is None:
        raise AssertionError('underbody clearance is unobserved')
    if c['minUnderbodyClearance'] < .12:
        raise AssertionError('underbody clearance below .12m: '+str(c))
    if 30 <= p[2] <= 38 and abs(p[0]-80) > .65:
        raise AssertionError('vehicle left bounded connector centre corridor: '+str(p))
    if not 76 <= p[0] <= 84 or not 8 <= p[2] <= 53:
        raise AssertionError('measured drive left surveyed route bounds: '+str(p))
    if abs(v['speedMps'])>.5:capture_once('yard-mule-moving-'+label,state)
    driver=v.get('driver')
    if not isinstance(driver,dict) or not driver.get('active') or not driver.get('ready') or driver.get('transitioning') or driver.get('weight',0)<.99:
        raise AssertionError('measured route requires settled, visible seated driver: '+str(driver))
    if driver.get('clip')!='sit_drive':
        raise AssertionError('measured route lacks actual sit_drive clip: '+str(driver))
    check_hand_errors(driver,'seated steering contact')
    for key in ('leftFootError','rightFootError'):
        value=driver.get(key)
        if not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=.1:
            raise AssertionError('seated pedal contact exceeds .10m: '+str(driver))


def wrapped(angle):
    return (angle+180)%360-180


return_steering = ReturnSteering()


def drive_to(target, reverse=False, timeout=60, observe=safety_sample, climb_gate=False):
    """Observe heading, use only actual W/A/S/D/Space; no yaw or transform injection."""
    started=time.monotonic();last_progress=started;best=float('inf');held=set()
    key_changes = []
    def controls(wanted):
        wanted=set(wanted)
        if wanted != held:
            key_changes.append(dict(frame=state['frame'], hostSeconds=time.monotonic(), keys=sorted(wanted)))
        for key in sorted(held-wanted):qa.key(key,False)
        for key in sorted(wanted-held):qa.key(key,True)
        held.clear();held.update(wanted)
    pilot = WalkingPaceDriver()
    # Sight further along the same observed tyre path while carrying momentum on the straight.
    return_steering.look_ahead = 6.5 if climb_gate else ReturnSteering.look_ahead
    last_throttle = None
    qa.release_all();qa.focus()
    try:
        while time.monotonic()-started < timeout*WALL_TIME:
            state=read_state();v=state['vehicle'];p=v['position'];dx,dz=target[0]-p[0],target[2]-p[2]
            distance=math.hypot(dx,dz)
            observe('reverse' if reverse else 'forward',state)
            rear = return_steering.rear_axle(v)
            if not reverse:
                return_steering.record(rear)
            if distance < best-.08:
                best=distance;last_progress=time.monotonic()
            if time.monotonic()-last_progress > 8*WALL_TIME:
                raise AssertionError(f'drive stalled without .08m progress for {8*WALL_TIME} seconds')
            if distance <= .4:
                controls(())
                brake();break
            if distance < .65 and abs(v['speedMps'])>.25:
                controls(('space',));time.sleep(.10);continue
            desired=math.degrees(math.atan2(dx,dz))+(180 if reverse else 0)
            current=math.degrees(math.atan2(v['forward'][0],v['forward'][2]))
            error=wrapped(desired-current)
            if abs(error)>65:
                raise AssertionError('heading error exceeds straight-route recovery envelope: '+str(error))
            keys = pilot.update(state, target, reverse)
            if reverse:
                # Tracking the rear axle lets the Mule begin steering before the next bend.
                steering = return_steering.key(rear, math.radians(current), state['frame'])
                keys = [key for key in keys if key not in ('a', 'd')]
                if steering:
                    keys.append(steering)
            if climb_gate and reverse and p[0] < -60.1:
                # Use the stock reverse gear on the open grade. Resume walking pace
                # on the Ward paving before the separate stop beyond the crest.
                keys = ['s'] + [key for key in keys if key in ('a', 'd')]
            if p[0] < -74 and ('w' in keys or 's' in keys):
                # Leave one brake command between power pulses on the bend.
                frame = state['frame']
                if last_throttle is not None and 0 < frame - last_throttle < 2:
                    keys = [key for key in keys if key not in ('w', 's')] + ['space']
                else:
                    last_throttle = frame
            pilot.samples[-1].update(actualKeys=list(keys), rearAxle=rear, yaw=current)
            controls(keys);time.sleep(.10)
        else:raise TimeoutError('drive route timed out')
        final=read_state();p=final['vehicle']['position']
        require(math.hypot(p[0]-target[0],p[2]-target[2])<.8,'loaded route target reached by real driving',dict(target=target,vehicle=final['vehicle']))
        require(abs(final['vehicle']['speedMps'])<.2,'vehicle stopped at route target',final['vehicle'])
        return final
    finally:
        qa.release_all()
        with suppress(OSError):
            if not reverse:
                (S.OUT / "pip-outbound-rear-axle.json").write_text(json.dumps(return_steering.track))
            with (S.OUT / "mule-physical-key-trace.jsonl").open("a") as trace:
                trace.write(json.dumps(dict(target=target, reverse=reverse, samples=pilot.samples, keyChanges=key_changes)) + "\n")


def drive_loaded_outbound():
    """Align in the wide yard before entering the unchanged narrow connector envelope."""
    for target in OUTBOUND_WAYPOINTS:
        require(mission()['loadedCount']==3,'three secured crates before staged outbound leg',dict(target=target,mission=mission()))
        drive_to(target)


def enter_vehicle():
    data=read_state();v=data['vehicle']
    entry=(v.get('points') or {}).get('entryApproach')
    walk_to(entry or [v['position'][0]-1.75,0,v['position'][2]])
    at=read_state();diag=at['vehicle'].get('entryDiagnostics')
    approach=dict(vehicle=at['vehicle'],interaction=S.snap()['interaction'],player=qa.pos())
    S.report.setdefault('cabApproaches',[]).append(approach);S.save_report()
    require(isinstance(diag,dict) and diag.get('entryEnabled') is True and diag.get('cargoBlocksEntry') is False,
            'cab entry available while empty-handed outside Mule',diag)
    prompt_contains('Drive Yard Mule')
    start=time.monotonic()
    qa.tap('e')
    entered=wait_for(lambda s:s['vehicle']['occupied'],'enter Mule with E')
    require(True,'enter Mule with real E',entered['vehicle'])
    history=[entered["vehicle"]["driver"]]
    while time.monotonic()-start<5*WALL_TIME:
        entered=read_state();d=entered['vehicle'].get('driver') or {};history.append(d)
        if d.get('clip')=='enter_vehicle':capture_once('driver-entering-mule',entered,clip='enter_vehicle')
        if d.get('active') and d.get('ready') and not d.get('transitioning') and d.get('weight',0)>=.99:
            break
        time.sleep(.06)
    else:require(False,'driver completes seated entry transition',history)
    require(any(d.get('clip')=='enter_vehicle' for d in history),'real enter_vehicle animation observed',history)
    require(history[-1].get('clip')=='sit_drive','authored seated driving clip active',history[-1])
    check_hand_errors(history[-1],'driver seated entry contact')
    ANIMATION_TRACE.extend(dict(label='enter_vehicle',animation=d) for d in history)
    if CAPTURE and 'driver-seated-front-quarter' not in CAPTURES:
        camera=S.snap()['camera'];saved={key:camera[key] for key in ('yaw','pitch','boom')}
        inspection=dict(cameraBefore=saved,vehicleHeading=entered['vehicle']['yaw'],views=[])
        S.report.setdefault('driverInspectionViews',[]).append(inspection)
        try:
            qa.yaw(entered['vehicle']['yaw']+115);qa.pitch(12);time.sleep(.25)
            capture_once('driver-seated-controls',read_state(),clip='sit_drive')
            I.wait_png('driver-seated-controls',timeout=15)
            qa.cmd('cameraBoom',boom=2.8);qa.pitch(8)
            for name,angle in (('driver-seated-side',80),('driver-seated-front-quarter',145)):
                qa.yaw(entered['vehicle']['yaw']+angle);time.sleep(.25)
                state=read_state();actual=S.snap()['camera']
                capture_once(name,state,clip='sit_drive',cameraInspection=True,
                             camera={key:actual[key] for key in ('yaw','pitch','boom')})
                # Keep this view until its original render has reached the PNG.
                path=I.wait_png(name,timeout=15)
                inspection['views'].append(dict(name=name,file=str(path),
                                                camera={key:actual[key] for key in ('yaw','pitch','boom')},
                                                vehiclePosition=state['vehicle']['position'],
                                                speedMps=state['vehicle']['speedMps']))
        finally:
            qa.cmd('cameraBoom',boom=saved['boom']);qa.yaw(saved['yaw']);qa.pitch(saved['pitch'])
            time.sleep(.25)
            after=S.snap()['camera'];inspection['cameraRestored']={key:after[key] for key in ('yaw','pitch','boom')}
            S.save_report()


def exit_vehicle():
    brake();qa.tap('e')
    history=[];deadline=time.monotonic()+5*WALL_TIME
    while time.monotonic()<deadline:
        exited=read_state();history.append(exited['vehicle'].get('driver') or {})
        if history[-1].get('clip')=='exit_vehicle':capture_once('driver-leaving-mule',exited,clip='exit_vehicle')
        if not exited['vehicle']['occupied']:break
        time.sleep(.06)
    else:require(False,'exit Mule with E',history)
    require(any(d.get('active') and d.get('clip')=='exit_vehicle' for d in history),'real exit_vehicle animation observed',history)
    ANIMATION_TRACE.extend(dict(label='exit_vehicle',animation=d) for d in history)
    qa.wait(lambda:S.snap()['player']['grounded'],4,what='safe vehicle exit grounded')
    p=qa.pos();require(S.snap()['player']['grounded'],'safe exit stands on ground',p)
    require(math.hypot(p[0]-exited['vehicle']['position'][0],p[2]-exited['vehicle']['position'][2])>1.0,
            'exit position clears vehicle centre',dict(player=p,vehicle=exited['vehicle']['position']))


def crates(state=None):
    value=mission(state).get('crates')
    if not isinstance(value,list) or len(value)!=3:
        raise AssertionError('mission must expose three crate observations')
    return value


def carry_and_load():
    before=mission()['loadedCount']
    available=[c for c in crates() if not c['onVehicle'] and not c['delivered']]
    require(bool(available),'source provision crate remains')
    c=available[0];index=c['index'];approach_slot('sourceSlots',index)
    cargo_interact('Pick up provision crate',lambda s:s['mission']['carriedIndex']==index,'lift provision crate with E','pickup_low')
    approach_slot('cargoSockets',index)
    cargo_interact('Seat crate',lambda s:s['mission']['loadedCount']==before+1 and s['mission']['carriedIndex']<0,'seat physical crate on Mule with E','load_bed')


def carry_and_unload():
    before=mission()['deliveredCount'];loaded=[c for c in crates() if c['onVehicle'] and not c['delivered']]
    require(bool(loaded),'loaded crate remains for receiving')
    c=loaded[0];index=c['index'];approach_slot('cargoSockets',index)
    cargo_interact('Lift crate for receiving',lambda s:s['mission']['carriedIndex']==index,'lift loaded crate with E','unload_bed')
    approach_slot('receiverSlots',index)
    cargo_interact('Place crate',lambda s:s['mission']['deliveredCount']==before+1 and s['mission']['carriedIndex']<0,'place crate on receiving pallet with E','place_low')


def validate_workers():
    require(len(WORKER_TRACE)>=2,'two workers retained throughout cargo run',list(WORKER_TRACE))
    for name,samples in WORKER_TRACE.items():
        carrying=[w for w in samples if w.get('stage') in ('CarryToA','CarryToB')]
        require(len(carrying)>=2,name+' observed carrying along authored route',dict(samples=len(samples),carrySamples=len(carrying)))
        require(all(w.get('poseReady') is True for w in carrying),name+' has bound hands during carrying',carrying)
        for w in carrying:check_hand_errors(w,name+' worker hand contact')
        placements=[w['placements'] for w in samples]
        require(max(placements)>min(placements),name+' actually completes a load/unload placement',dict(first=min(placements),last=max(placements)))


def resume_route(expected,start):
    """Continue spawns inside the East Gate; never aim diagonally through the perimeter wall."""
    if start[0]<49:
        route=list(RESUME_GATE_ROUTE)
    elif start[0]<60:
        route=list(RESUME_GATE_ROUTE[1:])
    else:
        # A future save that restores exterior feet still needs no trip back through the wall.
        route=list(RESUME_GATE_ROUTE[2:])
    route+=RESUME_RECEIVING_ROUTE if expected.get('deliveredCount',0)>0 else RESUME_SOURCE_ROUTE
    return route


def resume(save,expected,run):
    stop_video();finish_captures()
    qa.stop();I.launch(save=save,run=run);I.start();I.at(HOUR)
    start_video()
    data=read_state();m=data['mission']
    for key,value in expected.items():require(m[key]==value,'continue preserves '+key,dict(expected=value,actual=m[key]))
    require(m['carriedIndex']<0,'continue returns hand-held crate to durable source/socket',m)
    validate_telemetry(data)
    qa.view('follow');start=qa.pos();route=resume_route(expected,start)
    row=dict(run=run,start=start,route=route,method='real-input walking through East Gate; no teleport',legs=[])
    S.report.setdefault('resumeApproaches',[]).append(row)
    for target in route:
        walk_to(target);row['legs'].append(dict(target=target,actual=qa.pos()))
    require(len(row['legs'])==len(route),'Continue reaches the next cargo area through the actual gate',row)
    S.save_report()


def main_body():
    require(HOUR in (13.,20.5),'supported day/night test hour',HOUR)
    require(not VIDEO or CAPTURE,'video requires an explicitly separate MULE_CAPTURE=1 run')
    load_voice_contract()
    save=I.fixture_save();I.launch(save=save);I.start();I.at(HOUR);qa.view('follow')
    qa.goto(SETUP)  # Initial test staging only; no later route leg teleports.
    data=read_state();validate_telemetry(data)
    S.report['vehicleContract']=dict(sourceSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),phase=PHASE,hour=HOUR,
                                  setupLandmark=SETUP,route=[DISPATCH_POSITION,*OUTBOUND_WAYPOINTS],
                                  observedDispatchPosition=data['vehicle']['position'],loadedBidirectional=LOADED_BIDIRECTIONAL,
                                  loadedReverseRoute=[[80,0,48],[80,0,12]],
                                  repeatedOutboundRoute=[[80,0,12],*OUTBOUND_WAYPOINTS],
                                  resumeGateRoute=RESUME_GATE_ROUTE,resumeSourceRoute=RESUME_SOURCE_ROUTE,
                                  resumeReceivingRoute=RESUME_RECEIVING_ROUTE,
                                  captureEnabled=CAPTURE,videoEnabled=VIDEO,performanceQualification=not CAPTURE,
                                  teleportPolicy='initial setup only; every cargo/drive verb uses keys')
    start_video();capture_workers()
    approach_station('dispatch');interact('Take a freight run',lambda s:s['mission']['accepted'],'accept freight job with E')
    wait_voice_played('accepted')
    initial_credits=credits()
    carry_and_load()
    if PHASE=='resume':resume(save,{'loadedCount':1,'deliveredCount':0,'paid':False},'resume-part-loaded')
    carry_and_load();carry_and_load()
    require(mission()['loadedCount']==3,'three crates loaded before driving',mission())
    wait_voice_played('loaded')
    before_player=qa.pos();before_vehicle=vehicle()['position']
    qa.tap('Tab');qa.wait(lambda:qa.state()=='Inventory',5,what='Inventory at loaded Mule')
    try:
        qa.hold('w',.4)
        require(read_state()['mission']['voice']['sourcePlaying'] is False,'Inventory pauses mission voice playback')
        require(math.dist(before_player,qa.pos())<.04,'Inventory blocks walking at loaded Mule')
        require(math.dist(before_vehicle,vehicle()['position'])<.04,'parked Mule remains still during modal input')
    finally:
        if qa.state()=='Inventory':qa.tap('Escape')
    qa.wait(lambda:qa.state()=='Play',5,what='Play after loaded-Mule Inventory')
    capture_once('loaded-mule',read_state())
    enter_vehicle()
    if not CAPTURE:qa.cmd('profileStart')
    try:
        drive_loaded_outbound()
        if LOADED_BIDIRECTIONAL:
            require(mission()['loadedCount']==3,'all freight remains secured before loaded reverse',mission())
            drive_to([80,0,12],reverse=True)
            require(mission()['loadedCount']==3,'fully loaded reverse preserves three secured crates',mission())
            drive_loaded_outbound()
    finally:
        if CAPTURE:
            (S.OUT/'loaded-drive-profile-skipped.json').write_text(json.dumps(dict(reason='separate visual capture run; screenshots/video can perturb frame timing',performanceQualification=False)))
        else:
            qa.cmd('profileStop');(S.OUT/'loaded-drive-frames.json').write_text(json.dumps(qa.read('profile.json')))
    exit_vehicle()
    require(mission()['vehicleAtReceiver'],'vehicle parked inside actual receiving bay',mission())
    wait_voice_played('arrival')
    carry_and_unload()
    if PHASE=='resume':resume(save,{'loadedCount':2,'deliveredCount':1,'paid':False},'resume-part-unloaded')
    carry_and_unload();carry_and_unload()
    paid=wait_for(lambda s:s['mission']['paid'],'delivery paid')
    require(paid['mission']['deliveredCount']==3,'all three crate identities delivered',paid['mission'])
    require(credits()==initial_credits+30,'exactly30 credits paid for first delivery',dict(before=initial_credits,after=credits()))
    wait_voice_played('paid');repeat_receipt_without_voice()
    require(credits()==initial_credits+30,'repeated receipt interaction does not pay twice',credits())
    if PHASE=='resume':
        resume(save,{'loadedCount':0,'deliveredCount':3,'paid':True},'resume-paid')
        require(credits()==initial_credits+30,'paid receipt remains exactly once after continue',credits())
        repeat_receipt_without_voice()
    capture_once('received-mule',read_state())
    enter_vehicle();drive_to([80,0,12],reverse=True);exit_vehicle()
    require(mission()['paid'],'real reverse return preserves completed receipt',mission())
    validate_workers()


def main():
    global I,S,qa,ok
    import interface_qa as interface
    I=interface;S=I.S;qa=I.qa;ok=I.ok
    def body():
        try:main_body()
        finally:
            qa.release_all();stop_video();finish_captures()
            (S.OUT/'vehicle-route-trace.json').write_text(json.dumps(TRACE,indent=2))
            (S.OUT/'vehicle-animation-trace.json').write_text(json.dumps(ANIMATION_TRACE,indent=2))
            (S.OUT/'worker-contact-trace.json').write_text(json.dumps(WORKER_TRACE,indent=2))
            (S.OUT/'mission-voice-trace.json').write_text(json.dumps(VOICE_TRACE,indent=2))
            (S.OUT/'mission-voice-events.json').write_text(json.dumps(VOICE_EVENTS,indent=2))
    S.run(body)


if __name__=='__main__':main()
