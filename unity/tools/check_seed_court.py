"""Native real-input Seed court traversal, day/night views and warmed frame distributions."""
import json,math,os,subprocess,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok
PHASE=os.environ.get('SEED_PHASE','connections')
ROUTE=[('north_connection',88.5,-51),('north_street',108.5,-51),('east_lane',108.5,-83),('south_connection',83.5,-83),('west_return',88.5,-83),('west_lane',88.5,-63.4),('court_crossing',99.5,-63.4),('north_door_front',95,-63.4),('north_door_approach',95,-61.4),('north_door_return',95,-63.4),('court_return',99.5,-63.4),('working_lane',99.5,-71.6),('potting_front',93.5,-71.6),('potting_interior',93.5,-76),('potting_exit',93.5,-71.6),('working_lane_return',99.5,-71.6),('east_door_front',99.5,-75),('east_door_approach',100.6,-75),('east_door_return',99.5,-75),('south_return',99.5,-83),('rear_old_link',83.5,-83),('old_cistern_lane',83.5,-51),('north_return',88.5,-51)]
def traverse(tag='',run=True):
 for name,x,z in ROUTE:R.walk(tag+name,x,z,run=run,tol=.25)
def body():
 I.launch();R.start();I.day();qa.cmd('resize',width=1920,height=1080);I.third_person();qa.cmd('cameraPitch',pitch=12)
 if PHASE=='capture':
  for hour in (13.,20.5):
   I.at(hour)
   for camera in ['entry','court','homes','potting','rear','overview','beds','shared_boundary']:
    qa.goto('seed_court');qa.view('cam_sc_'+camera);time.sleep(1.5);I.shot('seed-court-'+camera+'-'+I.hour_tag(hour))
   I.follow('seed_potting');I.first_person();qa.face(93.8,-78.3);time.sleep(1);I.shot('potting-interior-'+I.hour_tag(hour))
   I.follow('seed_court');I.third_person();qa.face(93,-67);time.sleep(1);I.shot('seed-court-player-'+I.hour_tag(hour))
  ok(True,'native day/night architecture, close, prop and player views captured');return
 I.follow('cistern_north');R.walk('existing_north_entry',83.5,-51,run=True)
 if PHASE=='profile':
  I.at(float(os.environ.get('SEED_HOUR','13')));traverse('warm_');R.walk('sample_start',83.5,-51,run=True)
  qa.cmd('profileStart');traverse('sample_');qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
  (S.OUT/'moving-frames.json').write_text(json.dumps(frames));(S.OUT/'moving-profile.json').write_text(json.dumps(summary,indent=2));S.report['movingProfile']=summary
  ok(bool(frames),'warmed seed-court walking frame times recorded',summary);return
 if PHASE=='connections':
  traverse();I.follow('seed_court');qa.face(93,-67);I.shot('new-seed-court-third-person')
  before=qa.pos();qa.tap('space',secs=.08,settle=.15);air=qa.pos();ok(air[1]>before[1]+.15,'jump leaves seed court',dict(before=before,air=air));time.sleep(1.3);ok(abs(qa.pos()[1])<.12,'jump lands on seed court',qa.pos())
  qa.tap('Tab');qa.wait(lambda:qa.state()=='Inventory',10,what='Inventory');before=qa.pos();qa.hold(['w'],.45);ok(math.dist(before,qa.pos())<.04,'inventory blocks movement in seed court');qa.tap('Escape');qa.wait(lambda:qa.state()=='Play',10,what='Play')
  I.follow('seed_court');R.walk('first_person_working_lane',99.5,-71.6,run=True);R.walk('first_person_potting_front',93.5,-71.6,run=True);I.first_person();R.walk('first_person_potting_entry',93.5,-76);qa.face(93.8,-78.3);I.shot('potting-first-person');R.walk('first_person_potting_exit',93.5,-71.6)
  I.at(20.5);I.third_person();R.walk('night_working_lane',99.5,-71.6,run=True);R.walk('night_south_lane',99.5,-83,run=True);R.walk('night_old_connection',83.5,-83,run=True);I.shot('night-return-connection');return
 if PHASE=='walkthrough':
  recording=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'walkthrough.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
  try:traverse('record_',run=False)
  finally:recording.communicate(b'q',timeout=15)
  ok(recording.returncode==0,'native real-input walkthrough recorded separately from frame profiling');return
 raise ValueError(PHASE)
if __name__=='__main__':S.run(body)
