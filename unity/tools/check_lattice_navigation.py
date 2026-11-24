"""Native Lattice survey acceptance, using a private old-format save and real X11 input.

Run with the Dawn native wrapper and ATHEN_EXE pointing at the integrated development player.
The bridge only places the test near known locations, reads back state, and captures evidence.
"""
import json
import math
import shutil
import time

import showcase_qa as S
from showcase_qa import cap, ok, qa

CARTOGRAPHY = 'cartography_mk1'
TACTICAL = 'tactical_sensor_mk2'
LEGACY = 'legacy_signal_mk3'
SIGNAL = 'signal:identity_conflict'


def fixture():
    folder = S.OUT / 'save'
    folder.mkdir(exist_ok=True)
    original = json.dumps({
        'version': 4, 'savedUtc': '2026-11-24T12:00:00Z', 'build': 'navigation-qa',
        'credits': 120, 'items': [],
        'city': {'visitedHill': True, 'boughtFlask': True, 'soldScrap': True, 'linked': True,
                 'spoken': ['npc_mira', 'npc_linn', 'npc_torr', 'npc_vex'], 'flags': []},
        'bermsStep': 'Complete', 'hasPistol': True,
        'character': {
            'version': 2, 'level': 2,
            'equipped': [{'slot': 'storage', 'itemId': 'field_backpack'},
                         {'slot': 'secondary', 'itemId': 'scrap_pistol'},
                         {'slot': 'armour_chest', 'itemId': 'field_vest'}],
        },
    }, indent=2)
    (folder / 'ward-save.json').write_text(original)
    (S.OUT / 'initial-ward-save.json').write_text(original)
    return folder


def map_state():
    return S.snap()['map']


def navigation():
    return map_state()['navigation']


def element(name):
    return qa.el(qa.ui(), name)


def shown(name):
    return bool((element(name) or {}).get('visible'))


def quantity(item):
    return qa.qty(item) or 0


def credits():
    return S.snap()['session']['credits']


def check(cond, label, detail=None):
    if not ok(cond, label, detail):
        raise AssertionError(label)


def open_tamsin():
    qa.goto('field_supply')
    qa.walk_to(19.0, -9.6, tol=.5)
    qa.walk_to(20.8, -8.55, tol=.45)
    qa.wait(lambda: 'Tamsin' in (S.snap()['interaction']['prompt'] or ''), 8, what="Tamsin's counter prompt")
    qa.tap('e')
    qa.wait(lambda: qa.state() == 'Dialogue', what="Tamsin's dialogue")
    qa.activate('choice1')  # The first-visit magazine question opens a follow-up to her real counter.
    qa.activate('choice0')
    qa.wait(lambda: qa.state() == 'Shop', what='Field Supply shop')


def buy(item, price, search):
    before = credits()
    qa.focus_ui('merchant-search', max_tabs=65)
    qa.hold(['Control_L', 'a'], .07)
    for key in search:
        qa.tap(key)
    stock_id = 'merchant-item-' + item
    qa.wait(lambda: shown(stock_id), what=item + ' search row')
    qa.activate(stock_id, max_tabs=65)
    qa.activate('merchant-trade', max_tabs=65)
    qa.wait(lambda: quantity(item) == 1, what=item + ' acquired')
    check(credits() == before - price, item + ' purchase is atomic', [before, credits(), quantity(item)])


def home():
    qa.tap('F1')
    qa.wait(lambda: shown('lattice-action-' + CARTOGRAPHY), what='Lattice Home')


def field_settings(mode, orientation, zoom):
    qa.tap('Escape')
    qa.wait(lambda: qa.state() == 'Paused', what='pause')
    qa.activate('settings-button')
    qa.activate('controls-tab')

    def choose(name, index):
        qa.focus_ui(name, max_tabs=90)
        qa.tap('Return')
        qa.tap('Home')
        for _ in range(index):
            qa.tap('Down')
        qa.tap('Return')
    choose('interface-mode', mode)
    choose('minimap-orientation', orientation)
    choose('minimap-zoom', zoom)
    qa.activate('video-tab')

    def video():
        qa.cmd('settingsSnapshot')
        return qa.read('settings.json')

    def video_previewing(expected):
        settings = video()
        return settings if settings['previewing'] == expected else None

    original = video()['frameLimit']
    preview = 60 if original == 30 else 30
    frame_limits = element('frame-limit')['choices']
    choose('frame-limit', frame_limits.index(f'{preview} fps'))
    qa.activate('apply-video')
    active = qa.wait(lambda: video_previewing(True), what='video apply preview')
    check(active['frameLimit'] == preview, 'Video preview applies the chosen limit while settings stays open', active)
    cap('video-preview')
    restored = qa.wait(lambda: video_previewing(False), 22, what='video preview timeout')
    check(restored['frameLimit'] == original and qa.state() == 'Settings',
          'Unconfirmed video preview restores the previous setting', restored)
    qa.tap('Escape')
    qa.wait(lambda: qa.state() == 'Paused', what='settings returns to its invoking pause')
    qa.tap('Escape')
    qa.wait(lambda: qa.state() == 'Play', what='return to play')


def drag_minimap():
    from Xlib import X
    from Xlib.ext import xtest

    layout = qa.ui()
    initial = qa.el(layout, 'minimap')['bounds']
    title = qa.el(layout, 'minimap-title')['bounds']
    hud = qa.el(layout, 'hud')['bounds']
    sx = layout['width'] / hud[2]
    sy = layout['height'] / hud[3]
    display = qa.focus(center=False)
    origin = display.screen().root.translate_coords(qa.window(), 0, 0)
    x = origin.x + (title[0] - hud[0] + title[2] * .5) * sx
    y = origin.y + (title[1] - hud[1] + title[3] * .5) * sy

    def move(px, py):
        xtest.fake_input(display, X.MotionNotify, x=round(px), y=round(py))
        display.sync()
        time.sleep(.07)

    qa.key('Alt_L', True)
    try:
        move(x, y)
        qa.button(1, True)
        try:
            for step in range(1, 9):
                move(x - 56 * step / 8, y - 44 * step / 8)
        finally:
            qa.button(1, False)
    finally:
        qa.key('Alt_L', False)
    moved = element('minimap')['bounds']
    check(initial[0] - moved[0] > 30 and initial[1] - moved[1] > 20,
          'Field survey moves by dragging its header with Left Alt', [initial, moved])
    return moved


def open_separate_map():
    qa.tap('m')
    qa.wait(lambda: qa.state() == 'Map', what='M opened survey')
    check(not shown('minimap'), 'Full survey uses its own viewport', map_state()['view'])
    return qa.wait(lambda: map_state()['view'], what='full map viewport laid out')


def nearest_feral():
    player = qa.pos()
    entries = S.snap()['combat']['enemies']
    candidates = [d for d in entries if d['alive'] and qa.dist_xz(d['position'], player) < 52]
    return min(candidates, key=lambda e: qa.dist_xz(e['position'], player), default=None)


def induce_contact():
    qa.goto('nextlevel_ironclad_camp')
    qa.view('follow')
    qa.tap('2')
    started = time.monotonic()
    diagnostics = []
    while time.monotonic() - started < 19:
        state = navigation()
        text = state['diagnostic']
        if text and text not in diagnostics:
            diagnostics.append(text)
            cap('signal-' + text.lower().replace(' ', '-'), layout=False)
        if state['identitySeen']:
            if len(diagnostics) == 3:
                return diagnostics
            time.sleep(.12)
            continue
        droid = nearest_feral()
        if droid:
            x, _, z = droid['position']
            qa.face(x, z)
            if qa.dist_xz(qa.pos(), (x, z)) > 9:
                qa.hold('w', .35)
            else:
                qa.tap('f', settle=.15)
        else:
            time.sleep(.25)
    return diagnostics


def body():
    save = fixture()
    S.launch(run='1080p', save=save)
    S.start()
    check(navigation()['tier'] == 0 and not shown('minimap'), 'Legacy save starts with no field minimap')
    open_separate_map()
    cap('legacy-full-survey')
    qa.tap('m')
    qa.wait(lambda: qa.state() == 'Play', what='M closed survey')

    open_tamsin()
    buy('cartography_chip_mk1', 16, 'cartography')
    buy('tactical_sensor_chip_mk2', 54, 'tactical')
    cap('tamsin-sensor-counter')
    qa.tap('Escape')
    check(navigation()['tier'] == 0 and not shown('minimap'), 'Owned chips do not activate the field survey')

    home()
    qa.activate('lattice-action-' + CARTOGRAPHY)
    check(quantity('cartography_chip_mk1') == 0 and navigation()['tier'] == 0, 'Installing consumes one chip without enabling it')
    qa.activate('lattice-action-' + CARTOGRAPHY)
    qa.tap('Escape')
    qa.wait(lambda: shown('minimap'), what='Cartography field survey')
    check(navigation()['tier'] == 1 and not navigation()['threat'], 'Cartography Mk I supplies navigation without tactical contacts')
    north = element('minimap-bearing')
    check(north and north['text'] == 'N UP', 'North-up is the default')
    cap('ward-north-up')
    qa.wait(lambda: not shown('minimap'), 9, what='quiet Adaptive minimap fades')
    qa.key('Alt_L', True)
    try:
        qa.wait(lambda: shown('minimap'), what='Alt wakes field survey')
    finally:
        qa.key('Alt_L', False)
    check(True, 'Adaptive quiet survey wakes when Left Alt is held')

    # Moving focus into a new survey view must not alter the full map's scale or inputs.
    old_full_view = open_separate_map()
    qa.tap('Escape')
    field_settings(0, 1, 2)
    qa.wait(lambda: shown('minimap'), what='Full interface minimap')
    check(navigation()['headingUp'] and navigation()['widthMetres'] == 144, 'Heading-up and Wide settings apply in Play')
    new_full_view = open_separate_map()
    check(math.isclose(old_full_view['scale'], new_full_view['scale'], abs_tol=.01), 'Minimap zoom leaves full survey scale intact')
    qa.tap('Escape')
    moved = drag_minimap()
    qa.tap('m')
    qa.wait(lambda: qa.state() == 'Map', what='show full map after minimap drag')
    qa.tap('m')
    qa.wait(lambda: qa.state() == 'Play' and shown('minimap'), what='return to moved minimap')
    resumed = element('minimap')['bounds']
    check(all(math.isclose(a, b, abs_tol=1) for a, b in zip(moved, resumed)),
          'Minimap retains dragged placement across full map', [moved, resumed])
    qa.tap('p')
    qa.wait(lambda: S.show()['photo']['active'], what='photo mode')
    check(not shown('minimap'), 'Hidden photo interface suppresses field survey')
    cap('photo-hidden-survey')
    qa.tap('p')
    qa.wait(lambda: not S.show()['photo']['active'], what='returned from photo')

    home()
    if S.snap()['lattice']['used'] == 2:
        qa.activate('lattice-action-emp_pulse')
        qa.activate('lattice-action-nano_overcharge')
    check(S.snap()['lattice']['used'] == 4, 'Cartography and both starter programs reserve four NCU')
    qa.activate('lattice-action-' + TACTICAL)
    qa.activate('lattice-action-' + TACTICAL)
    check(navigation()['tier'] == 1, 'Tactical sensor waits when all six starter NCU are committed')
    qa.activate('lattice-action-emp_pulse')
    qa.activate('lattice-action-' + TACTICAL)
    qa.tap('Escape')
    check(navigation()['tier'] == 2 and navigation()['threat'], 'Mk II adds tactical navigation and threat analysis')
    received = induce_contact()
    check(received == ['REMOTE NODE DETECTED', 'LEGACY NETWORK RESPONSE', 'IDENTITY CONFLICT'],
          'Real Berms encounter displays the complete signal sequence', received)
    check(navigation()['identitySeen'], 'Signal is recorded once')
    ok(any(item['kind'] == 'Droid' for item in navigation()['contacts'] or []), 'Mk II samples live tactical droid contacts', navigation())
    cap('berms-tactical')

    qa.goto('field_supply')
    home()
    qa.activate('lattice-action-' + CARTOGRAPHY)  # Mk II retains the survey while Mk I releases capacity.
    qa.activate('lattice-action-' + LEGACY)
    qa.activate('lattice-action-' + LEGACY)
    qa.tap('Escape')
    check(navigation()['legacy'] and navigation()['tier'] == 2, 'Mk III can be enabled from the recorded anomaly alongside Mk II')
    qa.wait(lambda: SIGNAL in json.loads((save / 'ward-save.json').read_text()).get('lattice', {}).get('scannedIds', []),
            what='the persistent signal discovery')
    S.stop()

    restart = S.OUT / '720p'
    shutil.copytree(S.OUT / '1080p' / 'config', restart / 'config')
    qa.launch(restart, save_dir=save)
    S.start()
    before_resize = element('minimap')['bounds']
    check(all(math.isclose(a, b, abs_tol=1) for a, b in zip(moved, before_resize)),
          'Dragged field survey placement restores across Continue', [moved, before_resize])
    qa.cmd('resize', width=1280, height=720)
    qa.wait(lambda: (S.snap()['width'], S.snap()['height']) == (1280, 720), what='1280 × 720 player window')
    qa.focus()
    qa.wait(lambda: shown('minimap'), what='restored minimap')
    layout = qa.ui()
    panel = qa.el(layout, 'minimap')['bounds']
    hud = qa.el(layout, 'hud')['bounds']
    check(panel[0] >= hud[0] and panel[1] >= hud[1] and panel[0] + panel[2] <= hud[0] + hud[2]
          and panel[1] + panel[3] <= hud[1] + hud[3], 'Moved survey is clamped inside the 720p HUD', [panel, hud])
    check(navigation()['tier'] == 2 and navigation()['legacy'] and navigation()['identitySeen'],
          'Continue restores the tactical map, legacy sensor and diagnostic record', navigation())
    qa.goto('depot_approach')
    qa.wait(lambda: any(item['kind'] == 'Signal' for item in navigation()['contacts'] or []),
            what='legacy echo near the already discovered depot')
    check(navigation()['diagnostic'] is None, 'Reading a legacy echo does not replay the first encounter')
    layout = qa.ui()
    minimap = qa.el(layout, 'minimap')['bounds']
    guidance = next((e['bounds'] for e in layout['elements'] if e['visible'] and 'checkpoint-guidance' in e['classes']), None)
    check(guidance is not None, 'Tracked mission guidance is visible at the depot')
    x, y, w, h = guidance
    mx, my, mw, mh = minimap
    check(x + w <= mx or mx + mw <= x or y + h <= my or my + mh <= y,
          'World guidance remains readable beside the survey at 720p', [guidance, minimap])
    risk = qa.el(layout, 'burn-risk')
    identity = qa.el(layout, 'identity')
    check(risk and risk['visible'] and identity and identity['visible']
          and risk['bounds'][1] >= identity['bounds'][1] + identity['bounds'][3] + 5,
          'The carried-risk badge clears the NCU readout at 720p', [risk, identity])
    cap('berms-legacy-720')
    open_separate_map()
    cap('berms-survey-720')


if __name__ == '__main__':
    S.run(body)
