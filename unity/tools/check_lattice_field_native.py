"""Matched field, scrolling inventory and moving navigation samples. The integrated player
also exercises the app dock and the discovery boundary with real keyboard input."""
import json
import os
import re
import statistics
import time

import showcase_qa as S
from showcase_qa import qa
from check_inventory_redesign import click, centre, move, pixels
from lookbook import summarize

BASELINE = os.environ.get('ATHEN_LATTICE_BASELINE') == '1'
CARGO = ('water_flask scrap_coil droid_servo_damaged field_supply_crate ration_water_can '
         'dock_manifest karaveen_letter scavenger_notes scrap_alloy nanite_residue copper_filament '
         'micro_capacitor strap_webbing padded_liner rivet_stock optic_lens_cracked actuator_intact '
         'lattice_shard reaper_blade sentinel_optic rifle_receiver alloy_plate wound_coil charge_cell_core').split()


def fixture(run):
    folder = S.kit_save(S.OUT / ('save' + str(run)), extra_items=[(item, 1) for item in CARGO])
    path = folder / 'ward-save.json'
    save = json.loads(path.read_text())
    save['version'] = 4
    character = save['character']
    character['equipped'] = [row for row in character['equipped'] if row['slot'] != 'primary']
    for skill in character['skills']:
        if skill['id'] == 'rifle':
            skill['count'] = 0
    save['items'].append({'itemId': 'field_rifle', 'quantity': 1})
    save['lattice'] = {'bootSeen': True, 'unlockedModules': ['cartography_mk1'],
                       'activeModules': ['cartography_mk1']}
    path.write_text(json.dumps(save))
    return folder


def sample(scene, activity):
    time.sleep(2)
    qa.cmd('profileStart')
    try:
        activity()
    finally:
        qa.cmd('profileStop')
    frames = qa.read('profile.json')
    if len(frames) < 20:
        raise AssertionError(f'{scene}: too few frames ({len(frames)})')
    summary = summarize(frames)
    for key in ('allocatedBytes', 'layoutPasses'):
        values = [f[key] for f in frames if f.get(key, -1) >= 0]
        summary[key] = None if not values else {'mean': statistics.mean(values), 'max': max(values)}
    (qa.RUN / (scene + '-frames.json')).write_text(json.dumps(frames))
    S.report.setdefault('samples', {}).setdefault(scene, []).append(summary)
    S.save_report()


def scroll():
    for i in range(48):
        button = 5 if (i // 8) % 2 == 0 else 4
        qa.button(button, True)
        qa.button(button, False)
        time.sleep(.12)


def wait_state(state):
    qa.wait(lambda: qa.state() == state, what=state)


def typed(text):
    for key in text:
        qa.tap('space' if key == ' ' else key, secs=.04, settle=.015)


def pane_text():
    return ' '.join(e['text'] for e in qa.ui()['elements'] if e['visible'] and e.get('text'))


def apps():
    for key, state in [('F1','Lattice'),('j','Journal'),('m','Map'),('l','Slate')]:
        qa.tap(key)
        wait_state(state)
    click('slate-question')
    typed('what lets me equip my field rifle')
    qa.tap('Return')
    qa.wait(lambda: 'Train Rifle' in pane_text(), what='known rifle training advice')
    text = pane_text()
    values = re.search(r'Rifle ([0-9.]+) / 20\. Need ([0-9.]+) more', text)
    S.ok(values is not None and abs(sum(map(float,values.groups())) - 20) < .001,
         'Rifle report gives current skill, required skill and exact shortfall', text[text.find('Rifle '):][:160])
    S.ok(qa.state() == 'Slate', 'Typing device shortcut letters keeps the question focused')
    S.cap('assistant-known-rifle')
    click('slate-address')
    qa.hold(['Control_L', 'a'], .08)
    typed('records')
    qa.tap('slash')
    typed('identity')
    qa.tap('Return')
    qa.wait(lambda: 'Search: records/identity' in pane_text(), what='search for the submitted record address')
    text = pane_text()
    S.ok('Its source is unresolved' not in text and 'conflicting identity response' not in text,
         'A guessed legacy record address conceals its contents')
    click('lattice-app-lattice')
    wait_state('Lattice')
    def player_size():
        layout = qa.ui()
        return layout['width'], layout['height']

    for width, height in [(1440,1080),(1920,800),(1280,720)]:
        qa.cmd('resize', width=width, height=height)
        qa.wait(lambda: player_size() == (width, height),
                what=f'player resize to {width} × {height}')
        layout = qa.ui()
        hx, hy, hw, hh = qa.el(layout,'hud')['bounds']
        mx, my, mw, mh = qa.el(layout,'modal')['bounds']
        S.ok(mx >= hx-1 and my >= hy-1 and mx+mw <= hx+hw+1 and my+mh <= hy+hh+1,
             f'Device fits {width} × {height}', [mx,my,mw,mh])
        S.cap(f'home-{width}x{height}')
    click('lattice-tab-hardware')
    click('lattice-port-implant_wrist', 'modal-scroll')
    wait_state('Inventory')
    S.cap('inspect-wrist-720')
    qa.tap('Escape')
    if qa.state() == 'Inventory':
        qa.tap('Escape')
    wait_state('Play')


def body():
    for run in (1, 2):
        S.launch(run=f'run{run}', save=fixture(run))
        S.start()
        qa.cmd('resize',width=1920,height=1080)
        S.time_set(13)
        qa.cmd('dev.weather.set',state='breezy',instant=True)
        qa.goto('west_gate')
        qa.view('follow')
        qa.yaw(270)
        qa.pitch(8)
        time.sleep(7)
        sample('quiet', lambda: time.sleep(6))
        qa.tap('Tab')
        wait_state('Inventory')
        layout = qa.ui()
        move(*pixels(centre(qa.el(layout,'inventory-scroll')['bounds']),layout))
        sample('scrolling-pack',scroll)
        qa.tap('Escape')
        wait_state('Play')
        qa.goto('west_gate')
        qa.yaw(270)
        if not BASELINE:
            qa.key('Alt_L',True)
            try:
                qa.wait(lambda: S.snap()['map']['navigation']['contacts'] is not None,what='visible equipped minimap')
            finally:
                qa.key('Alt_L',False)
        def walk():
            qa.hold(['w'],6)
        sample('walking',walk)
        if not BASELINE and run==2:
            apps()
        S.report['environment'] = qa.read('environment.json')
        S.stop()
    for scene, runs in S.report['samples'].items():
        S.ok(len(runs)==2, scene + ' recorded twice', [r['p50Ms'] for r in runs])


if __name__ == '__main__':
    S.run(body)
