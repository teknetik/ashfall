"""Separate native service/cancel/recovery check; root launches serially in its capped wrapper.

Uses a private damaged-Mule/save fixture with20 coils/200 credits. After the single
km_dispatch setup, every interaction and relocation uses ordinary E/W/A/S/D/Space.
No runtime mutation commands, deliberate collision damage, captions, or audio cheats.
This is acceptance QA, not a performance sample; capture/encoding remains disabled.
"""
import json
import hashlib
import math
from pathlib import Path
import time

import check_karaveen_vehicle as K

I = S = qa = None
POSTS = {'repair':[74.5,0,6.5],'upgrade':[74.5,0,9.5],'recovery':[74.5,0,12.5]}


def inventory():
    session=S.snap()['session']
    return dict(coils=int(session['quantities'].get('scrap_coil',0)),credits=int(session['credits']))


def service_approach(name):
    p=POSTS[name];K.walk_to([p[0]-1.2,0,p[2]]);qa.face(p[0],p[2])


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
    save=I.fixture_save(extra_items=(('scrap_coil',20),));path=save/'ward-save.json';data=json.loads(path.read_text())
    data['version']=4
    data['yardMule']=dict(version=1,position=dict(x=83.5,y=.1,z=12),yaw=0,condition=55,motorUpgraded=False)
    path.write_text(json.dumps(data,indent=2)+'\n')
    S.report['fixture']=dict(inventory=dict(coils=20,credits=200),initialVehicle=data['yardMule'],
                             purpose='private damaged vehicle for repair-cost test; no in-game condition mutation')
    return save


def body():
    K.require(not K.CAPTURE and not K.VIDEO,'service QA runs without screenshots or encoding')
    K.load_voice_contract();save=fixture();I.launch(save=save);I.start();I.at(K.HOUR);qa.view('follow');qa.goto('km_dispatch')
    state=K.read_state();K.validate_telemetry(state)
    K.require(inventory()==dict(coils=20,credits=200),'private service inventory loaded',inventory())
    K.require(abs(state['vehicle']['condition']-55)<.01 and not state['vehicle']['motorUpgraded'],'private damaged, unmodified Mule loaded',state['vehicle'])
    S.report['serviceContract']=dict(source='KaraveenVehicleDelivery20261128 service posts',posts=POSTS,
        helperSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),sharedHarnessSha256=hashlib.sha256(Path(K.__file__).read_bytes()).hexdigest(),
        repairCost=dict(coils=3,credits=0),upgradeCost=dict(coils=5,credits=20),
        setup='km_dispatch once',movement='ordinary real input after initial staging',performanceQualification=False)

    service_approach('repair');before=inventory()
    K.interact('Repair Mule',lambda s:s['vehicle']['condition']>=99.9,'repair worn Mule through real service E')
    K.require(inventory()==dict(coils=before['coils']-3,credits=before['credits']),'repair commits exactly3 coils and zero credits',inventory())
    after=inventory();K.prompt_contains('no repairs needed');qa.tap('e');time.sleep(.2);K.read_state()
    K.require(inventory()==after,'healthy repair retry spends nothing',inventory())

    service_approach('upgrade');before=inventory()
    K.interact('Upgrade torque motor',lambda s:s['vehicle']['motorUpgraded'],'fit torque motor through real service E')
    K.require(inventory()==dict(coils=before['coils']-5,credits=before['credits']-20),'motor upgrade commits exactly5 coils and20 credits',inventory())
    after=inventory();K.prompt_contains('installed torque motor');qa.tap('e');time.sleep(.2);K.read_state()
    K.require(inventory()==after,'installed upgrade retry spends nothing',inventory())

    K.approach_station('dispatch');first_accept=voice_tags('accepted')
    K.interact('Take a freight run',lambda s:s['mission']['accepted'],'accept first freight run with real E');wait_new_voice('accepted',first_accept)
    K.carry_and_load();before=inventory();cancel_before=voice_tags('cancel')
    K.approach_station('reset');cancelled=K.interact('Stand down freight run',lambda s:not s['mission']['accepted'] and s['mission']['loadedCount']==0,'cancel unpaid loaded freight with real E')
    require_sources_restored(cancelled);K.require(inventory()==before,'cancel neither spends nor pays money or coils',inventory());wait_new_voice('cancel',cancel_before)

    accepted_before=voice_tags('accepted');K.approach_station('dispatch')
    K.interact('Take a freight run',lambda s:s['mission']['accepted'],'accept freight again after cancellation');second_accept=wait_new_voice('accepted',accepted_before)
    K.require(not(second_accept&accepted_before),'new acceptance gets a distinct spoken caption tag',sorted(second_accept))
    K.carry_and_load();K.require(K.mission()['loadedCount']==1,'one real crate secured before recovery drive')
    K.enter_vehicle();K.drive_to([80,0,22]);K.exit_vehicle();moved=K.read_state()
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
    K.require(inventory()==dict(coils=12,credits=180),'service/cancel/recovery totals contain exactly one repair and upgrade, no payout',inventory())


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
