"""Repeat the unchanged city walk when an initial pair shows a long-frame concern."""
import json,os
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok

def body():
    I.launch();R.start();I.day();qa.cmd('resize',width=1920,height=1080)
    I.follow('west_gate');I.third_person();qa.cmd('cameraPitch',pitch=12)
    route=[(13,0),(12.8,-20),(-12.8,-20),(-12.8,20.5),(12.8,20.5),(13,0),(43,0)]
    for n,(x,z) in enumerate(route):R.walk('warm_'+str(n),x,z,run=True)
    qa.cmd('profileStart')
    for n,(x,z) in enumerate(route):R.walk('sample_'+str(n),x,z,run=True)
    qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
    (S.OUT/'matched-walk-frames.json').write_text(json.dumps(frames));(S.OUT/'matched-walk-profile.json').write_text(json.dumps(summary,indent=2))
    S.report['matchedWalk']=summary;ok(bool(frames),'repeated matched city walk recorded',summary)
    if os.environ.get('CISTERN_REPEAT_RESIDENTIAL')=='1':
        I.follow('residential_court');I.third_person();qa.cmd('cameraPitch',pitch=12);R.walk('old_start',-9,-51)
        old=[(-27,-51),(-27,-83),(10.5,-83),(10.5,-51),(-9,-51),(-9,-62),(-9,-51)]
        for n,(x,z) in enumerate(old):R.walk('old_warm_'+str(n),x,z,run=True)
        qa.cmd('profileStart')
        for n,(x,z) in enumerate(old[:-1]):R.walk('old_sample_'+str(n),x,z,run=True)
        qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        (S.OUT/'old-walk-frames.json').write_text(json.dumps(frames));(S.OUT/'old-walk-profile.json').write_text(json.dumps(summary,indent=2));S.report['oldWalk']=summary;ok(bool(frames),'repeated original-residential walk recorded',summary)
if __name__=='__main__':S.run(body)
