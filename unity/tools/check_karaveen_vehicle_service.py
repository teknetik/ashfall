"""Separate native service/cancel/recovery check; root launches serially in its capped wrapper.

Uses an isolated damaged Mule, winding stock and 200 credits. Landmarks stage the depot,
Salvage and yard. Real E searches the wreck and opens the winding bench. The winding jig, service, payment and driving all use real input.
This is acceptance QA, not a performance sample; capture/encoding remains disabled.
"""
import json
import hashlib
import math
import os
import shutil
from pathlib import Path
import time

import check_karaveen_vehicle as K

I = S = qa = None
WORKSHOP_ONLY = os.environ.get('MULE_WORKSHOP_ONLY')=='1'
START_COILS = 1 if WORKSHOP_ONLY else 20
POSTS = {'repair':[74.5,0,6.5],'upgrade':[74.5,0,9.5],'recovery':[74.5,0,12.5]}


def inventory():
    session=S.snap()['session']
    return dict(coils=int(session['quantities'].get('scrap_coil',0)),credits=int(session['credits']))


def service_approach(name):
    p=POSTS[name]
    if WORKSHOP_ONLY and name=='upgrade':
        # Stop when the actual post is usable. Low frame rates can carry a
        # walking character through an arbitrary 25 cm test waypoint.
        qa.walk_to(p[0]-1.2,p[2],tol=.6)
        qa.face(p[0],p[2])
        qa.wait(lambda:any(term in (S.snap()['interaction']['prompt'] or '').lower()
                           for term in ('motor winding','winding instructions','torque winding','installed torque motor')),
                12,what='motor service post in reach')
        return
    K.walk_to([p[0]-1.2,0,p[2]]);qa.face(p[0],p[2])


def voice_tags(key,kind='played'):
    return {(event['run'],event['tag']) for event in K.voice_events(key,kind)}


def wait_new_voice(key,previous):
    K.wait_for(lambda state:bool(voice_tags(key)-previous),key+' has a new actual voice playback',timeout=20)
    fresh=voice_tags(key)-previous
    K.require(bool(fresh&voice_tags(key,'queued')),key+' new spoken line has its own queued caption tag',sorted(fresh))
    return fresh


def require_sources_restored(state):
    slots={slot['index']:slot['position'] for slot in state['mission']['sourceSlots']}
    for crate in state['mission']['crates']:
        K.require(not crate['onVehicle'] and not crate['delivered'] and math.dist(crate['position'],slots[crate['index']])<.01,
                  'cancel physically restores provision crate '+str(crate['index']),crate)


def fixture():
    save=I.fixture_save(extra_items=(('scrap_coil',START_COILS),('copper_filament',2)));path=save/'ward-save.json';data=json.loads(path.read_text())
    data['version']=4
    data['yardMule']=dict(version=1,position=dict(x=83.5,y=.1,z=12),yaw=0,condition=100 if WORKSHOP_ONLY else 55,motorUpgraded=False)
    path.write_text(json.dumps(data,indent=2)+'\n')
    S.report['fixture']=dict(inventory=dict(coils=START_COILS,credits=200),initialVehicle=data['yardMule'],
                             purpose='healthy work-order test drive' if WORKSHOP_ONLY else 'private damaged vehicle for repair-cost test')
    return save


def play_winding():
    import check_steady_hands_bench as bench
    for _ in range(24):  # eight ordinary actions plus room for recovery and redirected picks
        state=bench.settled()
        if not state.get('open'):
            grade=(state.get('lastResult') or {}).get('quality')
            K.require(grade in ('Rough','Standard','Fine'),'bench graded the fitted winding',grade)
            return grade
        action=bench.action(state,state['next'])
        K.require(action is not None,'winding jig offers a physical action',state['next'])
        bench.free_hand(action)
        K.require(bench.take_tool(action),'winding tool in hand',action.get('tool'))
        result=bench.VERBS[action['verb']](bench.action(bench.settled(),action['id']) or action)
        if result=='redirected':
            continue
        if not result:
            bench.trace('winding-input',bench.asm())
        K.require(result,'winding action completed by input',action['id'])
    raise AssertionError('winding jig did not finish')


def recover_and_wind():
    K.prompt_contains('Take motor winding work order')
    qa.tap('e')
    qa.wait(lambda:S.snap()['journal']['tracked']=='karaveen_mule_winding',5,what='work order tracked')
    K.require('depot' in S.snap()['journal']['trackedObjective'].lower(),'work order points to a real salvage source')
    K.require(S.snap()['session']['quantities'].get('mule_stator_core',0)==0,'fixture begins without a core')
    qa.goto('berms_foreman_hall')
    found=qa.heap_search('D-worker-carcass')
    K.require('carcass' in found['prompt'].lower(),'searched an industrial wreck by hand',found['prompt'])
    qa.wait(lambda:qa.state()=='Loot',6,what='wreck loot window')
    tile='loot-cache-mule_stator_core'
    K.require(any(e.get('name')==tile and e.get('visible') for e in qa.ui()['elements']),'the recovered stator has its own selectable loot tile')
    I.click(tile,park_after=False)
    qa.wait(lambda:S.snap()['session']['quantities'].get('mule_stator_core',0)==1,6,what='chosen stator in pack')
    if qa.state()=='Loot':qa.tap('Escape')
    K.require(S.snap()['session']['quantities'].get('mule_stator_core')==1,'first carcass supplied a stator core')
    qa.goto('salvage_bench')
    qa.tap('e')
    qa.wait(lambda:qa.state()=='Assembly' and (S.snap().get('assembly') or {}).get('recipe')=='assembly_wound_coil',8,what='real winding bench')
    K.require(not S.snap()['assembly']['detached'],'the winding jig reserves actual ingredients')
    grade=play_winding()
    qa.wait(lambda:qa.state()=='Play' and S.snap()['session']['quantities'].get('wound_coil',0)>0,8,what='finished coil in pack')
    qa.goto('km_dispatch')
    service_approach('upgrade')
    return grade


def drive_loaded_mule(bonus):
    K.enter_vehicle()
    start=len(K.TRACE)
    K.drive_to([80,0,22])
    # Compare measured WheelCollider torque against the actual fixed-step throttle, including diagonal input.
    powered=[f['vehicle'] for f in K.TRACE[start:] if abs(f['vehicle']['throttle'])>.1]
    K.require(bool(powered),'recorded powered frames with a secured crate')
    for vehicle in powered:
        expected=500*vehicle['throttle']*(1+bonus/100)*(.55+.45*vehicle['condition']/100)
        observed=sum(wheel['driveTorque'] for wheel in vehicle['wheels'])
        if abs(observed-expected)>.1:
            raise AssertionError(f"Wheel torque {observed} Nm did not match demanded {expected} Nm")
    K.require(True,'loaded wheels deliver the torque earned at the bench',dict(frames=len(powered),bonus=bonus))


def series_checkpoint(path):
    origin=Path(path)
    save=S.OUT/'save'
    save.mkdir(exist_ok=True)
    shutil.copy2(origin,save/'ward-save.json')
    S.report['continuedFrom']=dict(path=str(origin),sha256=hashlib.sha256(origin.read_bytes()).hexdigest())
    return save


def approach_handoff(target,prompt):
    """Use the game's grounded handoff distance and visible prompt on the actual side of the load."""
    point=target['position']
    approach=target['approachPosition']
    deadline=time.monotonic()+75
    while time.monotonic()<deadline:
        snap=S.snap();feet=snap['player']['position']
        distance=math.hypot(feet[0]-point[0],feet[2]-point[2])
        if distance<=1.03 and snap['player']['grounded']:
            qa.face(point[0],point[2])
            if prompt.lower() in (S.snap()['interaction']['prompt'] or '').lower():
                K.require(True,prompt+' reached through the live interaction',dict(distanceMetres=distance,feet=feet))
                return
        # Walk toward the open side of the crate or bed. Check the real prompt
        # after each footstep so a low frame rate cannot skip a valid handoff.
        qa.face(approach[0],approach[2])
        qa.hold('w',min(.5,max(.08,(distance-.75)/5)))
        qa.settle_frames(1)
    raise AssertionError((prompt,qa.pos(),point,S.snap()['interaction']['prompt']))


def drive_from_workshop_save(path):
    """Continue the actual installed winding, load one crate and measure a straight loaded start."""
    K.load_voice_contract()
    I.launch(save=series_checkpoint(path));I.start();qa.goto('km_dispatch')
    s=K.read_state()
    bonus=s['vehicle']['pullBonusPercent']
    K.require(s['vehicle']['motorUpgraded'] and bonus==20 and inventory()['credits']==180,
              'Continue restored the paid Fine winding and its +20% pull')
    if not s['mission']['accepted']:
        K.prompt_contains('Take a freight run')
        qa.tap('e')
        s=K.wait_for(lambda row:row['mission']['accepted'],'freight run accepted',timeout=35)
    index=next(c['index'] for c in s['mission']['crates'] if not c['delivered'] and not c['onVehicle'])
    source=K.slot('sourceSlots',index,s)
    approach_handoff(source,'Pick up provision crate')
    qa.tap('e')
    K.wait_for(lambda row:row['mission']['carriedIndex']==index and not row['mission']['handlingCargo'],'crate lifted by hand',timeout=45)
    # Leave the pallet row at its open south end and approach the west side of the bed.
    qa.walk_to(76.7,11.6,tol=.6)
    qa.walk_to(80,10.6,tol=.7)
    socket=K.slot('cargoSockets',index,K.read_state())
    approach_handoff(socket,'Seat crate on the Mule')
    qa.tap('e')
    s=K.wait_for(lambda row:row['mission']['loadedCount']==1 and not row['mission']['handlingCargo'],'crate seated on the Mule',timeout=45)
    crate=next(c for c in s['mission']['crates'] if c['index']==index)
    K.require(crate['onVehicle'] and s['mission']['loadedMassKg']>0,'real load secured in the cargo socket',
              dict(index=index,massKg=s['mission']['loadedMassKg'],position=crate['position']))
    entry=s['vehicle']['points']['entryApproach']
    qa.walk_to(entry[0],entry[2],tol=.45)
    qa.face(s['vehicle']['position'][0],s['vehicle']['position'][2]);K.prompt_contains('Drive Yard Mule');qa.tap('e')
    s=K.wait_for(lambda row:row['vehicle']['occupied'] and (row['vehicle'].get('driver') or {}).get('ready')
                 and not row['vehicle']['driver']['transitioning'],'driver seated',timeout=50)
    start=s['vehicle']['position'];samples=[];deadline=time.monotonic()+55;distance=0
    qa.focus();qa.key('w',True)
    try:
        while time.monotonic()<deadline and distance<2:
            s=K.read_state();v=s['vehicle']
            K.TRACE.append(dict(label='loaded start',hostSeconds=time.monotonic(),vehicle=v,mission=s['mission']))
            distance=math.hypot(v['position'][0]-start[0],v['position'][2]-start[2])
            if v['throttle']>.1:
                torques=[w['driveTorque'] for w in v['wheels']]
                expected=500*v['throttle']*(1+bonus/100)*(.55+.45*v['condition']/100)
                assert len(torques)==4 and all(abs(t-expected/4)<.025 for t in torques),(torques,expected)
                assert v['groundedWheelCount']>=2 and not v['clearance']['bodyOverlapPaths'],v['clearance']
                sample=dict(frame=s['frame'],throttle=v['throttle'],torqueNm=torques,distanceMetres=distance,
                            loadedMassKg=s['mission']['loadedMassKg'],groundedWheels=v['groundedWheelCount'])
                samples.append(sample)
                with (S.OUT/'loaded-wheel-torque.jsonl').open('a') as log:
                    log.write(json.dumps(sample)+'\n')
    finally:
        qa.key('w',False)
    K.require(bool(samples) and distance>=2,'loaded Mule moved under the measured torque earned at the bench',
              dict(distanceMetres=distance,poweredSamples=samples,bonusPercent=bonus,loadedMassKg=s['mission']['loadedMassKg']))
    qa.key('space',True)
    try:
        K.wait_for(lambda row:abs(row['vehicle']['speedMps'])<.15,'braked to a stop',timeout=30)
    finally:
        qa.key('space',False)
    K.require(True,'brake brought the loaded Mule to a stop')


def body():
    K.require(not K.CAPTURE and not K.VIDEO,'service QA runs without screenshots or encoding')
    drive_save=os.environ.get('MULE_WORKSHOP_DRIVE_SAVE')
    if drive_save:
        drive_from_workshop_save(drive_save)
        return
    K.load_voice_contract()
    checkpoint=os.environ.get('MULE_WORKSHOP_CONTINUE') if WORKSHOP_ONLY else None
    if checkpoint:
        save=series_checkpoint(checkpoint)
    else:
        save=fixture()
    I.launch(save=save);I.start();I.at(K.HOUR);qa.view('follow');qa.goto('km_dispatch')
    state=K.read_state();K.validate_telemetry(state)
    if checkpoint:
        K.require(inventory()['credits']==200,'the prior workshop fee is still in the pack',inventory())
    else:
        K.require(inventory()==dict(coils=START_COILS,credits=200),'private service inventory loaded',inventory())
    K.require(abs(state['vehicle']['condition']-(100 if WORKSHOP_ONLY else 55))<.01 and not state['vehicle']['motorUpgraded'],'private unmodified Mule loaded with its saved condition',state['vehicle'])
    S.report['serviceContract']=dict(source='KaraveenVehicleDelivery20261128 service posts',posts=POSTS,
        helperSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),sharedHarnessSha256=hashlib.sha256(Path(K.__file__).read_bytes()).hexdigest(),
        repairCost=dict(coils=3,credits=0),upgradeCost=dict(wound_coil=1,mule_stator_core=1,credits=20),
        setup='yard, depot and bench landmarks',movement='real local walking, driving, salvage, winding and fitting',performanceQualification=False)

    if not WORKSHOP_ONLY:
        service_approach('repair');before=inventory()
        K.interact('Repair Mule',lambda s:s['vehicle']['condition']>=99.9,'repair worn Mule through real service E')
        K.require(inventory()==dict(coils=before['coils']-3,credits=before['credits']),'repair commits exactly3 coils and zero credits',inventory())
        after=inventory();K.prompt_contains('no repairs needed');qa.tap('e');time.sleep(.2);K.read_state()
        K.require(inventory()==after,'healthy repair retry spends nothing',inventory())

    service_approach('upgrade')
    if checkpoint:
        data=json.loads(Path(checkpoint).read_text())
        quality=next(q for q in data['crafting']['carriedQuality'] if q['itemId']=='wound_coil')
        actual=S.snap()['session']['quantities']
        K.require(quality['fine']==1 and actual['mule_stator_core']==1 and actual['wound_coil']==1,
                  'Continue restored the recovered stator and Fine coil made in the previous run')
        grade='Fine'
    else:
        grade=recover_and_wind()
    before=inventory()
    parts=S.snap()['session']['quantities']
    result=K.interact('Fit torque winding',lambda s:s['vehicle']['motorUpgraded'],'fit scavenged stator and hand-wound coil through real E')
    K.require(result['vehicle']['pullBonusPercent']=={'Rough':10,'Standard':15,'Fine':20}[grade],'bench workmanship changes applied motor torque',grade)
    qa.wait(lambda:any(m['id']=='karaveen_mule_winding' and m['status']=='Complete' for m in S.snap()['journal']['missions']),6,what='completed workshop order in journal')
    fitted=S.snap()['session']['quantities']
    K.require(all(fitted[k]==parts[k]-1 for k in ('mule_stator_core','wound_coil')),'exactly one core and winding consumed')
    K.require(inventory()==dict(coils=before['coils'],credits=before['credits']-20),'installation commits exactly 20 credits',inventory())
    after=inventory();K.prompt_contains('installed torque motor');qa.tap('e');time.sleep(.2);K.read_state()
    K.require(inventory()==after,'installed upgrade retry spends nothing',inventory())

    K.approach_station('dispatch');first_accept=voice_tags('accepted')
    K.interact('Take a freight run',lambda s:s['mission']['accepted'],'accept first freight run with real E')
    if not WORKSHOP_ONLY:
        wait_new_voice('accepted',first_accept)
    K.carry_and_load()
    if WORKSHOP_ONLY:
        K.require(K.mission()['loadedCount']==1,'freight crate secured for the workshop test drive')
        drive_loaded_mule(result['vehicle']['pullBonusPercent'])
        K.exit_vehicle()
        return
    before=inventory();cancel_before=voice_tags('cancel')
    K.approach_station('reset');cancelled=K.interact('Stand down freight run',lambda s:not s['mission']['accepted'] and s['mission']['loadedCount']==0,'cancel unpaid loaded freight with real E')
    require_sources_restored(cancelled);K.require(inventory()==before,'cancel neither spends nor pays money or coils',inventory());wait_new_voice('cancel',cancel_before)

    accepted_before=voice_tags('accepted');K.approach_station('dispatch')
    K.interact('Take a freight run',lambda s:s['mission']['accepted'],'accept freight again after cancellation');second_accept=wait_new_voice('accepted',accepted_before)
    K.require(not(second_accept&accepted_before),'new acceptance gets a distinct spoken caption tag',sorted(second_accept))
    K.carry_and_load();K.require(K.mission()['loadedCount']==1,'one real crate secured before recovery drive')
    drive_loaded_mule(result['vehicle']['pullBonusPercent'])
    K.exit_vehicle();moved=K.read_state()
    K.require(math.hypot(moved['vehicle']['position'][0]-83.5,moved['vehicle']['position'][2]-12)>5,'recovery begins away from the depot',moved['vehicle']['position'])
    K.walk_to([80,0,12]);service_approach('recovery');before=inventory();condition=moved['vehicle']['condition'];recover_before=voice_tags('recover')
    recovered=K.interact('Recover parked Mule',lambda s:math.hypot(s['vehicle']['position'][0]-83.5,s['vehicle']['position'][2]-12)<.15,'recover Mule through real service post E')
    m,v=recovered['mission'],recovered['vehicle']
    K.require(m['loadedCount']==1 and m['deliveredCount']==0 and m['carriedIndex']<0 and not m['paid'],'recovery preserves secured freight without issuing a receipt',m)
    K.require(v['motorUpgraded'] and abs(v['condition']-condition)<.01 and not v['occupied'],'recovery preserves upgrades and wear and releases driver',v)
    K.require(inventory()==before,'recovery is free',inventory())
    crate=next(c for c in m['crates'] if c['onVehicle']);socket=K.slot('cargoSockets',crate['index'],recovered)
    K.require(math.dist(crate['position'],socket['position'])<.01,'secured crate physically follows recovered vehicle',dict(crate=crate,socket=socket))
    wait_new_voice('recover',recover_before)
    K.require(inventory()['credits']==180,'service/cancel/recovery totals contain exactly one fitting fee and no payout',inventory())


def main():
    global I,S,qa
    import interface_qa as interface
    I=interface;S=I.S;qa=I.qa;K.I=I;K.S=S;K.qa=qa;K.ok=I.ok
    def checked():
        try:body()
        finally:
            qa.release_all()
            for name,data in (('service-voice-trace.json',K.VOICE_TRACE),('service-voice-events.json',K.VOICE_EVENTS),
                              ('service-driving-trace.json',K.TRACE),('service-animation-trace.json',K.ANIMATION_TRACE)):
                (S.OUT/name).write_text(json.dumps(data,indent=2)+'\n')
    S.run(checked)


if __name__=='__main__':main()
