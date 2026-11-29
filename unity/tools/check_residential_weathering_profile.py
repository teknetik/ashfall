"""Longer daylight samples for the two inconsistent shared-host city views."""
import json,subprocess,time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok

def hardware():
    try:
        return subprocess.check_output(['nvidia-smi','--query-gpu=pstate,clocks.gr,clocks.mem,temperature.gpu,utilization.gpu,power.draw','--format=csv,noheader,nounits'],text=True).strip()
    except Exception as e:return str(e)

def body():
    I.launch(); R.start(); I.day(); qa.cmd('resize',width=1920,height=1080)
    rows=[]
    for landmark,camera in [('oa_hill','cam_hill'),('basic_general','cam_avenue')]:
        qa.goto(landmark);qa.view(camera);time.sleep(8)
        before=hardware();qa.cmd('profileStart');time.sleep(15);qa.cmd('profileStop')
        frames=qa.read('profile.json');summary=qa.summarize_profile(frames)
        rows.append(dict(camera=camera,hour=13.0,summary=summary,hardwareBefore=before,hardwareAfter=hardware()))
        (S.OUT/(camera+'-frames.json')).write_text(json.dumps(frames))
        ok(bool(frames),'longer warmed daylight sample: '+camera,summary)
    (S.OUT/'matched-profiles.json').write_text(json.dumps(rows,indent=2))

if __name__=='__main__': S.run(body)
