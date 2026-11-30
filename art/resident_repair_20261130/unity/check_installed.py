"""Short normal-launcher check after byte-identical candidate promotion."""
import math,time
import interface_qa as I
S,qa=I.S,I.qa

def main():
    I.launch(save=I.fixture_save());qa.wait_menu();qa.activate('continue-game')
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
    qa.capture('installed-resident-walk')
    S.ok(qa.state()=='Play','normal installed player remains in Play')

if __name__=='__main__':S.run(main)
