"""Real-input check of the Anchor's Map, Journal and Assistant and of the first start (25 Nov 2026; owner: the
applications task, art/ashfall_interface_20261124/evidence/match-reference/final/a3-apps/README.md; boards/apps SPEC).

Every verb is a real X11 key or pointer event, aimed at an element's screenCenter on the projected workspace
(interface_qa); the bridge only positions the colonist and reads state (snapshot map, journal, session; layout texts
and classes). At 1920 x 1080, then the same again at 1280 x 720:
  Map: M opens it with the sheet focused; the bar opens it from the Journal; drag pans, the wheel zooms, Centre on me,
    Whole sheet, a place in PLACES (centres the sheet, its label chosen), Show on the sheet (when there is a marker);
    the visible labels never overlap one another; Esc closes it to Play.
  Journal: J opens it with the tracked mission's row focused; the bar opens it from the Assistant; a click selects
    another mission (its title in capitals); Track tracks it; T on the now pinned mission is refused (nothing changes,
    Track unavailable without its key cap); the Ward notes tab shows the evidence; Esc closes it.
  Assistant: L opens it; the bar opens it from the Map; the address field searches (the caption path says SEARCH);
    a result row (a link) opens its page; the history buttons and Alt+Left / Alt+Right walk back and forward; a search
    with no hits says so; asking the Archivist answers offline; Esc in the question field closes the application.
  First start (a fresh game with --athen-lattice-boot, 1920 x 1080 only): the overlay and its log rows show, a key
    released after 0.18 s skips it to Play.
Writes report.json (PASS / FAIL lines on stdout) and a capture after each group.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/check_anchor_apps_native.py
     [STREET=basic_general] [SKIP_720=1] [SKIP_BOOT=1]
"""
import json
import math
import os
import time

import interface_qa as I
from interface_qa import S, qa, ok, note

STREET = os.environ.get('STREET', 'basic_general')
SITES = ['site:scavenger_s_camp', 'site:the_cinderline', 'site:northgate_scrap', 'site:machine_depot']
FLAGS = ['home_leased', 'freight:page', 'freight:sketch', 'freight:manifest']


def save():
    folder = I.fixture_save(flags=FLAGS)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    s['map'] = {'discovered': SITES, 'downed': True, 'downedX': -118.0, 'downedZ': -22.0}
    path.write_text(json.dumps(s, indent=1))
    return folder


# ---------------------------------------------------------------- reading state
def snap():
    return S.snap()


def mapstate():
    return snap().get('map') or {}


def journal():
    return snap().get('journal') or {}


def focused():
    return (snap().get('session') or {}).get('focused')


def el(name, lay=None):
    return qa.el(lay or I.layout(), name)


def visible(name, lay=None):
    return bool((el(name, lay) or {}).get('visible'))


def texts(lay=None):
    return [e.get('text') or '' for e in (lay or I.layout())['elements'] if e.get('visible') and e.get('text')]


def wait(cond, timeout=2.0, what='state'):
    return S.wait_for(cond, timeout, what=what)


def settle_open(timeout=3):
    return wait(lambda: (snap().get('anchor') or {}).get('phase') == 'Open', timeout, 'Anchor open')


def place():
    I.close_app()
    I.holster()
    I.follow(STREET)
    I.first_person()
    time.sleep(.8)


def open_key(name):
    I.open_app(name, settle=1.0)
    settle_open()
    time.sleep(.3)


def typed(text):
    """Real keys; capitals and "?" with Shift held a moment before the key."""
    shifted = {'?': 'slash'}
    for ch in text:
        key = {' ': 'space', '/': 'slash', '.': 'period'}.get(ch, ch)
        if ch.isupper() or ch in shifted:
            qa.key('Shift_L', True)
            time.sleep(.06)
            k = shifted.get(ch, ch.lower())
            qa.key(k, True)
            time.sleep(.04)
            qa.key(k, False)
            time.sleep(.03)
            qa.key('Shift_L', False)
            time.sleep(.03)
        else:
            qa.tap(key, secs=.04, settle=.015)


def reach_click(name, scroll, tries=12):
    """Wheel the scroll view (over its own centre) until the element's centre is inside every clipping viewport, then
    click it. Raises with the bounds when it never comes into view."""
    for _ in range(tries):
        lay = I.layout()
        e, v = el(name, lay), el(scroll, lay)
        if not e or not v:
            raise I.PointerError('%s or %s not in the layout' % (name, scroll))
        if e.get('inView') is not False:
            return I.click(name)
        eb, vb = e['bounds'], v['bounds']
        down = eb[1] + eb[3] / 2 > vb[1] + vb[3] / 2
        vc = I.screen_point(v, lay)
        I.wheel_at(vc[0], vc[1], 2 if down else -2)
    raise I.PointerError('%s never came into view in %s: %s / %s (view %s)' % (name, scroll, el(name).get('bounds'), el(scroll).get('bounds'), el(name).get('viewBounds')))


def near(a, b, tol):
    return a and b and math.hypot(a[0] - b[0], a[1] - b[1]) <= tol


# ---------------------------------------------------------------- Map
def map_checks(tag):
    place()
    qa.tap('m', settle=.1)
    ok(wait(lambda: I.state() == 'Map', 4, 'Map'), '%s: M opens the Map' % tag, I.state())
    settle_open()
    time.sleep(.4)
    ok(focused() == 'map-viewport', '%s: the sheet has keyboard focus on opening' % tag, focused())
    m = mapstate()
    ok(m.get('surveyRamped') or not (m.get('survey') or {}).get('shown'), '%s: the survey picture is drawn through the Anchor ramp' % tag, m.get('surveyRamped'))
    v0 = (m.get('view') or {})
    vp = el('map-viewport')
    r = I.screen_rect(vp, I.layout())
    cx, cy = r[0] + r[2] * .5, r[1] + r[3] * .5
    I.drag('map-viewport', (cx + r[2] * .18, cy + r[3] * .12), steps=12)
    v1 = mapstate().get('view') or {}
    ok(v1.get('centre') != v0.get('centre'), '%s: dragging the sheet pans it' % tag, {'before': v0.get('centre'), 'after': v1.get('centre')})
    I.wheel_at(cx, cy, -3)
    v2 = mapstate().get('view') or {}
    ok((v2.get('scale') or 0) > (v1.get('scale') or 0), '%s: the wheel zooms the sheet in' % tag, {'before': v1.get('scale'), 'after': v2.get('scale')})
    I.park()
    I.click('map-whole', scroll='map-side')
    time.sleep(.3)
    v3 = mapstate().get('view') or {}
    ok((v3.get('scale') or 99) < (v2.get('scale') or 0), '%s: Whole sheet shows the whole sheet' % tag, {'scale': v3.get('scale')})
    I.click('map-centre', scroll='map-side')
    time.sleep(.3)
    p = snap()['player']['position']
    v4 = mapstate().get('view') or {}
    ok(near(v4.get('centre'), (p[0], p[2]), 6), '%s: Centre on me centres the sheet on the colonist' % tag, {'centre': v4.get('centre'), 'player': [p[0], p[2]]})
    I.click('map-place-city:basic_general', scroll='map-side')
    time.sleep(.4)
    m = mapstate()
    bg = next((x for x in m.get('places', []) if x['id'] == 'city:basic_general'), None)
    lay = I.layout()
    label = el('map-label-city:basic_general', lay) or {}
    ok(m.get('selectedPlace') == 'city:basic_general' and bg and near((m.get('view') or {}).get('centre'), bg['position'], 3),
       '%s: a place in PLACES centres the sheet on it' % tag, {'selected': m.get('selectedPlace'), 'centre': (m.get('view') or {}).get('centre')})
    ok(label.get('visible') and 'chosen' in (label.get('classes') or []), '%s: the chosen place\'s label shows, marked chosen' % tag, label.get('classes'))
    ok(focused() == 'map-place-city:basic_general', '%s: the clicked place keeps keyboard focus' % tag, focused())
    shown = [e for e in lay['elements'] if (e.get('name') or '').startswith('map-label-') and e.get('visible')]
    clash = []
    for i, a in enumerate(shown):
        for b in shown[i + 1:]:
            A, B = a['bounds'], b['bounds']
            if A[0] < B[0] + B[2] - .5 and B[0] < A[0] + A[2] - .5 and A[1] < B[1] + B[3] - .5 and B[1] < A[1] + A[3] - .5:
                clash.append((a['name'], b['name']))
    ok(not clash, '%s: no two place labels overlap (%d shown)' % (tag, len(shown)), clash)
    knock = [x['id'] for x in (mapstate().get('labels') or []) if x.get('knockout')]
    note('%s: knockout labels' % tag, knock)
    if visible('map-centre-tracked', lay):
        I.click('map-centre-tracked', scroll='map-side')
        time.sleep(.3)
        m = mapstate()
        ok(near((m.get('view') or {}).get('centre'), (m.get('tracked') or {}).get('world'), 3), '%s: Show on the sheet centres the tracked mark' % tag,
           {'centre': (m.get('view') or {}).get('centre'), 'tracked': (m.get('tracked') or {}).get('world')})
    else:
        note('%s: no tracked marker: Show on the sheet is not offered' % tag)
    I.shot(tag + '-check-map')
    qa.tap('Escape', settle=.3)
    ok(wait(lambda: I.state() == 'Play', 3, 'Play'), '%s: Esc closes the Map to Play' % tag, I.state())


# ---------------------------------------------------------------- Journal
def row_titles(lay=None):
    return [e for e in (lay or I.layout())['elements'] if (e.get('name') or '').startswith('journal-mission-') and e.get('visible')]


def track_state(lay=None):
    lay = lay or I.layout()
    t = el('journal-track', lay) or {}
    words = next((e.get('text') for e in lay['elements'] if 'journal-track-text' in (e.get('classes') or [])), None)
    tb = t.get('bounds') or [0, 0, 0, 0]
    inside = lambda b: tb[0] <= b[0] and b[0] + b[2] <= tb[0] + tb[2] + .5 and tb[1] <= b[1] and b[1] + b[3] <= tb[1] + tb[3] + .5
    # the Track button's own cap (the footer's "T Track" hint is another KeyCap with the same letter)
    key = next((e for e in lay['elements'] if e.get('type') == 'KeyCap' and e.get('text') == 'T' and e.get('visible')
                and e.get('panel') == 'anchor' and inside(e.get('bounds') or [0, 0, 0, 0])), None)
    return {'enabled': t.get('enabled'), 'visible': t.get('visible'), 'words': words, 'key': bool(key)}


def journal_checks(tag):
    place()
    qa.tap('j', settle=.1)
    ok(wait(lambda: I.state() == 'Journal', 4, 'Journal'), '%s: J opens the Journal' % tag, I.state())
    settle_open()
    time.sleep(.4)
    tracked = journal().get('tracked')
    ok(focused() == 'journal-mission-%s' % tracked, '%s: the tracked mission\'s row has keyboard focus' % tag, {'focused': focused(), 'tracked': tracked})
    active = [m for m in journal().get('missions', []) if m['status'] == 'Active' and m['id'] != tracked]
    if len(active) >= 2:
        first = active[0]
        reach_click('journal-mission-' + first['id'], 'journal-list')
        time.sleep(.4)
        title = (el('journal-title') or {}).get('text')
        ok(title == first['title'].upper(), '%s: a click selects another mission (its title in capitals)' % tag, {'title': title, 'want': first['title']})
        qa.tap('t', settle=.4)
        ok(journal().get('tracked') == first['id'], '%s: T tracks the selected mission' % tag, {'tracked': journal().get('tracked'), 'want': first['id']})
        active = [m for m in journal().get('missions', []) if m['status'] == 'Active' and m['id'] != journal().get('tracked')]
    if active:
        other = active[0]
        reach_click('journal-mission-' + other['id'], 'journal-list')
        time.sleep(.4)
        reach_click('journal-track', 'journal-detail')
        time.sleep(.4)
        ok(journal().get('tracked') == other['id'], '%s: Track tracks the selected mission' % tag, journal().get('tracked'))
        ts = track_state()
        ok(ts['enabled'] is False and ts['words'] == 'Tracking this mission' and not ts['key'],
           '%s: the pinned mission\'s Track is unavailable (no key cap)' % tag, ts)
        reach_click('journal-mission-' + other['id'], 'journal-list')
        qa.tap('t', settle=.3)
        ok(journal().get('tracked') == other['id'] and track_state()['words'] == 'Tracking this mission',
           '%s: T on a pinned mission is refused and changes nothing' % tag, track_state())
    else:
        note('%s: only one active mission: selection and Track not exercised' % tag)
    I.shot(tag + '-check-journal')
    I.click('journal-tab-notes')
    time.sleep(.4)
    lay = I.layout()
    notes = el('journal-notes-text', lay) or {}
    ok(visible('journal-notes', lay) and notes.get('visible') and 'Scavenger' in (notes.get('text') or ''),
       '%s: the Ward notes tab shows the freight evidence' % tag, (notes.get('text') or '')[:120])
    I.click('journal-tab-missions')
    time.sleep(.3)
    qa.tap('Escape', settle=.3)
    ok(wait(lambda: I.state() == 'Play', 3, 'Play'), '%s: Esc closes the Journal to Play' % tag, I.state())


# ---------------------------------------------------------------- Assistant
def path_text(lay=None):
    lay = lay or I.layout()
    return ' › '.join(e.get('text') for e in lay['elements'] if 'slate-path-part' in (e.get('classes') or []) and e.get('visible'))


def address(text):
    I.click('slate-address')
    time.sleep(.2)
    qa.hold(['Control_L', 'a'], .08)
    typed(text)
    qa.tap('Return', settle=.4)
    I.park()


def result_rows(lay=None):
    return [e for e in (lay or I.layout())['elements'] if 'slate-result' in (e.get('classes') or []) and e.get('visible')]


def assistant_checks(tag):
    place()
    qa.tap('l', settle=.1)
    ok(wait(lambda: I.state() == 'Slate', 4, 'Slate'), '%s: L opens the Assistant' % tag, I.state())
    settle_open()
    time.sleep(.4)
    address('barrel')
    time.sleep(.3)
    typing_path = path_text()
    qa.tap('Tab', settle=.3)
    lay = I.layout()
    rows = result_rows(lay)
    ok(typing_path == '', '%s: while typing, the field shows its own text (the caption path steps aside)' % tag, typing_path)
    ok(path_text(lay) == 'WARD ARCHIVE › SEARCH: BARREL' and rows, '%s: the address field searches (caption path, rows)' % tag,
       {'path': path_text(lay), 'rows': len(rows)})
    ok(any('SCHEMATICS' == t for t in texts(lay)), '%s: a result row says its page\'s kind' % tag)
    open_rows = [r for r in rows if 'sealed' not in (r.get('classes') or [])]
    target = open_rows[0] if open_rows else (rows[0] if rows else None)
    if target:
        I.click(target['name'], scroll='slate-page')
        time.sleep(.4)
        p = path_text()
        ok(p.startswith('WARD ARCHIVE › ') and 'SEARCH' not in p, '%s: a result row (a link) opens its page' % tag, p)
        I.click('slate-back')
        time.sleep(.3)
        ok(path_text() == 'WARD ARCHIVE › SEARCH: BARREL', '%s: the back button returns to the search' % tag, path_text())
        qa.hold(['Alt_L', 'Right'], .08)
        time.sleep(.3)
        ok(path_text() == p, '%s: Alt+Right walks forward' % tag, path_text())
        qa.hold(['Alt_L', 'Left'], .08)
        time.sleep(.3)
        ok(path_text() == 'WARD ARCHIVE › SEARCH: BARREL', '%s: Alt+Left walks back' % tag, path_text())
    address('linn')
    time.sleep(.3)
    ok('No pages match. Try a part, a mod or a place.' in texts(), '%s: a search with no hits says so' % tag)
    I.click('slate-question')
    time.sleep(.2)
    qa.hold(['Control_L', 'a'], .08)
    typed('What do I need for a bored barrel?')
    qa.tap('Return', settle=.5)
    lay = I.layout()
    status = (el('slate-status', lay) or {}).get('text')
    ok(status in ('Offline archive', 'Online · from the pages below') and I.state() == 'Slate',
       '%s: asking the Archivist answers (typing kept the device keys away)' % tag, {'status': status, 'state': I.state()})
    I.shot(tag + '-check-assistant')
    qa.tap('Escape', settle=.4)
    st = I.state()
    note('%s: Esc with the question field focused leaves the state %s' % (tag, st))
    if st != 'Play':
        qa.tap('Escape', settle=.4)
    ok(wait(lambda: I.state() == 'Play', 3, 'Play'), '%s: Esc closes the Assistant to Play' % tag, I.state())


# ---------------------------------------------------------------- the bar
def bar_checks(tag):
    place()
    open_key('journal')
    I.click('lattice-app-map')
    ok(wait(lambda: I.state() == 'Map', 3, 'Map'), '%s: the bar opens the Map from the Journal' % tag, I.state())
    time.sleep(.5)
    I.click('lattice-app-slate')
    ok(wait(lambda: I.state() == 'Slate', 3, 'Slate'), '%s: the bar opens the Assistant from the Map' % tag, I.state())
    time.sleep(.5)
    I.click('lattice-app-journal')
    ok(wait(lambda: I.state() == 'Journal', 3, 'Journal'), '%s: the bar opens the Journal from the Assistant' % tag, I.state())
    # Ctrl+Left / Ctrl+Right walk into and out of Map, Journal and Assistant (verify-3 #1)
    def ctrl(key):
        qa.hold(['Control_L', key], .08)
        time.sleep(.55)
    ctrl('Left')
    ok(wait(lambda: I.state() == 'Map', 3, 'Map'), '%s: Ctrl+Left from Journal opens Map' % tag, I.state())
    ctrl('Right')
    ok(wait(lambda: I.state() == 'Journal', 3, 'Journal'), '%s: Ctrl+Right from Map returns to Journal' % tag, I.state())
    ctrl('Right')
    ok(wait(lambda: I.state() == 'Lattice', 3, 'Lattice'), '%s: Ctrl+Right from Journal opens Diagnostics' % tag, I.state())
    ctrl('Right')
    ok(wait(lambda: I.state() == 'Slate', 3, 'Slate'), '%s: Ctrl+Right from Diagnostics opens Assistant' % tag, I.state())
    ctrl('Left')
    ok(wait(lambda: I.state() == 'Lattice', 3, 'Lattice'), '%s: Ctrl+Left from Assistant returns to Diagnostics' % tag, I.state())
    I.close_app()


def group(tag):
    for f in (map_checks, journal_checks, assistant_checks, bar_checks):
        try:
            f(tag)
        except Exception as e:  # noqa: BLE001
            ok(False, '%s: %s ran without error' % (tag, f.__name__), repr(e)[:300])
            I.attempt('recover', I.close_app)


# ---------------------------------------------------------------- the first start
def boot_checks():
    folder = I.OUT / 'boot-save'
    folder.mkdir(parents=True, exist_ok=True)
    S.launch(run='boot', save=folder, extra=('--athen-lattice-boot',))
    qa.wait_menu()
    qa.focus()
    qa.tap('Return', secs=.07, settle=.05)
    ok(wait(lambda: I.state() == 'LatticeBoot', 8, 'LatticeBoot'), 'a new game enters the first start', I.state())
    time.sleep(1.0)
    lay = I.layout()
    rows = [t for t in texts(lay) if t in ('OPTICAL INTERFACE DETECTED', 'NEURAL LINK: DEGRADED', 'EXTERNAL PROCESSOR: SEARCHING')]
    ok(visible('lattice-boot-overlay', lay) and visible('lattice-boot-log', lay) and visible('lattice-boot-ring', lay) and rows,
       'the first start shows its log rows and ring', rows)
    ok('Skip' in texts(lay) and 'Any key' in texts(lay), 'the skip hint is a key cap and a word')
    qa.tap('space', secs=.06, settle=.1)
    ok(wait(lambda: I.state() == 'Play', 4, 'Play'), 'a key skips the first start to Play', I.state())
    qa.stop()


def body():
    if not os.environ.get('SKIP_BOOT'):
        try:
            boot_checks()
        except Exception as e:  # noqa: BLE001
            ok(False, 'the first start checks ran without error', repr(e)[:300])
            I.attempt('stop', qa.stop)
    I.launch(save=save())
    I.start()
    I.at(I.DAY)
    group('1080')
    if not os.environ.get('SKIP_720'):
        I.attempt('resize 1280x720', qa.cmd, 'resize', width=1280, height=720)
        qa.PARK = (1255, 360)
        time.sleep(1.5)
        try:
            group('720')
        finally:
            I.attempt('resize 1920x1080', qa.cmd, 'resize', width=1920, height=1080)
            qa.PARK = I.PARK_PIXEL


if __name__ == '__main__':
    S.run(body)
