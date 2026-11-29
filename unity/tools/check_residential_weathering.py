"""Native art review: close views of reused sand, plants, litter and papers."""
import time
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S, qa, ok

def body():
    I.launch(); R.start(); I.day()
    qa.cmd('resize', width=1920, height=1080)
    I.third_person(); I.follow('residential_court')
    for name,x,z in [('shared_table_front',-8,-60.6),('shared_table_west',-8,-69.6),('shared_table_rear',-3.4,-69.5),('shared_table_east',-3.4,-60.6),('return_to_centre',-9,-60.6)]:
        R.walk(name,x,z)
    for hour in (13.0, 20.5):
        I.at(hour)
        for camera in ('court_west','east_lane','west_lane','rear','notices','shared_table','poster_front'):
            qa.goto('residential_court'); qa.view('cam_rw_'+camera); time.sleep(1)
            I.shot('weathering-'+camera+'-'+I.hour_tag(hour))
    ok(True, 'fourteen day/night native weathering views captured')

if __name__=='__main__': S.run(body)
