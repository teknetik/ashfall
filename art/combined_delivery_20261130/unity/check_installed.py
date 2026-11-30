"""Short normal-launcher check after byte-identical candidate promotion."""
import math,time
import interface_qa as I
import check_karaveen_vehicle as K
S,qa=I.S,I.qa

def main():
    I.launch(save=I.fixture_save(flags=['karaveen:mule:first:paid']));qa.wait_menu();qa.activate('continue-game')
    qa.wait(lambda:qa.state()=='Play',60,what='installed normal player Continue')
    I.at(13)
    observed={};end=time.monotonic()+180
    while time.monotonic()<end:
        qa.cmd('populationSnapshot');c=qa.read('population.json')
        if (c['actual'],c['target'],c['authored'],c['activeAuthored'])!=(50,50,29,29):raise AssertionError(c)
        if any(r['idleUsedForWalking'] for r in c['residents']):raise AssertionError('Idle assigned to walking')
        for r in c['residents']:
            if r['walking'] and r['animationPlaying'] and r['leftFoot'] and r['rightFoot']:
                observed.setdefault(r['identity'],[]).append(r)
        animated=[v for v in observed.values() if len(v)>2 and max(a['Travelled'] for a in v)-min(a['Travelled'] for a in v)>.3 and all(max(math.dist(a[f],b[f]) for a in v for b in v)>.035 for f in ('leftFoot','rightFoot'))]
        if len(animated)>=5:break
        time.sleep(1)
    S.ok(len(animated)>=5,'normal installed player has moving animated residents',dict(actors=len(animated),population=c['actual']))
    if len(animated)<5:raise AssertionError('Insufficient installed gait observations')
    K.I,K.S,K.qa,K.ok=I,S,qa,S.ok
    state=K.read_state()
    ids={v['id'] for v in state['vehicles']}
    both=ids=={'yard_mule','road_hauler_02'} and state['vehicle']['id']=='yard_mule'
    S.ok(both,'normal player retains independent Mule and Hauler',sorted(ids))
    if not both:raise AssertionError('Vehicle identities changed')
    pip=state['robotRescue']
    folded=bool(pip) and pip['folded'] and min(pip['leftKneeDegrees'],pip['rightKneeDegrees'])>115
    S.ok(folded,'normal player contains folded Pip with measured hinge angles',pip)
    if not folded:raise AssertionError('Pip prefab or measured knees missing')
    journal=S.snap()['journal']['missions']
    winding=any(m['id']=='karaveen_mule_winding' for m in journal)
    S.ok(winding,'earned freight exposes the winding work order in the combined journal',journal)
    if not winding:raise AssertionError('Winding journal missing')
    # The first freight-watch capture landed behind a wall. Keep that original
    # evidence and sample the same ordinary actor later along its live route.
    from actual_window_capture import capture_window
    for index in range(3):
        qa.view('cam_crowd_freight_watch')
        capture_window(qa,qa.RUN/('freight-watch-retake-'+str(index)+'.png'))
        if index<2:
            before=qa.snap()['frame']
            qa.wait(lambda:qa.snap()['frame']>=before+30,110,what='ordinary resident reaches a later route position')
    qa.view('follow')
    qa.capture('installed-resident-walk')
    S.ok(qa.state()=='Play','normal installed player remains in Play')

if __name__=='__main__':S.run(main)
