"""Private empty-Mule fixture; real cab entry, W/A/S/D/Space out and reverse.
This checks the newly graded eastern exit, not the whole Outer Berms.
"""
import json,math,time
import check_karaveen_vehicle as K
I=S=qa=None
TRACE=[]
def sample(label,state):
 v=state['vehicle'];p=v['position'];c=v['clearance'];TRACE.append(dict(label=label,vehicle=v))
 checks=[(v['occupied'],'driver remains aboard'),(v['groundedWheelCount']>=3,'at least three tyres supported'),
         (91<p[0]<105 and -2<p[2]<2,'stays in exit survey corridor'),(-.5<p[1]<2,'remains on shallow grade'),
         (not c['bodyOverlapPaths'],'no body overlap'),(c['minUnderbodyClearance'] is not None and c['minUnderbodyClearance']>=.12,'underbody clears ground')]
 for condition,name in checks:
  if not condition:raise AssertionError(name+': '+str(v))
 for w in v['wheels']:
  if w['grounded'] and w['contactNormal'][1]<.7:raise AssertionError('unsafe contact slope '+str(w))

def body():
 save=I.fixture_save();p=save/'ward-save.json';d=json.loads(p.read_text());d['yardMule']=dict(version=1,position=dict(x=95,y=.1,z=0),yaw=90,condition=100,motorUpgraded=False);p.write_text(json.dumps(d))
 I.launch(save=save);I.start();I.day();qa.goto('karaveen_spine');qa.view('follow');K.read_state();K.walk_to([86,0,5]);K.walk_to([95,0,5]);K.enter_vehicle()
 for _ in range(2):
  K.drive_to([102,0,0]);K.drive_to([95,0,0],reverse=True)
 K.exit_vehicle()
 I.ok(len(TRACE)>30,'exit crossed outward and in reverse twice with real controls',dict(samples=len(TRACE),minGroundedWheels=min(r['vehicle']['groundedWheelCount'] for r in TRACE),minimumClearance=min(r['vehicle']['clearance']['minUnderbodyClearance'] for r in TRACE)))
 I.ok(not K.vehicle()['occupied'],'cab exit restores walking')

def main():
 global I,S,qa
 import interface_qa as interface
 I=interface;S=I.S;qa=I.qa;K.I=I;K.S=S;K.qa=qa;K.ok=I.ok;K.safety_sample=sample
 def checked():
  try:body()
  finally:
   qa.release_all();(S.OUT/'exit-driving-trace.json').write_text(json.dumps(TRACE,indent=2))
 S.run(checked)
if __name__=='__main__':main()
