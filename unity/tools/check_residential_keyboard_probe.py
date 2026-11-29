"""Bounded comparison of the existing app keyboard path after resizing Inventory."""
import json,time,os
from desktop_input import focus_window,key
import interface_qa as I
import check_residential_greybox as R
from interface_qa import S,qa,ok

def body():
    I.launch(save=I.fixture_save(extra_items=(("water_flask",1),)));R.start();os.environ['ATHEN_NATIVE_PID']=str(qa.pid());qa.cmd('resize',width=1920,height=1080)
    I.open_app('inventory');I.click('inv-water_flask');time.sleep(.3)
    qa.cmd('resize',width=1280,height=720);time.sleep(1.1)
    trace=[]
    for i in range(10):
        trace.append(S.snap()['session']['focused'])
        # Match the September helper's per-key X focus operation and modifier timing.
        d,w=focus_window();w.set_input_focus(1,0);d.sync()
        key(d,'Shift_L',True);time.sleep(.045);key(d,'Tab',True);time.sleep(.1)
        key(d,'Tab',False);key(d,'Shift_L',False);time.sleep(.2)
    (S.OUT/'shift-tab-after-resize.json').write_text(json.dumps(trace,indent=1))
    for name in ['equipment','implants','stats']:
        qa.key('Control_L',True)
        try:qa.tap('Right',settle=.35)
        finally:qa.key('Control_L',False)
        time.sleep(.2);lay=I.layout();e=next(e for e in lay['elements'] if e['name']=='lattice-app-'+name)
        ok('anchor-active' in e['classes'],'documented Ctrl+Right opens '+name,dict(classes=e['classes'],focused=S.snap()['session']['focused']))
    I.click('character-stat-group-derived');I.shot('stats-720');qa.tap('Escape')
    ok(qa.state()=='Play','Escape returns to play after Stats')
if __name__=='__main__':S.run(body)
