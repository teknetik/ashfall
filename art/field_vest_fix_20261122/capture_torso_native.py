"""Native torso-piece frames: the conversation camera and the follow camera, once with field_vest and once with
warden_plate_carrier, nothing else of the armour worn. Every run records what the player really wears.

ATHEN_TORSO_MOTION=1 adds idle, walk, run and both weapon holds from the riding review rigs.

Run through steady-hands native_check.sh with ATHEN_EXE and ATHEN_OUT set (display :5 must be up).
"""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'unity/tools'))
import showcase_qa as S
from showcase_qa import qa, ok, note, cap

TALK = [('mira', 'basic_general', (8.0, 15.8), 13), ('vex', 'west_gate', (41.7, -1.5), 13),
        ('linn', 'oa_hill', (2.5, 4.7), 13), ('brann', 'salvage_counter', (-15.8, 15.45), 20.5),
        ('tamsin', 'field_supply_counter', (20.45, -11.7), 13)]


def save_with(item):
    folder = S.kit_save(S.OUT / ('save-' + item), flags=['home_asked', 'home_leased'])
    p = folder / 'ward-save.json'; d = json.loads(p.read_text())
    eq = [e for e in d['character']['equipped'] if not e['slot'].startswith('armour_')]
    d['character']['equipped'] = eq + [{'slot': 'armour_chest', 'itemId': item}]
    p.write_text(json.dumps(d, indent=1))
    return folder


def shoot(item):
    S.launch(run=item, save=save_with(item)); S.start(); S.time_set(13); time.sleep(1)
    worn = S.snap()['combat'].get('wornArmour')
    ok(worn == [item], f'{item}: the only armour model drawn', worn)
    for name, landmark, xz, hour in TALK:
        S.time_set(hour); qa.goto(landmark); qa.view('follow'); time.sleep(1.0)
        qa.face(*xz); time.sleep(1.0)
        cap(f'follow-{name}', layout=False)
        qa.tap('e', settle=.1)
        if ok(S.wait_for(lambda: qa.state() == 'Dialogue', 3), f'{item}: dialogue with {name}'):
            S.wait_for(lambda: S.show()['conversation']['weight'] >= .999, 3); time.sleep(1.0)
            cap(f'conversation-{name}', layout=False)
            qa.tap('Escape', settle=.8)
    if os.environ.get('ATHEN_TORSO_MOTION') == '1':
        motion()
    errs = [e['text'][:200] for e in S.errors() if 'Exception' in e['text']]
    ok(not errs, f'{item}: no runtime exceptions', errs)


def rig(name=None):
    qa.cmd('setActive', prefix='Arms review rig [', active=False)
    if name:
        qa.cmd('setActive', prefix=f'Arms review rig [{name}]', active=True); time.sleep(.3)
    else:
        qa.view('follow')


def posed(prefix, place, keys=(), button=None, weapon=None):
    """One frame per riding rig (they follow the colonist) while the inputs are held."""
    for view in ('behind', 'backright', 'front'):
        rig(None); qa.goto(place); qa.view('follow'); qa.yaw(270); qa.pitch(6); time.sleep(.7)
        if weapon:
            slot, wid = weapon
            for _ in range(4):
                c = S.snap()['combat']
                if c['Armed'] and c.get('weaponId') == wid: break
                qa.tap(slot, settle=.8)
            c = S.snap()['combat']
            if not ok(c['Armed'] and c.get('weaponId') == wid, f'{prefix} {view}: weapon drawn', c.get('weaponId')): break
            time.sleep(.8)
        rig(view); qa.focus()
        for k in keys: qa.key(k, True)
        if button: qa.button(button, True)
        try:
            time.sleep(1.1); cap(f'pose-{prefix}-{view}', layout=False); time.sleep(.2)
        finally:
            if button: qa.button(button, False)
            for k in keys: qa.key(k, False)
            qa.release_all()
    rig(None)


def motion():
    S.time_set(13)
    posed('idle', 'west_gate')
    posed('walk', 'west_gate', ('w',))
    posed('run', 'west_gate', ('Shift_L', 'w'))
    rifle, pistol = ('1', 'weapon_field_rifle'), ('2', 'weapon_scrap_pistol')
    posed('rifle-carry', 'checkpoint_firingline', weapon=rifle)
    posed('rifle-aim', 'checkpoint_firingline', button=3, weapon=rifle)
    posed('pistol-carry', 'checkpoint_firingline', weapon=pistol)
    posed('pistol-aim', 'checkpoint_firingline', button=3, weapon=pistol)


def body():
    shoot('field_vest'); S.stop()
    shoot('warden_plate_carrier')


S.run(body)
