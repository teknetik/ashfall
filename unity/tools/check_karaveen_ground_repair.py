"""Native visuals and walking checks for the scoped Karaveen ground repair."""
import os,time,math
from PIL import Image,ImageStat
import interface_qa as I
from interface_qa import S,qa,ok
REPAIRED=os.environ.get('KGR_REPAIRED')=='1'

def walk(x,z,label):
 qa.walk_to(x,z,tol=.25,timeout=40,run=False);qa.release_all();time.sleep(.3);p=qa.pos()
 if not ok(math.hypot(p[0]-x,p[2]-z)<.4 and S.snap()['player']['grounded'],label,dict(position=p,target=[x,z])):raise AssertionError(label)

def body():
 I.launch();I.start();I.day();qa.cmd('resize',width=1280,height=720);I.third_person();qa.focus();time.sleep(2)
 cams=['cam_kav_overview','cam_kav_arrival','cam_kav_shoulder']
 if REPAIRED:cams+=['cam_kgr_east_exit','cam_kgr_join_south','cam_kgr_wall_south','cam_kgr_wall_north']
 if os.environ.get('KGR_CAPTURE_ONLY')=='1':cams=['cam_kav_overview','cam_kgr_east_exit','cam_kgr_join_south','cam_kgr_wall_south','cam_kgr_wall_north']
 for hour in ([float(os.environ.get('KGR_HOUR','13'))] if os.environ.get('KGR_CAPTURE_ONLY')=='1' else ([13,20.5] if REPAIRED else [13])):
  I.at(hour)
  for cam in cams:
   qa.goto('karaveen_spine');qa.view(cam);qa.focus();time.sleep(1.5);name=cam+'-'+I.hour_tag(hour);I.shot(name);path=I.wait_png(name);stats=ImageStat.Stat(Image.open(path));valid=max(stats.stddev)>2
   if not ok(valid,cam+' non-black native screenshot '+str(hour),dict(mean=stats.mean,stddev=stats.stddev)):raise AssertionError('Black native capture '+name)
 I.day()
 if os.environ.get('KGR_CAPTURE_ONLY')=='1' and os.environ.get('KGR_WALK_AFTER_CAPTURE')!='1':return
 if not REPAIRED:
  I.follow('karaveen_spine');I.first_person();qa.face(98,0);I.shot('east-ground')
  I.follow('karaveen_south');I.first_person();qa.face(59,-28);I.shot('south-wall-end')
  I.follow('karaveen_north');I.first_person();qa.face(59,32);I.shot('north-wall-end');return
 I.follow('karaveen_spine');I.third_person();walk(86,4,'east approach north');walk(95,4,'east approach around parked cart');walk(95,0,'east approach');qa.face(106,0)
 for i in range(2):
  for x in [97,99,102,104,106,104,102,99,97,95]:walk(x,0,'east edge roundtrip %d X%d'%(i,x))
 I.follow('karaveen_south');I.third_person()
 for x,z in [(80,-29),(80,-32),(84,-32),(88,-32),(94,-32),(94,-29),(94,-26)]:walk(x,z,'south yard join '+str((x,z)))
 I.shot('south-join-walk')

if __name__=='__main__':S.run(body)
