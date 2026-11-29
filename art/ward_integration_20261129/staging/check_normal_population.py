"""Normal built-scene population acceptance. No population fixture/spawn command is enabled."""
import os,json,time,sys,traceback
import interface_qa as I
from interface_qa import S,qa,ok
expected=int(os.environ.get('WARD_EXPECT_POPULATION','50'))
def census():
    qa.cmd('populationSnapshot');return qa.read('population.json')
try:
    assert os.environ.get('ATHEN_POPULATION_TRIAL')!='1','This check must exercise the ordinary saved population'
    I.launch();qa.wait_menu();qa.release_all();qa.activate('continue-game');qa.wait(lambda:qa.state()=='Play',60,what='Play')
    I.at(13);state=census();(S.OUT/'population-start.json').write_text(json.dumps(state,indent=2))
    ok(state['actual']==expected and state['target']==expected,'ordinary built scene has expected population',dict(actual=state['actual'],expected=expected,authored=state['authored']))
    ok(state['activeAuthored']==expected-21,'all saved additional residents active',state['activeAuthored'])
    ok(len({p['root'] for p in state['people']})==expected,'people counted by unique actor root')
    for place,camera in [('west_gate','cam_avenue'),('west_gate','cam_routine_children'),('karaveen_spine','cam_frt_arrival')]:
        qa.goto(place);qa.view(camera);time.sleep(4);I.shot('normal-'+camera)
    time.sleep(65);state=census();(S.OUT/'population-end.json').write_text(json.dumps(state,indent=2))
    ok(state['actual']==expected,'normal population survives acceptance soak')
    moved=sum(r['Travelled']>5 for r in state['residents'])
    ok(moved>=state['authored']*.8,'at least80pct of saved residents make real journeys',dict(moved=moved,total=state['authored']))
    ok(all(c['CompletedJourneys']>=1 for c in state['children']),'both saved child routines travel',state['children'])
    ok(len(state['workers'])==2 and all(w['placements']==1 and w['stage']=='AwaitingCargo' for w in state['workers']),'ordinary loaders deliver once and return empty',state['workers'])
except Exception as e:
    S.report['error']=traceback.format_exc();ok(False,'normal population acceptance completed',str(e))
finally:
    try:qa.release_all()
    except Exception:pass
sys.exit(S.finish())
