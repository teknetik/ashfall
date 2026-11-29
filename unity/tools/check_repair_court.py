"""Real-input traversal, day/night review and frame samples for the adjoining east court."""
import json,math,os,subprocess,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok
PHASE=os.environ.get('REPAIRCOURT_PHASE','connections')
ROUTE=[('front_connection',19,-51),('front_street',42.5,-51),('main_lane',42.5,-66),('bay_threshold',46.15,-66),('bay_inside',50,-66),('bay_exit',42.5,-66),('rear_main',42.5,-83),('rear_connection',19,-83),('old_block_rear',10.5,-83),('return_east',19,-83),('link_lane',19,-65),('square_west',25,-65),('square_north',25,-63),('square_east',42.5,-63),('north_door_front',36.9,-63),('north_door_approach',36.9,-61.4),('north_door_return',36.9,-63),('main_return',42.5,-63),('main_south',42.5,-69.8),('south_door_front',35.9,-69.8),('south_door_approach',35.9,-71.4),('south_door_return',35.9,-69.8),('south_main_return',42.5,-69.8),('front_main_return',42.5,-51),('east_front',58.5,-51),('east_back',58.5,-83),('rear_lane',42.5,-83),('rear_link',19,-83),('north_link',19,-51),('old_city',10.5,-51),('original_city_return',10.5,-35)]

def traverse(tag='',run=True):
    for name,x,z in ROUTE:R.walk(tag+name,x,z,run=run,tol=.25)

def body():
    I.launch();R.start();I.day();qa.cmd('resize',width=1920,height=1080);I.third_person();qa.cmd('cameraPitch',pitch=12)
    if PHASE=='capture':
        for hour in (13.,20.5):
            I.at(hour)
            for camera in (['entry','square','homes','workshop','rear','overview','work_island','bay_inside','shared_boundary'] if os.environ.get('REPAIRCOURT_CLOSE_CAMERAS')=='1' else ['entry','square','homes','workshop','rear','overview']):
                qa.goto('repaircourt_square');qa.view('cam_rc_'+camera);time.sleep(1.3);I.shot('repair-court-'+camera+'-'+I.hour_tag(hour))
            I.follow('repaircourt_bay');I.first_person();qa.face(54,-72);time.sleep(1);I.shot('repair-bay-interior-'+I.hour_tag(hour))
            I.follow('repaircourt_square');I.third_person();qa.face(36,-65);time.sleep(1);I.shot('repair-court-player-'+I.hour_tag(hour))
        ok(True,'native day/night architectural, prop and player views captured')
        return
    I.follow('residential_east');R.walk('existing_south_entry',10.5,-51,run=True)
    if PHASE=='profile':
        traverse('warm_');R.walk('sample_start',10.5,-51,run=True)
        qa.cmd('profileStart');traverse('sample_');qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        (S.OUT/'moving-frames.json').write_text(json.dumps(frames));(S.OUT/'moving-profile.json').write_text(json.dumps(summary,indent=2));S.report['movingProfile']=summary
        ok(bool(frames),'warmed new-area walking frame times recorded',summary);return
    if PHASE=='connections':
        traverse()
        I.follow('repaircourt_square');qa.face(42,-65);I.shot('new-square-third-person')
        before=qa.pos();qa.tap('space',secs=.08,settle=.15);air=qa.pos();ok(air[1]>before[1]+.15,'jump leaves new square',dict(before=before,air=air));time.sleep(1.3);ok(abs(qa.pos()[1])<.12,'jump lands on new square',qa.pos())
        qa.tap('Tab');qa.wait(lambda:qa.state()=='Inventory',10,what='Inventory');before=qa.pos();qa.hold(['w'],.45);ok(math.dist(before,qa.pos())<.04,'inventory blocks movement in new square');qa.tap('Escape');qa.wait(lambda:qa.state()=='Play',10,what='Play')
        I.follow('repaircourt_north');R.walk('bay_first_person_main',42.5,-51,run=True);R.walk('bay_first_person_approach',42.5,-66,run=True);I.first_person();R.walk('bay_first_person_entry',50,-66);qa.face(54,-72);I.shot('bay-first-person');R.walk('bay_first_person_exit',42.5,-66)
        I.at(20.5);I.third_person();R.walk('night_lane',42.5,-83,run=True);R.walk('night_rear_connection',10.5,-83,run=True);I.shot('night-return-connection')
        return
    if PHASE=='walkthrough':
        recording=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'walkthrough.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
        try:traverse('record_',run=False)
        finally:recording.communicate(b'q',timeout=15)
        ok(recording.returncode==0,'native real-input walkthrough recorded separately from frame profiling');return
    raise ValueError(PHASE)
if __name__=='__main__':S.run(body)
