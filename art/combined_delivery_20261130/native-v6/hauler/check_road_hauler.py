"""Native six-wheel candidate check. Setup landmark only; real keyboard performs all verbs.
Run through the owned bounded native wrapper. This is functional evidence, not a profile.
"""
from pathlib import Path
import sys,os,json,time,math,re
ROOT=Path("/home/teknetik/code/ao2")
sys.path.insert(0,str(ROOT/'unity/tools'))
import interface_qa as I
import check_karaveen_vehicle as K
S,qa=I.S,I.qa
TRACE=[]
raw_read=K.read_state

def state():
    raw=raw_read();matches=[v for v in raw['vehicles']if v['id']=='road_hauler_02']
    assert len(matches)==1,'exactly one native Hauler required'
    assert raw['vehicle']['id']=='yard_mule','primary mission singleton must remain Mule'
    return dict(raw,primaryVehicle=raw['vehicle'],vehicle=matches[0])

def check(value,label,detail=None):K.require(value,label,detail)
def safety(label,s=None):
    s=s or state();v=s['vehicle'];c=v['clearance'];m=v['mechanisms']
    row=dict(label=label,frame=s['frame'],seconds=s['seconds'],vehicle=v);TRACE.append(row)
    assert len(v['wheels'])==6 and v['groundedWheelCount']==6,('six supported tyres',row)
    assert all(w['groundDistance'] is not None and .64<=w['groundDistance']<=.72 and w['contactNormal'][1]>=.96 for w in v['wheels']),('six actual tyre contacts/radii/normals',row)
    assert len(c['floorSampleY'])==35 and c['maxFloorDelta']<=.10,('complete35point supported underside',row)
    assert c['minUnderbodyClearance'] is not None and c['minUnderbodyClearance']>=.4,('underbody>=.4m',row)
    assert not c['bodyOverlapPaths'],('body clearance',row)
    assert m['cornerBindings']==6 and m['maximumWheelProxyOffset']<.015 and m['maximumRigidLinkError']<.001,('mechanical bindings',row)
    d=v['driver']
    if v['occupied'] and d['active'] and d['weight']>=.99 and not d['transitioning']:
        assert all(isinstance(d.get(k),(int,float)) and math.isfinite(d[k]) and 0<=d[k]<=.08 for k in ('leftHandError','rightHandError','leftFootError','rightFootError')),('all four actual driving contacts within8cm',row)
    return s

def wait(predicate,label,seconds=8):
    until=time.monotonic()+seconds;last=None
    while time.monotonic()<until:
        last=state()
        if predicate(last):return last
        time.sleep(.05)
    raise AssertionError((label,last))

def boarding(inspection_view=None):
    s=state();approach_prompt(s['vehicle']['points']['entryApproach'],'Drive Road Hauler');K.prompt_contains('Drive Road Hauler');qa.tap('e')
    samples=[];until=time.monotonic()+120;last_attempt=time.monotonic();inspection_applied=False
    while time.monotonic()<until:
        s=state();d=s['vehicle']['driver'];samples.append(d)
        if inspection_view and s['vehicle']['occupied'] and not inspection_applied:
            qa.view(inspection_view);inspection_applied=True
        if not s['vehicle']['occupied'] and s['vehicle']['entryDiagnostics']['lastEntryResult']=='cab_door_obstructed' and time.monotonic()-last_attempt>.6:
            qa.tap('e');last_attempt=time.monotonic()
        if s['vehicle']['occupied']and d['active']and not d['transitioning']and d['weight']>=.99:break
        time.sleep(.05)
    else:raise AssertionError(('driver settles',samples))
    check(any(d['active'] and d['clip']=='hauler_climb_left' for d in samples),'native climb clip observed',samples)
    check(s['drivenId']=='road_hauler_02'and not s['primaryVehicle']['occupied'],'Hauler drives independently of mission Mule')
    check(s['vehicle']['driver']['clip']=='hauler_drive','authored Hauler seated clip bound')
    K.check_hand_errors(s['vehicle']['driver'],'Hauler seated hand contact')
    for key in ('leftFootError','rightFootError'):
        error=s['vehicle']['driver'].get(key)
        check(isinstance(error,(int,float)) and math.isfinite(error) and 0<=error<=.08,'Hauler seated '+key+' stays within8cm of actual pedal',s['vehicle']['driver'])
    wait(lambda s:s['vehicle']['mechanisms']['readyToDrive'],'doors close before driving')
    return safety('seated')

def local_point(x,z):
    v=state()['vehicle'];f=v['forward'];n=math.hypot(f[0],f[2]);fx,fz=f[0]/n,f[2]/n;p=v['position']
    return [p[0]+fz*x+fx*z,0,p[2]-fx*x+fz*z]

def around_front(side):
    # The nose is+Z. Pass the full long body, never through a cab/cargo shortcut.
    for x,z in [(3*side,6),(-3*side,6)]:
        p=local_point(x,z);qa.walk_to(p[0],p[2],tol=.3,timeout=30,run=False)

def inspect_power_bay(opened=None):
    # Inspection post is authored on the right; the panel opens on the left.
    around_front(-1);approach_prompt(local_point(2.35,.4),'Inspect Road Hauler power bay')
    before=state()['vehicle'];K.prompt_contains('Inspect Road Hauler power bay');qa.tap('e')
    s=wait(lambda s:s['vehicle']['mechanisms']['serviceLeft']>.97,'real E opens power bay panel',7)
    check(not s['vehicle']['mechanisms']['readyToDrive']and not s['vehicle']['occupied'],'open stationary service panel holds drive readiness')
    check(s['vehicle']['mechanisms']['serviceRight']<.01,'other power bay panel remains closed')
    if opened:opened()
    K.prompt_contains('Close Road Hauler power bay');qa.tap('e')
    wait(lambda s:s['vehicle']['mechanisms']['serviceLeft']<.01 and s['vehicle']['mechanisms']['readyToDrive'],'real E closes power bay panel',7)
    s=safety('power-bay-reclosed');check(abs(s['vehicle']['condition']-before['condition'])<.01,'inspection preserves vehicle condition')
    around_front(1)

def steering_check():
    before=state()['vehicle']['position'];qa.key('space',True)
    try:
        for key,sign in [('a',-1),('d',1)]:
            qa.key('w',True);qa.key(key,True)
            try:
                s=wait(lambda s:s['vehicle']['steering']*sign>.97,'full steering with real throttle and brake',4)
                safety('stationary-w-'+key,s)
                check(math.dist(before,s['vehicle']['position'])<.08,'brake holds truck during digital-axis steering check')
                wheels=s['vehicle']['wheels'];inner=0 if sign<0 else 1;outer=1-inner
                check(abs(wheels[inner]['steerAngle'])>abs(wheels[outer]['steerAngle']),'front Ackermann inner wheel turns farther',wheels[:2])
                check(all(abs(w['steerAngle'])<.01 for w in wheels[2:]),'four tandem wheels remain unsteered',wheels[2:])
            finally:qa.key('w',False);qa.key(key,False)
            wait(lambda s:abs(s['vehicle']['steering'])<.03,'steering returns to centre',4)
    finally:qa.release_all()

def settings_check():
    qa.cmd('settingsSnapshot');actual=qa.read('settings.json');video=actual['video']
    check(video['textureLimit']==int(os.environ.get('RH_TEXTURE_LIMIT','0')) and actual['textureLimit']==int(os.environ.get('RH_TEXTURE_LIMIT','0')),'actual private texture limit matches declared test scope',actual)
    check(video['width']==int(os.environ.get('RH_WIDTH','1920')) and video['height']==int(os.environ.get('RH_HEIGHT','1080')),'actual private resolution matches declared test scope',video)
    check(video['renderPercent']==int(os.environ.get('RH_RENDER_PERCENT','100')) and abs(actual['renderScale']-int(os.environ.get('RH_RENDER_PERCENT','100'))/100)<.005,'actual internal render percentage matches declared test scope',actual)
    environment=qa.read('environment.json')
    check('llvmpipe' in environment['gpu'].lower() and environment['api']=='OpenGLCore','actual Unity renderer is Mesa software OpenGLCore',environment)
    check(video['shadows']==0 and video['antiAliasing']==1 and not actual['postProcessing'] and actual['msaa']==1,'private software rendering uses shadows off/no postFX/no MSAA',actual)
    S.report['nativeEnvironment']=environment
    S.report['rendererScope']='CPU llvmpipe,640x360/internal50%,quarter textures,shadows/postFX/MSAA off; controls and physics only, no hardware or visual/performance certificate'
    S.report['privateSettings']=actual;S.report['performanceQualification']=False;S.save_report()

def start_continue():
    qa.wait_menu();qa.release_all();qa.activate('continue-game')
    qa.wait(lambda:qa.state()=='Play',60,what='explicit real-key Continue enters Play')
    qa.release_all();time.sleep(1);qa.PARK=I.PARK_PIXEL
    # A cold software driver can compile the first city frame for longer than the bridge timeout.
    # Wait only on file snapshots, with a separate bounded startup phase; gameplay timeouts stay intact.
    initial=qa.snap()['frame'];began=time.monotonic();samples=[]
    while time.monotonic()-began<90:
        if not qa.alive():raise RuntimeError('software player exited during first-city warmup')
        frame=qa.snap()['frame'];samples.append(dict(seconds=time.monotonic()-began,frame=frame))
        (S.OUT/('software-warmup-'+qa.RUN.name+'.json')).write_text(json.dumps(samples,indent=2)+'\n')
        if frame>=initial+5:break
        time.sleep(1)
    else:raise AssertionError(('software renderer did not advance5cityframes within90s',samples))
    S.report.setdefault('softwareWarmups',[]).append(samples);S.save_report()

def review_logs():
    rows=[];fatal=[]
    for log in sorted(S.OUT.rglob('Player.log')):
        errors=qa.log_errors(run=str(log.parent));exceptions=[]
        for row in errors:
            if re.search(r'\b\w*Exception\b|NullReference|MissingReference|UnassignedReference|Assertion failed|SIGSEGV|double fault|Fatal error',row['text']):exceptions.append(row)
        rows.append(dict(file=str(log),allMatchedErrors=errors,runtimeExceptions=exceptions));fatal.extend(exceptions)
    (S.OUT/'all-runtime-log-review.json').write_text(json.dumps(rows,indent=2)+'\n')
    S.report['allRunLogReview']=rows
    check(bool(rows),'native Player.log files retained and reviewed across all runs',list(r['file']for r in rows))
    check(not fatal,'all native runs have no runtime exceptions/assertions/crash lines',fatal)

def drive_prefix(direction):
    # Keep the authored bay and follow the actual supported departure curve.
    # This is an8m guide prefix, never a claim for the full52m route.
    import check_road_hauler_route as route
    assert route.R is sys.modules[__name__], 'route must share canonical state/safety/TRACE module'
    all_rows=json.loads(Path(__file__).with_name('survey-path.json').read_text())['rows']
    rows=[all_rows[0]];arc=0.
    for row in all_rows[1:]:
        arc+=math.dist(rows[-1]['rear'],row['rear']);rows.append(row)
        if arc>=8:break
    assert 8<=arc<8.5 and len(rows)<len(all_rows),('bounded surveyed departure prefix',arc,len(rows))
    (S.OUT/'hauler-short-guide.json').write_text(json.dumps(dict(scope='first8m rear-arclength of same336guide; full route remains separate',rearArcMetres=arc,rows=rows),indent=2)+'\n')
    try:return route.follow(rows,direction)
    finally:(S.OUT/'hauler-short-guide-controller.json').write_text(json.dumps(route.CONTROL,indent=2)+'\n')

def body():
    K.I=I;K.S=S;K.qa=qa;K.ok=I.ok;K.read_state=state;K.safety_sample=safety
    check(not K.CAPTURE and not K.VIDEO,'functional run has no capture/encoder profiling interference')
    save=I.fixture_save(extra_items=(('scrap_coil',20),));path=save/'ward-save.json';d=json.loads(path.read_text());d['vehicles']=[dict(id='road_hauler_02',state=dict(version=1,position=dict(x=83,y=.05,z=-4),yaw=0,condition=55,motorUpgraded=False))];path.write_text(json.dumps(d,indent=2)+'\n')
    I.launch(save=save);start_continue();settings_check();I.at(float(os.environ.get('HAULER_HOUR','13')));qa.view('follow');qa.goto('km_dispatch')
    s=safety('initial');check(not s['vehicle']['occupied']and abs(s['vehicle']['condition']-55)<.01,'private fixture loads Hauler condition independently',s['vehicle'])
    # Walk down the retained pedestrian spine, then approach from the driver's side.
    qa.walk_to(80,0,tol=.4,timeout=35,run=False);qa.walk_to(80,-2.7,tol=.4,timeout=20,run=False)
    boarding();steering_check()
    # The first native gate is a short actual forward/reverse/brake demonstration.
    # A longer swept route is a separate run; never infer it from the static survey.
    start=state()['vehicle']['position'];s=drive_prefix(1)
    check(math.dist(start,s['vehicle']['position'])>=3,'surveyed departure uses at least3m actual real-key movement',s['vehicle'])
    s=safety('braked');check(abs(s['vehicle']['speedMps'])<.2,'real Space brakes the six-wheel Hauler')
    # Modal input must hold the occupied truck stationary.
    qa.tap('Escape');before=state()['vehicle']['position'];qa.hold('w',.8);qa.release_all();after=state()['vehicle']['position'];check(math.dist(before,after)<.1,'pause blocks driving input');qa.tap('Escape')
    drive_prefix(-1);s=safety('reverse-return');check(s['vehicle']['condition']>=54.9,'short drive/reverse causes no collision wear')
    qa.tap('e');history=[];deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        s=state();history.append(s['vehicle']['driver'])
        if not s['vehicle']['occupied']:break
        time.sleep(.05)
    else:raise AssertionError(('physical driver exit',history))
    check(any(d['active'] and d['clip']in ('hauler_exit_left','hauler_exit_right')for d in history),'native authored exit clip observed',history)
    qa.wait(lambda:S.snap()['player']['grounded'],4,what='Hauler safe exit grounded')
    check(not state()['primaryVehicle']['occupied'],'Mule remains independently parked after truck exit')

def main():
    def run():
        try:body()
        finally:
            qa.release_all();(S.OUT/'hauler-native-trace.json').write_text(json.dumps(TRACE,indent=2)+'\n');S.stop();review_logs()
    S.run(run)
if __name__=='__main__':main()
