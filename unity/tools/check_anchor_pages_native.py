"""Real-input check of the Anchor's character pages and Diagnostics through the angled surface (24 Nov 2026; owner: the
pages task, art/ashfall_interface_20261124/evidence/match-reference/final/pages/README.md).

Every verb is a real X11 pointer or key event aimed at an element's screenCenter on the projected workspace
(interface_qa); the bridge only reads state (snapshot quantities, gear, lattice capacity; layout texts and classes).
At 1920 x 1080, then the pointer subset again at 1280 x 720:
  Equipment, SECONDARY: select the grip socket (its pane shows, the button says "Remove mod"); Remove takes the grip
    off and never the pistol; the grip fitted again by dragging it from the pack onto its socket, and once more by
    the socket pane's Fit button.
  Equipment, ARMOUR & KIT: take the chest piece off from the body map's inspector, wear it again from the inspector's
    candidate, drag it from the body map to the pack, drag it from the pack onto the chest box.
  Implants: select the head core and an augmentation socket, install an augmentation from the socket pane, remove it
    with the page's Remove (the implant stays), drag one from the pack onto a socket.
  Stats: spend an attribute point and a skill point with +.
  Diagnostics (F1): install a program from its chip, load it (capacity used rises by its cost), bind it to key 5,
    unload it (capacity falls back).
  Keys: Ctrl+Right / Ctrl+Left between pages, Right along the Equipment sub-pages, F1 and Tab between applications;
  Esc: what it closes first (a drag, then the application).
Added 25 Nov 2026 (task workspace): no lettering cut at a scroll view's top or foot in each page's first view and after
each selection (cut_rows, a line-aware reading of NativeQa's viewBounds) and no ellipsis on the Equipment foot; ARMOUR
& KIT shows the still hologram and every body-map leader ends at the body's outline (the hidden armour-figure-outline
label); the inspector no longer repeats the foot's Take off (the foot's button takes the piece off); Derived values
have no meter column heading; Diagnostics' software column is its own scroll (lattice-software-scroll).
Writes report.json (PASS / FAIL lines on stdout) and a capture after each group.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/check_anchor_pages_native.py
     [STREET=basic_general] [SKIP_720=1]
"""
import json
import os
import time

import interface_qa as I
from interface_qa import S, qa, ok, note

STREET = os.environ.get('STREET', 'basic_general')
GRIP = 'grip_stabilised_pistol'
CARRIER = 'warden_plate_carrier'
PACK = [('scrap_alloy', 2), ('copper_filament', 2), ('water_flask', 2), ('nano_cell', 1), ('field_vest', 1),
        ('grip_gyro_braced', 1), ('aug_cognition', 1), ('aug_reflex', 1), ('aug_sighting', 1),
        ('field_scan_chip', 1), ('nano_repair_chip', 1)]


def save():
    folder = I.fixture_save(extra_items=PACK)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    for k in s['character']['skills']:
        if k['id'] == 'armourHandling':
            k['count'] = 20
    path.write_text(json.dumps(s, indent=1))
    return folder


# ---------------------------------------------------------------- reading state
def snap():
    return S.snap()


def quantity(item):
    return ((snap().get('session') or {}).get('quantities') or {}).get(item) or 0


def chest():
    return (((snap().get('combat') or {}).get('gearEquipped')) or {}).get('chest')


def capacity_used():
    return (snap().get('lattice') or {}).get('used')


def el(name, lay=None):
    return I.element(name, lay)


def classes(name, lay=None):
    return (el(name, lay) or {}).get('classes') or []


def visible(name, lay=None):
    return bool((el(name, lay) or {}).get('visible'))


def text(name, lay=None):
    return (el(name, lay) or {}).get('text')


def child_text(name, cls, lay=None):
    """The text of the first element with class cls after the named element in tree order (its descendant label)."""
    lay = lay or I.layout()
    els = lay['elements']
    for i, e in enumerate(els):
        if e.get('name') == name:
            for f in els[i + 1:i + 40]:
                if cls in (f.get('classes') or []):
                    return f.get('text')
            return None
    return None


def cut_rows(lay, tol=2.0):
    """Lettering a scroll viewport cuts (task workspace item 1, boards RULES 4): a visible text element of the workspace
    whose visible part ("viewBounds", NativeQa) starts or ends inside one of its lines, more than tol units from a line
    boundary (a wrapped paragraph's lines are its height over round(height / (1.2 x size)), the kit's line box). Only
    asserted at rest: the first view of a page and after a selection."""
    out = []
    for e in lay.get('elements', []):
        if e.get('panel') != 'anchor' or not e.get('visible'):
            continue
        t = (e.get('text') or '').strip()
        if not t or (e.get('fontSize') or 0) < 4:
            continue
        b, vb = e.get('bounds'), e.get('viewBounds')
        if not b or not vb or vb[3] <= 0 or vb[2] <= 0:
            continue
        size = e.get('fontSize') or 14
        lines = max(1, round(b[3] / (size * 1.2)))
        pitch = b[3] / lines
        for edge, hidden in ((vb[1], vb[1] - b[1]), (vb[1] + vb[3], b[1] + b[3] - (vb[1] + vb[3]))):
            if hidden > tol:
                k = (edge - b[1]) / pitch
                if abs(k - round(k)) * pitch > tol:
                    out.append('%s %r y %.0f-%.0f view %.0f-%.0f' % (e.get('name') or e.get('type'), t[:32], b[1], b[1] + b[3], vb[1], vb[1] + vb[3]))
                    break
    return out


def ellipses(lay):
    """Single-line lettering cut with an ellipsis (boards RULES 4: only an input's own text may be)."""
    return ['%s %r' % (e.get('name') or e.get('type'), e.get('text')) for e in lay.get('elements', [])
            if e.get('panel') == 'anchor' and e.get('visible') and '…' in (e.get('text') or '')]


def outline_faults(spec):
    """Leaders that end inside the body or nowhere near it, from a figure's hidden QA label ("slot:L|R,x,y,left,right;",
    PackPanel.WriteOutlineQa / CharacterLoadoutPanel.ArrangeAnatomy): a left box's leader must end at or left of the
    body's left edge at that height, a right box's at or right of its right edge, within 12 units of it (on the edge,
    not in the air). Returns (checked, faults)."""
    checked, faults = 0, []
    for part in (spec or '').split(';'):
        if ':' not in part:
            continue
        slot, rest = part.split(':', 1)
        f = rest.split(',')
        if len(f) < 5 or not f[3] or not f[4]:
            continue
        side, x, left, right = f[0], float(f[1]), float(f[3]), float(f[4])
        checked += 1
        gap = (left - x) if side == 'L' else (x - right)
        if gap < -0.5 or gap > 12:
            faults.append('%s %s end %.1f edge %.1f-%.1f' % (slot, side, x, left, right))
    return checked, faults


def viewport(scroll, lay):
    """The named scroll view's viewport element (the first 'unity-content-viewport' after it in the dump): since the
    scroll fit shortens the viewport from the foot (task workspace), the scroll view's own rectangle also covers the
    band under the last whole row, where nothing is drawn."""
    els = lay['elements']
    for i, e in enumerate(els):
        if e.get('name') == scroll:
            for f in els[i + 1:i + 6]:
                if f.get('name') == 'unity-content-viewport':
                    return f
            return e
    return None


def click_in(name, scroll, timeout=12):
    """A real click on name inside scroll, wheeling toward it first by comparing its centre with the viewport (not the
    scroll view's rectangle: interface_qa._reach wheels up for an element hidden in the band, inside that rectangle)."""
    end = time.monotonic() + timeout
    while True:
        lay = I.layout()
        e, v = I.element(name, lay), viewport(scroll, lay)
        if e and e.get('inView') is not False:
            return I.click(name, scroll=scroll)
        if not e or not v or time.monotonic() > end:
            return I.click(name, scroll=scroll)
        pt, vr = I.screen_point(e, lay), I.screen_rect(v, lay)
        sv = I.screen_rect(I.element(scroll, lay) or v, lay)
        I.wheel_at(sv[0] + sv[2] / 2, sv[1] + sv[3] / 2, 2 if pt[1] > vr[1] + vr[3] else -2)


def settle_open(timeout=3):
    return S.wait_for(lambda: (snap().get('anchor') or {}).get('phase') == 'Open' and (snap().get('anchor') or {}).get('pointerAccepted'),
                      timeout, what='Anchor open')


def open_inventory():
    if I.state() != 'Inventory':
        I.open_app('inventory', settle=.8)
        settle_open()


def page(entry, settle=.6):
    open_inventory()
    I.click('lattice-app-' + entry)
    time.sleep(settle)


def wait(cond, timeout=2.0, what='state'):
    return bool(S.wait_for(cond, timeout, what=what))


# ---------------------------------------------------------------- Equipment: weapon sockets
def weapon_sockets(tag):
    page('equipment')
    I.click('character-tab-primary')
    time.sleep(.6)
    lay = I.layout()
    cuts = cut_rows(lay) + ellipses(lay)
    ok(not cuts, '%s: PRIMARY first view: no lettering cut at a scroll foot, no ellipsis' % tag, cuts)
    I.click('character-tab-secondary')
    time.sleep(.6)
    q0, pistol0 = quantity(GRIP), quantity('scrap_pistol')
    I.click('socket-grip', scroll='character-scroll')
    time.sleep(.5)
    lay = I.layout()
    pane = visible('weapon-socket-details', lay)
    ok(pane and 'selected' in classes('socket-grip', lay), '%s: a click on the grip socket selects it (its pane shows)' % tag,
       {'pane': pane, 'socket': classes('socket-grip', lay)})
    cuts = cut_rows(lay) + ellipses(lay)
    ok(not cuts, '%s: after selecting the grip socket no lettering is cut and the foot has no ellipsis' % tag, cuts)
    label = child_text('character-remove', 'anchor-cl-button-label', lay)
    ok(label == 'Remove mod', '%s: with the socket selected the button says what it takes off' % tag, label)
    if not pane:
        I.shot('%s-fail-socket' % tag)
        return
    I.click('character-remove')
    time.sleep(.5)
    q1, pistol1 = quantity(GRIP), quantity('scrap_pistol')
    worn = 'empty' not in classes('equipment-secondary')
    ok(q1 == q0 + 1 and pistol1 == pistol0 and worn, '%s: Remove takes the grip off, never the pistol' % tag,
       {'grip': [q0, q1], 'pistolInPack': [pistol0, pistol1], 'pistolWorn': worn, 'result': text('equipment-result')})
    I.shot('%s-eq-socket-removed' % tag)
    if q1 != q0 + 1:
        return
    try:
        I._reach('inv-' + GRIP, 'inventory-scroll', 12)
        I._reach('socket-grip', 'character-scroll', 8)
        I.drag('inv-' + GRIP, 'socket-grip', steps=20)
    except Exception as e:  # noqa: BLE001
        I.couldnt('%s drag the grip onto its socket' % tag, e)
    time.sleep(.6)
    ok(quantity(GRIP) == q0, '%s: dragging the grip from the pack onto its socket fits it' % tag, {'grip': [q1, quantity(GRIP)], 'result': text('equipment-result')})
    if quantity(GRIP) != q0:
        # put it back by the pane's Fit button, so the steps after this one start from the fixture's state
        I.attempt('%s restore the grip' % tag, I.click, 'socket-grip', scroll='character-scroll')
        I.attempt('%s restore the grip by Fit' % tag, I.click, 'fit-mod-' + GRIP, scroll='character-scroll')
        time.sleep(.5)
        return
    # once more by the socket pane's Fit button
    I.click('socket-grip', scroll='character-scroll')
    time.sleep(.4)
    I.click('character-remove')
    time.sleep(.5)
    I.attempt('%s Fit button' % tag, I.click, 'fit-mod-' + GRIP, scroll='character-scroll')
    time.sleep(.5)
    ok(quantity(GRIP) == q0, '%s: the socket pane\'s Fit button fits it again' % tag, {'grip': quantity(GRIP), 'result': text('equipment-result')})


# ---------------------------------------------------------------- Equipment: the body map
VEST = 'field_vest'  # the fixture's Armour Handling 20 meets it; the plate carrier asks for Strength 12 (the fixture has 10)


def body_map(tag):
    page('equipment')
    I.click('character-tab-armour')
    time.sleep(1.0)
    worn = chest()
    q0 = quantity(worn) if worn else 0
    # the figure is the Items page's still hologram, and every leader ends at the body's outline (task workspace item 2)
    lay = I.layout()
    ok('anchor-figure-hologram' in classes('anatomy-image', lay), '%s: ARMOUR & KIT shows the still hologram figure' % tag, classes('anatomy-image', lay))
    n, faults = outline_faults(text('armour-figure-outline', lay))
    ok(n >= 6 and not faults, '%s: every body-map leader ends at the body\'s edge (%d checked)' % (tag, n), faults or text('armour-figure-outline', lay))
    cuts = cut_rows(lay)
    ok(not cuts, '%s: ARMOUR & KIT first view cuts no lettering at a scroll foot' % tag, cuts)
    I.click('equipment-armour_chest')
    time.sleep(.5)
    lay = I.layout()
    cuts = cut_rows(lay)
    ok(not cuts, '%s: after selecting the chest box no lettering is cut' % tag, cuts)
    # the inspector no longer repeats the foot's Take off (verify-2 item 13)
    ok(not visible('unequip-armour_chest', lay), '%s: the inspector does not repeat the foot\'s Take off' % tag, el('unequip-armour_chest', lay))
    label = child_text('character-remove', 'anchor-cl-button-label', lay)
    ok(label == 'Take off', '%s: the foot\'s button says Take off' % tag, label)
    I.click('character-remove')
    time.sleep(.6)
    ok(chest() is None and quantity(worn) == q0 + 1, '%s: Take off on the body map\'s foot takes the chest piece off' % tag,
       {'took': worn, 'chest': chest(), 'inPack': quantity(worn), 'result': text('equipment-result')})
    if chest() is not None:
        I.shot('%s-fail-takeoff' % tag)
        return
    I.attempt('%s wear from the inspector' % tag, I.click, 'equip-carried-' + VEST, scroll='equipment-inspector-scroll')
    time.sleep(.6)
    ok(chest() == VEST, '%s: the inspector\'s candidate wears the field vest' % tag, {'chest': chest(), 'result': text('equipment-result')})
    I.shot('%s-armour-worn' % tag)
    if chest() != VEST:
        return
    worn, q0 = VEST, quantity(VEST)
    # drag from the body map to the pack
    try:
        lay = I.layout()
        col = el('pack-col', lay)
        dest = I.screen_point(col, lay)
        I.drag('equipment-armour_chest', dest, steps=20)
    except Exception as e:  # noqa: BLE001
        I.couldnt('%s drag the chest box to the pack' % tag, e)
    time.sleep(.6)
    ok(chest() is None and quantity(worn) == q0 + 1, '%s: dragging the chest box onto the pack takes it off' % tag,
       {'chest': chest(), 'inPack': quantity(worn), 'result': text('equipment-result')})
    if chest() is not None:
        return
    try:
        I._reach('inv-' + worn, 'inventory-scroll', 12)
        I.drag('inv-' + worn, 'equipment-armour_chest', steps=20)
    except Exception as e:  # noqa: BLE001
        I.couldnt('%s drag %s onto the chest box' % (tag, worn), e)
    time.sleep(.6)
    ok(chest() == worn, '%s: dragging it from the pack onto the chest box wears it' % tag, {'chest': chest(), 'result': text('equipment-result')})
    if chest() != worn:
        # wear it again by the inspector, so the Esc step has a piece to drag
        I.attempt('%s select the chest box' % tag, I.click, 'equipment-armour_chest')
        I.attempt('%s wear it again from the inspector' % tag, I.click, 'equip-carried-' + VEST, scroll='equipment-inspector-scroll')
        time.sleep(.5)


# ---------------------------------------------------------------- Implants
def implants(tag):
    page('implants', .9)
    I.click('equipment-implant_head')
    time.sleep(.5)
    head_worn = 'empty' not in classes('equipment-implant_head')
    click_in('modification-socket-0', 'equipment-inspector-scroll')
    time.sleep(.5)
    lay = I.layout()
    ok(visible('augmentation-details', lay) and 'selected' in classes('modification-socket-0', lay),
       '%s: a click on augmentation socket 1 selects it (its pane shows)' % tag, classes('modification-socket-0', lay))
    cuts = cut_rows(lay)
    ok(not cuts, '%s: after selecting the socket the inspector cuts no lettering at its top or foot' % tag, cuts)
    a0 = quantity('aug_cognition')
    I.attempt('%s install' % tag, I.click, 'install-augmentation-aug_cognition', scroll='equipment-inspector-scroll')
    time.sleep(.5)
    ok(quantity('aug_cognition') == a0 - 1, '%s: the socket pane installs the augmentation' % tag,
       {'aug': [a0, quantity('aug_cognition')], 'result': text('equipment-result')})
    I.shot('%s-implants-installed' % tag)
    label = child_text('character-remove', 'anchor-cl-button-label')
    ok(label == 'Remove augmentation', '%s: the page\'s button says it removes the augmentation' % tag, label)
    I.click('character-remove')
    time.sleep(.5)
    still = 'empty' not in classes('equipment-implant_head')
    ok(quantity('aug_cognition') == a0 and still == head_worn, '%s: Remove takes the augmentation out, the implant stays' % tag,
       {'aug': quantity('aug_cognition'), 'implantWorn': still, 'result': text('equipment-result')})
    # a drag from the pack onto socket 2
    r0 = quantity('aug_reflex')
    try:
        I._reach('inv-aug_reflex', 'inventory-scroll', 12)
        I._reach('modification-socket-1', 'equipment-inspector-scroll', 8)
        I.drag('inv-aug_reflex', 'modification-socket-1', steps=20)
    except Exception as e:  # noqa: BLE001
        I.couldnt('%s drag an augmentation onto socket 2' % tag, e)
    time.sleep(.6)
    ok(quantity('aug_reflex') == r0 - 1, '%s: dragging an augmentation from the pack onto a socket installs it' % tag,
       {'aug': [r0, quantity('aug_reflex')], 'result': text('equipment-result')})


# ---------------------------------------------------------------- Stats
def points(name):
    t = text(name) or ''
    return int(t.split()[0]) if t[:1].isdigit() else 0


def stats(tag):
    page('stats')
    I.click('character-stat-group-attributes')
    time.sleep(.5)
    p0 = points('character-attribute-points')
    v0 = child_text('breakdown-strength', 'character-stat-number')
    I.click('raise-strength', scroll='character-scroll')
    time.sleep(.5)
    p1 = points('character-attribute-points')
    v1 = child_text('breakdown-strength', 'character-stat-number')
    ok(p1 == p0 - 1 and v1 != v0, '%s: + spends an attribute point on Strength' % tag, {'points': [p0, p1], 'strength': [v0, v1]})
    I.click('character-stat-group-skills')
    time.sleep(.5)
    s0 = points('character-skill-points')
    raise_name = next((e['name'] for e in I.layout()['elements'] if (e.get('name') or '').startswith('raise-') and e.get('visible') and e.get('enabled')), None)
    if raise_name:
        I.click(raise_name, scroll='character-scroll')
        time.sleep(.5)
    s1 = points('character-skill-points')
    ok(raise_name is not None and s1 < s0, '%s: + spends skill points' % tag, {'skill': raise_name, 'points': [s0, s1]})
    I.shot('%s-stats-spent' % tag)
    # Derived values: no heading over an empty column (verify-2 item 10), and whole rows at the foot of both scrolls
    I.click('character-stat-group-derived')
    time.sleep(.5)
    lay = I.layout()
    heads = [e.get('text') for e in lay['elements'] if e.get('visible') and 'anchor-cl-stat-meter-caption' in (e.get('classes') or [])]
    ok(not any((h or '').strip() for h in heads), '%s: Derived values have no meter column heading (no RANGE over empty cells)' % tag, heads)
    cuts = cut_rows(lay)
    ok(not cuts, '%s: Derived values first view cuts no lettering at a scroll foot' % tag, cuts)
    for group in ('attributes', 'skills'):
        I.click('character-stat-group-' + group)
        time.sleep(.5)
        cuts = cut_rows(I.layout())
        ok(not cuts, '%s: %s first view cuts no lettering (rows and the side panel)' % (tag, group.capitalize()), cuts)


# ---------------------------------------------------------------- Diagnostics
def diagnostics(tag):
    I.open_app('diagnostics', settle=1.0)
    settle_open()
    pid = 'field_scan_ping'
    used0, chips0 = capacity_used(), quantity('field_scan_chip')
    # the software column scrolls in its own section (task workspace item 1): rows end whole at its foot
    lay = I.layout()
    cuts = cut_rows(lay)
    ok(not cuts, '%s: Diagnostics first view cuts no lettering at the software column\'s foot' % tag, cuts)
    ok(visible('lattice-software-scroll', lay), '%s: the software column is a scroll of its own' % tag, el('lattice-software-scroll', lay))
    click_in('lattice-action-' + pid, 'lattice-software-scroll')
    time.sleep(.5)
    state = child_text('lattice-row-' + pid, 'lattice-module-state')
    ok(quantity('field_scan_chip') == chips0 - 1 and state == 'OFFLINE', '%s: Install takes the chip and installs the program' % tag,
       {'chips': [chips0, quantity('field_scan_chip')], 'state': state, 'feedback': text('lattice-feedback')})
    click_in('lattice-action-' + pid, 'lattice-software-scroll')
    time.sleep(.5)
    used1 = capacity_used()
    state = child_text('lattice-row-' + pid, 'lattice-module-state')
    ok(state == 'ONLINE' and used1 == used0 + 3, '%s: Load brings it online and reserves its 3 NCU' % tag,
       {'used': [used0, used1], 'state': state, 'feedback': text('lattice-feedback')})
    # Load selects it for binding; a key binds it
    click_in('lattice-bind-' + pid, 'lattice-software-scroll')
    time.sleep(.3)
    click_in('lattice-hotbar-5', 'lattice-software-scroll')
    time.sleep(.5)
    key = child_text('lattice-hotbar-5', 'anchor-diag-key-name')
    ok(key == 'Field Scan Ping' or (key or '').lower().startswith('field scan'), '%s: Bind then key 5 puts the program on 5' % tag,
       {'key5': key, 'feedback': text('lattice-feedback')})
    I.shot('%s-diagnostics-bound' % tag)
    click_in('lattice-action-' + pid, 'lattice-software-scroll')
    time.sleep(.5)
    used2 = capacity_used()
    state = child_text('lattice-row-' + pid, 'lattice-module-state')
    ok(state == 'OFFLINE' and used2 == used0, '%s: Unload takes it offline and frees the capacity' % tag, {'used': [used0, used2], 'state': state})


# ---------------------------------------------------------------- keys between pages, and Esc
def ctrl(key):
    qa.key('Control_L', True)
    try:
        qa.tap(key, settle=.35)
    finally:
        qa.key('Control_L', False)
    time.sleep(.2)


def keys(tag):
    page('equipment')
    ctrl('Right')
    ok('anchor-active' in classes('lattice-app-implants'), '%s: Ctrl+Right from Equipment opens Implants' % tag, classes('lattice-app-implants'))
    ctrl('Right')
    ok('anchor-active' in classes('lattice-app-stats'), '%s: Ctrl+Right again opens Stats' % tag, classes('lattice-app-stats'))
    ctrl('Left')
    ctrl('Left')
    ok('anchor-active' in classes('lattice-app-equipment'), '%s: Ctrl+Left twice returns to Equipment' % tag, classes('lattice-app-equipment'))
    # the Equipment sub-pages: Right along the strip from PRIMARY
    I.click('character-tab-primary')
    time.sleep(.4)
    qa.tap('Right', settle=.35)
    focused = (snap().get('session') or {}).get('focused')
    ok(focused == 'character-tab-secondary', '%s: Right on PRIMARY moves to SECONDARY' % tag, focused)
    qa.tap('F1', settle=.6)
    ok(I.state() == 'Lattice', '%s: F1 switches to Diagnostics' % tag, I.state())
    # Tab opens the Inventory only from play or the Inventory itself (GameSession.HandleDeviceShortcut); inside another
    # application it is keyboard focus movement and must not leave it
    qa.tap('Tab', settle=.6)
    ok(I.state() == 'Lattice', '%s: Tab inside Diagnostics moves focus and stays in Diagnostics' % tag, {'state': I.state(), 'focused': (snap().get('session') or {}).get('focused')})
    ctrl('Right')
    ok(I.state() == 'Slate', '%s: Ctrl+Right from Diagnostics opens the Assistant' % tag, I.state())
    ctrl('Left')
    ok(I.state() == 'Lattice', '%s: Ctrl+Left from the Assistant returns to Diagnostics' % tag, I.state())
    qa.tap('F1', settle=.6)
    ok(I.state() == 'Play', '%s: F1 in Diagnostics closes it' % tag, I.state())


def escape_order(tag):
    """What Esc closes first on a character page: a drag from the body map (a press and a short sweep) ends with the
    drag-label gone, and (as the game has it, GameSession.Close) the same press closes the application; a second Esc
    in play pauses and a third resumes."""
    page('equipment')
    I.click('character-tab-armour')
    time.sleep(.8)
    _, start, _ = I.target('equipment-armour_chest')
    I.move(*start)
    qa.button(1, True)
    try:
        for i in range(1, 9):
            I.move(start[0] - 7 * i, start[1] + 3 * i)
        time.sleep(.2)
        lay = I.layout()
        dragging = any('drag-source' in (e.get('classes') or []) for e in lay['elements'])
        qa.key('Escape', True)
        time.sleep(.06)
        qa.key('Escape', False)
        time.sleep(.35)
        st = I.state()
        lay = I.layout()
        ghost = any(e.get('name') == 'equipment-drag-ghost' for e in lay['elements'])
    finally:
        qa.button(1, False)
    time.sleep(.3)
    worn = chest()
    ok(dragging, '%s: the drag from the body map started' % tag)
    ok(not ghost and worn is not None, '%s: Esc during the drag leaves no drag label and the piece where it was' % tag, {'ghost': ghost, 'chest': worn})
    S.report.setdefault('escapeOrder', {})[tag] = {'afterFirstEsc': st, 'ghost': ghost}
    note('%s: state after the first Esc during a drag' % tag, st)
    if st != 'Play':
        I.close_app()
    qa.tap('Escape', settle=.5)
    paused = I.state()
    qa.tap('Escape', settle=.5)
    ok(paused == 'Paused' and wait(lambda: I.state() == 'Play', 2, 'Play'), '%s: then Esc pauses and Esc again resumes' % tag, {'second': paused, 'third': I.state()})


def run(tag, full=True):
    I.attempt(tag + ' weapon sockets', weapon_sockets, tag)
    I.attempt(tag + ' body map', body_map, tag)
    if full:
        I.attempt(tag + ' implants', implants, tag)
        I.attempt(tag + ' stats', stats, tag)
        I.attempt(tag + ' close before Diagnostics', I.close_app)
        I.attempt(tag + ' diagnostics', diagnostics, tag)
        I.attempt(tag + ' close after Diagnostics', I.close_app)
        I.attempt(tag + ' keys', keys, tag)
    I.attempt(tag + ' close before Esc', I.close_app)
    I.attempt(tag + ' escape order', escape_order, tag)
    I.attempt(tag + ' close', I.close_app)


def body():
    I.launch(save=save())
    I.start()
    S.full_condition()
    I.at(I.DAY)
    I.follow(STREET)
    I.first_person()
    time.sleep(1.0)
    run('1080')
    if os.environ.get('SKIP_720') != '1':
        qa.cmd('resize', width=1280, height=720)
        qa.PARK = (1255, 360)
        time.sleep(2.0)
        I.follow(STREET)
        I.first_person()
        time.sleep(.6)
        run('720', full=False)
        qa.cmd('resize', width=1920, height=1080)
        qa.PARK = I.PARK_PIXEL
    note('could not do %d step(s)' % len(S.report.get('couldNot', [])), [c['step'] for c in S.report.get('couldNot', [])][:20])


if __name__ == '__main__':
    S.run(body)
