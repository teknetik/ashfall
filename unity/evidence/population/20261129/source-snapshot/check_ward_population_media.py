"""Untimed100-person day/night review, separate from frame profiles."""
import os,time,sys,traceback
from check_ward_population import prepare,population,save,VIEWS,MONITOR_STOP
from interface_qa import S,qa,ok
import interface_qa as I
try:
    prepare()
    state=population('set',total=100)
    time.sleep(20)
    for hour,label in [(13,'day'),(20.5,'night')]:
        I.at(hour)
        for landmark,camera in VIEWS+[('west_gate','cam_mule_workers'),('west_gate','cam_routine_yard')]:
            qa.goto(landmark);qa.view(camera);time.sleep(3);I.shot(label+'-'+camera)
        save(label+'-population.json',population('snapshot'))
    state=population('snapshot');save('population-final.json',state)
    ok(state['actual']==100,'100 unique people retained through day/night captures')
except Exception as e:
    S.report['error']=traceback.format_exc();ok(False,'day/night population media completed',str(e))
finally:
    MONITOR_STOP.set()
    try:qa.release_all()
    except Exception:pass
sys.exit(S.finish())
