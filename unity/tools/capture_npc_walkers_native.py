"""Walker review for art/npc_rebuild_20261122: each ambient walker is followed for a few steps and photographed from the
player's follow camera, with clip and movement recorded.

  ATHEN_EXE=<player> ATHEN_OUT=<folder> python unity/tools/capture_npc_walkers_native.py
"""
import time
import showcase_qa as S
from showcase_qa import qa, ok, note


def body():
    S.launch(run='run', save=S.kit_save(S.OUT / 'save'))
    S.start(); S.time_set(13.0); time.sleep(1)
    for name in ('WardWalker Daro', 'WardWalker Sel', 'WardWalker Anso'):
        a = S.actors().get(name)
        if not ok(a, name + ' is in the build'):
            continue
        p0 = a['position']; time.sleep(2.0); a = S.actors()[name]; p1 = a['position']
        ok(S.dist(p0, p1) > .6 and 'walk' in (a.get('CurrentClip') or ''), name + ' walks', {'moved': S.dist(p0, p1), 'clip': a.get('CurrentClip')})
        best = None
        for landmark in ('west_gate', 'oa_hill', 'mission_slab', 'basic_general'):
            try:
                qa.goto(landmark); time.sleep(.4); d = S.dist(qa.pos(), S.actors()[name]['position'])
                if best is None or d < best[0]: best = (d, landmark)
            except Exception as e:  # noqa: BLE001
                note('landmark', str(e))
        qa.goto(best[1]); qa.view('follow'); time.sleep(.5)
        t = S.actors()[name]['position']
        try:
            qa.walk_to(t[0], t[2], tol=2.6, timeout=20, run=True)
        except Exception as e:  # noqa: BLE001
            note('walk_to', str(e))
        for i in range(4):
            t = S.actors()[name]['position']; qa.face(t[0], t[2]); qa.pitch(6); time.sleep(.2)
            S.cap('%s-%d' % (name.split()[-1].lower(), i), layout=False); time.sleep(.5)


S.run(body)
