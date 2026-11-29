"""Real-input traversal, day/night review and frame samples for the cistern lane."""
import json,math,os,subprocess,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok
PHASE=os.environ.get('CISTERN_PHASE','connections')
ROUTE=[('north_connection',62.3,-51),('north_street',83.5,-51),('east_lane',83.5,-65),('shared_crossing',72,-65),('west_crossing',62.3,-65),('west_lane',62.3,-83),('rear_link',58.5,-83),('rear_crossing',75.3,-83),('wash_approach',75.3,-73.5),('wash_shelter',78.5,-73.5),('wash_exit',75.3,-73.5),('inner_lane',75.3,-69.8),('south_door_front',69.9,-69.8),('south_door_approach',69.9,-70.6),('south_door_return',69.9,-69.8),('inner_return',75.3,-69.8),('square_return',75.3,-65),('north_door_front',77.9,-65),('north_door_approach',77.9,-61.4),('north_door_return',77.9,-65),('east_crossing',83.5,-65),('rear_east',83.5,-83),('rear_old',58.5,-83),('old_repair_lane',58.5,-51),('north_return',62.3,-51)]

def traverse(tag='',run=True):
    for name,x,z in ROUTE:R.walk(tag+name,x,z,run=run,tol=.25)

def body():
    I.launch();R.start();I.day();qa.cmd('resize',width=1920,height=1080);I.third_person();qa.cmd('cameraPitch',pitch=12)
    if PHASE=='capture':
        for hour in (13.,20.5):
            I.at(hour)
            for camera in (['entry','square','homes','wash','rear','overview','cistern','shared_boundary'] if os.environ.get('CISTERN_CLOSE_CAMERAS')=='1' else ['entry','square','homes','wash','rear','overview']):
                qa.goto('cistern_square');qa.view('cam_cl_'+camera);time.sleep(1.3);I.shot('cistern-lane-'+camera+'-'+I.hour_tag(hour))
            I.follow('cistern_wash');I.first_person();qa.face(80.3,-75.6);time.sleep(1);I.shot('wash-shelter-interior-'+I.hour_tag(hour))
            I.follow('cistern_square');I.third_person();qa.face(68,-67.8);time.sleep(1);I.shot('cistern-lane-player-'+I.hour_tag(hour))
        ok(True,'native day/night architectural, prop and player views captured')
        return
    I.follow('repaircourt_north');R.walk('existing_north_entry',58.5,-51,run=True)
    if PHASE=='profile':
        I.at(float(os.environ.get('CISTERN_HOUR','13')))
        traverse('warm_');R.walk('sample_start',58.5,-51,run=True)
        qa.cmd('profileStart');traverse('sample_');qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        (S.OUT/'moving-frames.json').write_text(json.dumps(frames));(S.OUT/'moving-profile.json').write_text(json.dumps(summary,indent=2));S.report['movingProfile']=summary
        ok(bool(frames),'warmed cistern-lane walking frame times recorded',summary);return
    if PHASE=='connections':
        traverse()
        I.follow('cistern_square');qa.face(78,-67);I.shot('new-square-third-person')
        before=qa.pos();qa.tap('space',secs=.08,settle=.15);air=qa.pos();ok(air[1]>before[1]+.15,'jump leaves new square',dict(before=before,air=air));time.sleep(1.3);ok(abs(qa.pos()[1])<.12,'jump lands on new square',qa.pos())
        qa.tap('Tab');qa.wait(lambda:qa.state()=='Inventory',10,what='Inventory');before=qa.pos();qa.hold(['w'],.45);ok(math.dist(before,qa.pos())<.04,'inventory blocks movement in new square');qa.tap('Escape');qa.wait(lambda:qa.state()=='Play',10,what='Play')
        I.follow('cistern_south');R.walk('wash_first_person_lane',75.3,-83,run=True);R.walk('wash_first_person_approach',75.3,-73.5,run=True);I.first_person();R.walk('wash_first_person_entry',78.5,-73.5);qa.face(80.3,-75.6);I.shot('wash-first-person');R.walk('wash_first_person_exit',75.3,-73.5)
        I.at(20.5);I.third_person();R.walk('night_lane',75.3,-83,run=True);R.walk('night_rear_connection',58.5,-83,run=True);I.shot('night-return-connection')
        return
    if PHASE=='walkthrough':
        recording=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'walkthrough.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
        try:traverse('record_',run=False)
        finally:recording.communicate(b'q',timeout=15)
        ok(recording.returncode==0,'native real-input walkthrough recorded separately from frame profiling');return
    raise ValueError(PHASE)
if __name__=='__main__':S.run(body)
