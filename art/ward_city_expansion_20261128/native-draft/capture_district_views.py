"""Fixed native art views only. No district traversal claim from staging."""
import os,sys,time
from pathlib import Path
import route_contract as C
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'unity/tools/interface_qa.py').is_file())
sys.path.insert(0,str(ROOT/'unity/tools'))
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok

def body():
    zone=os.environ.get('DISTRICTS_ZONE','all')
    zones=list(C.CAMERAS) if zone=='all' else [zone]
    if any(z not in C.CAMERAS for z in zones):raise ValueError(zone)
    S.report['scope']='Fixed native day/night art captures only; staging uses inherited East Gate landmark, no traversal claim'
    I.launch();R.start();qa.cmd('resize',width=1920,height=1080);I.third_person()
    for hour in (13.,20.5):
        I.at(hour);qa.goto(C.START_LANDMARK)
        for zone in zones:
            for camera in C.CAMERAS[zone]:
                qa.view(camera);time.sleep(2)
                if not ok(I.shot(camera+'-'+I.hour_tag(hour)),camera+' fixed art capture saved'):raise AssertionError(camera)
    I.follow()

if __name__=='__main__':S.run(body)
