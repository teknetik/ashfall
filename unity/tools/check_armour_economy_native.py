"""Native check for art/armour_crafting_20261122 phase 0.

  A. A NEW game at Mira's counter, by real input: no armour or craftable upgrade is listed; the motor costs more than
     the purse; the flask still sells (the city loop needs it).
  B. A QA save in the full kit with plates and liners: a drone-sized and a gunner-sized hit both still hurt.

  ATHEN_EXE=<player> ATHEN_OUT=<folder> python unity/tools/check_armour_economy_native.py
"""
import json
import time
import showcase_qa as S
from showcase_qa import qa, ok, cap

BUILT = ['field_vest', 'field_boots', 'field_helmet', 'field_armguards', 'field_gloves', 'field_leggings',
         'warden_plate_carrier', 'armour_extra_plate', 'armour_impact_liner', 'armour_thermal_liner']


def click(name):
    layout = qa.ui()
    e = qa.el(layout, name)
    if not e or not e.get('visible'):
        return False
    p = (qa.el(layout, 'hud') or {}).get('bounds', [0, 0, layout['width'], layout['height']])
    b = e['bounds']
    qa.click_at((b[0] + b[2] / 2 - p[0]) * layout['width'] / p[2], (b[1] + b[3] / 2 - p[1]) * layout['height'] / p[3])
    time.sleep(.5)
    return True


def reveal(name, scroll='merchant-scroll'):
    """Wheel the list until the row's middle is inside it: rows out of view still report visible."""
    for _ in range(24):
        layout = qa.ui()
        row, view = qa.el(layout, name), qa.el(layout, scroll)
        if not row or not view:
            return False
        r, v = row['bounds'], view['bounds']
        middle = r[1] + r[3] / 2
        if v[1] + 8 <= middle <= v[1] + v[3] - 8:
            return True
        p = (qa.el(layout, 'hud') or {}).get('bounds', [0, 0, layout['width'], layout['height']])
        qa.click_at((v[0] + v[2] / 2 - p[0]) * layout['width'] / p[2], (v[1] + v[3] / 2 - p[1]) * layout['height'] / p[3],
                    5 if middle > v[1] + v[3] / 2 else 4)
        time.sleep(.5)
    return False


def text(name):
    return str((qa.el(qa.ui(), name) or {}).get('text') or '')


def listed(item):
    # rows scrolled out of view are still in the layout, so presence is the test, not visibility
    return qa.el(qa.ui(), 'merchant-item-' + item) is not None


def counter():
    empty = S.OUT / 'empty-save'
    empty.mkdir(parents=True, exist_ok=True)
    for f in empty.glob('*'):
        f.unlink()
    S.launch(run='counter', save=empty)
    S.start()
    S.time_set(13.0)
    qa.goto('basic_general')
    time.sleep(1.0)
    qa.tap('e', settle=1.0)
    qa.activate('choice0')
    time.sleep(1.0)
    ok(qa.state() == 'Shop', "Mira's counter opens", qa.state())
    click('merchant-tab-buy')
    ok(listed('water_flask'), 'the flask is still stocked')
    on_shelf = [i for i in BUILT if listed(i)]
    ok(not on_shelf, 'no armour or craftable upgrade is on the counter', on_shelf)
    click('merchant-filter-mods')
    ok(listed('armour_leg_motor'), 'the motor, which has no schematic, is still stocked')
    cap('mira-mods')
    row = 'merchant-item-armour_leg_motor'
    picked = reveal(row) and click(row) and text('merchant-name') == 'Stride-assist Motor'
    ok(picked, 'the motor is selected', text('merchant-name'))
    if picked:
        ok('120' in text('merchant-price'), 'the motor costs 120', text('merchant-price'))
        cap('mira-motor')
        before = S.snap()['session']
        click('merchant-trade')
        after = S.snap()['session']
        ok(after['credits'] == before['credits'] and after['quantities'] == before['quantities'],
           'a new colonist cannot afford the motor', {'before': before['credits'], 'after': after['credits']})
        ok('Not enough credits' in text('merchant-reason'), 'the counter says why', text('merchant-reason'))
    click('merchant-filter-all')
    cap('mira-all')
    errors = [e for e in S.errors() if 'Exception' in e['text']]
    ok(not errors, 'counter: no runtime exceptions', errors[:3])
    S.stop()


def floor():
    save = S.kit_save(S.OUT / 'kit-save')
    path = save if save.is_file() else save / 'ward-save.json'
    data = json.loads(path.read_text())
    worn = {e['slot']: e['itemId'] for e in data['character']['equipped']}
    worn.update(armour_chest='warden_plate_carrier', armour_head='field_helmet', armour_arms='field_armguards',
                armour_hands='field_gloves', armour_legs='field_leggings', armour_feet='field_boots')
    data['character']['equipped'] = [{'slot': k, 'itemId': v} for k, v in worn.items()]
    mod = lambda slot, i, item: {'slot': slot, 'socketIndex': i, 'itemId': item}
    data['character']['modifications'] = [
        mod('armour_chest', 0, 'armour_extra_plate'), mod('armour_chest', 1, 'armour_extra_plate'),
        mod('armour_chest', 2, 'armour_impact_liner'), mod('armour_head', 0, 'armour_impact_liner'),
        mod('armour_arms', 0, 'armour_impact_liner'), mod('armour_hands', 1, 'armour_impact_liner'),
        mod('armour_legs', 1, 'armour_impact_liner'), mod('armour_feet', 1, 'armour_impact_liner')]
    # nested armour components only load from save version 3 / character version 2
    data['version'] = 3
    data['character']['version'] = 2
    path.write_text(json.dumps(data))
    S.launch(run='floor', save=save)
    S.start()
    for hit in (8, 17):
        before = S.snap()['combat']['health']
        qa.cmd('damage', amount=hit)
        time.sleep(.3)
        lost = before - S.snap()['combat']['health']
        ok(abs(lost - hit * .25) < .3, 'full kit: a hit of %d still takes a quarter' % hit, lost)
    cap('full-kit')
    errors = [e for e in S.errors() if 'Exception' in e['text']]
    ok(not errors, 'floor: no runtime exceptions', errors[:3])
    S.stop()


def body():
    counter()
    floor()


S.run(body)
