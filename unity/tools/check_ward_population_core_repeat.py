"""Focused diagnostic repeat of the observed day100-person core hitch.
Fresh launch,21/100/21, same ordinary W-key route. Does not replace primary results.
"""
import time,sys,traceback,hashlib
from pathlib import Path
from check_ward_population import prepare,population,save,measure,MONITOR_STOP
from interface_qa import S,qa,ok
import interface_qa as I
try:
    prepare()
    save('repeat-contract.json',dict(reason='Day100 primary core walk had21 frames above50ms,8 above100ms,max168.214ms',
        kind='Focused fresh-launch diagnostic; original failure retained',sequence=[21,100,21],
        helperSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    for index,total in enumerate([0,100,0]):
        state=population('set',total=total);time.sleep(12)
        state=population('snapshot');tag='%02d-n%d'%(index,state['actual']);save(tag+'-population.json',state)
        assert state['actual']==(21 if total==0 else total)
        qa.goto('west_gate');qa.view('follow');I.third_person(boom=4.2);qa.pitch(12)
        qa.walk_to(43,0,tol=.3,timeout=55,run=False);time.sleep(4)
        def walk():
            for x,z in [(20,0),(13,0),(13,12),(13,0),(43,0)]:qa.walk_to(x,z,tol=.35,timeout=60,run=False)
        measure(tag+'-core-walk',walk)
        ok(True,tag+' focused core repeat completed')
except Exception as e:
    S.report['error']=traceback.format_exc();ok(False,'focused repeat completed',str(e))
finally:
    MONITOR_STOP.set()
    try:qa.release_all()
    except Exception:pass
sys.exit(S.finish())
