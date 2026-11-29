"""Native six-wheel candidate check. Setup landmark only; real keyboard performs all verbs.
Run through the owned bounded native wrapper. This is functional evidence, not a profile.
"""
from pathlib import Path
import sys,os,json,time,math
ROOT=Path(__file__).resolve().parents[3]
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
    assert c['minUnderbodyClearance'] is not None and c['minUnderbodyClearance']>=.4,('underbody>=.4m',row)
    assert not c['bodyOverlapPaths'],('body clearance',row)
    assert m['cornerBindings']==6 and m['maximumWheelProxyOffset']<.015 and m['maximumRigidLinkError']<.001,('mechanical bindings',row)
    return s

def wait(predicate,label,seconds=8):
    until=time.monotonic()+seconds;last=None
    while time.monotonic()<until:
        last=state()
        if predicate(last):return last
        time.sleep(.05)
    raise AssertionError((label,last))

def boarding():
    s=state();K.walk_to(s['vehicle']['points']['entryApproach']);K.prompt_contains('Drive Road Hauler');qa.tap('e')
    samples=[];until=time.monotonic()+8
    while time.monotonic()<until:
        s=state();d=s['vehicle']['driver'];samples.append(d)
        if s['vehicle']['occupied']and d['active']and not d['transitioning']and d['weight']>=.99:break
        time.sleep(.05)
    else:raise AssertionError(('driver settles',samples))
    check(any(d['clip']=='hauler_climb_left' for d in samples),'native climb clip observed',samples)
    check(s['drivenId']=='road_hauler_02'and not s['primaryVehicle']['occupied'],'Hauler drives independently of mission Mule')
    check(s['vehicle']['driver']['clip']=='hauler_drive','authored Hauler seated clip bound')
    K.check_hand_errors(s['vehicle']['driver'],'Hauler seated hand/foot contact')
    wait(lambda s:s['vehicle']['mechanisms']['readyToDrive'],'doors close before driving')
    return safety('seated')

def body():
    K.I=I;K.S=S;K.qa=qa;K.ok=I.ok;K.read_state=state;K.safety_sample=safety
    check(not K.CAPTURE and not K.VIDEO,'functional run has no capture/encoder profiling interference')
    save=I.fixture_save(extra_items=(('scrap_coil',20),));path=save/'ward-save.json';d=json.loads(path.read_text());d['vehicles']=[dict(id='road_hauler_02',state=dict(version=1,position=dict(x=83,y=.05,z=-4),yaw=0,condition=55,motorUpgraded=False))];path.write_text(json.dumps(d,indent=2)+'\n')
    I.launch(save=save);I.start();I.at(float(os.environ.get('HAULER_HOUR','13')));qa.view('follow');qa.goto('km_dispatch')
    s=safety('initial');check(not s['vehicle']['occupied']and abs(s['vehicle']['condition']-55)<.01,'private fixture loads Hauler condition independently',s['vehicle'])
    # Walk down the retained pedestrian spine, then approach from the driver's side.
    qa.walk_to(80,0,tol=.4,timeout=35,run=False);qa.walk_to(80,-2.7,tol=.4,timeout=20,run=False)
    boarding()
    # The first native gate is a short actual forward/reverse/brake demonstration.
    # A longer swept route is a separate run; never infer it from the static survey.
    start=state()['vehicle']['position'];qa.key('w',True)
    try:
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            s=safety('forward');p=s['vehicle']['position']
            if math.dist(p,start)>=3:break
            time.sleep(.1)
        else:raise AssertionError('Hauler failed real W movement')
    finally:qa.release_all()
    K.brake();s=safety('braked');check(abs(s['vehicle']['speedMps'])<.2,'real Space brakes the six-wheel Hauler')
    # Modal input must hold the occupied truck stationary.
    qa.tap('Escape');before=state()['vehicle']['position'];qa.key('w',True);time.sleep(.8);qa.release_all();after=state()['vehicle']['position'];check(math.dist(before,after)<.1,'pause blocks driving input');qa.tap('Escape')
    K.drive_to(start,reverse=True,timeout=35);s=safety('reverse-return');check(s['vehicle']['condition']>=54.9,'short drive/reverse causes no collision wear')
    qa.tap('e');history=[];deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        s=state();history.append(s['vehicle']['driver'])
        if not s['vehicle']['occupied']:break
        time.sleep(.05)
    else:raise AssertionError(('physical driver exit',history))
    check(any(d['clip']in ('hauler_exit_left','hauler_exit_right')for d in history),'native authored exit clip observed',history)
    qa.wait(lambda:S.snap()['player']['grounded'],4,what='Hauler safe exit grounded')
    check(not state()['primaryVehicle']['occupied'],'Mule remains independently parked after truck exit')

def main():
    def run():
        try:body()
        finally:
            qa.release_all();(S.OUT/'hauler-native-trace.json').write_text(json.dumps(TRACE,indent=2)+'\n')
    S.run(run)
if __name__=='__main__':main()
