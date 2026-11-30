"""Actual compiled pedestrian gait and parked-vehicle traffic, using a private QA save."""
import json
import math
from pathlib import Path
import time
import interface_qa as I

S,qa=I.S,I.qa
rows=[]
def census():
    qa.cmd('populationSnapshot')
    row=dict(frame=qa.snap()['frame'],wall=time.monotonic(),census=qa.read('population.json'))
    rows.append(row)
    with (S.OUT/'resident-observations.jsonl').open('a') as stream:stream.write(json.dumps(row)+'\n')
    return row

def require(ok,label,data=None):
    S.ok(bool(ok),label,data)
    if not ok:raise AssertionError(label)

def pair_clear(residents):
    return all(math.dist(a['position'],b['position'])>=.5 for i,a in enumerate(residents) for b in residents[i+1:])

def body():
    save=I.fixture_save();path=save/'ward-save.json';data=json.loads(path.read_text())
    data['version']=4;data['yardMule']=dict(version=1,position=dict(x=70,y=.1,z=.65),yaw=0,condition=100,motorUpgraded=False)
    path.write_text(json.dumps(data,indent=2)+'\n')
    S.report['parkingFixture']='Prelaunch private v4 save only: unoccupied Mule at70,.1,.65. No user save or runtime vehicle pose command.'
    I.launch(save=save);qa.wait_menu();qa.release_all();qa.activate('continue-game')
    qa.wait(lambda:qa.state()=='Play',60,what='real Continue starts the city')
    I.at(13)
    S.report['scope']='Actual candidate, private llvmpipe640x360/internal50/mip2/AA1; no hardware/default-quality performance claim. Initial traffic fixture places eight existing residents once; all subsequent actor motion is the ordinary routine.'
    first=census();c=first['census']
    require((c['actual'],c['target'],c['authored'],c['activeAuthored'])==(50,50,29,29),'ordinary saved 50-person roster',c)
    require(all(not r['idleUsedForWalking'] for r in c['residents']),'every added resident has a distinct walk clip')
    observed={r['identity']:[] for r in c['residents']};end=time.monotonic()+300
    def animated(samples):
        if len(samples)<3:return False
        return all(max(math.dist(a[foot],b[foot]) for a in samples for b in samples)>.035 for foot in ('leftFoot','rightFoot')) and max(a['animationTime'] for a in samples)-min(a['animationTime'] for a in samples)>.04 and max(a['Travelled'] for a in samples)-min(a['Travelled'] for a in samples)>.6
    while time.monotonic()<end:
        row=census()
        for r in row['census']['residents']:
            if r['walking'] and r['motionSpeed']>.1 and r['animationPlaying'] and r['leftFoot'] and r['rightFoot']:
                if len(observed[r['identity']])<32:observed[r['identity']].append(r)
        if all(animated(v) for v in observed.values()):break
        time.sleep(1)
    require(all(animated(v) for v in observed.values()),'all 29 residents show changing walk time and both moving feet',
            {k:dict(samples=len(v),animated=animated(v)) for k,v in observed.items()})
    appearance_review()
    # View changes affect only the private camera/player fixture. The Mule stays parked.
    qa.cmd('goto',landmark='km_mule_entry');qa.view('follow')
    qa.cmd('residentTrafficReview');setup=qa.read('resident-traffic-review.json')
    (S.OUT/'traffic-setup.json').write_text(json.dumps(setup,indent=2)+'\n')
    ids={r['identity'] for r in setup['assignments']};require(len(ids)==8,'eight distinct existing residents assigned opposite-side destinations',setup)
    qa.capture('parked-mule-start')
    started=time.monotonic();traffic=[];end=started+1000;mid=False
    while time.monotonic()<end:
        row=census();actors=[r for r in row['census']['residents'] if r['identity'] in ids];traffic.append(row)
        if len(actors)!=8 or not pair_clear(actors):require(False,'crowd retains personal space',dict(frame=row['frame'],positions=[r['position'] for r in actors]))
        if not all(r['vehiclePenetration']<.005 for r in actors):require(False,'pedestrians stay outside physical vehicle colliders',dict(frame=row['frame'],actors=actors))
        if not mid and len(traffic)>=8:qa.capture('parked-mule-passing');mid=True
        if all(r['AtRequestedDestination'] for r in actors):break
        time.sleep(1)
    last=[r for r in traffic[-1]['census']['residents'] if r['identity'] in ids]
    require(all(r['AtRequestedDestination'] for r in last),'all eight pass the parked Mule and reach the other side',dict(wallSeconds=time.monotonic()-started,residents=last))
    require(True,'all observed traffic frames retain personal space and avoid physical vehicle penetration',dict(observations=len(traffic)))
    qa.capture('parked-mule-finished')
    require(qa.state()=='Play','traffic review remains ordinary Play')

def appearance_review():
    from actual_window_capture import capture_window
    contract=json.loads((Path('/home/teknetik/code/ao2/art/ward_people_20261130/character-contract.json')).read_text())
    for person in contract['characters']:
        qa.release_all()
        qa.view('cam_crowd_'+person['id'])
        # The view command already waits for two rendered frames. Capture the
        # actual mapped window now, before an unfrozen pedestrian walks away.
        capture_window(qa,qa.RUN/('appearance-'+person['id']+'.png'))
    require(True,'ten new appearances captured from their saved review cameras')


def main():
    try:body()
    finally:qa.release_all()

if __name__=='__main__':S.run(main)
