"""Real-keyboard residential terrace/portal/room walkthrough and matched native frame samples.

Run through the residential programme native.sh wrapper. RESIDENTIAL_PHASE=profile
profiles the original city cameras on either the saved baseline or the candidate.
All fixtures and captures are private; no player saves or desktop input are touched.
"""
import json
import math
import os
import subprocess
import time

import interface_qa as I
from interface_qa import S, qa, ok

PHASE = os.environ.get('RESIDENTIAL_PHASE', 'connections')


def start():
    # Interrupted XTEST runs can leave keys down on the private X server.
    # Focus Continue explicitly instead of trusting the main menu's hover/focus.
    qa.wait_menu();qa.release_all();qa.activate('continue-game')
    qa.wait(lambda:qa.state()=='Play',60,what='Play after Continue')
    qa.release_all();time.sleep(1);S.full_condition()
    if os.environ.get('ATHEN_TEXSTREAM_PROBE')=='1':
        # Apply the private residency budget, then stop periodic diagnostic scans before profiling.
        qa.cmd('setActive',prefix='Texture streaming probe',active=False)
        changed=qa.read('set-active.json')
        ok(changed['changed']==1,'texture diagnostic scans stopped after private budget applied',changed)
    qa.cmd('settingsSnapshot');qa.cmd('memorySnapshot')


def walk(name, x, z, run=False, tol=.3):
    started = time.monotonic()
    qa.walk_to(x, z, tol=tol, timeout=70, run=run)
    snap = S.snap()
    p, camera = snap['player'], snap['camera']
    detail = dict(position=p['position'], grounded=p['grounded'], camera=camera,
                  seconds=round(time.monotonic()-started, 2))
    S.report.setdefault('legs', {})[name] = detail
    ok(math.hypot(p['position'][0]-x, p['position'][2]-z) <= tol+.05, name+' reached with real movement', p['position'])
    ok(abs(p['position'][1]) < .12, name+' stays on the paving datum', p['position'][1])
    ok(not camera['overlaps'], name+' follow camera clear of solid geometry', camera['overlaps'])
    return snap


def profile():
    I.launch(); start(); I.day()
    qa.cmd('resize', width=1920, height=1080)
    # Same positions, lens and time in the original installed player and candidate.
    rows = []
    cameras=[('oa_hill','cam_hill'),('basic_general','cam_avenue'),('west_gate','cam_gate')]
    if os.environ.get('RESIDENTIAL_PROFILE_EXTENDED')=='1':
        cameras += [('oa_hill','cam_grid'),('basic_general','cam_whompah'),('west_gate','cam_hero')]
    for hour in (13.0, 20.5):
        I.at(hour)
        for landmark, camera in cameras:
            qa.goto(landmark);qa.view(camera);time.sleep(3)
            qa.cmd('profileStart');time.sleep(7);qa.cmd('profileStop')
            frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
            tag=camera+'-'+I.hour_tag(hour)
            (S.OUT/(tag+'-frames.json')).write_text(json.dumps(frames))
            rows.append(dict(camera=camera,hour=hour,summary=summary))
            S.cap(tag,layout=False)
            ok(bool(frames),'frame samples recorded: '+tag,summary)
    (S.OUT/'matched-profiles.json').write_text(json.dumps(rows,indent=2))
    S.report['profiles']=rows
    if os.environ.get('RESIDENTIAL_PROFILE_WALK')=='1':
        # A matched walk on streets present in both builds; the new terrace has no before route.
        I.day();I.follow('west_gate');I.third_person();qa.cmd('cameraPitch',pitch=12)
        route=[(13,0),(12.8,-20),(-12.8,-20),(-12.8,20.5),(12.8,20.5),(13,0),(43,0)]
        for n,(x,z) in enumerate(route):walk('city_warm_'+str(n),x,z,run=True)
        qa.cmd('profileStart')
        for n,(x,z) in enumerate(route):walk('city_sample_'+str(n),x,z,run=True)
        qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        (S.OUT/'matched-walk-frames.json').write_text(json.dumps(frames))
        (S.OUT/'matched-walk-profile.json').write_text(json.dumps(summary,indent=2))
        S.report['matchedWalk']=summary
        ok(bool(frames),'matched existing-city walking frame times recorded',summary)


def body():
    if PHASE not in ('connections','room','moving','walkthrough','capture','profile'):
        raise ValueError('Unknown residential check phase: '+PHASE)
    if PHASE=='profile':return profile()
    I.launch(); start(); I.day()
    qa.cmd('resize',width=1920,height=1080)
    I.third_person();qa.cmd('cameraPitch',pitch=12)
    if PHASE=='capture':
        for hour in (13.0,20.5):
            I.at(hour)
            for camera in ('west','east','court','room','rear','overview'):
                qa.goto('residential_court');qa.view('cam_residential_'+camera);time.sleep(.8)
                I.shot('view-'+camera+'-'+I.hour_tag(hour))
        return
    if PHASE in ('moving','walkthrough'):
        qa.goto('residential_court');walk('profile_start',-9,-51)
        recording=None
        if PHASE=='walkthrough':
            recording=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'walkthrough.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
        else:
            for n,(x,z) in enumerate([(-27,-51),(-27,-83),(10.5,-83),(10.5,-51),(-9,-51),(-9,-62),(-9,-51)]):
                walk('warm_residential_'+str(n),x,z,run=True)
            qa.cmd('profileStart')
        for name,x,z in [('profile_west',-27,-51),('profile_rear_west',-27,-83),('profile_rear_east',10.5,-83),('profile_front_east',10.5,-51),('profile_front_court',-9,-51),('profile_court',-9,-62)]:
            walk(name,x,z,run=True)
        if recording:
            recording.communicate(b'q',timeout=15)
            ok(recording.returncode==0,'native walking video recorded separately from performance samples')
            return
        qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        S.report['movingProfile']=summary
        (S.OUT/'moving-frames.json').write_text(json.dumps(frames));(S.OUT/'moving-profile.json').write_text(json.dumps(summary,indent=2))
        ok(bool(frames),'moving traversal frame times recorded',summary)
        return
    if PHASE=='room':
        qa.goto('residential_court')
        room_checks()
        if os.environ.get('RESIDENTIAL_INSTALLED_CAPTURE')=='1':
            I.third_person();qa.goto('residential_court')
            for name in ('overview','court'):
                qa.view('cam_residential_'+name);time.sleep(1)
                I.shot('installed-'+name+'-1300')
        return
    qa.goto('residential_west');qa.face(-22,-55)
    I.shot('01-west-approach')
    # Walk from the existing city, through both portals and all four new street sides.
    for name,x,z in [('west_inside',-22,-42),('west_crossing',-22,-47),('west_front',-22,-51),
                     ('northwest_corner',-27,-51),('southwest_corner',-27,-83),
                     ('southeast_corner',10.5,-83),('east_front',10.5,-51),
                     ('east_crossing',10.5,-46),('east_inside',10.5,-35)]:
        walk(name,x,z,run=True)
        if name in ('west_crossing','southwest_corner','east_crossing'):I.shot(name)


def room_checks():
    walk('court_front',-9,-51);walk('court_centre',-9,-63)
    qa.face(-9,-75);I.shot('02-courtyard-third-person')
    # Jumping and modal input blocking on the new ground, using normal keys.
    before=qa.pos();qa.tap('space',secs=.08,settle=.15);air=qa.pos()
    ok(air[1]>before[1]+.15,'jump leaves new courtyard ground',dict(before=before,air=air))
    time.sleep(1.3);ok(abs(qa.pos()[1])<.12,'jump lands back on the terrace',qa.pos())
    qa.tap('Tab');qa.wait(lambda:qa.state()=='Inventory',10,what='Inventory')
    before=qa.pos();qa.hold(['w'],.45)
    ok(math.dist(before,qa.pos())<.04,'inventory still blocks movement in new district')
    qa.tap('Escape');qa.wait(lambda:qa.state()=='Play',10,what='Play')
    # Enter the sample room through its real 1.2 m doorway.
    walk('room_approach',-5,-58);walk('room_threshold',-1.9,-58,tol=.12);walk('room_inside',2,-58)
    I.shot('03-room-third-person')
    walk('room_exit',-7,-58)
    I.first_person();walk('room_first_person_entry',2,-58)
    qa.face(5,-59);I.shot('04-room-first-person')
    walk('room_first_person_exit',-7,-58)


if __name__=='__main__':S.run(body)
