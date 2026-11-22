"""Native check and review frames for the walk-in Repairs armoury (armour crafting phase 1).

  ATHEN_EXE=<player> ATHEN_OUT=<folder> python unity/tools/check_armoury_native.py

A new game: the prompt and dialogue at the armour bench, none at the old terminal-court spot, the player's view from
the porch, and cam_armoury_* at 13:00 and 20:30. (The walk in by real input is the city loop's torr route.)
"""
import time
import showcase_qa as S
from showcase_qa import qa, ok, cap

CAMERAS = ['cam_armoury_' + n for n in ('bay', 'forge', 'bench', 'plates', 'torr', 'inside_out')]
STREET = ('cam_audit_repairs_front', 'cam_rollout_repairs_door')      # the PLATE board from the avenue


def prompt():
    s = S.snap()
    return str((s.get('interaction') or {}).get('prompt') or s['session'].get('prompt') or '')


def body():
    empty = S.OUT / 'empty-save'
    empty.mkdir(parents=True, exist_ok=True)
    for f in empty.glob('*'):
        f.unlink()
    S.launch(run='armoury', save=empty)
    S.start()
    S.time_set(13.0)

    qa.goto('mission_slab')
    time.sleep(1.0)
    ok('Torr' not in prompt(), 'nobody answers as Torr at the old spot', prompt())

    qa.goto('armoury')
    qa.view('follow')
    time.sleep(1.5)
    cap('porch-follow-1300')

    qa.goto('armoury_bench')
    qa.view('follow')
    time.sleep(1.5)
    ok('Talk to Torr' in prompt(), 'the bench front offers Torr', prompt())
    cap('bench-follow-1300')
    qa.tap('e', settle=1.5)
    ok(qa.state() == 'Dialogue' and 'npc_torr' in S.snap()['session']['spoken'], 'E opens Torr and counts the visit', qa.state())
    time.sleep(1.0)
    cap('dialogue-1300')
    qa.tap('Escape', settle=.8)

    for hour, tag in ((13.0, '1300'), (20.5, '2030')):
        S.time_set(hour)
        time.sleep(1.0)
        for c in CAMERAS:
            qa.view(c)
            time.sleep(.6)
            cap('%s-%s' % (c, tag), layout=False)
        for c in STREET:
            qa.view(c)
            time.sleep(.6)
            cap('%s-%s' % (c, tag), layout=False)
        qa.view('follow')
    qa.goto('armoury')
    time.sleep(1.5)
    cap('porch-follow-2030')
    errors = [e for e in S.errors() if 'Exception' in e['text']]
    ok(not errors, 'no runtime exceptions', errors[:3])
    S.stop()


S.run(body)
