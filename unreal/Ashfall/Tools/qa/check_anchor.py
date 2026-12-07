"""Ashfall Unreal: the Anchor wrist workspace and the completed ocular HUD with real input (2 Dec 2026, anchor port).

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT on the private display :5 (no start menu) and plays the Anchor the way a
player does: Tab opens it, Ctrl+Left / Ctrl+Right walk the applications, the bar is clicked, a pack item is dragged
onto the hotbar strip and used by its key after closing, a helmet is worn by double-click and taken off on the
Equipment page, an attribute point is spent on Stats, a mission is tracked in the Journal (T) and the HUD's mission
block and mark follow, Esc and Tab close; then Interface Scale 125 % (the Anchor keeps its size, RULES 6) and Larger
Text through Settings. Keys and pointer are real XTEST input into :5; the QA mailbox only observes (snapshot,
uiSnapshot) and sets up (dev.item.grant, dev.survival.set, dev.ui.xp, timeSet, teleport). Captures every app and the
HUD by day and at night.

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh anchor1 unreal/Ashfall/Tools/qa/check_anchor.py
Prints numbered PASS/FAIL lines, writes report.json beside the captures, exits 1 on any FAIL.
"""
import json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

ok, cmd, snap, ui, el, wait, tap, key, capture, click_element, click_at = L.ok, L.cmd, L.snap, L.ui, L.el, L.wait, L.tap, L.key, L.capture, L.click_element, L.click_at
OUT, report = L.OUT, L.report
report['captures'] = []
SCALE = {}


def cap(name):
    c = capture(name); report['captures'].append(c); return c


def set_choice(name, index):
    """Settings choices open a list (Unity DropdownField, stations rework 2 Dec): click the row, then the entry."""
    click_element(name); time.sleep(.5)
    click_element('popup-%s-%d' % (name, index)); time.sleep(.8)


def focused_name():
    return ui().get('focused', '')


def anchor(lay=None):
    return (lay or ui()).get('anchor', {})


def hud(lay=None):
    return (lay or ui()).get('hud', {})


def settings():
    return ui().get('settings', {})


def visible(name, lay=None):
    e = el(lay or ui(), name)
    return bool(e and e['visible'])


def chord(mod, k, settle=.45):
    L.focus(); key(mod, True); time.sleep(.05); key(k, True); time.sleep(.07); key(k, False); key(mod, False); time.sleep(settle)


def centre(e):
    x, y, w, h = e['bounds']; return x + w / 2, y + h / 2


def drag(a, b, steps=24):
    """Press on element a, move in steps (past the 7-unit threshold), release on element b."""
    from Xlib import X
    from Xlib.ext import xtest
    d = L.display(); w = L.window(); L.focus()
    o = d.screen().root.translate_coords(w, 0, 0)
    (ax, ay), (bx, by) = centre(a), centre(b)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(ax), y=o.y + int(ay)); d.sync(); time.sleep(.15)
    L.button(1, True); time.sleep(.12)
    for i in range(1, steps + 1):
        t = i / steps
        xtest.fake_input(d, X.MotionNotify, x=o.x + int(ax + (bx - ax) * t), y=o.y + int(ay + (by - ay) * t)); d.sync(); time.sleep(.02)
    time.sleep(.15); L.button(1, False); time.sleep(.5)


def double_click(e):
    x, y = centre(e)
    from Xlib import X
    from Xlib.ext import xtest
    d = L.display(); w = L.window(); L.focus()
    o = d.screen().root.translate_coords(w, 0, 0)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(x), y=o.y + int(y)); d.sync(); time.sleep(.12)
    for _ in range(2):
        L.button(1, True); time.sleep(.04); L.button(1, False); time.sleep(.08)
    time.sleep(.5)


def no_leak(what):
    a = L.pos(); L.hold_sample('w', .8); b = L.pos()
    return ok(L.horiz(a, b) < .05, '%s: W does not move the player' % what, {'moved m': round(L.horiz(a, b), 3)})


def open_controls():
    """Pause > Settings > Controls by pointer; the first click after the cursor was locked can be taken by the viewport."""
    tap('Escape', settle=.8)
    for _ in range(3):
        click_element('pause-settings'); time.sleep(.6)
        if visible('controls-tab'):
            break
    click_element('controls-tab'); time.sleep(.4)


def app_state(lay=None):
    return anchor(lay).get('state', {})


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-athen-new-game', '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
        if not ok(s is not None, 'game starts in play'):
            return
        time.sleep(3); L.release_all()
        cmd('timeSet', hour=13.0); cmd('timePause', paused=True)
        L.teleport(30.0, .5, 2.0, -90)
        # set-up: a water flask and a helmet in the pack, water low, experience for a level
        cmd('dev.item.grant', itemId='water_flask', quantity=2)
        cmd('dev.item.grant', itemId='field_helmet', quantity=1)
        cmd('dev.item.grant', itemId='rifle_sling', quantity=1)
        cmd('dev.item.grant', itemId='scrap_pistol', quantity=1)
        cmd('dev.survival.set', water=40)
        time.sleep(1.0)

        # ---- the completed HUD
        lay = ui(); h = hud(lay)
        ok(h.get('layout') == 'play', 'HUD in play', h.get('layout'))
        slots = h.get('hotbarSlots', [])
        ok(len(slots) == 10 and slots[2].get('icon') and slots[2].get('count', -1) >= 0, 'hotbar cell 3 shows its picture and count (medkit by default)', slots[2:4] if slots else None)
        ok(h.get('missionTitle'), 'the tracked mission block has its title', h.get('missionTitle'))
        ok(h.get('place'), 'the place under the compass', h.get('place'))
        mode = lay.get('settings', {}).get('interfaceMode')
        if mode == 'Full':
            ok(h.get('groups', {}).get('hints', 0) > .5, 'key hints (Tab Anchor, J Journal, Esc Pause) in Full mode', h.get('groups', {}).get('hints'))
        else:
            L.focus(); key('Alt_L', True); time.sleep(.6); hh = hud(); key('Alt_L', False); time.sleep(.3)
            ok(hh.get('groups', {}).get('hints', 0) > .5 and hh.get('groups', {}).get('actions', 0) > .5, 'Adaptive: Left Alt shows the key hints and the credits', hh.get('groups'))
        ok(any('RECOVERED' in t for t in h.get('toasts', [])), 'items that arrive in play raise the RECOVERED toast', h.get('toasts'))
        cap('h01-hud-day')

        # ---- Interface Scale 125 % and Larger Text first (pointer path as check_interface.py)
        open_controls()
        set_choice('interface-scale', 3)
        ok(settings().get('interfaceScale') == 125, 'Interface scale 125 % by pointer', settings().get('interfaceScale'))
        tap('Escape', settle=.6); tap('Escape', settle=.8)
        tap('Tab', settle=1.2)
        lay = ui(); pp = el(lay, 'anchor-panel'); SCALE['panel125'] = pp and pp['bounds']
        cap('a10-inventory-125')
        tap('Tab', settle=1.0); cap('h04-hud-125')
        open_controls()
        set_choice('interface-scale', 1)
        ok(settings().get('interfaceScale') == 100, 'Interface scale back to 100 %', settings().get('interfaceScale'))
        set_choice('interface-text-size', 1); time.sleep(.5)
        ok(settings().get('largerText'), 'Larger Text on')
        tap('Escape', settle=.6); tap('Escape', settle=.8)
        tap('Tab', settle=1.2)
        lay = ui()
        ok(anchor(lay).get('open') and visible('lattice-app-inventory', lay), 'the Anchor opens under Larger Text (screens rebuilt)', anchor(lay).get('barIcons'))
        cap('a11-inventory-larger')
        click_element('lattice-app-stats'); time.sleep(.6); cap('a12-stats-larger')
        tap('Tab', settle=1.0)
        open_controls()
        set_choice('interface-text-size', 0); time.sleep(.5)
        ok(not settings().get('largerText'), 'Larger Text back off')
        tap('Escape', settle=.6); tap('Escape', settle=.8)
        ok(snap()['session']['state'] == 'Play', 'back in play after Settings')

        # ---- Tab opens the Anchor
        tap('Tab', settle=1.0)
        lay = ui(); a = anchor(lay)
        ok(a.get('open') and a.get('app') == 'inventory', 'Tab opens the Anchor on Inventory', {'open': a.get('open'), 'app': a.get('app')})
        ok(visible('anchor-panel', lay) and visible('lattice-app-inventory', lay) and visible('anchor-close-hint', lay), 'panel, bar and close hint are drawn')
        ok(a.get('wristVisible') and a.get('deviceMeshLoaded') and abs(a.get('panelTiltDeg', 0)) > 0.5, 'first-person wrist device and tilted projection active', {k: a.get(k) for k in ('wristVisible', 'deviceMeshLoaded', 'panelTiltDeg')})
        ok('AnchorRaise' in lay.get('cues', []) and 'AnchorProjectOn' in lay.get('cues', []), 'raise and project cues', lay.get('cues', [])[-6:])
        ok(hud(lay).get('layout') == 'device', 'the HUD keeps to the edges (Device layout)', hud(lay).get('layout'))
        g = hud(lay).get('groups', {}); dv = hud(lay).get('device', {})
        ok(g.get('vitals', 0) > .5 and g.get('needs', 0) > .5, 'Device layout: unified hero stats box stays visible', g)
        ok('NCU' in dv.get('latticeLine', '') and dv.get('healthMax', 0) > 0 and dv.get('nanoMax', 0) > 0, 'the Lattice NCU line and the Vitality / Nano numbers are read', dv)
        ok(snap()['cursor']['lockState'] == 'None', 'the cursor is free while the Anchor is up', snap()['cursor'])
        no_leak('Anchor')
        panel100 = el(lay, 'anchor-panel')
        cap('a01-inventory')

        # ---- Ctrl+arrows walk the bar through all seven apps
        seen = []
        for _ in range(6):
            chord('Control_L', 'Right'); seen.append(anchor().get('app'))
        ok(seen == ['stats', 'craft', 'map', 'journal', 'lattice', 'slate'], 'Ctrl+Right walks all seven apps in bar order', seen)
        chord('Control_L', 'Left')
        ok(anchor().get('app') == 'lattice', 'Ctrl+Left walks back', anchor().get('app'))
        lay = ui()
        ok(anchor(lay).get('switches', 0) >= 7 and 'AnchorApp' in lay.get('cues', []), 'each switch plays the app cue', {'switches': anchor(lay).get('switches'), 'cues': lay.get('cues', [])[-10:]})
        click_element('lattice-app-inventory'); time.sleep(.6)
        ok(anchor().get('app') == 'inventory', 'a click on the bar entry opens it', anchor().get('app'))
        hints = anchor().get('hints', [])
        ok(len(hints) >= 2 and visible('anchor-close-hint'), 'footer key hints and the Close hint are drawn (RULES 1.3 drops the rest whole)', hints)

        # ---- drag a pack item onto the hotbar strip, then use it by key
        lay = ui()
        src = el(lay, 'inv-water_flask'); dst = el(lay, 'packbar-slot5')
        ok(src and src['visible'] and dst and dst['visible'], 'the flask cell and hotbar cell 5 are drawn', {'src': src and src['bounds'], 'dst': dst and dst['bounds']})
        if src and dst:
            drag(src, dst)
        st = app_state()
        ok(st.get('hotbar', {}).get('5') == 'water_flask', 'dragging the flask onto cell 5 puts it on hotbar 5', st.get('hotbar'))
        cap('a02-inventory-dragged')
        lay = ui(); c5 = el(lay, 'packbar-slot5'); c6 = el(lay, 'packbar-slot6')
        if c5 and c6:
            drag(c5, c6)
        ok(app_state().get('hotbar', {}).get('6') == 'water_flask' and not app_state().get('hotbar', {}).get('5', 'None').strip('None'), 'dragging cell 5 onto 6 moves it', app_state().get('hotbar'))
        # digits with an item focused assign it (Unity PackPanel): focus the flask and press 7
        lay = ui(); f = el(lay, 'inv-water_flask')
        if f:
            click_at(*centre(f))
        tap('7', settle=.5)
        ok(app_state().get('hotbar', {}).get('7') == 'water_flask', 'a digit with an item focused assigns it to that cell', app_state().get('hotbar'))
        # the helmet needs armour handling 15: refused with the reason in the notice line
        lay = ui(); hm = el(lay, 'inv-field_helmet')
        if hm:
            double_click(hm)
        a = anchor()
        ok(a.get('state', {}).get('worn', {}).get('armour_head') in ('None', '') and a.get('notice'), 'a helmet the colonist cannot wear yet is refused with a reason', a.get('notice'))
        # the sling has no requirement: double-click wears it
        lay = ui(); sl = el(lay, 'inv-rifle_sling')
        if sl:
            double_click(sl)
        ok(app_state().get('worn', {}).get('sling') == 'rifle_sling', 'double-click wears the sling', app_state().get('worn'))
        ok('AnchorEquip' in ui().get('cues', []), 'the equip cue plays')
        cap('a03-inventory-worn')
        cmd('dev.item.grant', itemId='water_flask', quantity=1); time.sleep(.5)
        lay = ui(); f = el(lay, 'inv-water_flask')
        if f:
            click_at(*centre(f)); time.sleep(.4)
        n0 = snap()['session'].get('items', {}).get('water_flask')
        click_element('details-action-drop'); time.sleep(.6)
        n1 = snap()['session'].get('items', {}).get('water_flask')
        ok('Dropped' in (anchor().get('notice') or ''), 'DROP on the item card drops one and says so', {'notice': anchor().get('notice'), 'before': n0, 'after': n1})
        tap('Tab', settle=1.0)
        ok(not anchor().get('open') and snap()['cursor']['lockState'] == 'Locked', 'Tab closes the Anchor and the cursor locks again', snap()['cursor'])
        water0 = snap()['session'].get('water')
        tap('7', settle=1.0)
        water1 = snap()['session'].get('water')
        h = hud()
        ok(water0 is not None and water1 is not None and water1 > water0, 'key 7 drinks the flask from the hotbar (water rises)', {'before': water0, 'after': water1, 'hud slot 7': h.get('hotbarSlots', [{}] * 10)[6]})
        ok(h.get('comms'), 'the communications feed shows the session lines', h.get('comms'))

        # ---- Unified Equipment & Implants stage tabs on the Inventory screen
        tap('Tab', settle=1.0)
        lay = ui()
        ok(anchor(lay).get('app') == 'inventory' and app_state(lay).get('stageTab') == 'equipment' and visible('pack-worn-sling', lay) and anchor(lay).get('hologramFigure'),
           'Unified Inventory opens on Equipment tab with hologram figure and sling slot', {'stageTab': app_state(lay).get('stageTab'), 'hologramFigure': anchor(lay).get('hologramFigure')})
        ok(app_state(lay).get('preview3dActive') and app_state(lay).get('preview3dReady'),
           'Equipment tab mounts a live 3D character preview studio', {k: app_state(lay).get(k) for k in ('preview3dActive', 'preview3dReady', 'previewYawDeg', 'previewEquipmentSig')})
        # Equip scrap pistol in secondary so we verify both weapon stats AND that no weapon is overlaid on the 3D hologram
        lay = ui(); p_cand = el(lay, 'inv-scrap_pistol')
        if p_cand:
            double_click(p_cand); time.sleep(.5)
        ok(app_state().get('worn', {}).get('secondary') == 'scrap_pistol', 'double-click equips scrap_pistol into secondary', app_state().get('worn'))
        sig0 = app_state().get('previewEquipmentSig')
        click_element('pack-worn-sling'); time.sleep(.4)
        ok(app_state().get('slot') == 'sling', 'clicking the sling box selects it', app_state().get('slot'))
        cap('a04-equipment-armour')
        click_element('details-action-unequip'); time.sleep(.6)
        ok(app_state().get('worn', {}).get('sling') in ('None', '', None), 'TAKE OFF returns the sling to the pack', app_state().get('worn'))
        sig1 = app_state().get('previewEquipmentSig')
        ok(sig1 and sig1 != sig0, '3D preview equipment signature updates when unequipping the sling', {'before': sig0, 'after': sig1})
        lay = ui(); cand = el(lay, 'inv-rifle_sling')
        ok(cand and cand['visible'], 'the BACKPACK pane lists the carried sling', cand and cand['bounds'])
        if cand:
            click_at(*centre(cand)); time.sleep(.5)
        ok(app_state().get('worn', {}).get('sling') in ('None', '', None), 'a click in the backpack pane only selects', app_state().get('worn'))
        click_element('details-action-equip'); time.sleep(.6)
        ok(app_state().get('worn', {}).get('sling') == 'rifle_sling', 'EQUIP wears the picked sling again', app_state().get('worn'))
        ok(app_state().get('previewEquipmentSig') == sig0, '3D preview equipment signature restores when equipping the sling again', {'want': sig0, 'got': app_state().get('previewEquipmentSig')})
        yaw0 = app_state().get('previewYawDeg', 0.0)
        click_element('equip-rotate-right'); time.sleep(.4)
        click_element('equip-rotate-right'); time.sleep(.5)
        yaw1 = app_state().get('previewYawDeg', 0.0)
        ok(abs(yaw1 - yaw0) > 10.0, 'rotating the 3D figure changes previewYawDeg', {'before': yaw0, 'after': yaw1})
        cap('a04b-equipment-rotated')
        click_element('equip-rotate-reset'); time.sleep(.5)
        click_element('pack-worn-secondary'); time.sleep(.4)
        cap('a05-equipment-secondary')

        # ---- Implants stage tab (eye slot beside the head + hue-blue X-ray)
        click_element('stage-tab-implants'); time.sleep(.6)
        lay = ui()
        ok(app_state(lay).get('stageTab') == 'implants' and visible('slot-implant_eye', lay) and visible('slot-implant_head', lay),
           'Implants tab shows the eye slot beside the head')
        ok(app_state(lay).get('xrayLoaded'), 'Implants tab loads the hue-blue X-ray texture', app_state(lay).get('xrayLoaded'))
        ok(not app_state(lay).get('preview3dActive'), 'Implants tab throttles 3D preview captures off', app_state(lay).get('preview3dActive'))
        mp = app_state(lay).get('map', [])
        ok(len(mp) >= 9, 'one box per implant slot with its dot', len(mp))
        cap('a06-implants')
        click_element('stage-tab-equipment'); time.sleep(.5)

        # ---- Stats: spend an attribute point
        cmd('dev.ui.xp', amount=100); time.sleep(.6)
        click_element('lattice-app-stats'); time.sleep(.6)
        st = app_state(); pts0 = st.get('attributePoints', 0); str0 = st.get('attributes', {}).get('strength')
        ok(pts0 > 0, 'a level brings attribute points to spend', st)
        ag0 = st.get('attributes', {}).get('agility')
        click_element('stat-attr-agility'); time.sleep(.3); click_element('stats-raise'); time.sleep(.5)
        st = app_state()
        ok(st.get('attributes', {}).get('agility') == (ag0 or 0) + 1 and st.get('attributePoints') == pts0 - 1, 'RAISE spends a point on the selected attribute (Agility)', st)
        cap('a07-stats')
        tap('Escape', settle=1.0)
        ok(not anchor().get('open'), 'Esc closes the Anchor')
        h = hud()
        ok(h.get('pointsToSpend'), 'the HUD shows LEVEL UP · POINTS TO SPEND while points remain')

        # ---- Journal: J opens it, T tracks, the HUD follows
        tap('j', settle=1.0)
        lay = ui(); js = app_state(lay)
        ok(anchor(lay).get('open') and anchor(lay).get('app') == 'journal', 'J opens the Journal', anchor(lay).get('app'))
        others = [m for m in js.get('missions', []) if m.get('active') and m.get('id') != js.get('tracked')]
        target = others[0] if others else None
        if target:
            row = el(lay, 'mission-' + target['id'])
            if row:
                click_at(*centre(row))
            tap('t', settle=.6)
        js = app_state()
        ok(target and js.get('tracked') == target['id'], 'T tracks the selected mission', {'tracked': js.get('tracked'), 'wanted': target})
        cap('a08-journal')
        tap('j', settle=1.0)
        h = hud()
        ok(target and h.get('missionTitle') == target.get('title'), 'the HUD mission block follows the tracked mission', {'hud': h.get('missionTitle'), 'want': target and target.get('title')})
        cap('h02-hud-tracked')

        # ---- Craft: known and sealed schematics, the single pin
        tap('Tab', settle=1.0)
        click_element('lattice-app-craft'); time.sleep(.8)
        lay = ui(); cs = app_state(lay)
        ok(anchor(lay).get('app') == 'craft' and cs.get('recipes', 0) > 30 and 0 < cs.get('known', 0) < cs.get('recipes', 0), 'Craft lists every schematic, known and sealed', cs)
        rows = [e for e in lay.get('elements', []) if e.get('name', '').startswith('recipe-') and e.get('visible')]
        if rows:
            click_at(*centre(rows[0])); time.sleep(.4)
        cap('a13-craft')
        if app_state().get('selectedKnown'):
            tap('p', settle=.5)
            ok(app_state().get('pinned') == app_state().get('selected'), 'P pins the selected known schematic', app_state())
        else:
            click_element('craft-pin'); time.sleep(.5)
            ok(not app_state().get('pinned') and anchor().get('notice'), 'a sealed schematic cannot be pinned (refused with a reason)', anchor().get('notice'))
        tap('Tab', settle=1.0)

        # ---- Map on M: survey picture, places, a site discovered within 55 m
        tap('m', settle=1.2)
        lay = ui(); ms = app_state(lay)
        ok(anchor(lay).get('open') and anchor(lay).get('app') == 'map', 'M opens the world map', anchor(lay).get('app'))
        ok(ms.get('loaded') and ms.get('surveyLoaded') and ms.get('drawn', 0) > 3, 'the survey picture loads and the places are drawn', ms)
        cap('a14-map-city')
        tap('m', settle=1.0)
        L.teleport(-75.4, 1.5, -43.0, -90); time.sleep(2.0)
        tap('m', settle=1.2)
        cmd('ui.anchor.zoom', scale=1.0); time.sleep(.5)
        ms = app_state()
        ok('site:scrap_heap' in ms.get('discovered', []), 'walking within 55 m of a Berms site marks it on the map', ms.get('discovered'))
        cap('a15-map-berms')
        tap('m', settle=1.0)
        L.teleport(30.0, .5, 2.0, -90)

        # ---- Diagnostics on F1: NCU and modules
        tap('F1', settle=1.2)
        lay = ui(); ds = app_state(lay)
        ok(anchor(lay).get('app') == 'lattice' and ds.get('modules', 0) >= 8 and ds.get('ncuMax', 0) > 0, 'F1 opens Diagnostics with the NCU and the Lattice modules', ds)
        cap('a16-diagnostics')
        tap('F1', settle=1.0)

        # ---- the Field Slate on L: pages, links, search and the offline Archivist
        tap('l', settle=1.2)
        lay = ui(); ss = app_state(lay)
        ok(anchor(lay).get('app') == 'slate' and ss.get('loaded') and ss.get('pages', 0) > 100 and ss.get('links', 0) > 0, 'L opens the Field Slate on the archive home with links', ss)
        cap('a17-slate-home')
        addr0 = ss.get('address')
        click_element('slate-link-0'); time.sleep(.6)
        ok(app_state().get('address') != addr0 and app_state().get('blocks', 0) > 0, 'a link opens its page', app_state().get('address'))
        cap('a18-slate-page')
        click_element('slate-search'); time.sleep(.3)
        for ch in 'bench':
            tap(ch, settle=.05)
        tap('Return', settle=.8)
        ss = app_state()
        ok(ss.get('results', 0) > 0 and ss.get('answer'), 'search lists pages and the Archivist answers offline', {'results': ss.get('results'), 'answer': (ss.get('answer') or '')[:120]})
        cap('a19-slate-search')
        tap('Escape', settle=1.0)
        if anchor().get('open'):
            tap('Escape', settle=1.0)
        ok(not anchor().get('open'), 'Esc closes the Field Slate')

        # ---- night
        cmd('timeSet', hour=20.5); time.sleep(1.5)
        cap('h03-hud-night')
        tap('Tab', settle=1.0); cap('a09-inventory-night'); tap('Tab', settle=1.0)
        cmd('timeSet', hour=13.0); time.sleep(.5)

        # ---- pointer on the pause screen after using the Anchor (diagnostic: the same path ran first, below)
        tap('Escape', settle=.8)
        click_element('pause-settings'); time.sleep(.6)
        ok(visible('controls-tab'), 'after using the Anchor a pointer click on Settings opens it', focused_name())
        tap('Escape', settle=.6)
        if snap()['session']['state'] != 'Play':
            tap('Escape', settle=.8)
        p100 = panel100 and panel100['bounds']; p125 = SCALE.get('panel125')
        ok(p125 and p100 and abs(p125[2] - p100[2]) < 4 and abs(p125[3] - p100[3]) < 4,
           'at 125 % the Anchor keeps its size (Interface Scale does not apply to it)', {'100': p100, '125': p125})
        ok(snap()['session']['state'] == 'Play', 'back in play')
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    finally:
        try:
            L.release_all()
        except Exception:  # noqa: BLE001
            pass
        try:
            if L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if L.PROC.poll() is None:
            import signal
            os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
        n = len(L.checks); p = sum(1 for c in L.checks if c['passed'])
        print('%d/%d PASS' % (p, n), flush=True)
    sys.exit(0 if all(c['passed'] for c in L.checks) else 1)


if __name__ == '__main__':
    main()
