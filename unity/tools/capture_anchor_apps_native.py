"""Frames of the Anchor's Map, Journal and Assistant and of the first start (25 Nov 2026; owner: the applications task,
art/ashfall_interface_20261124/evidence/match-reference/final/a3-apps/README.md; targets boards/apps).

First person, with the fixture kit plus a save that gives every screen data: Berms sites discovered and a knock-down
cross on the map, the home leased (Home on the sheet), the freight notebook, sketch and manifest found (Ward notes with
evidence and the stamp question). Captures, each with its layout JSON and <name>-anchor.json (corners, panel size) for
the rectifier (evidence/match-reference/final/pages/tools/rectify.py):
  <tag>-map-berms        Map in the Outer Berms, the sheet focused (board map-1)
  <tag>-journal          Journal opened: the tracked mission selected and focused (journal-1)
  <tag>-assistant-page   Assistant: an open schematic and the Archivist's answer (assistant-1)
for tag 1300, 2030, 1300-720 (1280 x 720) and 1300-large (Larger Text); and at 13:00 only:
  1300-map-place         Map at the Ward's scale, a place chosen in PLACES and focused (map-2)
  1300-map-whole         the whole sheet (F) (map-3)
  1300-journal-pinned    Track pressed: the mission pinned, Track unavailable (journal-2)
  1300-journal-complete  a completed mission selected (journal-6)
  1300-journal-notes     Ward notes (journal-3)
  1300-assistant-index   the first open: the archive index (assistant-2)
  1300-assistant-search  a search with results; a sealed page among them (assistant-3)
  1300-assistant-sealed  a sealed schematic (assistant-4)
  1300-assistant-none    a search with no results (assistant-6)
and the first start, in a fresh game launched with --athen-lattice-boot (third person at the spawn, as the boards):
  boot-early             about 1.2 s in (boot-1)
  boot-complete          every line and the module lines (boot-2)
  boot-reduced-larger    Reduced Motion and Larger Text (boot-3)

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/capture_anchor_apps_native.py
     [ONLY=boot,1300,2030,720,large] [STREET=basic_general] [BERMS=checkpoint_firingline]
"""
import json
import os
import time

import interface_qa as I
from interface_qa import S, qa, note

STREET = os.environ.get('STREET', 'basic_general')
BERMS = os.environ.get('BERMS', 'checkpoint_firingline')
ONLY = set((os.environ.get('ONLY') or 'boot,1300,2030,720,large').split(','))
SITES = ['site:scavenger_s_camp', 'site:the_cinderline', 'site:northgate_scrap', 'site:machine_depot', 'site:scrapper_camp',
         'site:caravan_ambush', 'site:relay_knoll', 'site:wash_scrapyard']
FLAGS = ['home_leased', 'freight:page', 'freight:sketch', 'freight:manifest']
QUESTION = 'What do I need for a bored barrel?'


def save():
    """The fixture plus map discoveries, a knock-down, the home lease and the freight evidence (quiet: no dev notices)."""
    folder = I.fixture_save(flags=FLAGS)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    s['map'] = {'discovered': SITES, 'downed': True, 'downedX': -118.0, 'downedZ': -22.0}
    path.write_text(json.dumps(s, indent=1))
    return folder


def anchor_block():
    try:
        a = S.snap().get('anchor') or {}
        return {k: a.get(k) for k in ('phase', 'corners', 'panelSize', 'textureSize', 'surfaceShown', 'pointerAccepted')}
    except Exception as e:  # noqa: BLE001
        return {'error': str(e)}


def shot(name, **meta):
    a = anchor_block()
    c = I.shot(name, anchor=a, **meta)
    (qa.RUN / (name + '-anchor.json')).write_text(json.dumps(a, indent=1))
    return c


def settle_open(timeout=3):
    return S.wait_for(lambda: (S.snap().get('anchor') or {}).get('phase') == 'Open', timeout, what='Anchor open')


def place(landmark):
    I.close_app()
    I.holster()
    I.follow(landmark)
    I.first_person()
    time.sleep(1.0)


def open_app(name):
    I.open_app(name, settle=1.0)
    settle_open()
    time.sleep(.3)


def typed(text):
    """Real keys; capitals and "?" with Shift held a moment before the key (one held press arrived as lower case)."""
    shifted = {'?': 'slash'}
    for ch in text:
        key = {' ': 'space', '/': 'slash', "'": 'apostrophe', '.': 'period', ',': 'comma'}.get(ch, ch)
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


def address(text):
    I.click('slate-address')
    time.sleep(.2)
    qa.hold(['Control_L', 'a'], .08)
    typed(text)
    qa.tap('Return', settle=.4)


def ask(question):
    I.click('slate-question')
    time.sleep(.2)
    qa.hold(['Control_L', 'a'], .08)
    typed(question)
    qa.tap('Return', settle=.5)


def first_result(sealed=False, kind=None):
    lay = I.layout()
    for e in lay['elements']:
        cls = e.get('classes') or []
        if 'slate-result' in cls and e.get('visible') and (('sealed' in cls) == sealed) and (kind is None or 'slate-kind-' + kind in cls):
            return e['name']
    return None


def map_screens(tag, extra):
    I.attempt(tag + ' berms place', place, BERMS)
    open_app('map')
    shot(tag + '-map-berms')
    (qa.RUN / (tag + '-map-berms-map.json')).write_text(json.dumps(S.snap().get('map'), indent=1))
    if extra:
        I.close_app()
        I.attempt(tag + ' street place', place, STREET)
        open_app('map')
        I.attempt(tag + ' choose a place', I.click, 'map-place-city:basic_general', scroll='map-side')
        time.sleep(.6)
        shot(tag + '-map-place', note='Basic General chosen in PLACES (focused)')
        qa.tap('Escape', settle=.2) if I.state() != 'Map' else None
        I.attempt(tag + ' focus the sheet', I.click, 'map-viewport')
        qa.tap('f', settle=.5)
        shot(tag + '-map-whole', note='F: the whole sheet')
    I.close_app()


def journal_screens(tag, extra):
    I.attempt(tag + ' street place', place, STREET)
    open_app('journal')
    shot(tag + '-journal')
    if extra:
        # a click on the selected row first: keys reach the workspace once it has been clicked (T straight after J did
        # not track in apps-cap4; the check presses T after a click)
        tracked = (S.snap().get('journal') or {}).get('tracked')
        I.attempt(tag + ' click the tracked row', I.click, 'journal-mission-%s' % tracked, scroll='journal-list')
        time.sleep(.3)
        qa.tap('t', settle=.5)
        I.attempt(tag + ' detail to its end', I.wheel, 'journal-detail', 12)
        I.park()
        time.sleep(.3)
        shot(tag + '-journal-pinned', note='T: the selected mission pinned; the detail scrolled to its end')
        done = [m['id'] for m in (S.snap().get('journal') or {}).get('missions', []) if m.get('status') == 'Complete']
        if done:
            I.attempt(tag + ' list to its end', I.wheel, 'journal-list', 12)
            I.park()
            time.sleep(.3)
            I.attempt(tag + ' select a completed mission', I.click, 'journal-mission-' + done[0], scroll='journal-list')
            time.sleep(.5)
            shot(tag + '-journal-complete', note=done[0])
        I.attempt(tag + ' Ward notes', I.click, 'journal-tab-notes')
        time.sleep(.5)
        I.attempt(tag + ' the stamp question', I.click, 'journal-freight-stamp', scroll='journal-notes')
        time.sleep(.4)
        shot(tag + '-journal-notes')
    I.close_app()


def assistant_screens(tag, extra):
    I.attempt(tag + ' street place', place, STREET)
    open_app('assistant')
    if extra:
        I.attempt(tag + ' index', I.click, 'slate-home')
        time.sleep(.5)
        shot(tag + '-assistant-index')
    I.attempt(tag + ' search barrel', address, 'barrel')
    if extra:
        shot(tag + '-assistant-search')
        sealed = first_result(sealed=True)
        if sealed:
            I.attempt(tag + ' open the sealed row', I.click, sealed, scroll='slate-page')
            time.sleep(.5)
            shot(tag + '-assistant-sealed', note=sealed)
            I.attempt(tag + ' back', qa.hold, ['Alt_L', 'Left'], .08)
            time.sleep(.4)
    row = first_result(sealed=False, kind='recipe') or first_result(sealed=False)
    if row:
        I.attempt(tag + ' open a schematic', I.click, row, scroll='slate-page')
        time.sleep(.5)
    I.attempt(tag + ' ask', ask, QUESTION)
    I.park()
    shot(tag + '-assistant-page', note=row)
    if extra:
        I.attempt(tag + ' search linn', address, 'linn')
        I.park()
        shot(tag + '-assistant-none')
    I.close_app()


def all_screens(tag, extra):
    for f in (map_screens, journal_screens, assistant_screens):
        I.attempt('%s %s' % (tag, f.__name__), f, tag, extra)
    I.attempt(tag + ' close', I.close_app)


def larger():
    qa.cmd('largeText', on=True)
    time.sleep(1.0)
    try:
        all_screens('1300-large', False)
    finally:
        qa.cmd('largeText', on=False)
        time.sleep(.6)


def small_window():
    I.attempt('resize 1280x720', qa.cmd, 'resize', width=1280, height=720)
    qa.PARK = (1255, 360)
    time.sleep(1.5)
    try:
        all_screens('1300-720', False)
    finally:
        I.attempt('resize 1920x1080', qa.cmd, 'resize', width=1920, height=1080)
        qa.PARK = I.PARK_PIXEL
        time.sleep(1.5)


# ---------------------------------------------------------------- the first start
def boot_run(run, reduced_larger):
    folder = I.OUT / ('boot-save-' + run)
    folder.mkdir(parents=True, exist_ok=True)
    S.report.setdefault('couldNot', [])
    S.report.setdefault('manifest', [])
    S.launch(run=run, save=folder, extra=('--athen-lattice-boot',))
    qa.wait_menu()
    qa.focus()
    if reduced_larger:
        qa.cmd('largeText', on=True)
        I.attempt('settings from the menu', qa.activate, 'startup-settings')
        time.sleep(.6)
        I.attempt('reduced motion', qa.activate, 'settings-reduced-motion')
        time.sleep(.3)
        qa.tap('Escape', settle=.6)
    qa.tap('Return', secs=.07, settle=.05)
    t0 = time.monotonic()
    S.wait_for(lambda: I.state() == 'LatticeBoot', 8, step=.05, what='LatticeBoot')
    if reduced_larger:
        # Reduced Motion ends the first start at 1.0 s: capture at once (no settle)
        time.sleep(.15)
        I.snap_now('boot-reduced-larger')
        try:
            I.wait_png('boot-reduced-larger', 15)
        except Exception as e:  # noqa: BLE001
            I.couldnt('boot-reduced-larger capture', e)
        S.report['manifest'].append({'name': 'boot-reduced-larger', 'reducedMotion': (S.snap().get('session') or {}).get('reducedMotion')})
    else:
        time.sleep(max(0, 1.2 - (time.monotonic() - t0)))
        I.snap_now('boot-early')
        time.sleep(max(0, 3.0 - (time.monotonic() - t0)))
        I.snap_now('boot-complete')
        try:
            I.wait_png('boot-complete', 15)
        except Exception as e:  # noqa: BLE001
            I.couldnt('boot-complete capture', e)
        S.report['manifest'] += [{'name': 'boot-early'}, {'name': 'boot-complete'}]
    S.wait_for(lambda: I.state() == 'Play', 10, what='Play after the boot')
    qa.stop()


def body():
    if 'boot' in ONLY:
        I.attempt('first start', boot_run, 'boot', False)
        I.attempt('first start, reduced and larger', boot_run, 'boot-rl', True)
    if not ({'1300', '2030', '720', 'large'} & ONLY):
        return
    I.launch(save=save())
    I.start()
    for hour, tag in ((I.DAY, '1300'), (I.NIGHT, '2030')):
        if tag not in ONLY:
            continue
        I.at(hour)
        all_screens(tag, tag == '1300')
    I.at(I.DAY)
    if 'large' in ONLY:
        I.attempt('Larger Text', larger)
    if '720' in ONLY:
        small_window()
    names = [r['name'] for r in S.report['manifest'] if r.get('name')]
    I.attempt('contact sheet', lambda: note('contact sheet', str(I.contact(names, 'contact.png', title='Anchor applications'))))
    note('could not do %d step(s)' % len(S.report.get('couldNot', [])), [c['step'] for c in S.report.get('couldNot', [])][:30])


if __name__ == '__main__':
    S.run(body)
