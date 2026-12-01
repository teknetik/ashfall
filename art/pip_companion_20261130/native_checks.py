"""Pip acceptance through real keyboard/mouse input, with explicit isolated save preconditions."""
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
import traceback
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'unity/tools'))
import interface_qa as I
import showcase_qa as S
qa=I.qa
PROCESS=None
BRIDGE_STOPPED=False


def require(value,label,detail=None):
    if not S.ok(value,label,detail):raise AssertionError(label)


def launch(run,save,compact=False):
    global PROCESS
    folder=S.OUT/run;folder.mkdir(parents=True,exist_ok=False);qa.use(folder)
    video=dict(width=1920,height=1080,windowMode=0,preset=2,renderPercent=100,shadows=3,
        antiAliasing=32,textureLimit=0,postProcessing=True,vSync=False,frameLimit=60)
    if compact:video.update(width=1280,height=720)
    # Full speech processing, with the listener silent on Carl's desktop.
    sound=dict(master=.001,music=.5,ambience=1,effects=1,muted=False)
    for vendor,product in [('unknown','unknown'),('Free Column','Athen Hill')]:
        path=folder/'config/unity3d'/vendor/product;path.mkdir(parents=True,exist_ok=True)
        entries=''.join('<pref name="AthenHill.Settings.v1.QA.'+name+'" type="string">'+
            base64.b64encode(json.dumps(value).encode()).decode()+'</pref>' for name,value in [('Video',video),('Sound',sound)])
        if compact:entries+='<pref name="AthenHill.Settings.v1.QA.Interface" type="string">'+base64.b64encode(json.dumps(dict(largeText=True,scale=100)).encode()).decode()+'</pref>'
        (path/'prefs').write_text('<?xml version="1.0"?><unity_prefs version_major="1" version_minor="1">'+entries+'</unity_prefs>')
    args=[str(qa.EXE),'-force-glcore','-screen-width',str(video['width']),'-screen-height',str(video['height']),'-screen-fullscreen','0',
        '-logFile',str(folder/'Player.log'),'--athen-qa',str(folder),'--athen-qa-background','--athen-save-dir',str(save)]
    env=os.environ.copy();env['XDG_CONFIG_HOME']=str(folder/'config')
    log=(folder/'stdio.log').open('w');PROCESS=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT)
    (folder/'pid').write_text(str(PROCESS.pid));(folder/'launch.json').write_text(json.dumps(dict(args=args,video=video,sound=sound,
        runtimeSha256=hashlib.sha256((Path(qa.EXE).parent/'AthenHill_Data/Managed/AthenHill.Runtime.dll').read_bytes()).hexdigest()),indent=2))
    qa.wait(lambda:qa.alive() and qa.state()=='MainMenu',180,what='candidate main menu')
    qa.focus();I.click('continue-game');qa.wait(lambda:qa.state()=='Play',120,what='real Continue');time.sleep(1)
    I.at(13);qa.view('follow');qa.cmd('setActive',prefix='Texture streaming probe',active=False)
    qa.wait(lambda:(qa.snap().get('pip') or {}).get('available'),15,what='trusted online Pip')


def stop():
    global PROCESS
    if PROCESS is None:return
    qa.release_all()
    if PROCESS.poll() is None:qa.cmd('quit',timeout=15)
    code=PROCESS.wait(timeout=25);(qa.RUN/'observed-exit').write_text(str(code));PROCESS=None
    require(code==0,'native player closed cleanly',code)


def pip():return qa.snap()['pip']
def choose(number):
    qa.tap('b');qa.wait(lambda:pip()['menu'],3,what='command wheel')
    qa.tap(str(number));qa.wait(lambda:not pip()['menu'],3,what='issued command')


def capture(name):
    result=qa.capture(name,layout=True);S.report['captures'].append(str(qa.RUN/(name+'.png')));S.save_report();return result


def restart_helper():
    global BRIDGE_STOPPED
    def ready():
        try:
            with urllib.request.urlopen('http://127.0.0.1:18094/health',timeout=1) as response:return json.load(response).get('ready') is True
        except (OSError,ValueError):return False
    if ready():BRIDGE_STOPPED=False;return True
    result=subprocess.run(['systemd-run','--user','--unit=ward-pip-companion','--collect','-p','MemoryMax=256M','-p','MemorySwapMax=128M',
        '/usr/bin/python3',str(ROOT/'unity/tools/pip_companion_bridge.py'),'serve'],capture_output=True,text=True)
    deadline=time.monotonic()+12
    while time.monotonic()<deadline:
        if ready():BRIDGE_STOPPED=False;return True
        time.sleep(.1)
    return False


def fixture():
    flags=['karaveen:mule:first:paid','journey:pip:dispatched','freight:page','freight:sketch','freight:manifest','freight:worker_down']
    flags+=['robot:pip:'+x for x in ['heard','met','brush','stable','loaded','delivered','spindle','repaired','trusted']]
    folder=I.fixture_save(S.OUT/'save',flags=flags,extra_items=[('nano_cell',4)])
    path=folder/'ward-save.json';data=json.loads(path.read_text())
    data['version']=4
    data['lattice']=dict(bootSeen=True,unlockedModules=['pip_link'],activeModules=['pip_link'],loadedPrograms=[],scannedIds=[])
    data.pop('pip',None)  # Existing v4 save before companion orders were added.
    path.write_text(json.dumps(data,indent=2)+'\n')
    (S.OUT/'starting-save.json').write_bytes(path.read_bytes())
    S.report['fixture']='Pip already rescued and linked; freight manifest known, worker down, cached rail report unread. These isolated preconditions keep the normal worker proximity conversation from advancing the clue during the observation interval.'
    return folder


def combat_support():
    choose(5);qa.goto('nextlevel_post_relay')
    qa.wait(lambda:math.dist(pip()['position'],qa.pos())<5,20,what='Pip alongside at the authored relay')
    qa.wait(lambda:any(e['alive'] and 'sentinel' in e['displayName'].lower() and math.dist(e['position'],qa.pos())<40
        for e in qa.snap()['combat']['enemies']),10,what='living relay sentinel')
    require(True,'the combat fixture uses the real authored relay and its normal proximity activation')
    enemy=min((e for e in qa.snap()['combat']['enemies'] if e['alive'] and 'sentinel' in e['displayName'].lower()),key=lambda e:math.dist(e['position'],qa.pos()))
    p=enemy['position'];feet=qa.pos();dx,dz=feet[0]-p[0],feet[2]-p[2];length=max(.1,math.hypot(dx,dz))
    qa.walk_to(p[0]+dx/length*8.5,p[2]+dz/length*8.5,tol=.6,timeout=30)
    choose(2);qa.wait(lambda:pip()['order']=='Stay',3,what='manual combat precondition')
    before=qa.snap();old_pulses=pip()['Pulses'];health=sum(e['health'] for e in before['combat']['enemies'] if 'sentinel' in e['displayName'].lower())
    for attempt in range(8):
        if qa.snap()['combat']['health']<35:
            qa.cmd('heal');S.note('Combat fixture restored player vitality while selecting the moving target.')
        enemy=min((e for e in qa.snap()['combat']['enemies'] if e['alive'] and 'sentinel' in e['displayName'].lower()),key=lambda e:math.dist(e['position'],qa.pos()))
        # These sentinels retreat while aiming. Follow their current position with
        # real sprint input instead of aiming repeatedly from an obsolete 8.5m point.
        distance=math.dist(enemy['position'],qa.pos())
        if distance>9:
            qa.face(enemy['position'][0],enemy['position'][2]);qa.hold(['Shift_L','w'],min(.65,(distance-8)/6))
            enemy=min((e for e in qa.snap()['combat']['enemies'] if e['alive'] and 'sentinel' in e['displayName'].lower()),key=lambda e:math.dist(e['position'],qa.pos()))
        qa.aim_at(enemy['position'],lift=1)
        qa.tap('b');qa.wait(lambda:pip()['menu'],3,what='combat target wheel')
        capture('attack-target-'+str(attempt))
        qa.tap('4');qa.wait(lambda:not pip()['menu'],3,what='combat command issued')
        if pip()['order']=='Attack':break
    require(pip()['order']=='Attack','real crosshair and radial input issue Attack against a visible hostile',pip())
    deadline=time.monotonic()+15
    while pip()['Pulses']==old_pulses and time.monotonic()<deadline:
        if qa.snap()['combat']['health']<35:
            qa.cmd('heal');S.note('Combat fixture restored player vitality so the companion pulse, not survival balance, remains the test.')
        target=min((e for e in qa.snap()['combat']['enemies'] if e['alive'] and 'sentinel' in e['displayName'].lower()),key=lambda e:math.dist(e['position'],qa.pos()))
        if math.dist(target['position'],qa.pos())>9:
            qa.face(target['position'][0],target['position'][2]);qa.hold(['Shift_L','w'],.3)
        time.sleep(.15)
    require(pip()['Pulses']>old_pulses,'Pip physically reaches pulse range and uses his maintenance pulse',pip())
    after=qa.snap();new_health=sum(e['health'] for e in after['combat']['enemies'] if 'sentinel' in e['displayName'].lower())
    require(new_health<health and after['combat']['ShotsFired']==before['combat']['ShotsFired'],'the companion pulse damages an actual hostile without a player shot',dict(before=health,after=new_health))
    choose(3);qa.wait(lambda:pip()['order']=='Guard' and pip()['enemy'] is not None,5,what='autonomous guard interception')
    require(True,'Guard independently acquires the nearby engaging machine')
    # Keep the existing survival aid active across capture and walking, too.
    qa.cmd('heal');downs=qa.snap()['combat']['downs'];assert downs==0,'Combat fixture suffered a knockdown before the Guard-away check'
    (qa.RUN/'guard-away-before-snapshot.json').write_text(json.dumps(qa.snap(),indent=2)+'\n')
    S.note('Guard-away fixture uses the already-declared player heal aid; enemy health, Pip and orders are untouched.')
    capture('guard-interception')
    guard=pip()['anchor'];feet=qa.pos();dx,dz=feet[0]-guard[0],feet[2]-guard[2];length=max(.1,math.hypot(dx,dz))
    target=(guard[0]+dx/length*18,guard[2]+dz/length*18);walk_deadline=time.monotonic()+20;walk_samples=[]
    while time.monotonic()<walk_deadline:
        current=qa.snap()['combat'];assert current['downs']==downs,'Guard-away fixture suffered a knockdown'
        walk_samples.append(dict(time=time.monotonic(),health=current['health'],downs=current['downs'],player=qa.pos(),heal=current['health']<35))
        (qa.RUN/'guard-away-walk-samples.json').write_text(json.dumps(walk_samples,indent=2)+'\n')
        if current['health']<35:qa.cmd('heal')
        feet=qa.pos();distance=math.hypot(target[0]-feet[0],target[1]-feet[2])
        if distance<=.6:break
        qa.face(*target);qa.hold(['Shift_L','w'] if distance>4 else 'w',min(.6,max(.12,distance/5.5)))
    else:raise TimeoutError('Guard-away real-key walk failed to reach its unchanged destination')
    assert qa.snap()['combat']['downs']==downs,'Guard-away fixture suffered a knockdown'
    require(math.dist(qa.pos(),guard)>14,'the player has left manual attack-command range of the guard post')
    old_guard_pulses=pip()['Pulses'];deadline=time.monotonic()+10
    while pip()['Pulses']==old_guard_pulses and time.monotonic()<deadline:
        if qa.snap()['combat']['health']<35:qa.cmd('heal')
        time.sleep(.15)
    require(pip()['order']=='Guard' and pip()['Pulses']>old_guard_pulses and math.dist(pip()['position'],guard)<8.2,
        'Guard continues defending its own post after the player walks away',pip())
    qa.cmd('heal')
    capture('guard-with-player-away')
    (qa.RUN/'guard-away-final-snapshot.json').write_text(json.dumps(qa.snap(),indent=2)+'\n')
    assert qa.snap()['combat']['downs']==0,'Guard-away fixture suffered a knockdown during capture'
    choose(5)


def body():
    global BRIDGE_STOPPED
    subprocess.run(['systemctl','--user','stop','ward-pip-companion.service'],check=False,capture_output=True);BRIDGE_STOPPED=True
    require(restart_helper(),'the isolated live helper starts with the current prompt')
    S.report['helperSourceSha256']=hashlib.sha256((ROOT/'unity/tools/pip_companion_bridge.py').read_bytes()).hexdigest()
    save=fixture();launch('commands',save);qa.goto('journey_second_shift')
    qa.wait(lambda:math.dist(pip()['position'],qa.pos())<5,15,what='Pip alongside player')
    require(pip()['order']=='Assist' and pip()['chatter']==1,'a v4 save without companion data starts in Assist with normal observations',pip())
    qa.tap('b');qa.wait(lambda:pip()['menu'],3,what='keyboard toggle wheel')
    require(not qa.snap()['cursor']['looking'],'wheel blocks camera look')
    capture('wheel-day-1080')
    before=qa.snap();qa.button(1,True)
    try:qa.hold('w',.6)
    finally:qa.button(1,False)
    after=qa.snap()
    require(math.dist(before['player']['position'],after['player']['position'])<.2,'wheel blocks player movement')
    require(after['combat']['ShotsFired']==before['combat']['ShotsFired'],'wheel blocks weapon fire')
    qa.tap('Escape');qa.wait(lambda:not pip()['menu'],3,what='wheel cancellation')
    require(qa.state()=='Play','Escape cancels the wheel without opening Pause')
    qa.button(2,True)
    try:
        qa.wait(lambda:pip()['menu'],3,what='middle-mouse hold wheel')
        from Xlib import X
        from Xlib.ext import xtest
        display=qa._display()
        for _ in range(10):
            xtest.fake_input(display,X.MotionNotify,detail=1,x=12,y=-7);display.sync();time.sleep(.02)
        qa.wait(lambda:pip()['selection']==1,3,what='mouse selects Stay')
        require(True,'relative mouse motion selects the radial sector')
        require(pip()['selection']==1,'Stay remains selected while middle mouse is held')
    finally:qa.button(2,False)
    qa.wait(lambda:pip()['order']=='Stay' and not pip()['menu'],3,what='release issued Stay')
    require(pip()['localVoice']>0,'Stay has an immediate local voice acknowledgement',pip())
    anchor=pip()['position'];qa.yaw(90);qa.hold('w',1.5);time.sleep(.5)
    require(math.dist(anchor,pip()['position'])<.3,'Stay holds position while the player moves away',pip())
    choose(5);qa.wait(lambda:pip()['order']=='Assist',3,what='Recall')
    qa.wait(lambda:math.dist(pip()['position'],qa.pos())<3,15,what='physical return to player')
    require(True,'Recall walks back and resumes Assist')
    choose(3);require(pip()['order']=='Guard','Guard becomes the standing order')
    guard=pip()['anchor'];qa.yaw(90);qa.hold('w',1);time.sleep(.8)
    require(math.dist(guard,pip()['position'])<1,'Guard holds its own anchor',pip())
    stop();launch('continue',save)
    require(pip()['order']=='Guard' and math.dist(pip()['anchor'],guard)<.01,'real Continue preserves Guard and its anchor',pip())
    choose(5);qa.goto('freight_conflict');time.sleep(1)
    # A second fixture positioning is explicit. Every command and clue interaction remains real input.
    qa.wait(lambda:math.dist(pip()['position'],qa.pos())<5,15,what='Pip reaches the rail investigation')
    old=pip()['Decisions']
    qa.wait(lambda:pip()['Decisions']>old,70,what='Pip independently notices the visible mission clue')
    require(True,'Pip requests a grounded live-model hint without a player command')
    require('rail' in (pip()['LastObservation'] or '').lower(),'generated hint refers to the actual loading rail',pip())
    qa.wait(lambda:pip()['generatedVoice']>0,12,what='streamed ElevenLabs playback began')
    started_audio=time.monotonic()
    require(pip()['LastDecisionMs']>0,'live model latency is recorded',pip())
    capture('generated-rail-hint')
    qa.wait(lambda:not pip()['speaking'],20,what='speech stream drained')
    elapsed_audio=time.monotonic()-started_audio
    require(elapsed_audio<14,'streamed PCM drains through playback without reaching the stall deadline')
    import pip_companion_bridge as bridge
    digest=hashlib.sha256(json.dumps([bridge.VOICE,bridge.TTS_MODEL,pip()['LastObservation']]).encode()).hexdigest()
    cached=bridge.STATE/'voice-cache'/(digest+'.pcm')
    require(cached.is_file(),'live speech finished with a complete cached PCM take')
    duration=cached.stat().st_size/(bridge.RATE*2)
    require(elapsed_audio>=duration-.6,'playback retains the complete spoken phrase rather than stopping after network download',dict(observedSeconds=elapsed_audio,pcmSeconds=duration))
    subprocess.run(['systemctl','--user','stop','ward-pip-companion.service'],check=True);BRIDGE_STOPPED=True
    before_local=pip()['localVoice'];choose(2)
    require(pip()['order']=='Stay' and pip()['localVoice']>before_local,'local command voice works with the online helper stopped')
    choose(6)
    qa.wait(lambda:(pip()['speech'] or '').startswith('Our next lead:'),8,what='offline visible-objective hint')
    require(pip()['order']=='Stay','offline advice respects the explicit Stay order')
    capture('offline-hint-and-stay')
    require(restart_helper(),'the test restores the private online helper')
    # Changing the mission through its real E interaction must retire the old clue.
    prompt=qa.snap()['interaction']['prompt'] or ''
    if 'rail' in prompt.lower() or 'worker report' in prompt.lower():
        old_report_hint=pip()['LastObservation'];old_spoken=pip()['speech']
        qa.tap('e');time.sleep(.4)
        require('freight:conflict' in qa.snap()['interaction']['flags'],'the actual rail interaction advances the mission')
        qa.wait(lambda:not qa.snap()['session'].get('radio'),35,what='mission radio yields the speech channel')
        choose(6)
        qa.wait(lambda:pip()['speech'] not in (None,old_spoken),12,what='advice after the mission changes')
        require(pip()['speech']!=old_report_hint,'completed report advice is not spoken again after the mission advances',pip())
    else:S.note('Rail completion check could not run from this starting stance',prompt)
    choose(2);qa.tap('b');qa.wait(lambda:pip()['menu'],3,what='wheel for night and compact views')
    I.at(20.5);capture('wheel-night-1080')
    qa.tap('Escape');I.at(13)
    qa.cmd('profileStart');qa.hold('w',2);qa.cmd('profileStop')
    S.report['profile']=str(qa.RUN/'profile.json')
    require(pip()['order']=='Stay','an explicit order remains authoritative after generated advice')
    stop()
    launch('compact-large-text',save,compact=True)
    qa.tap('b');qa.wait(lambda:pip()['menu'],3,what='compact larger-text wheel')
    capture('wheel-720-large-text')
    layout=qa.ui();elements=layout['elements']
    labels=[e for e in elements if e.get('visible') and 'pip-command-label' in e.get('classes',[])]
    require(len(labels)==6 and all(e['screenFontSize']>=12 for e in labels),'all six commands remain readable at 720p with Larger Text',labels)
    require(all(e['screen'][0]>=0 and e['screen'][1]>=0 and e['screen'][0]+e['screen'][2]<=1281 and e['screen'][1]+e['screen'][3]<=721 for e in labels),'compact command labels remain on screen')
    qa.tap('Escape');combat_support();stop()


try:body()
except Exception as error:
    S.ok(False,'Pip native acceptance completed',str(error));(S.OUT/'failure.txt').write_text(traceback.format_exc())
    try:capture('failure')
    except Exception:pass
finally:
    if BRIDGE_STOPPED:
        try:restart_helper()
        except Exception as error:S.ok(False,'restore online helper',str(error))
    try:stop()
    except Exception as error:S.ok(False,'clean exit',str(error))
    logs=[]
    for path in S.OUT.rglob('Player.log'):
        text=path.read_text(errors='replace')
        errors=re.findall(r'^.*(?:\b[A-Za-z.]*Exception\b|Assertion failed|Shader error|Fatal error|SIGSEGV|SIGABRT|out of memory).*$',text,re.M|re.I)
        logs.append(dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),errors=errors))
    S.ok(not any(row['errors'] for row in logs),'all complete closed logs contain no runtime exceptions',logs)
    S.report['closedLogs']=logs;S.report['passed']=all(c['passed'] for c in S.report['checks']);S.save_report()
raise SystemExit(0 if S.report['passed'] else 1)
