"""Native route contract draft; publish under unity/tools after owner handoff.

Uses the existing real keyboard path helper. Captures and profile runs stay
separate. This is not evidence until run on a recorded candidate package.
"""
import json,math,os,subprocess,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok
PHASE=os.environ.get('KARAVEEN_PHASE','connections')
ROUTE=[('gate_a_inner',43,0),('gate_a_outer',54,0),('arrival_lane',64,0),('spine',80,0),('north_spine',80,12),('gate_b_return',54,12),('gate_b_inner',43,12),('gate_b_outer',54,12),('north_trade_lane',80,12),('north_reservation',80,31),('trade_front',80,20),('trade_approach',70,20),('trade_inside',68.5,24),('trade_exit',68.5,20),('spine_return',80,20),('rest_front',80,16),('rest_entry',90.5,16),('rest_inside',90.5,19.7),('rest_exit',90.5,16),('spine_middle',80,16),('tally_front',80,5.9),('tally_approach',75.3,5.9),('tally_exit',80,5.9),('packing_turn',80,-12.6),('packing_front',68.5,-12.6),('packing_interior',68.5,-18.5),('packing_exit',68.5,-12.6),('south_spine',80,-12.6),('south_reservation',80,-27),('repair_turn',80,-16),('repair_front',85,-16),('repair_interior',90,-16),('repair_exit',85,-16),('spine_home',80,-16),('arrival_return',80,0),('gate_a_home',43,0)]
def traverse(prefix='',run=True):
    for name,x,z in ROUTE:R.walk(prefix+name,x,z,run=run,tol=.25)
def body():
    I.launch();R.start();I.day();qa.cmd('resize',width=1920,height=1080);I.third_person();qa.cmd('cameraPitch',pitch=12)
    I.follow('west_gate')
    if PHASE=='capture':
        for hour in (13.,20.5):
            I.at(hour)
            for camera in ['gate','arrival','packing','trade','repair','rest','overview','shoulder']:
                qa.goto('karaveen_spine');qa.view('cam_kav_'+camera);time.sleep(1.5);I.shot('karaveen-'+camera+'-'+I.hour_tag(hour))
            I.follow('karaveen_packing');I.first_person();qa.face(68.6,-20.8);time.sleep(1);I.shot('packing-close-'+I.hour_tag(hour))
            I.follow('karaveen_repair');I.first_person();qa.face(93.3,-16.7);time.sleep(1);I.shot('repair-close-'+I.hour_tag(hour))
        ok(True,'native day/night architecture, material, prop and player views captured');return
    if PHASE=='profile':
        I.at(float(os.environ.get('KARAVEEN_HOUR','13')));traverse('warm_')
        qa.cmd('profileStart');traverse('sample_');qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        (S.OUT/'moving-frames.json').write_text(json.dumps(frames));(S.OUT/'moving-profile.json').write_text(json.dumps(summary,indent=2));S.report['movingProfile']=summary
        ok(bool(frames),'warmed Karaveen route frame distribution recorded',summary);return
    if PHASE=='connections':
        traverse();I.follow('karaveen_spine');I.shot('arrival-third-person')
        before=qa.pos();qa.tap('space',secs=.08,settle=.15);air=qa.pos();ok(air[1]>before[1]+.15,'jump leaves yard',dict(before=before,air=air));time.sleep(1.3);ok(abs(qa.pos()[1])<.12,'jump lands on yard',qa.pos())
        qa.tap('Tab');qa.wait(lambda:qa.state()=='Inventory',10,what='Inventory');before=qa.pos();qa.hold(['w'],.45);ok(math.dist(before,qa.pos())<.04,'inventory blocks yard movement');qa.tap('Escape');qa.wait(lambda:qa.state()=='Play',10,what='Play')
        I.at(20.5);I.follow('west_gate');traverse('night_');I.shot('night-gate-return');return
    if PHASE=='walkthrough':
        video=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'karaveen-walkthrough.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
        try:traverse('record_',run=False)
        finally:video.communicate(b'q',timeout=15)
        ok(video.returncode==0,'native real-input walkthrough recorded separately from frame profiling');return
    raise ValueError(PHASE)
if __name__=='__main__':S.run(body)
