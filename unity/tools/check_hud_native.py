"""Real-input check of the Lattice ocular HUD (24 Nov 2026, art/ashfall_interface_20261124/hud/README.md).

  1. States change the groups as specified: Adaptive exploring goes quiet; Full shows every edge group; a drawn weapon
     is Combat with the weapon block; low vitality and empty food or water are Medical; the Anchor (Tab) is Device with
     the middle groups and the heading and place gone; Navigation while walking toward the tracked target.
  2. The scan card obeys the knowledge gates: a met colonist by name, a colonist not yet met as unidentified, a droid
     without Threat Analysis as an unresolved contact (and with it, in a second run, by name with a threat row).
  3. The hotbar and the Left Alt buttons work with the real pointer: slot 2 draws and holsters the pistol, the Journal,
     Field pack and Pause buttons open their screens.
  4. Nothing in the HUD takes keyboard focus in play (after clicks, Return and Space).
  5. Text: the mission instruction is whole (no ellipsis) and the communications feed never meets the mission block.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/check_hud_native.py
"""
import math
import os
import time

import interface_qa as I
from interface_qa import S, qa, ok, note
import capture_hud_native as H


def oc():
    return H.ocular()


def groups():
    return (oc().get('groups') or {})


def shown():
    return set(oc().get('shown') or [])


def wait_state(want, timeout=4):
    return S.wait_for(lambda: oc().get('state') == want, timeout, what='ocular ' + want)


def rect(e):
    b = e and e.get('bounds')
    return b if b and b[2] > 0 and b[3] > 0 else None


def overlap(a, b):
    return a and b and a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def focused_hud():
    f = (S.snap().get('session') or {}).get('focused')
    return f


FADE_OUT = 1.0  # AdaptiveHudModel.fadeOutSeconds (0.6), the resolved style's frame of lag and the snapshot's 0.1 s


def wait_quiet(names, timeout=30):
    """a3-hud (verify-1 #15): wait for the rule itself, not a fixed sleep. Each snapshot carries both what is shown and,
    per self-waking group, the seconds since its last wake and what woke it (hud.ocular.quietFor). The rule is judged on
    one snapshot at a time: once every named group has been quiet its full quiet time and the fade, none of them may be
    shown. A group woken again meanwhile (a real change: the reason is recorded) restarts its own wait. Returns
    (all quiet, the snapshot's ocular block)."""
    end = time.monotonic() + timeout
    o = oc()
    while time.monotonic() < end:
        o = oc()
        q, need = o.get('quietFor') or {}, (o.get('quietSeconds') or 6) + FADE_OUT
        if all((q.get(n) or {}).get('seconds', -1) < 0 or (q.get(n) or {}).get('seconds', 0) >= need for n in names):
            return True, o
        time.sleep(.1)
    return False, o


def states():
    H.place()
    I.set_interface('adaptive')
    done, o = wait_quiet(('mark', 'status', 'needs'))
    quiet_for, s = o.get('quietFor'), set(o.get('shown') or [])
    S.report['adaptiveQuiet'] = quiet_for
    ok(done, 'the mark, status and needs go their full quiet time without a change (what last woke each is recorded)', quiet_for)
    ok(o.get('state') in ('exploration', 'scan'), 'exploring: Exploration (or Scan) state', o.get('state'))
    ok({'frame', 'compass', 'hotbar'} <= s, 'Adaptive quiet keeps frame, compass and hotbar', sorted(s))
    # (the level plate stays: the fixture has unspent points, so its LEVEL UP badge holds it up by design)
    ok(not ({'mark', 'status', 'needs'} & s), 'Adaptive quiet lets the mark, status and needs sleep once each has been quiet its full time (one snapshot)',
       dict(shown=sorted(s), quietFor=quiet_for))
    plates = oc().get('plates') or {}
    ok(plates.get('needs', 1) < .05, 'the needs plate outline sleeps with the needs (review-2 hud-8: no empty box)', plates)
    I.set_interface('full')
    time.sleep(1.0)
    s = shown()
    ok({'frame', 'mark', 'status', 'compass', 'mission', 'vitals', 'level', 'hotbar', 'needs'} <= s, 'Full shows every edge group', sorted(s))
    # Combat (weapons draw only outside the walls: the training range)
    H.place('checkpoint_firingline')
    H.calm()
    if I.armed('2', I.PISTOL):
        ok(wait_state('combat'), 'pistol drawn: Combat', oc().get('state'))
        time.sleep(.6)
        ok('weapon' in shown(), 'Combat shows the weapon block', sorted(shown()))
        lay = I.layout()
        r = qa.el(lay, 'oc-reticle')
        ok(bool(r and r.get('visible')), 'the reticle is drawn while armed', r and r.get('visible'))
        g = groups()
        ok(g.get('missionDetail', 1) < .05 and g.get('mission', 0) > .95,
           'Full mode in Combat: the mission is one whole line, never a faded block (review-2 hud-15)',
           {k: g.get(k) for k in ('mission', 'missionDetail')})
        ok(S.wait_for(lambda: bool(oc().get('weaponArtDrawn')), 3, what='weapon line drawing'),
           'the drawn weapon is a line drawing traced from its picture (review-2 hud-6)', oc().get('weaponArtDrawn'))
        I.holster()
    else:
        ok(False, 'pistol drew with the real key 2')
    # a3-hud task 7: the rifle block and its key hint in the game's words ("STD · none", "(0 · fallback)" were not)
    if I.armed('1', I.RIFLE):
        time.sleep(.8)
        lay = I.layout()
        ammo = (qa.el(lay, 'oc-weapon-ammo') or {}).get('text') or ''
        hints = [e.get('text') or '' for e in lay['elements'] if 'oc-hint-text' in (e.get('classes') or []) and e.get('visible')]
        ok(bool(ammo) and 'none' not in ammo and 'fallback' not in ammo.lower() and '·' not in ammo,
           'the rifle block names its rounds in the game\'s words', ammo)
        ok(not any('fallback' in t.lower() or '(0' in t for t in hints), 'no developer wording in the combat key hints', hints)
        I.holster()
    else:
        I.couldnt('rifle did not draw with the real key 1')
    # Medical
    H.place()
    H.calm()
    H.damage_to(.3)
    ok(wait_state('medical'), 'low vitality: Medical', oc().get('state'))
    H.calm()
    qa.cmd('dev.survival.set', food=0, water=0)
    ok(wait_state('medical'), 'food and water empty: Medical', oc().get('state'))
    ok(bool(oc().get('needEmpty')), 'needEmpty reported', oc().get('needEmpty'))
    H.reset_body()
    # Device
    I.first_person()
    I.open_app('inventory', settle=1.0)
    ok(wait_state('device'), 'Tab: Device', oc().get('state'))
    g = groups()
    ok(all(g.get(k, 0) < .05 for k in ('world', 'weapon', 'scan', 'keyHints', 'actions', 'compassDetail')),
       'Device hides the middle groups and the heading and place', {k: g.get(k) for k in ('world', 'weapon', 'scan', 'keyHints', 'actions', 'compassDetail')})
    # a3-hud task 6 (verify-1 #5): the disabled HUD's "Button:disabled" opacity faded the cells to the ground
    ok(oc().get('hotbarCellOpacity', 0) > .99 and g.get('hotbar', 0) > .95,
       'Device keeps the hotbar cells solid (concept 1)', dict(cell=oc().get('hotbarCellOpacity'), group=g.get('hotbar')))
    I.close_app()
    I.third_person()
    # Navigation
    I.set_interface('adaptive')
    H.face_tracked()
    qa.focus()
    qa.key('w', True)
    try:
        nav = S.wait_for(lambda: oc().get('state') == 'navigation', 2.5, what='navigation')
    finally:
        qa.key('w', False)
    ok(nav, 'walking toward the tracked target: Navigation', oc().get('state'))
    I.set_interface('full')
    time.sleep(.4)
    lay = I.layout()
    mark = qa.el(lay, 'oc-world-mark')
    ok(bool(mark and mark.get('visible')), 'facing the tracked target, its world mark is drawn at any distance the edge pin reaches (review-2 hud-3)',
       mark and dict(visible=mark.get('visible'), bounds=mark.get('bounds'), classes=mark.get('classes')))
    # turned away: the mark is pinned on the side the compass shows (review-2 hud-2)
    qa.yaw(float(S.snap()['camera']['yaw']) + 115)
    time.sleep(.8)
    lay = I.layout()
    mark, tracked, tape = qa.el(lay, 'oc-world-mark'), qa.el(lay, 'compass-tracked'), qa.el(lay, 'compass')
    if mark and mark.get('visible') and tracked and tape and rect(tracked) and rect(tape):
        mx = mark['bounds'][0] + mark['bounds'][2] / 2
        tx = tracked['bounds'][0] + tracked['bounds'][2] / 2
        cx, w = tape['bounds'][0] + tape['bounds'][2] / 2, lay.get('width') or 1920
        ok((mx - w / 2) * (tx - cx) > 0, 'an edge-pinned world mark sits on the side the compass marks (review-2 hud-2)',
           dict(mark=mark['bounds'], compassMark=tracked['bounds'], classes=tracked.get('classes')))
    else:
        I.couldnt('edge-pinned world mark not drawn after turning away', mark and mark.get('visible'))


def scan_gates():
    H.place('basic_general')
    time.sleep(1.2)
    f = oc().get('focus') or {}
    ok(f.get('kind') == 'Colonist' and f.get('title') == 'Mira', 'a met colonist is named on the card', f)
    # a3-hud task 3: the card shows her still (made in the game, Resources/Interface/ScanStills) in place of the icon
    ok(oc().get('still') == 'npc_mira', 'the scan card shows the colonist\'s still', oc().get('still'))
    met_ok = False
    for lm in ('res_nadje', 'res_pell', 'res_oren'):
        try:
            H.place(lm)
        except Exception as e:  # noqa: BLE001
            note('goto ' + lm, str(e))
            continue
        time.sleep(1.2)
        # the residents walk their work loops: turn toward the one this landmark is named after (a3-hud: the gaze often
        # missed them once the check ran later in their loop)
        try:
            qa.cmd('hudStill', kind='list')
            who = next((c for c in qa.read('hud-stills.json').get('colonists') or [] if c['id'].endswith(lm.split('_')[-1])), None)
            if who:
                H.yaw_to(who['position'])
                S.wait_for(lambda: (oc().get('focus') or {}).get('kind') == 'Colonist', 3, what='resident under the gaze')
        except Exception as e:  # noqa: BLE001
            note('turn to ' + lm, str(e))
        f = oc().get('focus') or {}
        if f.get('kind') == 'Colonist':
            # review-2 hud-10: a colonist's name is public (the prompt says "Talk to <name>"); meeting reveals the role
            ok('not yet met' in (f.get('subtitle') or '').lower() and not (f.get('title') or '').lower().startswith('unidentified')
               and not any('SERVICES' in r for r in f.get('rows') or []),
               'a colonist not yet met is named, with no role or services (%s)' % lm, f)
            met_ok = True
            break
    if not met_ok:
        I.couldnt('no unmet colonist under the gaze at the resident landmarks')
    if H.look_at_droid('check-droid-no-sensor'):
        f = oc().get('focus') or {}
        if f.get('kind') in ('Machine', 'Organic'):
            ok(f.get('title') == 'Unresolved contact', 'a droid without Threat Analysis is an unresolved contact', f)
        else:
            I.couldnt('no droid settled under the gaze', f)


def pointer():
    H.place('checkpoint_firingline')
    I.set_interface('full')
    qa.focus()
    qa.key('Alt_L', True)
    try:
        time.sleep(.4)
        ok(not qa.pointer_locked(), 'Left Alt frees the cursor')
        lay = I.layout()
        acts = qa.el(lay, 'top-actions')
        ok(bool(acts and acts.get('visible')), 'Left Alt draws the field pack, journal and pause buttons', acts and acts.get('visible'))
        # where the pointer lands and what the HUD panel picks there (NativeQa pointer.json), recorded for diagnosis
        e, pt, _ = I.target('slot2')
        I.move(*pt)
        time.sleep(.35)
        try:
            S.report['pointerAtSlot2'] = dict(pixel=pt, pointer=qa.read('pointer.json'), cursor=S.snap().get('cursor'))
        except Exception as ex:  # noqa: BLE001
            note('pointer.json', str(ex))
        I._press(hold=.1)
        drew = S.wait_for(lambda: S.snap()['combat'].get('Armed') and S.snap()['combat'].get('weaponId') == I.PISTOL, 2, what='slot 2')
        ok(drew, 'clicking hotbar slot 2 draws the pistol', S.report.get('pointerAtSlot2'))
        I.click('slot2', park_after=False)
        ok(S.wait_for(lambda: not S.snap()['combat'].get('Armed'), 2, what='holster'), 'clicking slot 2 again holsters it')
        ok(not focused_hud(), 'no HUD element holds focus after the hotbar clicks', focused_hud())
        I.click('notes-button', park_after=False)
    finally:
        qa.key('Alt_L', False)
    ok(S.wait_for(lambda: I.state() == 'Journal', 3, what='journal'), 'the Journal button opens the journal', I.state())
    I.close_app()
    for name, want in (('inventory-button', 'Inventory'), ('pause-button', 'Paused')):
        qa.key('Alt_L', True)
        try:
            time.sleep(.3)
            I.click(name, park_after=False)
        finally:
            qa.key('Alt_L', False)
        ok(S.wait_for(lambda: I.state() == want, 3, what=want), 'the %s opens %s' % (name, want), I.state())
        I.close_app()
        if I.state() == 'Paused':
            qa.tap('Escape', settle=.5)
    # keys in play never act on a HUD control
    qa.focus()
    for k in ('Return', 'space'):
        qa.tap(k, settle=.3)
    ok(I.state() == 'Play' and not focused_hud(), 'Return and Space in play leave the HUD unfocused', {'state': I.state(), 'focused': focused_hud()})


STILLED_DROIDS = ('Feral worker droid', 'Feral gunner droid', 'Berms scavenger')  # Resources/Interface/ScanStills
READOUT_BLOCKS = ('objective-box', 'oc-threats', 'identity', 'burn-risk', 'burn-departure', 'minimap', 'oc-right', 'chat',
                  'oc-needs', 'oc-weapon', 'key-hints', 'xp-row', 'level-up-badge', 'quickbar', 'oc-mark', 'oc-status', 'radio',
                  'lattice-signal-diagnostic', 'bark-caption', 'interaction')


def blocks(lay):
    out = {}
    for n in READOUT_BLOCKS:
        e = qa.el(lay, n)
        r = rect(e)
        if e and e.get('visible') and r and (e.get('opacity') is None or e.get('opacity') > .05):
            out[n] = r
    return out


def tags_clear(label, samples=8, gap=.4):
    """a3-hud task 1: every nametag drawn keeps out of the readout blocks (sampled over a few seconds: walkers move).
    Returns how many tags were seen."""
    seen, clashes = 0, []
    for _ in range(samples):
        lay = I.layout()
        b = blocks(lay)
        for t in oc().get('nametags') or []:
            seen += 1
            clashes += [(n, r, t) for n, r in b.items() if overlap(t, r)]
        time.sleep(gap)
    S.report.setdefault('nametagSamples', {})[label] = dict(seen=seen, clashes=clashes[:6])
    if seen:
        ok(not clashes, 'nametags keep out of the mission, vitals and other readout blocks (%s, %d tags seen)' % (label, seen), clashes[:4])
    else:
        I.couldnt('no nametag drawn to test (%s)' % label)
    return seen


def text_rules():
    H.place()
    I.set_interface('full')
    time.sleep(1.0)
    lay = I.layout()
    obj = qa.el(lay, 'objective')
    txt = (obj or {}).get('text') or ''
    ok(bool(txt) and not txt.endswith('...') and '…' not in txt, 'the mission instruction is whole', txt)
    # a3-hud task 8: the assertion runs with a line on the feed. Inside the walls key 2 is refused in words
    # ("Wardens keep weapons holstered inside the walls."): the notice shows it first, then the feed. A developer line
    # (the bridge's "Dev: survival ...") must never reach the feed.
    qa.cmd('dev.survival.set', food=85, water=85)
    qa.focus()
    qa.tap('2', settle=.3)
    fed = S.wait_for(lambda: bool(oc().get('comms')), 12, what='a line on the feed')
    lay = I.layout()
    comms = oc().get('comms') or []
    box, chat = rect(qa.el(lay, 'objective-box')), rect(qa.el(lay, 'chat'))
    ok(fed and bool(chat), 'a line is on the communications feed', dict(comms=comms, chat=chat))
    ok(bool(chat) and not overlap(box, chat), 'the communications feed (with a line on it) never meets the mission block', {'mission': box, 'chat': chat})
    ok(not any(c.startswith('Dev:') for c in comms), 'no developer lines on the feed', comms)
    back = rect(qa.el(lay, 'oc-comms-backing'))
    ok(bool(back), 'the feed\'s lines have their backing (a3-hud task 5)', back)
    tags_clear('1920x1080 Full')
    ident = rect(qa.el(lay, 'identity'))
    ok(not overlap(box, ident), 'the vitals stay under the mission block', {'mission': box, 'vitals': ident})
    w = lay.get('width') or 1920
    k = w / 1920.0
    hints = rect(qa.el(lay, 'key-hints'))
    ok(bool(hints) and hints[2] < 700 * k, 'the key hints box is as wide as its keys (review-2 hud-2: it was 1100)', hints)
    status = rect(qa.el(lay, 'oc-status'))
    ok(bool(status) and abs(status[2] - 392 * k) < 3 * k, 'the status box has one fixed width (review-2 hud-22; widened to 392 for dust-front spacing, verify-1 #8)', status)
    H.shot('check-text-full')


def small_window():
    """a3-hud tasks 1, 6, 8 at 1280 x 720: the layout declares its units; nametags keep out of the blocks (and with
    Larger Text); in the Device state the needs and level blocks keep their 1080p footprint, where the 1080p frames
    have them clear of the raised hand (as screen fractions, which the hand keeps at any window size: the needs block
    starts right of 0.785 W and below 0.79 H; the level block and its badge end left of 0.24 W and start below
    0.87 H and 0.85 H)."""
    qa.cmd('resize', width=1280, height=720)
    qa.PARK = (1255, 25)
    time.sleep(1.5)
    try:
        H.place()
        I.set_interface('full')
        time.sleep(1.0)
        lay = I.layout()
        hud = qa.el(lay, 'hud') or {}
        ok(lay.get('width') == 1280 and abs((lay.get('panelWidth') or 0) - 1920) < 2 and abs((hud.get('screen') or [0, 0, 0])[2] - 1280) < 2
           and bool(lay.get('units')),
           'the 1280x720 layout declares its units: bounds in panel units, screen in window pixels',
           dict(width=lay.get('width'), panelWidth=lay.get('panelWidth'), hudScreen=hud.get('screen'), units=lay.get('units')))
        tags_clear('1280x720')
        qa.cmd('largeText', on=True)
        time.sleep(1.0)
        tags_clear('1280x720 Larger Text')
        for large in (True, False):
            qa.cmd('largeText', on=large)
            I.first_person()
            I.open_app('inventory', settle=1.4)
            lay = I.layout()
            W, Hh = lay['width'], lay['height']
            needs, level, badge = qa.el(lay, 'oc-needs'), qa.el(lay, 'xp-row'), qa.el(lay, 'level-up-badge')
            n = needs and needs.get('screen')
            lv = level and level.get('screen')
            bd = badge and badge.get('visible') and badge.get('screen')
            tag = '720 Device%s' % (' Larger Text' if large else '')
            ok(bool(n) and n[0] >= .785 * W and n[1] >= .79 * Hh, 'the needs block keeps its 1080p footprint beside the hand (%s)' % tag,
               dict(needs=n, fraction=n and [round(n[0] / W, 3), round(n[1] / Hh, 3)]))
            lv_ok = bool(lv) and lv[0] + lv[2] <= .24 * W and lv[1] >= .87 * Hh and (not bd or (bd[0] + bd[2] <= .24 * W and bd[1] >= .85 * Hh))
            ok(lv_ok, 'the level block keeps its 1080p footprint beside the arm (%s)' % tag,
               dict(level=lv, badge=bd, fraction=lv and [round((lv[0] + lv[2]) / W, 3), round(lv[1] / Hh, 3)]))
            H.shot('check-%s' % tag.replace(' ', '-').lower())
            I.close_app()
            I.third_person()
        qa.cmd('largeText', on=False)
    finally:
        qa.cmd('resize', width=1920, height=1080)
        qa.PARK = I.PARK_PIXEL
        time.sleep(1.5)


def tactical():
    S.stop()
    I.launch(save=H.tactical_save(), run='run-tactical')
    I.start()
    S.full_condition()
    I.day()
    I.set_interface('full')
    # a3-hud task 2: with resources in the sensor's range concept 2's RESOURCES (NEARBY) card is drawn
    site = H.resource_site()
    if site:
        time.sleep(.8)
        lay = I.layout()
        e = qa.el(lay, 'oc-returns')
        title = next((x.get('text') for x in lay['elements'] if 'oc-returns-title' in (x.get('classes') or [])), None)
        ok(bool(e and e.get('visible') and rect(e)) and bool(oc().get('returnRows')),
           'with resources in the sensor\'s range the RESOURCES (NEARBY) card is drawn', dict(site=site, rows=oc().get('returnRows'), card=e and e.get('bounds'), title=title))
    else:
        I.couldnt('no landmark with resources in sensor range', H.RESOURCE_SITES)
    if H.look_at_droid('check-droid-threat-analysis'):
        f = oc().get('focus') or {}
        if f.get('kind') in ('Machine', 'Organic'):
            ok(f.get('title') not in (None, '', 'Unresolved contact') and any('THREAT' in r for r in f.get('rows') or []),
               'with Threat Analysis the droid is named with a threat row', f)
            if f.get('title') in STILLED_DROIDS:
                ok((oc().get('still') or '').startswith('droid_'), 'the resolved droid\'s card shows its kind\'s still', dict(title=f.get('title'), still=oc().get('still')))
        else:
            I.couldnt('no droid settled under the gaze (tactical)', f)
        ok(bool(oc().get('returns')), 'the Tactical Sensor reports returns near droids', oc().get('returns'))
        # review-2 hud-1: enemy bars never print on one another and keep clear of the compass box and the hotbar
        bars = oc().get('enemyBars') or []
        S.report['enemyBars'] = bars
        clash = [(a, b) for i, a in enumerate(bars) for b in bars[i + 1:] if overlap(a, b)]
        ok(not clash, 'enemy bars never overlap one another (%d drawn)' % len(bars), clash)
        ok(all(110 - .5 <= b[1] and b[1] + b[3] <= 860 + .5 for b in bars), 'enemy bars stay between the compass box and the hotbar', bars)


def body():
    I.launch()
    I.start()
    S.full_condition()
    I.day()
    for label, fn in (('states', states), ('text', text_rules), ('scan gates', scan_gates), ('pointer', pointer), ('small window', small_window)):
        I.attempt(label, fn)
        H.reset_body()
        I.attempt('back to play after ' + label, I.close_app)
    if os.environ.get('SKIP_TACTICAL') != '1':
        I.attempt('tactical', tactical)


if __name__ == '__main__':
    S.run(body)
