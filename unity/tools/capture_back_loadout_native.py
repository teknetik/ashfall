"""Native review frames and state checks for the visible back loadout (23 Nov 2026, art/back_loadout_20261122/README.md).

With a fixture save (primer complete, scrap pistol, field backpack, no belt, no chest armour, Engineering 35) and the
developer commands (dev.item.grant/remove, dev.carry.equip, dev.carry.fit, dev.carry.remove) it:
  1. fits the webbing belt with the holster, med pouch and cell pouch;
  2. for each chest state (none, field_vest, warden_plate_carrier; armour is only ever added, the bridge has no unequip)
     and each of the four packs: equips the pack (the patrol pack and the assault ruck with every MOLLE socket and the
     scabbard filled), checks that PlayerGearVisuals.Worn() (snapshot combat.wornGear) matches what the character model
     has equipped and fitted (combat.gearEquipped), and films the colonist with the riding review rigs (ArmsReviewRig,
     3.4 m, 40 degree lens: the body is about 70 % of the frame height) from behind, behind-right and the right at 13:00;
  3. one 20:30 frame per pack (behind-right), and walk and run frames from the right with the ruck and the patrol pack.

  ATHEN_EXE=<player> python unity/tools/capture_back_loadout_native.py [OUT]
Run through ~/.local/state/ward-programme/back-loadout-20261122/native_check.sh (QA display, lock, cap).
Output: OUT/run/*.png and OUT/report.json. The frames are for looking at; the script only checks state.
"""
import json, time
from pathlib import Path
import showcase_qa as S
from showcase_qa import qa, ok, note, cap

PACKS = ['field_backpack', 'frame_pack', 'warden_patrol_pack', 'warden_assault_ruck']
# storage socket order per pack (CharacterCatalog): fill every MOLLE socket, and the scabbard on the ruck
FULL = {
    'warden_patrol_pack': [(2, 'molle_ifak_pouch'), (3, 'molle_mag_pouch'), (4, 'molle_utility_pouch'), (5, 'molle_ifak_pouch')],
    'warden_assault_ruck': [(3, 'molle_ifak_pouch'), (4, 'molle_mag_pouch'), (5, 'molle_utility_pouch'), (6, 'molle_ifak_pouch'),
                            (7, 'molle_mag_pouch'), (8, 'molle_utility_pouch'), (9, 'pack_rifle_scabbard')],
}
BELT = [(0, 'belt_holster'), (1, 'belt_med_pouch'), (2, 'belt_cell_pouch')]
# Stills: the open range floor at the Warden firing line, facing east (a short real step turns the colonist to the heading,
# so the riding rigs sit where expected; the yaw command alone turns only the camera). Gaits: the spawn avenue heading
# west, as capture_character_arms_native.py does (the firing line walks him into the reset station within a metre).
CITY, EAST = 'checkpoint_firingline', 90
GAIT, WEST = 'west_gate', 270
SKILLS = S.SKILLS


def save(folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    s = {'version': 2, 'savedUtc': '2026-11-23T12:00:00.0000000Z', 'build': 'qa', 'credits': 500, 'purchases': 0, 'sales': 0,
         'items': [{'itemId': 'medkit', 'quantity': 2}],
         'crafting': {'known': [], 'crafted': [], 'crafts': 0, 'fitted': []},
         'bermsStep': 'Complete', 'hasPistol': True,
         'orders': {'index': 7, 'id': 'order_keep_charge', 'testFired': ['order_steady_hands'], 'reported': ['order_steady_hands', 'order_kit_helmet', 'order_long_arm', 'order_plate_carrier']},
         'city': {'visitedHill': True, 'boughtFlask': True, 'soldScrap': True, 'linked': True, 'spoken': ['npc_linn', 'npc_mira', 'npc_torr', 'npc_vex'],
                  'selectedDestination': '', 'flags': ['brann_met', 'tamsin_met', 'home_asked', 'home_leased']},
         'character': {'version': 1, 'level': 4, 'experience': 0, 'attributePoints': 0, 'skillPoints': 0,
                       'attributes': [{'id': a, 'count': 14} for a in ['agility', 'endurance', 'intellect', 'perception', 'resolve', 'strength']],
                       'skills': [{'id': k, 'count': 40 if k in ('engineering', 'armourHandling') else 20 if k == 'rifle' else 0} for k in SKILLS],
                       'equipped': [{'slot': 'secondary', 'itemId': 'scrap_pistol'}, {'slot': 'storage', 'itemId': 'field_backpack'}]}}
    (folder / 'ward-save.json').write_text(json.dumps(s, indent=1))
    return folder


def rig(name=None):
    qa.cmd('setActive', prefix='Arms review rig [', active=False)
    if name:
        qa.cmd('setActive', prefix=f'Arms review rig [{name}]', active=True)
        time.sleep(.35)
    else:
        qa.view('follow')


def gear():
    c = S.snap().get('combat') or {}
    return c.get('wornGear'), c.get('gearEquipped')


def expected(eq):
    """What PlayerGearVisuals should show for this equipment state (modules only where a model exists)."""
    want = set()
    if eq.get('storage') in PACKS:
        want.add(eq['storage'] + (' (over armour)' if eq.get('chest') else ''))
        want |= {m for m in eq.get('storageMods') or [] if m.split('@')[0] in MODELLED}
    if eq.get('belt') == 'webbing_belt':
        want.add('webbing_belt')
        want |= {m for m in eq.get('beltMods') or [] if m.split('@')[0] in MODELLED}
    return want


MODELLED = {'belt_holster', 'belt_med_pouch', 'belt_cell_pouch', 'molle_ifak_pouch', 'molle_mag_pouch', 'molle_utility_pouch', 'pack_rifle_scabbard'}


def check_worn(label):
    S.wait_for(lambda: gear()[1] is not None, 3)
    time.sleep(.3)
    worn, eq = gear()
    want = expected(eq or {})
    got = set(worn or [])
    ok(got == want, f'{label}: PlayerGearVisuals.Worn() matches the equipment', {'worn': sorted(got), 'expected': sorted(want), 'equipped': eq})
    return eq


def grant(item, n=1):
    qa.cmd('dev.item.grant', itemId=item, quantity=n)


def held(item):
    return ((S.snap().get('session') or {}).get('quantities') or {}).get(item) or 0


def equip(item, slot):
    if not held(item):
        grant(item)
    try:
        qa.cmd('dev.carry.equip', itemId=item, slot=slot)
        return True
    except RuntimeError as e:
        ok(False, f'equip {item} in {slot}', str(e)[:300]); return False


def strip(pack):
    """Take the pack's pouches off and out of the pack (they stack to 1: a swap returning two of a kind is refused)."""
    for i, m in FULL.get(pack, []):
        try:
            qa.cmd('dev.carry.remove', slot='storage', socketIndex=i)
            qa.cmd('dev.item.remove', itemId=m, quantity=1)
        except RuntimeError as e:
            ok(False, f'strip {m} from {pack}[{i}]', str(e)[:300])


def fit(slot, index, item):
    if not held(item):
        grant(item)
    try:
        qa.cmd('dev.carry.fit', slot=slot, socketIndex=index, itemId=item)
        return True
    except RuntimeError as e:
        ok(False, f'fit {item} on {slot}[{index}]', str(e)[:300]); return False


def stand():
    rig(None); qa.goto(CITY); qa.view('follow'); qa.yaw(EAST); qa.pitch(10); time.sleep(.6)
    qa.focus(); qa.key('w', True); time.sleep(.3); qa.key('w', False); qa.release_all()
    time.sleep(1.2)


def stills(prefix, views=('behind', 'backright', 'right')):
    for v in views:
        rig(v); time.sleep(.6)
        cap(f'{prefix}-{v}', layout=False)
    rig(None)


def gait(prefix, keys, seconds, every, view='right'):
    rig(None); qa.goto(GAIT); qa.view('follow'); qa.yaw(WEST); qa.pitch(10); time.sleep(.8)
    rig(view); time.sleep(.3)
    qa.focus()
    for k in keys:
        qa.key(k, True)
    try:
        time.sleep(.7)
        t0 = time.monotonic(); n = int(round(seconds / every))
        for i in range(n + 1):
            cap(f'{prefix}-{i * every:04.1f}s', layout=False)
            dt = t0 + (i + 1) * every - time.monotonic()
            if dt > 0: time.sleep(dt)
    finally:
        for k in keys:
            qa.key(k, False)
        qa.release_all()
    rig(None)


def body():
    S.launch(save=save(S.OUT / 'save'))
    S.start()
    S.time_set(13)
    _, eq = gear()
    ok(eq is not None and 'wornGear' in (S.snap().get('combat') or {}), 'snapshot exposes wornGear and gearEquipped', eq)
    stand()
    check_worn('start (field backpack, no belt)')
    # 1. belt
    equip('webbing_belt', 'belt')
    for i, m in BELT:
        fit('belt', i, m)
    check_worn('belt fitted')
    # 2. chest states x packs
    for chest in (None, 'field_vest', 'warden_plate_carrier'):
        if chest:
            equip(chest, 'armour_chest')
        tag = chest or 'bare'
        for pack in PACKS:
            if (gear()[1] or {}).get('storage') != pack:
                equip(pack, 'storage')
            S.report.setdefault('order', []).append(f'{tag}/{pack}')
            for i, m in FULL.get(pack, []):
                fit('storage', i, m)
            eq = check_worn(f'{tag} / {pack}')
            ok(eq and eq.get('storage') == pack and eq.get('chest') == chest, f'{tag} / {pack}: equipped as asked', eq)
            stand()
            stills(f'{tag}-{pack}')
            if chest is None or chest == 'warden_plate_carrier':
                S.time_set(20.5); time.sleep(.8)
                stills(f'{tag}-{pack}-2030', views=('backright',))
                S.time_set(13); time.sleep(.5)
            if chest == 'warden_plate_carrier' and pack in ('warden_patrol_pack', 'warden_assault_ruck'):
                gait(f'{tag}-{pack}-walk', ['w'], 1.6, .2)
                gait(f'{tag}-{pack}-run', ['Shift_L', 'w'], 1.2, .15)
            if chest is None and pack == 'warden_assault_ruck':
                gait(f'{tag}-{pack}-walk', ['w'], 1.6, .2)
                gait(f'{tag}-{pack}-run', ['Shift_L', 'w'], 1.2, .15)
            strip(pack)
        # back to the field backpack for the next chest state
        equip('field_backpack', 'storage')
    # 3. first person (wheel in): the colonist's renderers turn into shadow casters only; the modules made at run time
    #    must follow (PlayerGearVisuals copies the host piece's mode). Looking down at the belt should show no pouches.
    stand(); qa.pitch(55); time.sleep(.4)
    from Xlib import X
    from Xlib.ext import xtest
    d = qa.focus()
    for _ in range(12):
        xtest.fake_input(d, X.ButtonPress, 4); xtest.fake_input(d, X.ButtonRelease, 4); d.sync(); time.sleep(.06)
    time.sleep(.8)
    fp = S.snap()['camera']['firstPerson']
    ok(fp, 'wheel reaches first person', S.snap()['camera'])
    if fp:
        qa.pitch(55); time.sleep(.5)
        cap('first-person-looking-down', layout=False)
    for _ in range(12):
        xtest.fake_input(d, X.ButtonPress, 5); xtest.fake_input(d, X.ButtonRelease, 5); d.sync(); time.sleep(.06)


if __name__ == '__main__':
    S.run(body)
