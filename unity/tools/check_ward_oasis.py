"""Native day/night review and real-input movement across the removed shared wall."""
import os,time,json,subprocess
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok
PHASE=os.environ.get('OASIS_PHASE','capture')
def body():
 I.launch();R.start();I.day();qa.cmd('resize',width=1920,height=1080);I.third_person()
 if PHASE in ('capture','detail'):
  for hour in (13.,20.5):
   I.at(hour)
   for landmark,camera in ([('residential_court','cam_oasis_kitchen'),('residential_east','cam_oasis_greens'),('repaircourt_square','cam_oasis_growers'),('repaircourt_north','cam_oasis_open_seam'),('residential_east','cam_oasis_repair')] if PHASE=='detail' else [('residential_court','cam_residential_court'),('residential_east','cam_residential_east'),('repaircourt_square','cam_rc_square'),('repaircourt_square','cam_rc_homes'),('repaircourt_north','cam_rc_entry'),('repaircourt_south','cam_rc_rear')]):
    qa.goto(landmark)
    # The actual camera inventory is validated separately before this capture run.
    qa.view(camera);time.sleep(1.5);I.shot(camera+'-'+I.hour_tag(hour))
  return
 if PHASE=='connections':
  I.follow('residential_east');R.walk('north_approach',10.5,-51,run=True)
  for name,x,z in [('shared_north_west',13,-56),('shared_north_east',19,-56),('shared_mid_east',19,-66),('shared_mid_west',13,-66),('shared_south_west',13,-77),('shared_south_east',19,-77),('old_south_link',19,-83),('old_phase1_south',10.5,-83),('phase1_east_lane',10.5,-51),('phase1_court_entry',-9,-51),('food_court',-9,-66),('court_exit',-9,-51)]:R.walk(name,x,z,run=True)
  I.at(20.5);R.walk('night_court',-9,-66);I.shot('oasis-night-player');return
 if PHASE=='walkthrough':
  I.follow('residential_court');I.third_person();qa.cmd('cameraPitch',pitch=10)
  video=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','x11grab','-framerate','20','-window_id',str(qa.window().id),'-i',os.environ['DISPLAY'],'-c:v','libx264','-preset','ultrafast','-crf','23','-pix_fmt','yuv420p',str(S.OUT/'oasis-walkthrough.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=(S.OUT/'video.log').open('w'))
  try:
   for name,x,z in [('court_food_approach',-9,-66),('kitchen_side',-7.5,-69.5),('court_return',-9,-66),('court_front',-9,-51),('east_food_lane',10.5,-51),('herbs_front',10.5,-58.5),('shared_crossing_west',13,-56),('shared_crossing_east',19,-56),('shared_shade_lane',19,-65),('produce_approach',25,-65),('produce_front',25,-67)]:R.walk(name,x,z,run=False)
   I.first_person();qa.face(25,-69.7);time.sleep(2);I.shot('produce-first-person')
  finally:video.communicate(b'q',timeout=15)
  ok(video.returncode==0,'real-input oasis walkthrough recorded separately from performance samples');return
 if PHASE=='profile':
  I.follow('residential_east');I.at(float(os.environ.get('OASIS_HOUR','13')))
  route=[(10.5,-51),(19,-51),(19,-83),(10.5,-83),(10.5,-51),(-9,-51),(-9,-68),(-9,-51),(10.5,-51)]
  for i,(x,z) in enumerate(route):R.walk('warm_'+str(i),x,z,run=True)
  qa.cmd('profileStart')
  for i,(x,z) in enumerate(route):R.walk('sample_'+str(i),x,z,run=True)
  qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
  (S.OUT/'moving-frames.json').write_text(json.dumps(frames));(S.OUT/'moving-profile.json').write_text(json.dumps(summary,indent=2));ok(bool(frames),'matched oasis walking profile',summary);return
 raise ValueError(PHASE)
if __name__=='__main__':S.run(body)
