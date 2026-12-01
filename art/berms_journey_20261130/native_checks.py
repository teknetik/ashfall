"""Real-input candidate checks. Fixture setup is explicit; no mission verbs use the bridge."""
from pathlib import Path
import base64
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time

MODE=sys.argv.pop(1)
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'unity/tools'))
import interface_qa as I
import showcase_qa as S
qa=I.qa
PROCESS=None
KEYS=set()
TRACES=[]
NEXT_THREAT_CHECK=0
ISOLATED_RETURN=MODE in ('pip_return','pip_return_tail')
EXPEDITION_DRIVE=MODE=='pip_full' or ISOLATED_RETURN or os.environ.get('ATHEN_JOURNEY_FIELD_EXIT')=='1'
ORDER_IDS=['order_steady_hands','order_scavenger_camp','order_keep_charge','order_kit_helmet','order_bore_true',
    'order_nothing_off_the_shelf','order_depot_foreman','order_kit_arms','order_kit_hands','order_kit_legs','order_long_arm','order_plate_carrier','order_mark_two']
PAID='karaveen:mule:first:paid'
ACCEPTED='karaveen:mule:first:accepted'
RESCUE='journey:warden_rescue'

def require(condition,label,detail=None):
    if not S.ok(condition,label,detail):raise AssertionError(label)

def launch_owned(run,save_dir=None,video=None,background=True,extra=()):
    global PROCESS
    run=Path(run);qa.use(run);run.mkdir(parents=True,exist_ok=True)
    settings=json.loads((ROOT/'unity/evidence/courtyard/20260908/after-native/settings.json').read_text())['video']
    settings.update(antiAliasing=32,renderPercent=100,textureLimit=0,width=1920,height=1080,windowMode=0)
    settings.update(video or {})
    enc=base64.b64encode(json.dumps(settings).encode()).decode()
    sound=base64.b64encode(json.dumps(dict(master=1,music=.5,ambience=1,effects=1,muted=True)).encode()).decode()
    for vendor,product in [('unknown','unknown'),('Free Column','Athen Hill')]:
        folder=run/'config/unity3d'/vendor/product;folder.mkdir(parents=True,exist_ok=True)
        reduced='<pref name="AthenHill.Settings.v1.QA.ReducedMotion" type="int">1</pref>' if os.environ.get('ATHEN_JOURNEY_UI_PROBE_REDUCED')=='1' else ''
        (folder/'prefs').write_text('<?xml version="1.0"?><unity_prefs version_major="1" version_minor="1">'+reduced+
            '<pref name="AthenHill.Settings.v1.QA.Video" type="string">'+enc+'</pref>'
            '<pref name="AthenHill.Settings.v1.QA.Sound" type="string">'+sound+'</pref></unity_prefs>')
    args=[str(qa.EXE),'-force-glcore','-screen-width','1920','-screen-height','1080','-screen-fullscreen','0',
        '-logFile',str(run/'Player.log'),'--athen-qa',str(run),'--athen-qa-background','--athen-save-dir',str(Path(save_dir).resolve()),*extra]
    env=os.environ.copy();env['XDG_CONFIG_HOME']=str(run/'config')
    log=(run/'stdio.log').open('w');PROCESS=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT)
    dll=Path(qa.EXE).parent/'AthenHill_Data/Managed/AthenHill.Runtime.dll'
    source_manifest=ROOT/'art/berms_journey_20261130/candidate-source.json'
    (run/'pid').write_text(str(PROCESS.pid));(run/'launch.json').write_text(json.dumps(dict(args=args,pid=PROCESS.pid,video=settings,
        exeSha256=hashlib.sha256(Path(qa.EXE).read_bytes()).hexdigest(),runtimeSha256=hashlib.sha256(dll.read_bytes()).hexdigest(),
        sourceManifestSha256=hashlib.sha256(source_manifest.read_bytes()).hexdigest(),sourceRevision=json.loads(source_manifest.read_text())['revision']),indent=2))
    return PROCESS.pid

def launch(run='run',save=None,extra=()):
    folder=S.OUT/run;launch_owned(folder,save_dir=save or fixture(run+'-save'),extra=extra);return folder

def stop():
    global PROCESS
    if PROCESS is None:return 'not running'
    qa.release_all()
    if PROCESS.poll() is None:
        try:qa.cmd('quit',timeout=15)
        except Exception:pass
    try:code=PROCESS.wait(timeout=20)
    except subprocess.TimeoutExpired:
        PROCESS.terminate();code=PROCESS.wait(timeout=5)
    (qa.RUN/'observed-exit').write_text(str(code));PROCESS=None
    require(code==0,'player closed cleanly',code)
    return 'quit'

def capture(name,layout=False):
    from Xlib import X
    from PIL import Image
    qa.settle_frames(2)
    win=qa.window();display=qa._display();pid=win.get_full_property(display.intern_atom('_NET_WM_PID'),X.AnyPropertyType)
    require(pid is not None and int(pid.value[0])==qa.pid(),'capture belongs to the private player')
    g=win.get_geometry();raw=win.get_image(0,0,g.width,g.height,X.ZPixmap,0xffffffff)
    image=Image.frombytes('RGB',(g.width,g.height),raw.data,'raw','BGRX');path=qa.RUN/(name+'.png');image.save(path)
    require(max(hi-lo for lo,hi in image.getextrema())>20,'native capture contains the rendered world',name)
    S.report['captures'].append(str(path));S.save_report();return path

qa.launch=launch_owned;qa.stop=stop;qa.capture=capture;S.launch=launch;S.stop=stop
S.full_condition=lambda:None

def fixture(name,flags=(),items=(),vehicle=None,completed=True,pistol_only=False):
    folder=I.fixture_save(folder=S.OUT/name,flags=flags,extra_items=items);path=folder/'ward-save.json';data=json.loads(path.read_text())
    data['version']=4
    if completed:data['orders']=dict(index=13,id='#freeplay',completed=ORDER_IDS,testFired=['order_steady_hands'])
    data['yardMule']=dict(version=1,position=dict(x=80,y=.1,z=12),yaw=0,condition=100,energyVersion=1,fuelMetres=240,
        handlingUpgraded=False,rangeUpgraded=False,speedUpgraded=False)
    data['yardMule'].update(vehicle or {})
    if pistol_only:
        data['character']['equipped']=[e for e in data['character']['equipped'] if e['slot']!='primary']
        data['crafting']['weapons']=[w for w in data['crafting']['weapons'] if w['weaponId']!='weapon_field_rifle']
    path.write_text(json.dumps(data,indent=2)+'\n')
    S.report.setdefault('fixtures',[]).append(dict(file=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),purpose=MODE,
        note='Isolated preconditions; no claim of earning this entire prior progression in one native run.'))
    return folder

def prepared_pack(data):
    for equipped in data['character']['equipped']:
        if equipped['slot']=='storage':equipped['itemId']='frame_pack'
    data['character'].setdefault('modifications',[]).append(dict(slot='storage',socketIndex=0,itemId='pack_side_pouches'))

def expedition_loadout(data):
    prepared_pack(data)
    # These are ordinary fitted parts and the carrier's real equip requirements,
    # explicit starting preparation rather than a runtime damage override.
    for attribute in data['character']['attributes']:
        if attribute['id'] in ('strength','endurance'):attribute['count']=12
    next(skill for skill in data['character']['skills'] if skill['id']=='armourHandling')['count']=30
    data['character']['modifications'] += [dict(slot='armour_chest',socketIndex=0,itemId='armour_extra_plate'),
        dict(slot='armour_chest',socketIndex=1,itemId='armour_extra_plate'),
        dict(slot='armour_chest',socketIndex=2,itemId='armour_impact_liner')]
    S.report['preparedArmourFixture']=dict(strength=12,endurance=12,armourHandling=30,
        fitted=['armour_extra_plate','armour_extra_plate','armour_impact_liner'],
        scope='Explicit prepared-town equipment/training preconditions, not earned in this isolated journey. No game damage, health, invulnerability or enemy setting is changed.')
    # Explicit prepared-kit fixture: use the actual barrel/loadout earned in the
    # earlier real-input bench case, rather than just marking its receipt.
    donor=ROOT/'unity/evidence/berms_journey/20261130/native-rifle-20261130T182858/rifle-save/ward-save.json'
    earned=json.loads(donor.read_text());rifle=next(w for w in earned['crafting']['weapons'] if w['weaponId']=='weapon_field_rifle')
    data['crafting']['weapons']=[w for w in data['crafting']['weapons'] if w['weaponId']!='weapon_field_rifle']+[rifle]
    S.report['preparedRifleFixture']=dict(source=str(donor),sha256=hashlib.sha256(donor.read_bytes()).hexdigest(),
        scope='Prepared precondition copied from the real hand-built barrel case; this run does not claim to earn it again.')

def start(save,run,landmark=None):
    source=Path(save)/'ward-save.json';snapshot=S.OUT/(run+'-starting-save.json');snapshot.write_bytes(source.read_bytes())
    S.report.setdefault('startingSaves',[]).append(dict(run=run,file=str(snapshot),sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest()))
    I.launch(save=save,run=run);qa.wait(lambda:qa.alive() and qa.state()=='MainMenu',180,what='candidate main menu')
    qa.focus();I.click('continue-game');qa.wait(lambda:qa.state()=='Play',120,what='actual Continue');qa.release_all();time.sleep(1)
    if ISOLATED_RETURN and run=='pip-return':
        # Let saved story encounters initialize their Health components first.
        # Pause with a real key while preparing this explicitly isolated fixture.
        qa.tap('Escape');qa.wait(lambda:qa.state()!='Play',8,what='paused initial return fixture')
        setup=json.loads((ROOT/'art/berms_journey_20261130/cleared-return-encounters.json').read_text());changes=[]
        for root in setup['roots']:
            assert not root['geometry']
            if root['name']=='Outpost attacking machines':continue
            qa.cmd('setActive',prefix=root['name'],active=False);changes.append(qa.read('set-active.json'))
        S.report['initialClearedEncounters']=dict(scope=setup['scope'],changes=changes,
            note='Initial isolated loaded-return setup, paused after story initialization and before traversal. The saved defeated Warden encounter remains active. No static geometry is disabled; no live-patrol return or uninterrupted combat claim.')
        S.save_report();qa.tap('Escape');qa.wait(lambda:qa.state()=='Play',8,what='real return-fixture resume')
    I.at(13);qa.view('follow');qa.cmd('setActive',prefix='Texture streaming probe',active=False)
    if landmark:qa.goto(landmark)
    qa.cmd('settingsSnapshot')
    require(qa.read('settings.json')['textureLimit']==0,'source-texture quality is restored before the native gameplay check')
    S.report.setdefault('startupQuality',[]).append(qa.read('texture-startup-quality.json'))
    S.report.setdefault('environments',[]).append(qa.read('environment.json'));S.save_report()

def state():
    qa.cmd('vehicleState');return qa.read('vehicle-state.json')

def prompt(text):
    if MODE in ('pip_full','pip_field') or ISOLATED_RETURN:scout_threats()
    qa.wait(lambda:text.lower() in (qa.snap()['interaction']['prompt'] or '').lower(),8,what='prompt '+text)

def walk_until_prompt(text,target,timeout=30):
    # A usable interaction is the player's stopping point. Requiring the walk
    # to continue to a fixed world offset can put it inside a rotated chassis.
    before=qa.pos();deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        snap=qa.snap()
        if text.lower() in (snap['interaction']['prompt'] or '').lower():
            require(True,'real walking reached the broad interaction area: '+text,dict(start=before,position=qa.pos(),target=target))
            return
        qa.face(target[0],target[2]);qa.hold('w',.12)
    raise TimeoutError('Could not reach the real interaction prompt: '+text)

def tap_use():qa.tap('e');time.sleep(.15)

def wait_handling(holding=None):
    qa.wait(lambda:not state()['mission']['handlingCargo'],15,what='completed physical handoff')
    s=state()
    if holding is not None:require((s['mission']['carriedIndex']>=0)==holding,'expected durable/carry state after handoff',s['mission']['carriedIndex'])
    a=s['mission']['animation'];contact=a['lastContact']
    require(contact['verified'] and contact['leftHandError']<=.08 and contact['rightHandError']<=.08,
        'both hands reached the actual grips before committing',contact)
    return s

def wait_robot_handoff(label):
    rows=[];deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        s=state();rows.append(dict(frame=s['frame'],player=s['robotRescue']['player'],animation=s['mission']['animation']))
        if not s['mission']['handlingCargo']:break
        time.sleep(.04)
    (S.OUT/('robot-handoff-'+label+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
    require(not s['mission']['handlingCargo'],'the robot handoff finished: '+label)
    contact=s['mission']['animation']['lastContact']
    require(contact['verified'] and contact['leftHandError']<=.08 and contact['rightHandError']<=.08,
        'both real hands reached the robot tray: '+label,contact)
    return s

def set_keys(keys):
    global KEYS
    keys=set(keys)
    for k in KEYS-keys:qa.key(k,False)
    for k in keys-KEYS:qa.key(k,True)
    KEYS=keys

def park():
    set_keys(['space']);qa.wait(lambda:state()['vehicle']['speedMps']<.08,12,what='Mule stopped under brakes');set_keys([])

def enter(skip_threats=False):
    s=state();v=s['vehicle'];p=v['points']['entryApproach'];cx,_,cz=v['position'];fx,_,fz=v['forward'];length=math.hypot(fx,fz);fx/=length;fz/=length
    px,_,pz=qa.pos();side=(px-cx)*fz-(pz-cz)*fx;entry_side=(p[0]-cx)*fz-(p[2]-cz)*fx
    along=(px-cx)*fx+(pz-cz)*fz
    if side*entry_side<-.4 or abs(side)<1.1:
        # Walk around the rear rather than asking a colliding character to cross
        # the occupied body when a handoff finishes on the opposite side.
        end=3 if along>0 else -3
        for sign in [1 if side>0 else -1,1 if entry_side>0 else -1]:
            qa.walk_to(cx+end*fx+sign*1.7*fz,cz+end*fz-sign*1.7*fx,tol=.3,timeout=30)
    if not (skip_threats and 'drive' in (qa.snap()['interaction']['prompt'] or '').lower()):
        qa.walk_to(p[0],p[2],tol=.22,timeout=30)
    if skip_threats:qa.wait(lambda:'drive' in (qa.snap()['interaction']['prompt'] or '').lower(),8,what='real drive prompt')
    else:prompt('drive')
    tap_use()
    qa.wait(lambda:state()['vehicle']['occupied'],8,what='Mule occupied');time.sleep(1)

def exit_cab():
    park();tap_use();qa.wait(lambda:not state()['vehicle']['occupied'],10,what='safe animated cab exit');time.sleep(.7)

def observe(s,label):
    v=s['vehicle'];c=v['clearance'];row=dict(phase=label,frame=s['frame'],position=v['position'],yaw=v['yaw'],speed=v['speedMps'],wheels=v['groundedWheelCount'],
        clearance=c['minUnderbodyClearance'],overlaps=c['bodyOverlapPaths'],fuel=v['expedition']['fuelMetres'])
    TRACES.append(row)
    if len(TRACES)>1:
        if math.dist(row['position'],TRACES[-2]['position'])>=12:raise AssertionError('Drive fell or recovered to another part of the world: '+str(row))
    if v['groundedWheelCount']<2 or c['bodyOverlapPaths'] or c['minUnderbodyClearance'] is None or c['minUnderbodyClearance']<.12:
        raise AssertionError('Unsafe native vehicle sample: '+str(row))
    return row

def drive_to(x,z,label='freight',timeout=100,max_speed=2.4):
    deadline=time.monotonic()+timeout
    try:
        while time.monotonic()<deadline:
            s=state();v=s['vehicle'];observe(s,label)
            if EXPEDITION_DRIVE and not ISOLATED_RETURN:
                before=time.monotonic()
                if scout_threats():deadline+=time.monotonic()-before;continue
            if ISOLATED_RETURN:
                combat=qa.snap()['combat']
                if combat['downs']!=0:raise AssertionError('The loaded-return driver was downed')
                if any(e['alive'] for e in combat['enemies']):raise AssertionError('A hostile appeared in the initially cleared, isolated return fixture')
            px,_,pz=v['position'];dx,dz=x-px,z-pz;d=math.hypot(dx,dz)
            if d<.45:
                park();print('REACHED',label,(x,z),'at',(px,pz),flush=True);return s
            if v['expedition']['fuelMetres']<22:
                park();before=v['expedition']['fuelMetres'];qa.tap('h');time.sleep(.2)
                require(state()['vehicle']['expedition']['fuelMetres']>before+50,'real H recharges a stopped Mule')
                continue
            bearing=math.degrees(math.atan2(dx,dz));heading=math.degrees(math.atan2(v['forward'][0],v['forward'][2]));error=(bearing-heading+180)%360-180
            if EXPEDITION_DRIVE and d<14 and abs(error)>65:
                deadline+=reverse_align(x,z,label)
                continue
            ceiling=min(max_speed,max(.3,(d-.3)*.55))
            if abs(error)>25:ceiling=min(ceiling,.8)
            keys=['space'] if v['speedMps']>=ceiling else ['w']
            if abs(error)>2:keys.append('d' if error>0 else 'a')
            set_keys(keys);time.sleep(.06)
        raise TimeoutError(f'Could not drive to {(x,z)} from {state()["vehicle"]["position"]}')
    finally:set_keys([])

def reverse_align(x,z,label):
    # A nearby lateral waypoint can lie inside the front-wheel turning circle.
    # Use a real, slow three-point manoeuvre; never alter a pose or steering limit.
    park();deadline=time.monotonic()+25;combat_delay=0
    try:
        while time.monotonic()<deadline:
            s=state();v=s['vehicle'];observe(s,label+'-reverse-align')
            before=time.monotonic()
            if not ISOLATED_RETURN and scout_threats():
                spent=time.monotonic()-before;deadline+=spent;combat_delay+=spent;continue
            dx,dz=x-v['position'][0],z-v['position'][2];distance=math.hypot(dx,dz)
            heading=math.degrees(math.atan2(v['forward'][0],v['forward'][2]));bearing=math.degrees(math.atan2(dx,dz));error=(bearing-heading+180)%360-180
            if distance<.45 or abs(error)<20:
                park();print('MANOEUVRED',label,'at',v['position'],'heading error',error,flush=True);return combat_delay
            ceiling=.4 if abs(error)<35 else .8
            keys=['space'] if v['speedMps']>=ceiling else ['s']
            keys.append('a' if error>0 else 'd');set_keys(keys);time.sleep(.06)
        raise TimeoutError('Could not align the Mule through a real reverse manoeuvre')
    finally:set_keys([])

def engaged_enemies(snapshot,radius=40):
    p=qa.pos()
    return [e for e in snapshot['combat']['enemies'] if e['alive'] and e['state'] not in ('Idle','Dead','Return')
        and math.dist(e['position'],p)<radius]

def back_to(x,z,label,timeout=90):
    deadline=time.monotonic()+timeout
    try:
        while time.monotonic()<deadline:
            v=state()['vehicle'];observe(state(),label)
            if qa.snap()['combat']['downs']!=0:raise AssertionError('The reverse driver was downed')
            dx,dz=x-v['position'][0],z-v['position'][2];distance=math.hypot(dx,dz)
            if distance<.45:park();print('REVERSED',label,(x,z),flush=True);return
            rear=math.degrees(math.atan2(-v['forward'][0],-v['forward'][2]));bearing=math.degrees(math.atan2(dx,dz));error=(bearing-rear+180)%360-180
            ceiling=min(.8,max(.3,(distance-.3)*.5));keys=['space'] if v['speedMps']>=ceiling else ['s']
            if abs(error)>2:keys.append('a' if error>0 else 'd')
            set_keys(keys);time.sleep(.06)
        raise TimeoutError('Could not reverse clear of the obstructed waypoint')
    finally:set_keys([])

def follow_observed_crossing():
    follow_observed_route('observed-return-crossing.json','observed-return-crossing')

def follow_observed_route(filename,label):
    # Follow the actual outward centre line in reverse order, using ordinary
    # W/A/D input and a rolling lookahead. Stopping at geometric arc endpoints
    # made the previous controller drift against the edge of the narrow grade.
    route=json.loads((ROOT/'art/berms_journey_20261130'/filename).read_text())
    points=route['points'];progress=0;deadline=time.monotonic()+180;axes=None
    try:
        while time.monotonic()<deadline:
            s=state();v=s['vehicle'];observe(s,label)
            if qa.snap()['combat']['downs']!=0:raise AssertionError('The crossing driver was downed')
            px,_,pz=v['position'];pos=[px,pz];distance=math.dist(pos,points[-1])
            if distance<.45:
                park();require(bool(axes),'keyboard steering keeps full Mule throttle and steering',axes)
                print('FOLLOWED',label,v['position'],flush=True);return
            progress=min(range(progress,len(points)),key=lambda i:math.dist(pos,points[i]))
            index=progress;length=0
            while index<len(points)-1 and length<3.2:
                length+=math.dist(points[index],points[index+1]);index+=1
            dx,dz=points[index][0]-px,points[index][1]-pz
            heading=math.degrees(math.atan2(v['forward'][0],v['forward'][2]));bearing=math.degrees(math.atan2(dx,dz));error=(bearing-heading+180)%360-180
            ceiling=min(1.2,max(.3,(distance-.3)*.55))
            if abs(error)>30:ceiling=min(ceiling,.6)
            keys=['space'] if v['speedMps']>=ceiling else ['w']
            if abs(error)>2:keys.append('d' if error>0 else 'a')
            set_keys(keys);time.sleep(.06)
            if axes is None and 'w' in keys and ('a' in keys or 'd' in keys):
                measured=state()['vehicle']
                if measured['throttle']>.99 and abs(measured['steering'])>.99:
                    axes=dict(throttle=measured['throttle'],steering=measured['steering'],position=measured['position'])
        raise TimeoutError('Could not follow the observed outward path: '+label)
    finally:set_keys([])

def scout_threats():
    global NEXT_THREAT_CHECK
    if time.monotonic()<NEXT_THREAT_CHECK:return False
    NEXT_THREAT_CHECK=time.monotonic()+.75;snap=qa.snap()
    if snap['combat']['downs']!=0:raise AssertionError('The expedition player was downed and respawned')
    if not engaged_enemies(snap,32):return False
    vehicle=state()['vehicle'];driving=vehicle['occupied']
    if driving:exit_cab()
    if state()['robotRescue']['inHands']:raise AssertionError('A live patrol reached a loaded handoff; put the load safely down before fighting.')
    ready=qa.snap()['combat']
    if not ready['Armed'] or ready['weaponId']!='weapon_field_rifle':qa.tap('1')
    qa.wait(lambda:qa.snap()['combat']['Armed'],8,what='prepared rifle drawn');I.first_person();qa.button(3,True)
    before=qa.snap()['combat']['ShotsFired'];observed=[];deadline=time.monotonic()+180;stalls=0;last_health=None;previous=qa.pos()
    try:
        while time.monotonic()<deadline:
            snap=qa.snap();combat=snap['combat'];enemies=engaged_enemies(snap,48)
            player=snap['player']['position']
            if qa.state()!='Play' or combat['health']<=0 or combat['downs']!=0 or math.dist(player,previous)>12:
                raise AssertionError('The trail fight knocked down or respawned the prepared player')
            previous=player
            if not enemies:break
            if combat['health']<60 and snap['session']['quantities'].get('medkit',0)>0:qa.tap('3')
            if not combat['Armed'] or combat['weaponId']!='weapon_field_rifle':qa.tap('1');time.sleep(.25);continue
            target=min(enemies,key=lambda e:math.dist(e['position'],player));point=target['position']
            zones=[w for w in combat['feel']['weakPointZones'] if w['droid']==target['displayName']]
            if zones:point=min(zones,key=lambda w:math.dist(w['centre'],target['position']))['centre']
            else:point=[point[0],point[1]+(.15 if 'drone' in target['displayName'].lower() else 1.15),point[2]]
            observed.append(dict(frame=snap.get('frame'),health=combat['health'],target=target,shots=combat['ShotsFired']))
            strafe='d' if int(time.monotonic())%4<2 else 'a';set_keys([strafe])
            qa.aim_at(point,lift=0);qa.tap('f',.08,.12)
            stalls=stalls+1 if last_health==(target['displayName'],target['health']) else 0;last_health=(target['displayName'],target['health'])
            if stalls>=8:time.sleep(.8);stalls=0
        else:raise TimeoutError('Prepared rifle did not clear the engaged trail patrol')
    finally:qa.button(3,False);qa.release_all();set_keys([])
    after=qa.snap();require(after['combat']['ShotsFired']>before,'the prepared rifle cleared a trail threat with actual shots',
        dict(shots=after['combat']['ShotsFired']-before,health=after['combat']['health']))
    S.report.setdefault('trailCombat',[]).append(observed);S.save_report()
    # Existing corpses remain solid for fourteen seconds. Let their ordinary
    # sink finish before driving back through them; never disable the colliders.
    time.sleep(15)
    if qa.snap()['combat']['Armed']:qa.tap('1')
    I.third_person()
    NEXT_THREAT_CHECK=time.monotonic()+5
    if driving:enter()
    NEXT_THREAT_CHECK=time.monotonic()+.75
    return True

def drive_arc(target,label):
    v=state()['vehicle'];heading=math.degrees(math.atan2(v['forward'][0],v['forward'][2]));error=(target-heading+180)%360-180
    assert 5<abs(error)<110,(heading,target)
    direction=1 if error>0 else -1;deadline=time.monotonic()+70
    try:
        while time.monotonic()<deadline:
            s=state();v=s['vehicle'];observe(s,label)
            heading=math.degrees(math.atan2(v['forward'][0],v['forward'][2]));error=(target-heading+180)%360-180
            if error*direction<=2:
                park();print('TURNED',label,target,'at',v['position'],flush=True);return
            ceiling=.4 if abs(error)<15 else .8
            set_keys((['space'] if v['speedMps']>=ceiling else ['w'])+['d' if direction>0 else 'a']);time.sleep(.06)
        raise TimeoutError('Could not complete real steering arc '+str(target))
    finally:set_keys([])

def crossing():
    save=fixture('crossing-save',flags=[PAID,ACCEPTED],vehicle=dict(position=dict(x=-40,y=.1,z=54),yaw=270,
        handlingUpgraded=True,rangeUpgraded=True,speedUpgraded=True,fuelMetres=400))
    start(save,'crossing','journey_receiving');enter();drive_arc(210,'western-entry-left');drive_arc(270,'western-entry-right')
    drive_to(-72,50,label='western-graded-crossing');drive_to(-80,58,label='western-trail-entry')
    require(True,'real wheel torque crossed the western grade with supported tyres and no body overlap')

def crossing_return():
    # Explicit isolated loaded-return precondition; its height comes from the
    # preceding observed native crossing, not an injected mid-drive pose.
    observed=json.loads((ROOT/'unity/evidence/berms_journey/20261130/native-crossing-20261130T193607/drive-samples.json').read_text())
    height=min(observed,key=lambda r:(r['position'][0]+72)**2+(r['position'][2]-50)**2)['position'][1]
    flags=[PAID,ACCEPTED,'journey:pip:dispatched',*['robot:pip:'+s for s in ['heard','met','brush','stable','loaded']]]
    save=fixture('crossing-return-save',flags=flags,vehicle=dict(position=dict(x=-72,y=height,z=50),yaw=90,
        handlingUpgraded=True,rangeUpgraded=True,speedUpgraded=True,fuelMetres=400))
    start(save,'crossing-return','journey_receiving');require(state()['robotRescue']['seatedInBed'],'the isolated return actually carries Pip')
    enter();drive_to(-47.5,50,label='loaded-western-graded-crossing');drive_arc(40,'loaded-return-left');drive_arc(90,'loaded-return-right')
    drive_to(8,54,label='loaded-receiving-lane');require(True,'loaded wheel torque returned through the grade and the paid receiving lane')

def visual():
    # Include completed delivery props; inactive source geometry missed the old
    # receiving obstruction, so the visual review must inspect the paid state.
    save=fixture('visual-save',flags=[PAID,ACCEPTED,RESCUE+':accepted']);start(save,'visual','journey_second_shift')
    require(not state()['journey']['pipAvailable'],'Pip stays locked before expedition dispatch')
    for camera in ['cam_journey_north_floor','cam_journey_receiving','cam_journey_wardens','cam_journey_pip']:
        qa.view(camera);capture(camera+'-1300')
    qa.view('cam_gate');capture('city-east-gate-overview')
    qa.view('cam_avenue');capture('city-junction-diagnostic')
    qa.view('cam_hero');capture('city-hill-foot-diagnostic')
    I.at(20.5)
    for camera in ['cam_journey_wardens','cam_journey_pip']:
        qa.view(camera);capture(camera+'-2030')

def cargo():
    save=fixture('cargo-save');start(save,'cargo','journey_dispatch')
    prompt('freight run');before=qa.snap()['session']['credits'];tap_use();require(state()['mission']['accepted'],'real dispatch interaction accepts the new run')
    require(qa.snap()['session']['quantities'].get('nano_cell')==2,'dispatch supplied two starter nano cells')
    for _ in range(3):
        s=state();pending=[c for c in s['mission']['crates'] if not c['onVehicle'] and not c['delivered']]
        c=pending[0];x,y,z=c['position']
        if qa.pos()[0]>79.2:
            qa.walk_to(82,9.2,tol=.4,timeout=30);qa.walk_to(76.5,9.2,tol=.4,timeout=30)
        qa.walk_to(x-2.15,z,tol=.35,timeout=35);prompt('pick up provision')
        old=qa.pos();tap_use();s=wait_handling(True)
        require(qa.dist_xz(old,qa.pos())>.7,'pickup automatically walked the final step from a broad usable area')
        rail=s['mission']['loadingPoint']['position'];qa.walk_to(rail[0]-1.7,rail[2],tol=.25,timeout=35);prompt('seat crate');tap_use();wait_handling(False)
    require(state()['mission']['loadedCount']==3,'all three crates secured by real pickup and placement')
    capture('loaded-and-fuel');enter();qa.cmd('profileStart')
    for x,z in [(80,32),(80,45),(79,50),(76,53.8),(65,54),(-20,54),(-28,54)]:drive_to(x,z)
    qa.cmd('profileStop');require(state()['mission']['vehicleAtReceiver'],'Mule reached the distant Growers receiving bay')
    exit_cab();s=state();capture('growers-arrival')
    for _ in range(3):
        s=state();c=next(c for c in s['mission']['crates'] if c['onVehicle']);p=c['position']
        qa.walk_to(p[0]+1.3,p[2]-1.1,tol=.3,timeout=35);prompt('lift crate');tap_use();wait_handling(True)
        qa.walk_to(-31.2,52.8,tol=.35,timeout=35);prompt('place crate');tap_use();wait_handling(False)
    s=state();require(s['mission']['paid'] and s['mission']['deliveredCount']==3,'Growers received the complete physical load')
    require(qa.snap()['session']['credits']==before+60,'the longer delivery paid exactly 60 credits')
    tap_use();require(qa.snap()['session']['credits']==before+60,'repeated receiving interaction did not pay twice')
    fuel=s['vehicle']['expedition']['fuelMetres'];stop();start(save,'cargo-continue')
    after=state();require(after['mission']['paid'] and after['mission']['loadedCount']==0,'real Continue preserved delivery and an empty bed')
    require(abs(after['vehicle']['expedition']['fuelMetres']-fuel)<1,'real Continue preserved remaining charge')
    require(math.dist(after['vehicle']['position'],s['vehicle']['position'])<.4,'real Continue kept the Mule at supported Growers parking')

def workshop():
    stock=[('alloy_plate',1),('droid_servo_damaged',1),('charge_cell_core',1),('micro_capacitor',1),('wound_coil',1),('optic_lens_cracked',1),('nano_cell',2)]
    save=fixture('workshop-save',flags=[PAID],items=stock)
    p=save/'ward-save.json';data=json.loads(p.read_text());prepared_pack(data);data['crafting']['benchFinished']=['recipe_alloy_plate','recipe_charge_cell_core','recipe_wound_coil'];data['crafting']['handMade']=data['crafting']['benchFinished'];p.write_text(json.dumps(data,indent=2))
    start(save,'workshop','journey_workshop');before=qa.snap()['session']['credits']
    for z,title in [(.5,'Hold a Line'),(-2.5,'A Longer Way Home'),(-5.5,'Open the Governor')]:
        qa.walk_to(75.5,z,tol=.2,timeout=30);prompt('take '+title);tap_use();prompt('fit '+title);tap_use()
        require(any(u['title']==title and u['fitted'] for u in state()['journey']['upgrades']),'real fitting installed '+title)
    require(state()['vehicle']['expedition']['ready'],'all three distinct Mule upgrades are installed')
    require(qa.snap()['session']['credits']==before-30,'three workshop fittings charged exactly 30 credits')
    tap_use();require(qa.snap()['session']['credits']==before-30,'repeated workshop fitting charged nothing')
    enter();set_keys(['space','d']);time.sleep(1)
    steer=max(abs(w['steerAngle']) for w in state()['vehicle']['wheels'])
    require(steer>32,'handling upgrade reaches its wider low-speed steering angle',steer)
    set_keys(['space']);time.sleep(.8);s=state();start_z=s['vehicle']['position'][2];peak=0;deadline=time.monotonic()+20
    set_keys(['w'])
    while time.monotonic()<deadline:
        s=state();observe(s,'upgraded-speed-trial');peak=max(peak,s['vehicle']['speedMps'])
        if s['vehicle']['position'][2]-start_z>24:break
        time.sleep(.05)
    park();require(peak>6.2,'upgraded Mule exceeds the former 6 m/s speed cap under actual wheel torque',peak)
    exit_cab()
    stop();start(save,'workshop-continue');require(state()['vehicle']['expedition']['ready'],'real Continue preserved all three Mule upgrades')

def smoke():
    save=fixture('smoke-save',flags=[PAID,ACCEPTED],vehicle=dict(position=dict(x=40,y=.1,z=54),yaw=0));start(save,'smoke','journey_north_seam')
    qa.walk_to(36.8,49.5,tol=.5,timeout=30);enter()
    # The base Mule cannot turn around four-metre waypoint corners. Drive real
    # quarter-circle steering arcs, then take straight lines from the observed
    # end positions; retain every physical support/overlap/arrival predicate.
    drive_to(40,64,label='growers-repaired-shoulder',timeout=100)
    drive_arc(270,'growers-north-turn')
    v=state()['vehicle'];drive_to(27,v['position'][2],label='growers-repaired-shoulder',timeout=100)
    drive_arc(180,'growers-west-turn')
    v=state()['vehicle'];drive_to(v['position'][0],56.5,label='growers-repaired-shoulder',timeout=100)
    drive_arc(90,'growers-south-turn')
    v=state()['vehicle'];drive_to(40,v['position'][2],label='growers-repaired-shoulder',timeout=100)
    drive_arc(0,'growers-east-turn')
    exit_cab();qa.walk_to(43,56,tol=.5,timeout=30);qa.walk_to(43,47.4,tol=.5,timeout=30)
    require(all(t['position'][1]>-3 for t in TRACES),'actual Mule driving crossed the repaired Growers shoulder without falling')
    qa.walk_to(25,47.4,tol=.8,timeout=35);qa.walk_to(-50,47.4,tol=.8,timeout=60)
    require(qa.pos()[0]<-49 and qa.pos()[1]>-3,'real walking crossed the repaired north-wall strip without falling')
    qa.cmd('populationSnapshot');population=qa.read('population.json');S.report['population']=population
    previous=json.loads((ROOT/'unity/evidence/combined_delivery/20261130/native-installed-20261130T095221/run/population.json').read_text())
    identities=lambda p:{(a['name'],a['root']) for a in p['people']}
    require(identities(previous)<=identities(population) and population['target']==50 and population['activeAuthored']==29,
        'all fifty existing city people and all twenty-nine authored resident routines remain present',
        dict(actual=population['actual'],ordinaryBaseline=previous['actual'],missionActors=population['actual']-previous['actual']))
    require(not any(r['idleUsedForWalking'] for r in population['residents']),'existing residents retain their actual walking clips')
    require({v['id'] for v in state()['vehicles']}=={'yard_mule','road_hauler_02'},'the independent Mule and Hauler remain in the player')
    require(state()['robotRescue']['field'][0]<-450,'Pip is physically on the far western trail')
    capture('repaired-north-strip');qa.view('cam_gate');capture('city-regression')

def equipment():
    # This checks work-order acceptance and compatibility with already earned kit.
    # The unchanged timed equipment recipes have separate existing coverage.
    save=fixture('equipment-save',flags=[PAID])
    p=save/'ward-save.json';data=json.loads(p.read_text());prepared_pack(data);p.write_text(json.dumps(data,indent=2))
    start(save,'equipment','field_supply_counter');before=qa.snap()['session']['credits']
    qa.view('cam_hill');capture('city-western-hill-junction');qa.view('follow')
    require(not state()['journey']['rescue']['available'],'the outpost remains gated before the three equipment orders')
    for index in range(3):
        tap_use()
        if qa.state()=='Dialogue':qa.tap('Escape')
        qa.wait(lambda:qa.snap()['session']['credits']==before+10*(index+1),8,what='the next Field Supply work order recognizes earned equipment')
        require(qa.snap()['session']['credits']==before+10*(index+1),'Field Supply completed a distinct equipment work order',index+1)
    require(state()['journey']['rescue']['available'],'boots, frame pack and pouch work orders open the outpost rescue')
    tap_use()
    if qa.state()=='Dialogue':qa.tap('Escape')
    require(qa.snap()['session']['credits']==before+30,'revisiting Field Supply does not repeat equipment rewards')
    capture('field-supply-equipment-orders');stop();start(save,'equipment-continue')
    require(state()['journey']['rescue']['available'],'real Continue preserved the three equipment work orders')
    data=json.loads((save/'ward-save.json').read_text())
    require(all(x+':complete' in data['city']['flags'] for x in ('journey:field_boots','journey:field_pack','journey:pack_pouches')),
        'all three earned equipment receipts are durable')

def range_test():
    save=fixture('range-save',completed=False,pistol_only=True)
    path=save/'ward-save.json';data=json.loads(path.read_text())
    data['orders']=dict(index=0,id='order_steady_hands',completed=[],testFired=[],reported=['order_steady_hands'],benched=['order_steady_hands'])
    data['crafting']['benchFinished']=['recipe_grip_stabilised_pistol'];data['crafting']['handMade']=['recipe_grip_stabilised_pistol']
    path.write_text(json.dumps(data,indent=2))
    start(save,'range','checkpoint_firingline')
    qa.snap();c=qa.read('crafting.json');require(c['fieldOrder']==0 and c['orderStage']=='TestFire','Steady Hands reached its real range test',c)
    require('automatically' in c['objective'].lower(),'the range objective explains automatic plates',c['objective'])
    qa.tap('2');I.first_person();qa.button(3,True);time.sleep(.7);before=qa.snap()['combat']['ShotsFired']
    for _ in range(3):
        qa.aim_at([-84,-1.4,9.03],lift=1.1);qa.tap('f',.08,.65)
    qa.button(3,False)
    qa.snap();c=qa.read('crafting.json')
    require(qa.snap()['combat']['ShotsFired']==before+3,'three real controlled pistol shots were fired')
    require(c['fieldOrder']>0,'Steady Hands completed without touching the practice-reset control',c)
    capture('steady-hands-completed-without-reset')

def rifle():
    def ui_phase(label):
        time.sleep(.4)
        rows=(qa.RUN/'Player.log').read_text(errors='replace').splitlines()
        S.report.setdefault('uiDiagnostics',[]).append(dict(phase=label,assertions=sum('Assertion failed' in row for row in rows),lines=len(rows)))
        S.save_report()
    flags=[PAID,RESCUE+':rifle',*[x+':complete' for x in ['journey:field_boots','journey:field_pack','journey:pack_pouches']], 'journey:rifle_precision']
    save=fixture('rifle-save',flags=flags,items=[('scrap_alloy',3),('copper_filament',2),('field_toolkit',1)])
    path=save/'ward-save.json';data=json.loads(path.read_text());prepared_pack(data)
    for skill in data['character']['skills']:
        if skill['id']=='engineering':skill['count']=40
    for weapon in data['crafting']['weapons']:
        if weapon['weaponId']=='weapon_field_rifle':weapon['fitted']=[]
    path.write_text(json.dumps(data,indent=2));start(save,'rifle-bench','bench_fabrication');before=qa.snap()['session']['credits']
    ui_phase('before-fabricator')
    tap_use();qa.wait(lambda:qa.state()=='Fabricator',10,what='Brann fabrication panel')
    ui_phase('fabricator-open')
    I.click('fab-recipe-recipe_rifle_precision_barrel',scroll='modal-scroll')
    qa.wait(lambda:(qa.el(qa.ui(),'fabricator-recipe') or {}).get('text')=='Precision Rifle Barrel',6,what='rifle barrel selected in the visible recipe list')
    ui_phase('rifle-selected')
    I.click('fabricator-build',scroll='modal-scroll')
    qa.wait(lambda:qa.state()=='Assembly',10,what='precision rifle barrel hand job')
    ui_phase('assembly-open')
    if os.environ.get('ATHEN_JOURNEY_UI_PROBE')=='1':return
    os.environ['BENCH_FULL']='1';os.environ['BENCH_MODE']='mouse';os.environ.pop('BENCH_SOFT',None)
    import check_steady_hands_bench as B
    B.GRANT=[];B.SOFT=False
    require(B.play(),'the entire rifle barrel was manufactured with real bench input')
    qa.wait(lambda:qa.state()=='Play',10,what='hand-built rifle barrel returned')
    require(state()['journey']['equipmentReady'],'the fitted hand-built barrel completed expedition equipment preparation')
    require(qa.snap()['session']['credits']==before+10,'the rifle work order paid its ten credits once')
    capture('rifle-barrel-built-by-hand');stop();start(save,'rifle-continue')
    require(state()['journey']['equipmentReady'],'real Continue preserved the completed rifle work order')
    saved=json.loads((save/'ward-save.json').read_text());rifle_state=next(w for w in saved['crafting']['weapons'] if w['weaponId']=='weapon_field_rifle')
    require('recipe_rifle_precision_barrel' in saved['crafting']['benchFinished'] and any(m['itemId']=='rifle_precision_barrel' for m in rifle_state['fitted']),
        'the save contains the actual hand-built receipt and fitted rifle barrel')

def rescue():
    prep=[PAID,*[x+':complete' for x in ['journey:field_boots','journey:field_pack','journey:pack_pouches']]]
    save=fixture('rescue-save',flags=prep,items=[('nano_cell',4)],pistol_only=True)
    start(save,'rescue-accept','journey_distress');require(state()['journey']['rescue']['available'],'equipment preparation opens the Warden distress call')
    prompt('outpost rescue');tap_use();require(state()['journey']['rescue']['accepted'],'real E accepted Ossa\'s distress call')
    stop();start(save,'rescue-fight','journey_outpost')
    S.note('The earned acceptance save is used for a separate combat/handoff stage; this is not a continuous city-to-outpost sortie.')
    qa.walk_to(-305,64,tol=.7,timeout=25);qa.tap('2');qa.wait(lambda:qa.snap()['combat']['Armed'],8,what='pistol drawn');I.first_person()
    deadline=time.monotonic()+240;seen=[]
    while time.monotonic()<deadline:
        s=state();r=s['journey']['rescue'];combat=qa.snap()['combat']
        if r['cleared']:break
        if qa.state()!='Play' or combat['health']<1:raise AssertionError('Player was knocked down during the outpost fight')
        if combat['health']<55 and qa.snap()['session']['quantities'].get('medkit',0)>0:qa.tap('3')
        enemies=[e for e in combat['enemies'] if e['alive'] and math.hypot(e['position'][0]+314,e['position'][2]-54)<30]
        if not enemies:time.sleep(.2);continue
        target=min(enemies,key=lambda e:math.dist(e['position'],qa.pos()));distance=math.dist(target['position'],qa.pos())
        seen.append(dict(frame=s['frame'],enemies=enemies,health=combat['health']))
        qa.aim_at(target['position'],lift=1.15)
        qa.key('d' if int(time.monotonic())%2==0 else 'a',True)
        try:qa.tap('f',.08,.08)
        finally:qa.release_all()
        if distance<3.5:qa.hold('s',.3)
    else:raise TimeoutError('Outpost attackers were not cleared')
    (qa.RUN/'combat-observations.json').write_text(json.dumps(seen,indent=2));require(state()['journey']['rescue']['cleared'],'all four outpost attackers fell to real pistol fire')
    qa.tap('2');I.third_person();r=state()['journey']['rescue']
    for w in r['wardens']:
        p=w['position'];qa.walk_to(p[0],p[2]+1.4,tol=.45,timeout=30);prompt('surviving warden');tap_use()
    require(all(state()['journey']['rescue']['aided']),'all three surviving Wardens were checked with E')
    # The fallen rifle lies just east of the three survivors, beside the low wall.
    qa.walk_to(-310.4,62.2,tol=.35,timeout=30);prompt('recover the fallen');before=qa.snap()['session']['credits'];tap_use()
    require(state()['journey']['rescue']['rifleRecovered'],'the fallen Warden rifle was recovered')
    require(qa.snap()['session']['quantities'].get('field_rifle')==1,'the rescue granted an actual rifle to a pistol-only player')
    require(qa.snap()['session']['credits']==before+40,'the rescue paid its reward once');capture('three-wardens-rescued')
    stop();start(save,'rescue-continue');r=state()['journey']['rescue']
    require(r['rifleRecovered'] and all(r['aided']) and r['remaining']==0,'real Continue preserved every rescued Warden and dead attacker')

def pip():
    flags=[PAID,'journey:pip:dispatched',*[f'robot:pip:{x}' for x in ['heard','met','brush','stable']]]
    vehicle=dict(position=dict(x=-512,y=5.3,z=-41),yaw=0,energyVersion=1,fuelMetres=400,
        handlingUpgraded=True,rangeUpgraded=True,speedUpgraded=True)
    save=fixture('pip-save',flags=flags,items=[('nano_cell',8)],vehicle=vehicle)
    start(save,'pip-loaded-return','journey_far_pip');s=state()
    require(s['robotRescue']['field'][0]<-450 and not s['journey']['legacyRescue'],'new Pip is at the far site with the new dispatch receipt')
    p=s['robotRescue']['tray'];qa.walk_to(p[0]+1.9,p[2]-1,tol=.25,timeout=30);prompt('lift Pip');tap_use()
    qa.wait(lambda:not state()['mission']['handlingCargo'],15,what='Pip lifted by its actual handles');require(state()['robotRescue']['inHands'],'Pip is physically in the player\'s hands')
    rail=state()['mission']['loadingPoint']['position'];qa.walk_to(rail[0]+1.2,rail[2]-1.1,tol=.25,timeout=30);prompt('secure Pip');tap_use()
    qa.wait(lambda:not state()['mission']['handlingCargo'],15,what='Pip secured in the bed');require(state()['robotRescue']['seatedInBed'],'Pip is secured in the Mule bed')
    capture('far-pip-loaded');enter()
    route=json.loads((ROOT/'art/berms_journey_20261130/west-drive-route.json').read_text())['points']
    for x,z in reversed(route[:-1]):drive_to(x,z,label='pip-loaded-return',timeout=120)
    exit_cab();s=state();require(s['robotRescue']['robotInBed'] and s['mission']['loadedMassKg']==22,'the long drive retained the actual folded robot and its 22 kg load')
    p=s['robotRescue']['tray'];qa.walk_to(p[0],p[2]-1.7,tol=.3,timeout=30);prompt('lift Pip');tap_use();qa.wait(lambda:not state()['mission']['handlingCargo'],15,what='Pip lifted from the returned Mule')
    stand=state()['robotRescue']['stand'];qa.walk_to(stand[0],stand[2]-1.5,tol=.45,timeout=40);prompt('lower Pip');tap_use()
    qa.wait(lambda:not state()['mission']['handlingCargo'],15,what='Pip placed on Second Shift\'s stand');require(state()['robotRescue']['delivered'],'the distant rescue reached its real shop stand')
    capture('pip-returned-to-second-shift');stop();start(save,'pip-return-continue')
    require(state()['robotRescue']['delivered'] and state()['robotRescue']['seatedAtShop'],'real Continue preserved Pip on the repair stand')

def pip_full():
    flags=[PAID,ACCEPTED,RESCUE+':accepted',RESCUE+':cleared',RESCUE+':rifle',
        *[RESCUE+':aided:'+str(i) for i in range(3)],*[RESCUE+':enemy:'+str(i) for i in range(4)],
        *[x+':complete' for x in ['journey:field_boots','journey:field_pack','journey:pack_pouches','journey:rifle_precision']]]
    vehicle=dict(position=dict(x=-56,y=.1,z=2),yaw=90,fuelMetres=400,
        handlingUpgraded=True,rangeUpgraded=True,speedUpgraded=True)
    save=fixture('pip-full-save',flags=flags,vehicle=vehicle,items=[('ammo_rifle_standard',160)])
    path=save/'ward-save.json';data=json.loads(path.read_text());expedition_loadout(data)
    # This case begins after town preparation. Carry an explicit resupply for
    # the long road fights; no supplies or combat outcomes are injected in play.
    next(item for item in data['items'] if item['itemId']=='medkit')['quantity']=6
    path.write_text(json.dumps(data,indent=2))
    start(save,'pip-full','journey_second_shift')
    quantities=qa.snap()['session']['quantities']
    S.report['expeditionSupplies']=dict(ammunition=quantities.get('ammo_rifle_standard',0),medkits=quantities.get('medkit',0),
        scope='Explicit prepared-town resupply in the starting save; not earned during this isolated recovery case.')
    require(state()['journey']['canDispatch'] and not state()['robotRescue']['heard'],'the final briefing is available after explicit completed preparation')
    prompt('final Berms recovery');tap_use();require(qa.snap()['session']['quantities'].get('nano_cell')==10,'Second Shift supplied the ten reserve cells once')
    enter();authored=json.loads((ROOT/'art/berms_journey_20261130/west-drive-route.json').read_text())['points']
    # Start aligned with the clear eastbound aisle rather than cutting the corner
    # of the parked Karaveen truck from the southern parking recess.
    # The shop's half-metre foundation occupies the western edge of this lane.
    # Begin the north turn later and keep its centre at x=-12, between that
    # foundation and the protected hill plinth. Return uses the corresponding
    # southbound turn-in point so the rear axle clears the same corner.
    # Use the broad eastern avenue for the north exit. The smaller western
    # arch exits beside Growers' water manifold and has no forward turning room.
    city=[[-56,2],[-14.5,2],[-12,18],[0,26],[14,26],[20,34],[20,49.5],[8,54],[-40,54]]
    # Northgate's scrap heap intrudes into the long z=58 leg. Stay on that
    # supported approach until x=-110, then pass south of the heap on the
    # clear z=50 shoulder before rejoining the authored trail. Each segment
    # passes the existing oriented collision grid; native checks remain final.
    trail=authored[10:12]+[[-110,58],[-126,50],[-160,50],[-180,58]]+authored[12:-1]
    return_city=[[8,54],[17.5,54],[20,34],[14,26],[0,26],[-8,26],[-12,21.5]]
    (S.OUT/'pip-full-control-route.json').write_text(json.dumps(dict(city=city,trail=trail,returnCity=return_city,
        outboundCrossingArcs=[210,270],returnCrossingArcs=[40,90],returnArcStart=[-47.5,50],
        parking='Clear west-side parking, heading east outbound and west on return',arrivalMargin=.45,citySpeedCeiling=1.2),indent=2)+'\n')
    for index,(x,z) in enumerate(city[1:]):drive_to(x,z,label='pip-full-outbound',timeout=180,max_speed=1.2 if index<5 else 2.4)
    drive_arc(210,'pip-outbound-crossing-left');drive_arc(270,'pip-outbound-crossing-right')
    for x,z in trail:drive_to(x,z,label='pip-full-outbound',timeout=180)
    # Park heading back toward the trail after a real turning loop on the open apron.
    for x,z in [(-522,-30),(-522,-38),(-512,-38)]:drive_to(x,z,label='pip-apron-parking',timeout=100)
    recover_field_pip()
    drive_pip_home(return_city)
    finish_pip_at_shop(save)

def drive_pip_home(return_city=None,tail=False):
    # The return needs its own turn-in: the diagonal skims West fans' container,
    # and the ramp must be approached already pointing east. Keep both clear.
    trail=[[-522,-30],[-522,-16],[-502,-4],[-468,20],[-422,60],[-332,60],[-316,76],[-252,76],[-234,58],
        [-180,58],[-160,50],[-126,50],[-110,58]]
    city_only=os.environ.get('ATHEN_JOURNEY_RETURN_CITY_ONLY')=='1'
    if city_only:
        trail=[]
        S.report['cityDiagnostic']='Initial observed safe Growers position, explicitly east-aligned, for city/repair diagnosis only; not the complete far-site return.'
    elif tail:
        back_to(-110,58,'clear-obstructed-return-waypoint')
        trail=[]
    return_city=return_city or [[8,54],[17.5,54],[20,34],[14,26],[0,26],[-8,26],[-12,21.5]]
    if city_only:return_city=return_city[1:]
    (S.OUT/'loaded-return-control-route.json').write_text(json.dumps(dict(trail=trail,city=return_city,
        observedCrossing='qa-source/observed-return-crossing.json',observedShop='qa-source/observed-shop-return.json',crossingLookaheadMetres=3.2,
        scope='Real steering around the existing guard post and east-aligned ramp approach; no collider or tolerance change.'),indent=2)+'\n')
    for x,z in trail:drive_to(x,z,label='pip-full-loaded-return',timeout=180)
    if not city_only:
        follow_observed_crossing();drive_to(-47.5,50,label='loaded-western-graded-crossing')
        drive_arc(40,'pip-return-crossing-left');drive_arc(90,'pip-return-crossing-right')
    for x,z in return_city:drive_to(x,z,label='pip-full-loaded-return',timeout=180,max_speed=1.2 if x>-20 and z<32 else 2.4)
    follow_observed_route('observed-shop-return.json','observed-shop-return')

def finish_pip_at_shop(save):
    if state()['vehicle']['occupied']:exit_cab()
    # Cab exit remains inside the higher-priority Drive prompt. Walk around
    # the actual rear corner to the loading area before asking to lift Pip.
    s=state();v=s['vehicle'];cx,_,cz=v['position'];fx,_,fz=v['forward'];length=math.hypot(fx,fz);fx,fz=fx/length,fz/length
    p=qa.pos();side=1 if (p[0]-cx)*fz-(p[2]-cz)*fx>=0 else -1
    for sign in (side,-side):
        if 'lift pip' in (qa.snap()['interaction']['prompt'] or '').lower():break
        qa.walk_to(cx-2.65*fx+sign*1.85*fz,cz-2.65*fz-sign*1.85*fx,tol=.3,timeout=35)
    if 'lift pip' not in (qa.snap()['interaction']['prompt'] or '').lower():
        p=state()['mission']['cargoSockets'][2]['approachPosition'];qa.walk_to(p[0],p[2],tol=.2,timeout=30)
    prompt('lift Pip');tap_use();wait_robot_handoff('shop-pickup')
    stand=state()['robotRescue']['stand'];qa.walk_to(stand[0]-.8,stand[2]+.2,tol=.3,timeout=40)
    prompt('lower Pip');tap_use();wait_robot_handoff('shop-lower')
    require(state()['robotRescue']['delivered'],'the isolated loaded return reached Second Shift' if ISOLATED_RETURN else 'the continuous long rescue reached Second Shift')
    # The existing market aisle keeps the walk to the returns rack clear of stalls.
    aisle=[(-53.2,-1.8),(-53.2,3.35),(-48,3.35),(-39,3.35),(-20,1)]
    for x,z in aisle:qa.walk_to(x,z,tol=.5,timeout=35)
    rack=state()['robotRescue']['returns'];qa.walk_to(rack[0],rack[2]-.7,tol=.3,timeout=35);prompt('twin-marked spindle');tap_use()
    require(state()['robotRescue']['spindleInPack'],'the real returns rack supplied the knee spindle')
    for x,z in reversed(aisle):qa.walk_to(x,z,tol=.5,timeout=35)
    qa.walk_to(stand[0]-.8,stand[2]+.2,tol=.3,timeout=35);prompt('fit the knee spindle');tap_use()
    require(state()['robotRescue']['repaired'],'the actual spindle repaired Pip\'s knee')
    prompt('answer Pip');tap_use();qa.wait(lambda:state()['robotRescue']['trusted'] and state()['robotRescue']['linked'],15,what='Pip accepted the companion link')
    require(qa.snap()['combat']['downs']==0,'the isolated loaded return finished without a down or respawn' if ISOLATED_RETURN else 'the complete expedition finished without a down or respawn')
    capture('full-pip-home-and-repaired');stop();start(save,'pip-full-continue')
    r=state()['robotRescue'];require(r['trusted'] and r['repaired'] and r['linked'] and not r['seatedInBed'],'real Continue preserved returned Pip, repair and companion link')

def pip_return(tail=False):
    # Separate, explicit return fixture. Preserve the actual earned outbound save;
    # initialize only a known safe, physically driven departure pose from the
    # retained field replay. This does not certify an uninterrupted round trip.
    source=Path(os.environ.get('ATHEN_JOURNEY_RETURN_SOURCE',str(ROOT/'unity/evidence/berms_journey/20261130/native-pip_full-20261201T000156/pip-full-save/ward-save.json')))
    pose_source=Path(os.environ.get('ATHEN_JOURNEY_RETURN_POSE',str(ROOT/'unity/evidence/berms_journey/20261130/native-pip_field-20261130T235045/pip-field/vehicle-state.json')))
    data=json.loads(source.read_text());pose=json.loads(pose_source.read_text())['vehicle'];p=pose['position']
    data['yardMule'].update(position=dict(x=p[0],y=p[1],z=p[2]),yaw=pose['yaw'])
    # Reloading revives ordinary patrols, so this separate traversal case needs
    # its own explicit starting resupply. It does not qualify combat attrition
    # across one uninterrupted expedition. Keep the earned Mule charge/cells.
    for item_id,quantity in [('ammo_rifle_standard',256),('medkit',6)]:
        row=next((i for i in data['items'] if i['itemId']==item_id),None)
        if row:row['quantity']=quantity
        else:data['items'].append(dict(itemId=item_id,quantity=quantity))
    entry=pose['points']['entryApproach']
    data['expedition']=dict(sortie=1,seed=1696080916,outside=True,position=dict(x=entry[0],y=entry[1],z=entry[2]),
        yaw=pose['yaw'],health=112,heat=0,dose=0,sinceSortie=999,burning=0,treatments=0,taken=[],fallen=[],cleared=[],footing=[])
    save=S.OUT/'pip-return-save';save.mkdir();(save/'ward-save.json').write_text(json.dumps(data,indent=2)+'\n')
    S.report['linkedReturnFixture']=dict(outboundSave=str(source),outboundSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        safeDeparturePose=str(pose_source),poseSha256=hashlib.sha256(pose_source.read_bytes()).hexdigest(),
        resupply=dict(ammunition=256,medkits=6,freshSortie=True,initialHealth=112),initialHeading=pose['yaw'],
        scope='Separate isolated loaded return: earned mission flags/character/robot load/Mule fuel/nano cells preserved; safe observed departure pose, player beside cab, explicit initial supplies/fresh sortie and initially cleared hostile encounters. Static geometry remains active. No pose, item, mission or health injection after launch. Not live-patrol return, uninterrupted rescue or combat-attrition acceptance.')
    start(save,'pip-return');require(state()['robotRescue']['seatedInBed'],'the linked return starts with the actual recovered robot secured')
    require(not any(e['alive'] for e in qa.snap()['combat']['enemies']),'the isolated return starts with hostile encounters cleared')
    qa.cmd('populationSnapshot');require(qa.read('population.json')['actual']==50,'the isolated return keeps the ordinary resident roster at50')
    if os.environ.get('ATHEN_JOURNEY_RETURN_SHOP_ONLY')=='1':
        S.report['cityDiagnostic']='Real Continue of the actual earned R14 shop parking, then public-street walk, physical unload/repair and Continue. Diagnostic only, not a whole far-site return.'
        print('SHOP DIAGNOSTIC START',qa.pos(),flush=True)
        for x,z in [(28,0),(13.8,0),(13.8,-10),(13.8,-20),(-.5,-20),(-12.8,-20),(-12.8,-10),(-12.8,0),
            (-20,1),(-39,3.35),(-48,3.35),(-53.2,3.35)]:qa.walk_to(x,z,tol=.4,timeout=40)
        finish_pip_at_shop(save);return
    if os.environ.get('ATHEN_JOURNEY_RETURN_CITY_ONLY')=='1':
        initial=qa.pos();S.report['cityDiagnosticStart']=dict(player=initial,vehicle=state()['vehicle']['position'],
            scope='Isolated city/repair diagnostic. A city Continue may wake at East Gate; walk the existing public streets back to the observed parked Mule. No post-launch pose change.')
        print('CITY DIAGNOSTIC START',initial,flush=True)
        if initial[0]>30 and abs(initial[2])<5:
            points=[(28,0),(13.8,0),(13.8,-10),(13.8,-20),(-.5,-20),(-12.8,-20),(-12.8,-10),(-12.8,0),
                (-12,18),(0,26),(14,26),(20.5,34),(20.5,54),(18,55.5)]
        elif math.dist(initial,state()['vehicle']['points']['entryApproach'])<3:
            points=[]
        else:points=[(20.5,54),(18,55.5)]
        for x,z in points:qa.walk_to(x,z,tol=.4,timeout=40)
        entry=state()['vehicle']['points']['entryApproach'];qa.walk_to(entry[0],entry[2],tol=.22,timeout=30)
    enter(skip_threats=True);drive_pip_home(tail=tail);finish_pip_at_shop(save)

def recover_field_pip():
    if state()['vehicle']['occupied']:exit_cab()
    scout_threats();s=state();require(s['robotRescue']['heard'],'the distant maintenance call began on arrival')
    qa.walk_to(-515,-36,tol=.5,timeout=30);qa.walk_to(-515,-42,tol=.5,timeout=30)
    p=s['robotRescue']['tray'];qa.walk_to(p[0]-1.5,p[2]+.7,tol=.3,timeout=30);prompt('answer the maintenance');tap_use()
    require(state()['robotRescue']['met'],'Pip answered the real first conversation')
    qa.walk_to(-505,-38,tol=.5,timeout=30);rack=state()['robotRescue']['brushRack'];qa.walk_to(rack[0],rack[2]+1,tol=.3,timeout=30)
    prompt('brush');tap_use();require(state()['robotRescue']['brushInPack'],'the feeder reel yielded its physical contact brush')
    qa.walk_to(-505,-38,tol=.5,timeout=30);p=state()['robotRescue']['tray'];qa.walk_to(p[0]-1.5,p[2]+.7,tol=.3,timeout=30)
    prompt('fit the contact');tap_use();require(state()['robotRescue']['stable'],'the brush restored Pip\'s answer')
    prompt('lift Pip');tap_use();wait_robot_handoff('field-pickup')
    require(state()['robotRescue']['inHands'],'Pip was lifted from the far site')
    rail=state()['mission']['loadingPoint']['position'];walk_until_prompt('secure Pip',rail)
    prompt('secure Pip');tap_use();wait_robot_handoff('field-load')
    require(state()['robotRescue']['seatedInBed'],'the rescued robot is a real bed load');capture('full-far-rescue-loaded');enter()

def pip_field():
    flags=[PAID,ACCEPTED,'journey:pip:dispatched']
    vehicle=dict(position=dict(x=-512,y=5.3,z=-38),yaw=90,fuelMetres=400,handlingUpgraded=True,rangeUpgraded=True,speedUpgraded=True)
    if os.environ.get('ATHEN_JOURNEY_FIELD_POSE'):
        source=Path(os.environ['ATHEN_JOURNEY_FIELD_POSE']);actual=json.loads(source.read_text())['vehicle'];p=actual['position']
        vehicle.update(position=dict(x=p[0],y=p[1],z=p[2]),yaw=actual['yaw'])
        S.report['rotatedParkingFixture']=dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),yaw=actual['yaw'],position=p)
    save=fixture('pip-field-save',flags=flags,items=[('ammo_rifle_standard',24),('nano_cell',8)],vehicle=vehicle)
    path=save/'ward-save.json';data=json.loads(path.read_text());expedition_loadout(data);path.write_text(json.dumps(data,indent=2))
    start(save,'pip-field','journey_far_pip');recover_field_pip();require(state()['vehicle']['occupied'],'the actual field handoff ended in a ready driving seat')
    if os.environ.get('ATHEN_JOURNEY_FIELD_EXIT')=='1':
        drive_to(-512,-30,label='field-loaded-departure',timeout=120)
        require(state()['robotRescue']['seatedInBed'],'the real loaded departure retained Pip')
    stop();start(save,'pip-field-continue');r=state()['robotRescue']
    require(r['met'] and r['stable'] and r['seatedInBed'],'real Continue preserved the far brush repair and secured robot')

def pip_pickup():
    flags=[PAID,ACCEPTED,'journey:pip:dispatched',*['robot:pip:'+x for x in ['heard','met','brush','stable']]]
    save=fixture('pip-pickup-save',flags=flags,items=[('ammo_rifle_standard',24)],vehicle=dict(
        position=dict(x=-512,y=5.3,z=-38),yaw=90,fuelMetres=400,handlingUpgraded=True,rangeUpgraded=True,speedUpgraded=True))
    path=save/'ward-save.json';data=json.loads(path.read_text());expedition_loadout(data);path.write_text(json.dumps(data,indent=2))
    start(save,'pip-pickup','journey_far_pip');scout_threats();qa.walk_to(-515,-36,tol=.5,timeout=30);qa.walk_to(-515,-42,tol=.5,timeout=30)
    p=state()['robotRescue']['tray'];qa.walk_to(p[0]-1.5,p[2]+.7,tol=.3,timeout=30)
    prompt('lift Pip');tap_use();rows=[];captured=False;deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        s=state();rows.append(dict(frame=s['frame'],player=s['robotRescue']['player'],tray=s['robotRescue']['tray'],animation=s['mission']['animation']))
        if s['mission']['animation']['contactWaiting'] and not captured:capture('pip-pickup-contact-diagnostic');captured=True
        if not s['mission']['handlingCargo']:break
        time.sleep(.04)
    (S.OUT/'pickup-pose-trace.json').write_text(json.dumps(rows,indent=2)+'\n')
    require(state()['robotRescue']['inHands'],'diagnosed field pickup reached its actual handles')

def finish():
    try:stop()
    except Exception as e:S.ok(False,'clean exit',str(e))
    logs=[]
    for p in S.OUT.rglob('Player.log'):
        text=p.read_text(errors='replace');errors=re.findall(r'^.*(?:\w+Exception:|Assertion failed|Shader error|NullReferenceException|MissingReferenceException).*$',text,re.M)
        logs.append(dict(file=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),errors=errors))
    require(not any(x['errors'] for x in logs),'complete closed Player.logs contain no runtime exceptions',logs)
    (S.OUT/'drive-samples.json').write_text(json.dumps(TRACES,indent=2));S.report['closedLogs']=logs
    S.report['passed']=all(c['passed'] for c in S.report['checks']);S.report['summary']=f'{sum(c["passed"] for c in S.report["checks"])}/{len(S.report["checks"])}'
    S.save_report()

try:
    {'visual':visual,'cargo':cargo,'workshop':workshop,'equipment':equipment,'smoke':smoke,'crossing':crossing,'crossing_return':crossing_return,'range':range_test,'rifle':rifle,'rescue':rescue,'pip':pip,'pip_pickup':pip_pickup,'pip_field':pip_field,'pip_full':pip_full,'pip_return':pip_return,'pip_return_tail':lambda:pip_return(True)}[MODE]()
except Exception as error:
    import traceback
    S.ok(False,'native '+MODE+' case completed',str(error));(S.OUT/'failure.txt').write_text(traceback.format_exc())
    try:capture('failure-'+MODE)
    except Exception:pass
finally:
    try:set_keys([])
    except Exception:pass
    finish()
raise SystemExit(0 if S.report.get('passed') else 1)
