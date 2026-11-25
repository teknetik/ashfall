"""Native captures and checks of the Ashfall start menu (24 Nov 2026, art/ashfall_interface_20261124/menu).

Three launches of the working development build on the QA display, real keys and pointer for every verb:
  run         no save: Start Game focused, 1920x1080 and 1280x720, Settings opened from the menu, Reduced Motion
              switched on there (the painting's drift must stop), back to the menu, Return starts a new game.
  run-return  the fixture save, exactly what every other native check does first (showcase_qa.start: wait for the
              menu, Return, Play): Return must continue the saved game.
  run-save    the fixture save: Continue focused with its summary, a real pointer move over Settings moves focus,
              1280x720, New Game opens the confirmation (Keep my save focused) at both sizes, Escape returns to the
              actions with New Game focused, Tab to Continue and Return continues.
Captures (PNG plus -layout.json) in <out>/<run>; contact sheet <out>/contact-menu.png; report.json in <out>.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh menu unity/tools/capture_main_menu_native.py
"""
import time
from pathlib import Path

import interface_qa as I
from interface_qa import S, qa, ok, note

NAMES = []
PARK = {1920: (1915, 540), 1280: (1275, 360)}


def focused():
    return (S.snap().get('session') or {}).get('focused')


def state():
    return qa.state()


def shot(name, **meta):
    I.shot(name, **meta)
    NAMES.append(str(qa.RUN.name + '/' + name))


def resize(w, h):
    qa.cmd('resize', width=w, height=h)
    qa.PARK = PARK[w]
    S.wait_for(lambda: (S.snap()['width'], S.snap()['height']) == (w, h), 6, what='resize')
    time.sleep(1.2)
    return ok((S.snap()['width'], S.snap()['height']) == (w, h), 'window is %dx%d' % (w, h), [S.snap()['width'], S.snap()['height']])


def element(name, lay=None):
    return qa.el(lay or qa.ui(), name) or {}


def window_point(name, lay=None):
    """Window pixel at the centre of a startup element (panel units scaled by startup-screen, the full-panel element
    shown on the menu)."""
    lay = lay or qa.ui()
    e, screen = element(name, lay), element('startup-screen', lay)
    sx, sy = lay['width'] / screen['bounds'][2], lay['height'] / screen['bounds'][3]
    x, y, w, h = e['bounds']
    return (x + w / 2) * sx, (y + h / 2) * sy


def pointer_to(x, y):
    from Xlib import X
    from Xlib.ext import xtest
    d = qa.focus(center=False)
    o = d.screen().root.translate_coords(qa.window(), 0, 0)
    for k in range(6, 0, -1):  # a short real movement ending on the point
        xtest.fake_input(d, X.MotionNotify, x=o.x + int(x) + 4 * k, y=o.y + int(y))
        d.sync()
        time.sleep(.03)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(x), y=o.y + int(y))
    d.sync()
    time.sleep(.3)


def art_changed(a, b, box=(0.55, 0.05, 0.95, 0.45)):
    """Mean absolute difference (0-255) between two captures in a box of the painting (sky, ring, tree)."""
    from PIL import Image, ImageChops, ImageStat
    pa, pb = qa.RUN / (a + '.png'), qa.RUN / (b + '.png')
    with Image.open(pa) as ia, Image.open(pb) as ib:
        w, h = ia.size
        crop = tuple(round(v * s) for v, s in zip(box, (w, h, w, h)))
        diff = ImageChops.difference(ia.convert('RGB').crop(crop), ib.convert('RGB').crop(crop))
        return sum(ImageStat.Stat(diff).mean) / 3


def menu_ready(label):
    qa.wait_menu()
    qa.PARK = PARK[1920]
    qa.focus()
    time.sleep(1.5)  # arrival (0.3 s) and focus transitions
    ok(state() == 'MainMenu', label + ': main menu open', state())


def log_clean(label):
    errs = S.errors()
    bad = [e['text'][:200] for e in errs if 'Exception' in e['text'] or 'factory' in e['text'].lower()
           or 'StartupMenu' in e['text'] or 'Wordmark' in e['text'] or 'Unable to' in e['text']]
    ok(not bad, label + ': no exceptions or UXML errors in Player.log', bad[:6])
    log = (qa.RUN / 'Player.log').read_text(errors='replace')
    ok('has no registered factory' not in log and 'Unknown element' not in log, label + ': custom menu elements resolved')


def common_layout_checks(label, lay):
    wm = element('startup-wordmark', lay)
    ok(wm.get('visible') and abs((wm.get('bounds') or [0, 0, 0, 0])[2] - 440) < 2, label + ': wordmark element 440 wide',
       wm.get('bounds'))
    ok(not element('hud', lay).get('visible'), label + ': HUD hidden on the menu')
    for name in ('startup-backdrop', 'startup-shade', 'startup-location', 'startup-hints', 'startup-build'):
        ok(element(name, lay).get('visible'), '%s: %s shown' % (label, name))
    build = element('startup-build', lay).get('text', '')
    ok(build.startswith('BUILD '), label + ': build label from the player version', build)


def run_no_save():
    empty = I.OUT / 'save-empty'
    empty.mkdir(parents=True, exist_ok=True)
    for f in empty.glob('*'):
        f.unlink()
    I.launch(save=empty, run='run')
    menu_ready('no save')
    ok(focused() == 'start-game', 'no save: Start Game focused', focused())
    lay = qa.ui()
    ok(not element('continue-game', lay).get('visible'), 'no save: Continue hidden')
    ok(element('start-game-label', lay).get('text') == 'START GAME', 'no save: label in capitals',
       element('start-game-label', lay).get('text'))
    common_layout_checks('no save', lay)
    shot('a1-nosave-1920x1080')
    time.sleep(3)
    shot('a2-nosave-1920x1080-3s-later')
    drift = art_changed('a1-nosave-1920x1080', 'a2-nosave-1920x1080-3s-later')
    ok(drift > 0.3, 'painting drifts slowly (Reduced Motion off)', round(drift, 2))
    if resize(1280, 720):
        shot('a3-nosave-1280x720')
    resize(1920, 1080)

    qa.activate('startup-settings')
    ok(S.wait_for(lambda: state() == 'Settings', 4, what='settings'), 'Settings opens from the menu with Return', state())
    time.sleep(.8)
    shot('a4-settings-1920x1080')
    before = bool(S.snap()['session']['reducedMotion'])
    qa.activate('settings-reduced-motion')
    rm = bool(S.snap()['session']['reducedMotion'])
    ok(rm != before, 'Reduced Motion switched in Settings', [before, rm])
    if not rm:
        qa.activate('settings-reduced-motion')
    qa.tap('Escape', settle=.6)
    ok(S.wait_for(lambda: state() == 'MainMenu', 4, what='menu'), 'Escape returns to the menu', state())
    time.sleep(1.0)
    ok(focused() == 'start-game', 'focus back on Start Game', focused())
    shot('a5-reduced-1920x1080')
    time.sleep(3)
    shot('a6-reduced-1920x1080-3s-later')
    still = art_changed('a5-reduced-1920x1080', 'a6-reduced-1920x1080-3s-later')
    ok(still < 0.3, 'painting still with Reduced Motion on', round(still, 2))

    qa.tap('Return', settle=.4)
    ok(S.wait_for(lambda: state() == 'Play', 60, what='Play'), 'Return on Start Game starts a new game', state())
    time.sleep(1.5)
    lay = qa.ui()
    ok(not element('startup-screen', lay).get('visible'), 'menu gone after start')
    shot('a7-started-new-game')
    log_clean('no save')
    S.stop()


def run_return_first():
    I.launch(run='run-return')
    S.start()  # wait for the menu, Return, Play: the opening of every native check
    ok(state() == 'Play', 'fixture save: Return on the opened menu continues the game', state())
    shot('b1-continued-by-return')
    log_clean('return first')
    S.stop()


def run_save():
    I.launch(run='run-save')
    menu_ready('save')
    ok(focused() == 'continue-game', 'save: Continue focused', focused())
    lay = qa.ui()
    summary = element('continue-summary', lay).get('text', '')
    ok(bool(summary), 'save: Continue summary shown', summary)
    ok(element('start-game-label', lay).get('text') == 'NEW GAME', 'save: New Game label in capitals',
       element('start-game-label', lay).get('text'))
    common_layout_checks('save', lay)
    shot('c1-save-1920x1080')

    pointer_to(*window_point('startup-settings'))
    ok(S.wait_for(lambda: focused() == 'startup-settings', 2, what='hover focus'), 'pointer over Settings moves focus there',
       focused())
    shot('c2-hover-settings-1920x1080')
    pointer_to(*PARK[1920])
    qa.focus_ui('continue-game')

    if resize(1280, 720):
        qa.focus_ui('continue-game')
        time.sleep(.4)
        shot('c3-save-1280x720')
    resize(1920, 1080)

    qa.activate('start-game')
    ok(S.wait_for(lambda: element('new-game-confirm').get('visible'), 3, what='confirm'), 'New Game asks before replacing the save')
    time.sleep(.8)
    ok(focused() == 'cancel-new-game', 'Keep my save focused', focused())
    shot('c4-confirm-1920x1080')
    if resize(1280, 720):
        qa.focus_ui('cancel-new-game')
        time.sleep(.4)
        shot('c5-confirm-1280x720')
    resize(1920, 1080)
    qa.tap('Escape', settle=.5)
    lay = qa.ui()
    ok(not element('new-game-confirm', lay).get('visible') and element('startup-actions', lay).get('visible'),
       'Escape closes the confirmation')
    ok(focused() == 'start-game', 'focus back on New Game', focused())
    qa.focus_ui('continue-game')
    qa.tap('Return', settle=.4)
    ok(S.wait_for(lambda: state() == 'Play', 60, what='Play'), 'Return on Continue continues', state())
    time.sleep(1.0)
    shot('c6-continued')
    log_clean('save')
    S.stop()


def body():
    S.report.setdefault('manifest', [])
    S.report.setdefault('couldNot', [])
    for label, fn in (('no save', run_no_save), ('return first', run_return_first), ('save', run_save)):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - record, stop that player, carry on with the next run
            ok(False, label + ': run completed', '%s: %s' % (type(e).__name__, e))
            try:
                S.cap(label.replace(' ', '-') + '-error')
            except Exception:  # noqa: BLE001
                pass
            S.stop()
    paths = [I.OUT / n for n in NAMES]
    try:
        from compare_sheet import contact_sheet
        note('contact sheet', str(contact_sheet([Path(str(p) + '.png') for p in paths], I.OUT / 'contact-menu.png',
                                                 title='Ashfall start menu')))
    except Exception as e:  # noqa: BLE001
        note('contact sheet failed', str(e))


if __name__ == '__main__':
    S.run(body)
