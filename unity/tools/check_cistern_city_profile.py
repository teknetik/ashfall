"""Warmed matched views and optional unchanged city walk; no art or acceptance thresholds are hidden."""
import json,os,subprocess,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok

def hardware():
    return subprocess.check_output(['nvidia-smi','--query-gpu=name,driver_version,memory.used,pstate,clocks.gr,utilization.gpu,power.draw','--format=csv,noheader,nounits'],text=True).strip()
def body():
    I.launch();R.start();qa.cmd('resize',width=1920,height=1080);rows=[]
    for hour in (13.,20.5):
        I.at(hour)
        for landmark,camera in [('oa_hill','cam_hill'),('basic_general','cam_avenue'),('west_gate','cam_gate')]:
            qa.goto(landmark);qa.view(camera);time.sleep(9);before=hardware();qa.cmd('profileStart');time.sleep(15);qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
            tag=camera+'-'+I.hour_tag(hour);(S.OUT/(tag+'-frames.json')).write_text(json.dumps(frames));rows.append(dict(camera=camera,hour=hour,summary=summary,hardwareBefore=before,hardwareAfter=hardware()));ok(bool(frames),'warmed city sample '+tag,summary);S.cap(tag,layout=False)
    (S.OUT/'matched-profiles.json').write_text(json.dumps(rows,indent=2))
    if os.environ.get('CISTERN_EXTENDED_VIEWS')=='1':
        for hour in (13.,20.5):
            I.at(hour)
            for landmark,camera in [('oa_hill','cam_grid'),('basic_general','cam_whompah'),('west_gate','cam_hero')]:
                qa.goto(landmark);qa.view(camera);time.sleep(3);S.cap(camera+'-'+I.hour_tag(hour),layout=False)
    if os.environ.get('CISTERN_CITY_WALK')=='1':
        I.day();I.follow('west_gate');I.third_person();qa.cmd('cameraPitch',pitch=12)
        route=[(13,0),(12.8,-20),(-12.8,-20),(-12.8,20.5),(12.8,20.5),(13,0),(43,0)]
        for n,(x,z) in enumerate(route):R.walk('warm_'+str(n),x,z,run=True)
        qa.cmd('profileStart')
        for n,(x,z) in enumerate(route):R.walk('sample_'+str(n),x,z,run=True)
        qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames);(S.OUT/'matched-walk-frames.json').write_text(json.dumps(frames));(S.OUT/'matched-walk-profile.json').write_text(json.dumps(summary,indent=2));S.report['matchedWalk']=summary;ok(bool(frames),'matched existing-city walking frames recorded',summary)
    if os.environ.get('CISTERN_OLD_WALK')=='1':
        I.day();I.follow('residential_court');I.third_person();qa.cmd('cameraPitch',pitch=12);R.walk('old_profile_start',-9,-51)
        route=[(-27,-51),(-27,-83),(10.5,-83),(10.5,-51),(-9,-51),(-9,-62),(-9,-51)]
        for n,(x,z) in enumerate(route):R.walk('old_warm_'+str(n),x,z,run=True)
        qa.cmd('profileStart')
        for n,(x,z) in enumerate(route[:-1]):R.walk('old_sample_'+str(n),x,z,run=True)
        qa.cmd('profileStop');frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        (S.OUT/'old-walk-frames.json').write_text(json.dumps(frames));(S.OUT/'old-walk-profile.json').write_text(json.dumps(summary,indent=2));S.report['oldWalk']=summary;ok(bool(frames),'matched original-residential walking frames recorded',summary)
if __name__=='__main__':S.run(body)
