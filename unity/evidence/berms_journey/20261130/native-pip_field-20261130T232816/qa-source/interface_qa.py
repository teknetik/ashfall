"""Helpers for the Ashfall interface native checks (24 Nov 2026), on top of showcase_qa and the real-input harness
(unity/evidence/gameplay-v2/20260930-reqa2/qa.py). The harness rule holds: the bridge observes and positions, real X11
keys and pointer do every verb.

  import interface_qa as I
  I.launch(); I.start(); I.day(); I.first_person(); I.open_app('inventory'); I.click('inv-medkit'); I.shot('01-pack')

What it adds:
  * fixture_save(): the showcase kit (rifle primary, pistol secondary, armour) plus the carry mounts that since 22 Nov
    2026 a draw needs: webbing belt with holster, med pouch and cell pouch, and the rifle sling.
  * first_person() / third_person(): cameraBoom, confirmed by snapshot.camera.firstPerson.
  * open_app(name) / close_app(): real keys (Tab, F1, J, M, L; Escape), waiting on session.state.
  * day() / night() / at(hour): clock set and paused; set_interface('full'|'adaptive'); reduced_motion(on).
  * armed(slot, weapon) / holster(): real 1 / 2, confirmed by snapshot.combat.
  * pointer helpers that work on the projected Anchor surface: an element hosted there carries "panel":"anchor",
    "screen":[x,y,w,h] in window pixels and "screenCenter":[x,y] in ui-layout.json (ARCHITECTURE.md 3.6); click(),
    double_click(), drag() and wheel() use screenCenter when present and otherwise map the element's panel bounds to
    window pixels through the full-panel element "hud" (HUD elements).
  * crop() and region_stats() on captures (Pillow, via compare_sheet).
  * tune(key, value) -> bridge dev.anchor.set; tuning_dump().
  * attempt(label, fn, ...): runs a step and records it under report['couldNot'] instead of failing the run.

Output folder: argv[1], else ATHEN_OUT, else art/ashfall_interface_20261124/evidence/native/<script name>.
Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/<script>.py
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if len(sys.argv) < 2 and not os.environ.get('ATHEN_OUT'):
    os.environ['ATHEN_OUT'] = str(ROOT / 'art/ashfall_interface_20261124/evidence/native' / Path(sys.argv[0] or 'interface').stem)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import showcase_qa as S  # noqa: E402
from showcase_qa import qa, ok, note  # noqa: E402
import compare_sheet as C  # noqa: E402

OUT = S.OUT
PISTOL, RIFLE = 'weapon_scrap_pistol', 'weapon_field_rifle'
WEAPON_KEY = {PISTOL: '2', RIFLE: '1'}
# Personal applications: key and the CityState it lands in (GameSession.HandleDeviceShortcut).
APPS = {
    'inventory': ('Tab', 'Inventory'), 'pack': ('Tab', 'Inventory'),
    'diagnostics': ('F1', 'Lattice'), 'device': ('F1', 'Lattice'), 'lattice': ('F1', 'Lattice'),
    'journal': ('j', 'Journal'),
    'map': ('m', 'Map'),
    'assistant': ('l', 'Slate'), 'slate': ('l', 'Slate'),
}
PERSONAL_STATES = {'Inventory', 'Lattice', 'Journal', 'Map', 'Slate'}
THIRD_PERSON_BOOM = 4.2  # FollowCamera default
DAY, NIGHT = 13.0, 20.5
PARK_PIXEL = (1915, 540)  # where the pointer rests between clicks (window pixels): right edge, mid height


class PointerError(AssertionError):
    pass


def snap():
    return S.snap()


def state():
    return qa.state()


def hour_tag(hour):
    """13 -> '1300', 20.5 -> '2030'."""
    h = int(hour)
    return '%02d%02d' % (h, round((hour - h) * 60))


# ---------------------------------------------------------------- fixture, launch, run bookkeeping
def fixture_save(folder=None, extra_items=(), flags=(), equipped_extra=(), modifications_extra=()):
    """showcase_qa.kit_save plus the carry mounts both weapons need to draw: the webbing belt (holster, med pouch, cell
    pouch in sockets 0-2) and the rifle sling (slot 'sling', item 'rifle_sling', as check_next_level_enemies.py)."""
    folder = Path(folder or OUT / 'save')
    S.kit_save(folder, flags=flags, extra_items=extra_items)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    ch = s['character']
    have = {e['slot'] for e in ch['equipped']}
    for slot, item in [('belt', 'webbing_belt'), ('sling', 'rifle_sling')] + list(equipped_extra):
        if slot not in have:
            ch['equipped'].append({'slot': slot, 'itemId': item})
    ch['modifications'] = [{'slot': 'belt', 'socketIndex': 0, 'itemId': 'belt_holster'},
                           {'slot': 'belt', 'socketIndex': 1, 'itemId': 'belt_med_pouch'},
                           {'slot': 'belt', 'socketIndex': 2, 'itemId': 'belt_cell_pouch'}] + list(modifications_extra)
    path.write_text(json.dumps(s, indent=1))
    return folder


def launch(save=None, extra=(), run='run'):
    """Private run folder, config and HOME; the fixture save unless another save folder is given."""
    S.report.setdefault('couldNot', [])
    S.report.setdefault('manifest', [])
    return S.launch(run=run, save=save or fixture_save(), extra=extra)


def start():
    S.start()
    qa.PARK = PARK_PIXEL


def couldnt(label, detail=None):
    """Record a step that could not be done (not a failed check)."""
    S.report.setdefault('couldNot', []).append({'step': label, 'detail': None if detail is None else str(detail)[:600]})
    note('could not: ' + label, None if detail is None else str(detail)[:300])
    S.save_report()


def attempt(label, fn, *args, **kw):
    """Run fn; on any error record it under couldNot, release keys, and return None."""
    try:
        return fn(*args, **kw)
    except Exception as e:  # noqa: BLE001
        couldnt(label, '%s: %s' % (type(e).__name__, e))
        S.report.setdefault('tracebacks', []).append({'step': label, 'traceback': traceback.format_exc()[-2000:]})
        try:
            qa.release_all()
        except Exception:  # noqa: BLE001
            pass
        return None


def describe():
    """The state worth recording beside a capture."""
    s = snap()
    c = s.get('combat') or {}
    cam = s.get('camera') or {}
    sess = s.get('session') or {}
    return dict(state=sess.get('state'), reducedMotion=sess.get('reducedMotion'), firstPerson=cam.get('firstPerson'),
                boom=cam.get('boom'), yaw=cam.get('yaw'), pitch=cam.get('pitch'), armed=c.get('Armed'),
                weaponId=c.get('weaponId'), viewModelVisible=c.get('viewModelVisible'),
                cursor=(s.get('cursor') or {}).get('lockState'), wrist=(s.get('lattice') or {}).get('wrist'),
                hud={k: (s.get('hud') or {}).get(k) for k in ('interfaceMode', 'hidden', 'opacity')},
                width=s.get('width'), height=s.get('height'), frame=s.get('frame'))


def shot(name, layout=True, **meta):
    """Capture (PNG plus layout JSON) and add a manifest row with the state at that moment. None when it failed."""
    try:
        info = describe()
    except Exception as e:  # noqa: BLE001
        info = {'describeError': str(e)}
    c = S.cap(name, layout=layout)
    row = dict(info)
    row.update(meta)
    row.update(name=name, file=str(qa.RUN / (name + '.png')), captured=bool(c), utc=time.strftime('%H:%M:%S'))
    S.report.setdefault('manifest', []).append(row)
    S.save_report()
    if not c:
        couldnt('capture ' + name)
    return c


def snap_now(name):
    """A capture request sent without waiting for frames to settle (for timed moments). Returns the send time."""
    t = time.monotonic()
    (qa.RUN / (name + '.png')).unlink(missing_ok=True)
    qa.cmd('capture', name=name, settle=0)
    return t


def wait_png(name, timeout=15):
    from PIL import Image
    path = qa.RUN / (name + '.png')
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            with Image.open(path) as im:
                im.load()
                return path
        except (FileNotFoundError, OSError, SyntaxError):
            time.sleep(.1)
    raise TimeoutError('capture ' + name)


# ---------------------------------------------------------------- camera and clock
def first_person(timeout=4):
    """Boom 0 on the follow camera; True once snapshot.camera.firstPerson says so."""
    if (snap().get('camera') or {}).get('firstPerson'):
        return True
    qa.cmd('cameraBoom', boom=0.0)
    return bool(S.wait_for(lambda: snap()['camera']['firstPerson'], timeout, what='first person'))


def third_person(boom=THIRD_PERSON_BOOM, timeout=4):
    qa.cmd('cameraBoom', boom=float(boom))
    return bool(S.wait_for(lambda: not snap()['camera']['firstPerson'], timeout, what='third person'))


def follow(landmark=None, yaw=None, pitch=None):
    """Optionally teleport to a landmark, return to the follow camera, and aim it."""
    if landmark:
        qa.goto(landmark)
    qa.view('follow')
    if yaw is not None:
        qa.yaw(yaw)
    if pitch is not None:
        qa.pitch(pitch)


def at(hour, pause=True):
    S.time_set(hour, pause)


def day():
    at(DAY)


def night():
    at(NIGHT)


def set_interface(mode):
    """'full' or 'adaptive' through the bridge (saved under the QA prefix); True when the HUD reports it."""
    qa.cmd('interfaceMode', mode=mode)
    return bool(S.wait_for(lambda: (snap().get('hud') or {}).get('interfaceMode') == mode, 3, what='interface ' + mode))


def reduced_motion(on):
    """Reduced Motion through the pause menu with real keys (no bridge command exists). True when the session reports it."""
    if bool((snap().get('session') or {}).get('reducedMotion')) == bool(on):
        return True
    close_app()
    if state() != 'Play':
        raise RuntimeError('reduced_motion needs Play, state is %s' % state())
    qa.tap('Escape', settle=.5)
    try:
        qa.activate('reduced-motion')
    finally:
        if state() != 'Play':
            qa.tap('Escape', settle=.6)
    return bool(S.wait_for(lambda: bool(snap()['session']['reducedMotion']) == bool(on), 3, what='reduced motion'))


# ---------------------------------------------------------------- weapons
def armed(slot, weapon, tries=4):
    """Draw with the real key until snapshot.combat reports weapon drawn (slot '1' rifle, '2' pistol)."""
    for _ in range(tries):
        c = snap()['combat']
        if c.get('Armed') and c.get('weaponId') == weapon:
            return True
        qa.tap(slot, settle=.2)
        if S.wait_for(lambda: snap()['combat'].get('Armed') and snap()['combat'].get('weaponId') == weapon, 1.5, what='draw'):
            return True
    c = snap()['combat']
    return bool(c.get('Armed') and c.get('weaponId') == weapon)


def holster(tries=3):
    """Put the drawn weapon away by pressing its own key again. True when unarmed."""
    for _ in range(tries):
        c = snap()['combat']
        if not c.get('Armed'):
            return True
        qa.tap(WEAPON_KEY.get(c.get('weaponId'), '2'), settle=.2)
        S.wait_for(lambda: not snap()['combat'].get('Armed'), 1.5, what='holster')
    return not snap()['combat'].get('Armed')


# ---------------------------------------------------------------- personal applications
def open_app(name, settle=.5, timeout=4):
    """Open a personal application with its real key from Play (or switch to it from another one). Returns the state.
    settle covers the raise and unfold (pointer accepted from 0.18 s, ARCHITECTURE.md 3.4)."""
    key, want = APPS[name.lower()]
    if state() == want:
        return want
    qa.tap(key, settle=.1)
    got = S.wait_for(lambda: state() == want, timeout, what=name)
    if not got:
        raise RuntimeError('%s did not open: state %s' % (name, state()))
    time.sleep(settle)
    return want


def close_app(timeout=4):
    """Escape until back in Play (Escape closes item details first). Never presses Escape in Play (that pauses)."""
    for _ in range(4):
        st = state()
        if st == 'Play':
            return True
        qa.tap('Escape', settle=.15)
        S.wait_for(lambda: state() != st, timeout / 2, what='escape')
    S.wait_for(lambda: state() == 'Play', timeout, what='back to Play')
    return state() == 'Play'


# ---------------------------------------------------------------- layout and pointer
def layout():
    return qa.ui()


def element(name, lay=None):
    return qa.el(lay or layout(), name)


def on_anchor(e):
    return bool(e) and e.get('panel') == 'anchor'


def hud_bounds(lay):
    """Panel-unit rectangle of the full-panel element 'hud' (reference 1920x1080 panel units)."""
    b = (qa.el(lay, 'hud') or {}).get('bounds')
    # The HUD reports zero bounds while it is hidden (photo mode): fall back to the reference panel.
    return b if b and b[2] > 0 and b[3] > 0 else [0, 0, 1920, 1080]


def to_window(point, lay):
    """Panel units -> window pixels, for elements of the screen-space HUD document."""
    p = hud_bounds(lay)
    return ((point[0] - p[0]) * lay['width'] / p[2], (point[1] - p[1]) * lay['height'] / p[3])


def screen_rect(e, lay):
    """Window-pixel rectangle [x, y, w, h]: 'screen' when the element reports it (Anchor surface), else mapped bounds."""
    if e.get('screen'):
        return list(e['screen'])
    b = e['bounds']
    x0, y0 = to_window((b[0], b[1]), lay)
    x1, y1 = to_window((b[0] + b[2], b[1] + b[3]), lay)
    return [x0, y0, x1 - x0, y1 - y0]


def screen_point(e, lay):
    """Window pixel to aim at: 'screenCenter' when present (exact for the tilted surface), else the mapped centre."""
    if e.get('screenCenter'):
        return tuple(e['screenCenter'])
    r = screen_rect(e, lay)
    return (r[0] + r[2] / 2, r[1] + r[3] / 2)


def _inside(pt, rect, inset=2):
    return rect[0] + inset <= pt[0] <= rect[0] + rect[2] - inset and rect[1] + inset <= pt[1] <= rect[1] + rect[3] - inset


def target(name, lay=None, scroll=None, need_enabled=True):
    """(element, window point, layout) for a visible, enabled element whose point is in the window (and in the scroll
    viewport, when given). Raises PointerError saying why not."""
    lay = lay or layout()
    e = qa.el(lay, name)
    if not e:
        raise PointerError('element %s not in the layout (state %s)' % (name, lay.get('state')))
    if not e.get('visible'):
        raise PointerError('element %s hidden (state %s)' % (name, lay.get('state')))
    if need_enabled and not e.get('enabled', True):
        raise PointerError('element %s disabled' % name)
    # review-2 finding 19: an Anchor element scrolled out of its viewport is still "visible"; its screenCenter would land
    # on whatever is drawn there (the socket click that hit the footer). The snapshot's inView says whether the centre is
    # inside every clipping ancestor; refuse it when not (click(..., scroll=...) scrolls it into view first).
    if e.get('inView') is False:
        raise PointerError('element %s is clipped by a scroll viewport (state %s): pass scroll= to reach it' % (name, lay.get('state')))
    pt = screen_point(e, lay)
    if not _inside(pt, [0, 0, lay['width'], lay['height']], 0):
        raise PointerError('element %s point %s is outside the %dx%d window' % (name, pt, lay['width'], lay['height']))
    if scroll:
        v = qa.el(lay, scroll)
        if v and not _inside(pt, screen_rect(v, lay)):
            raise PointerError('element %s point %s is outside scroll viewport %s' % (name, pt, scroll))
    return e, pt, lay


def _guard():
    if qa.pointer_locked():
        raise PointerError('cursor is locked (play): pointer moves would turn the camera; open a window or hold Left Alt')


def move(x, y):
    from Xlib import X
    from Xlib.ext import xtest
    _guard()
    d = qa.focus(center=False)
    o = d.screen().root.translate_coords(qa.window(), 0, 0)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(round(x)), y=o.y + int(round(y)))
    d.sync()
    time.sleep(.07)


def park():
    """Move the pointer off the interface (only while the cursor is free)."""
    if not qa.pointer_locked():
        move(*PARK_PIXEL)


def _press(button=1, hold=.06):
    qa.button(button, True)
    time.sleep(hold)
    qa.button(button, False)


def wheel_at(x, y, notches):
    """Wheel at a window pixel. Positive notches scroll down (X button 5), negative up (button 4)."""
    move(x, y)
    b = 5 if notches > 0 else 4
    for _ in range(abs(int(notches))):
        qa.button(b, True)
        qa.button(b, False)
        time.sleep(.045)
    time.sleep(.18)


def _reach(name, scroll, timeout):
    """Scroll the viewport until the element's point is inside it. Returns (element, point, layout)."""
    end = time.monotonic() + timeout
    while True:
        lay = layout()
        try:
            return target(name, lay, scroll)
        except PointerError:
            if not scroll or time.monotonic() >= end:
                raise
            e, v = qa.el(lay, name), qa.el(lay, scroll)
            if not e or not v or not e.get('visible'):
                raise
            pt, vr = screen_point(e, lay), screen_rect(v, lay)
            wheel_at(vr[0] + vr[2] / 2, vr[1] + vr[3] / 2, 2 if pt[1] > vr[1] + vr[3] else -2)


def click(name, button=1, scroll=None, timeout=12, park_after=True):
    """Real click on a named element (Anchor surface or HUD). Returns the element and the window pixel used."""
    e, pt, _ = _reach(name, scroll, timeout)
    move(*pt)
    _press(button)
    time.sleep(.2)
    if park_after:
        park()
    return dict(element=e, pixel=pt, anchor=on_anchor(e))


def double_click(name, scroll=None, timeout=12, park_after=True):
    e, pt, _ = _reach(name, scroll, timeout)
    move(*pt)
    _press(1, .04)
    time.sleep(.07)
    _press(1, .04)
    time.sleep(.25)
    if park_after:
        park()
    return dict(element=e, pixel=pt, anchor=on_anchor(e))


def drag(source, dest, steps=16, button=1, hold_keys=(), park_after=True):
    """Real drag from a named element to a named element or a window pixel (x, y): press, a slow sweep that crosses the
    7 px capture threshold, release at the target. hold_keys are held throughout (raw key events: tap() would recentre
    the pointer and end the drag)."""
    lay = layout()
    _, start, _ = target(source, lay)
    end = tuple(dest) if isinstance(dest, (tuple, list)) else target(dest, lay, need_enabled=False)[1]
    move(*start)
    for k in hold_keys:
        qa.key(k, True)
    qa.button(button, True)
    try:
        time.sleep(.12)
        for i in range(1, steps + 1):
            move(start[0] + (end[0] - start[0]) * i / steps, start[1] + (end[1] - start[1]) * i / steps)
        time.sleep(.12)
    finally:
        qa.button(button, False)
        for k in reversed(hold_keys):
            qa.key(k, False)
    time.sleep(.3)
    if park_after:
        park()
    return dict(source=source, dest=dest, startPixel=start, endPixel=end)


def wheel(name, notches, park_after=False):
    """Wheel over a named element. Positive notches scroll down, negative up."""
    _, pt, _ = target(name, need_enabled=False)
    wheel_at(pt[0], pt[1], notches)
    if park_after:
        park()
    return pt


def hover(name):
    _, pt, _ = target(name, need_enabled=False)
    move(*pt)
    return pt


def anchor_elements(lay=None):
    """Elements the snapshot reports as hosted on the Anchor surface."""
    return [e for e in (lay or layout())['elements'] if on_anchor(e)]


# ---------------------------------------------------------------- captures: crops and region statistics
def _image(name_or_path):
    p = Path(name_or_path)
    if not p.suffix:
        p = qa.RUN / (str(name_or_path) + '.png')
    return C.open_rgb(p), p


def crop(name, box, scale=1, label=None):
    """Save a crop of a capture (box in pixels, or fractions when all four values are <= 1), enlarged with nearest
    sampling when scale > 1, into <run>/crops/. Returns the path."""
    im, p = _image(name)
    out = qa.RUN / 'crops' / ('%s-%s.png' % (p.stem, label or '_'.join(str(round(v, 3)) for v in box)))
    out.parent.mkdir(parents=True, exist_ok=True)
    (C.enlarged(im, box, scale) if scale > 1 else im.crop(C.pixel_box(box, im.size))).save(out)
    return out


def region_stats(name, box=None):
    """Mean and stddev per RGB channel and of luminance in a box of a capture."""
    im, _ = _image(name)
    return C.region_stats(im, box)


def edge(name, box=None):
    """Anti-aliasing edge measure (compare_sheet.edge_metrics) of a box of a capture; box None finds one."""
    im, _ = _image(name)
    box = box or C.find_edge_box(im)
    return C.edge_metrics(im, box) if box else {'error': 'no clear edge found'}


def contact(names, out_name, title=None):
    """Contact sheet of captures in the run folder (missing ones listed), written into OUT."""
    return C.contact_sheet([qa.RUN / (n + '.png') for n in names], OUT / out_name, title=title)


# ---------------------------------------------------------------- Anchor tuning
def tune(key, value):
    """Set one Anchor tuning value through the development bridge (dev.anchor.set, provided by the Anchor rig)."""
    return qa.cmd('dev.anchor.set', key=key, value=value)


def tuning_dump():
    """The Anchor tuning values as the player reports them. Tries, in order: a dev.anchor.dump command writing
    anchor-tuning.json, an 'anchor' block in dev-state.json, an 'anchor' block in snapshot.json. Returns
    {'source': ..., 'values': ...}; source None when the build reports none of them."""
    try:
        (qa.RUN / 'anchor-tuning.json').unlink(missing_ok=True)
        qa.cmd('dev.anchor.dump')
        time.sleep(.2)
        if (qa.RUN / 'anchor-tuning.json').exists():
            return {'source': 'anchor-tuning.json', 'values': qa.read('anchor-tuning.json')}
    except Exception:  # noqa: BLE001 - the command may not exist in this build
        pass
    try:
        d = S.dev()
        if d.get('anchor') is not None:
            return {'source': 'dev-state.anchor', 'values': d['anchor']}
    except Exception:  # noqa: BLE001
        pass
    s = snap()
    if s.get('anchor') is not None:
        return {'source': 'snapshot.anchor', 'values': s['anchor']}
    return {'source': None, 'values': None}
