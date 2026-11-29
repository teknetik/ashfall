"""Matched districts-r3b / vehicle-candidate native frame samples; root launches one process per hour.

Run via the scene owner's locked, capped native wrapper with MULE_PROFILE_HOUR=13
or20.5 and MULE_PROFILE_LABEL=baseline|candidate. The wrapper must supply
ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072. This helper verifies global
mipmapLimit0 and the applied private budget, then stops the periodic texture scans.
It does not change shipping graphics defaults, call vehicle APIs, use km_* landmarks,
capture images/video, or interpret GPU timings. Reuse this exact file/settings for A/B.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

I = S = qa = None
CAMERAS = ('cam_kav_arrival','cam_kav_trade','cam_kav_overview')
WARM_SECONDS = 5
SAMPLE_SECONDS = 8
WALK_ROUTE = ((80,0),(80,28),(80,0))
ROWS = []


def require(value,label,detail=None):
    if not S.ok(bool(value),label,detail):raise AssertionError(label)


def distribution(frames):
    """Keep raw frames separately. Frame duration describes observed cadence, not GPU execution."""
    values=[];invalid=[];hitches=[];elapsed=0.
    for index,frame in enumerate(frames):
        dt=frame.get('dt')
        if not isinstance(dt,(int,float)) or not math.isfinite(dt) or dt<=0:
            invalid.append(index);continue
        ms=dt*1000;values.append(ms);elapsed+=dt
        if ms>50:
            hitches.append(dict(index=index,elapsedSeconds=elapsed,frameMs=ms,state=frame.get('state'),
                                speed=frame.get('speed'),mainMs=frame.get('mainMs'),renderMs=frame.get('renderMs'),
                                allocatedBytes=frame.get('allocatedBytes')))
    if not values:raise AssertionError('profile contains no finite positive frame durations')
    ordered=sorted(values)
    def percentile(q):return ordered[min(len(ordered)-1,int(q*(len(ordered)-1)+.5))]
    summary=dict(frames=len(values),rawFrames=len(frames),invalidFrameIndices=invalid,seconds=sum(values)/1000,
                 averageFps=1000*len(values)/sum(values),minMs=ordered[0],p50Ms=percentile(.5),p95Ms=percentile(.95),
                 p99Ms=percentile(.99),maxMs=ordered[-1],states=sorted({f.get('state','missing') for f in frames}),
                 hitchCounts={str(limit):sum(value>limit for value in values) for limit in (16.667,33.333,50,100,200)},
                 gpuTiming='not interpreted or certified; raw native fields retained')
    return summary,hitches


def save_json(name,data):
    (S.OUT/name).write_text(json.dumps(data,indent=2)+'\n')


def measure(label,work):
    before=S.snap();started=time.monotonic();qa.cmd('profileStart')
    try:work()
    finally:
        qa.release_all();qa.cmd('profileStop')
        frames=qa.read('profile.json');save_json(label+'-frames.json',frames)
        summary,hitches=distribution(frames)
        row=dict(label=label,hostSeconds=time.monotonic()-started,summary=summary,
                 startPlayer=before['player'],startCamera=before['camera'])
        ROWS.append(row);save_json(label+'-summary.json',row);save_json(label+'-hitches.json',hitches)
        save_json('matched-profiles.json',ROWS);S.report['profiles']=ROWS
        require(not summary['invalidFrameIndices'],label+' has valid frame durations',summary)
        require(summary['states']==['Play'],label+' samples remain in ordinary Play',summary)


def walk_loop(label):
    legs=[]
    for index,(x,z) in enumerate(WALK_ROUTE[1:]):
        qa.walk_to(x,z,tol=.25,timeout=40,run=False)
        snap=S.snap();p=snap['player']['position']
        if math.hypot(p[0]-x,p[2]-z)>.35:raise AssertionError(label+' foot endpoint not reached: '+str(p))
        if abs(p[1])>.15 or not snap['player']['grounded']:raise AssertionError(label+' unsupported spine endpoint: '+str(snap['player']))
        if snap['camera'].get('overlaps'):raise AssertionError(label+' follow camera overlaps geometry: '+str(snap['camera']['overlaps']))
        legs.append(dict(index=index,target=[x,0,z],actual=p,frame=snap.get('frame')))
    qa.release_all();return legs


def applied_streaming():
    def latest():
        try:
            lines=(qa.RUN/'texture-streaming.jsonl').read_text().splitlines()
            return json.loads(lines[-1]) if lines else None
        except (FileNotFoundError,IndexError,json.JSONDecodeError):return None
    value=qa.wait(latest,5,what='private texture streaming budget observation');settings=value['global']
    require(settings['active'] is True,'private texture streaming remains enabled',settings)
    require(abs(settings['budgetMB']-3072)<.1,'applied private streaming target is3072MB',settings)
    require(settings['mipmapLimit']==0,'global source-texture mipmap limit is0',settings)
    save_json('streaming-applied.json',value)
    qa.cmd('setActive',prefix='Texture streaming probe',active=False);changed=qa.read('set-active.json')
    require(changed['changed']==1,'periodic texture diagnostic scans stopped before warm-up/profiling',changed)


def body():
    hour=float(os.environ.get('MULE_PROFILE_HOUR','13'))
    require(hour in (13.,20.5),'one supported hour per process',hour)
    require(os.environ.get('ATHEN_TEXSTREAM_PROBE')=='1' and os.environ.get('ATHEN_TEXSTREAM_BUDGET')=='3072',
            'wrapper explicitly supplies private3072MB probe environment')
    require(os.environ.get('ATHEN_TEXSTREAM_OFF')!='1','streaming-off override is absent')
    I.launch();qa.wait_menu();qa.release_all();qa.activate('continue-game')
    qa.wait(lambda:qa.state()=='Play',60,what='Play after Continue');qa.release_all();time.sleep(1)
    S.full_condition();I.at(hour);qa.cmd('resize',width=1920,height=1080)
    qa.wait(lambda:S.snap().get('width')==1920 and S.snap().get('height')==1080,5,what='1920x1080 native render')
    applied_streaming();qa.cmd('settingsSnapshot');settings=qa.read('settings.json')
    require(settings['textureLimit']==0,'native settings preserve mipmapLimit0',settings['textureLimit'])
    save_json('settings-start.json',settings);save_json('environment.json',qa.read('environment.json'))
    exe=Path(qa.EXE);runtime=exe.parent/(exe.stem+'_Data')/'Managed/AthenHill.Runtime.dll'
    contract=dict(hour=hour,label=os.environ.get('MULE_PROFILE_LABEL','unlabelled'),executable=str(exe),
                  helperSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  runtimeSha256=hashlib.sha256(runtime.read_bytes()).hexdigest() if runtime.is_file() else None,
                  cameras=list(CAMERAS),warmSeconds=WARM_SECONDS,sampleSeconds=SAMPLE_SECONDS,
                  walkRoute=[[x,0,z] for x,z in WALK_ROUTE],walkMode='ordinary real W presses; no sprint; follow boom4.2/pitch12',
                  initialStaging='existing karaveen_spine landmark only',resolution=[1920,1080],mipmapLimit=0,
                  privateStreamingBudgetMB=3072,periodicTextureScans=False,captures=False,encoding=False,
                  gpuTimingClaims=False,fullResolutionResidencyEveryFrameCertified=False,
                  environment={k:os.environ.get(k) for k in ('ATHEN_TEXSTREAM_PROBE','ATHEN_TEXSTREAM_BUDGET','ATHEN_TEXSTREAM_REDUCTION','ATHEN_TEXSTREAM_OFF','ATHEN_MATERIAL_TUNE')})
    S.report['vehicleIncrementContract']=contract;save_json('profile-contract.json',contract)
    for camera in CAMERAS:
        qa.goto('karaveen_spine');qa.view(camera);time.sleep(WARM_SECONDS)
        measure(camera,lambda:time.sleep(SAMPLE_SECONDS))
    qa.goto('karaveen_spine');qa.view('follow');I.third_person(boom=4.2);qa.pitch(12);qa.yaw(0)
    time.sleep(WARM_SECONDS);save_json('spine-warm-legs.json',walk_loop('warm'))
    measured_legs=[]
    measure('spine-walk',lambda:measured_legs.extend(walk_loop('sample')))
    save_json('spine-measured-legs.json',measured_legs)
    qa.cmd('settingsSnapshot');end=qa.read('settings.json');save_json('settings-end.json',end)
    require(end['video']==settings['video'] and end['textureLimit']==0,'same graphics settings retained across samples')
    require(len(ROWS)==4,'three fixed views and one warmed real-input walk recorded',list(row['label'] for row in ROWS))


def main():
    global I,S,qa
    import interface_qa as interface
    I=interface;S=I.S;qa=I.qa
    # S.run's generic error handler takes an error-state screenshot. Keep even failed
    # profile runs capture-free; S.finish still scans errors and closes the owned player.
    try:body()
    except Exception as error:
        S.report['error']=traceback.format_exc();S.ok(False,'matched profile helper completed',str(error))
    finally:
        try:qa.release_all()
        except Exception:pass
    sys.exit(S.finish())


if __name__=='__main__':main()
