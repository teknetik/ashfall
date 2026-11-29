"""Focused recurrence check for the first night run's north-street hitch region."""
import json,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok

def body():
 I.launch();R.start();I.at(20.5);qa.cmd('resize',width=1920,height=1080);I.third_person();qa.cmd('cameraPitch',pitch=12)
 I.follow('cistern_north');R.walk('start',83.5,-51,run=True)
 for i in range(2):
  R.walk('warm_east_'+str(i),108.5,-51,run=True);R.walk('warm_west_'+str(i),83.5,-51,run=True)
 qa.cmd('profileStart')
 for i in range(5):
  R.walk('sample_east_'+str(i),108.5,-51,run=True);R.walk('sample_west_'+str(i),83.5,-51,run=True)
 qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
 (S.OUT/'turns-frames.json').write_text(json.dumps(frames));(S.OUT/'turns-profile.json').write_text(json.dumps(summary,indent=2));S.report['turnsProfile']=summary
 ok(bool(frames),'five bidirectional north-street cycles recorded without video or camera captures',summary)
if __name__=='__main__':S.run(body)
