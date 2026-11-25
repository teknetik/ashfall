"""Real-input check of the Anchor's Inventory application through the angled surface (24 Nov 2026, match pass; owner:
the inventory builder, art/ashfall_interface_20261124/evidence/match-reference/inventory/README.md).

Every verb is a real X11 pointer or key event aimed at an element's screenCenter on the projected workspace
(interface_qa); the bridge only reads state. At 1920 x 1080 and again at 1280 x 720 (the pointer subset):
  select (click), double-click to wear, drag onto a worn-kit box, drag onto the hotbar strip, lock (right-click),
  number-key assign, search (typed), a filter chip, the order button, the list view and back, comparison ("Worn now"),
  a weapon mod installed by drag and removed with Remove (Equipment page), switching application by a bar click, by
  Ctrl+Right and by M / J, and the order Esc closes things in (a drag first, then the application).
Writes report.json (PASS / FAIL lines on stdout) and a few captures.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/check_anchor_inventory_native.py
     [STREET=basic_general] [SKIP_720=1]
"""
import os
import time

import interface_qa as I
from interface_qa import S, qa, ok, note

STREET = os.environ.get('STREET', 'basic_general')
# A light pack: every kind in the first two rows of the grid, and storage to spare (a mod removed from a weapon goes
# back into the pack, which refuses it when the pack is over its storage: the first run's fixture was).
PACK = [('scrap_alloy', 2), ('copper_filament', 2), ('water_flask', 2), ('trail_ration', 2), ('nano_cell', 1),
        ('field_vest', 1), ('grip_gyro_braced', 1)]


def anchor():
    return S.snap().get('anchor') or {}


def settle_open(timeout=3):
    return S.wait_for(lambda: anchor().get('phase') == 'Open' and anchor().get('pointerAccepted') and anchor().get('surfaceShown'),
                      timeout, what='Anchor open')


def quantity(item):
    return ((S.snap().get('session') or {}).get('quantities') or {}).get(item) or 0


def chest():
    return (((S.snap().get('combat') or {}).get('gearEquipped')) or {}).get('chest')


def hotbar():
    return {e['slot']: e.get('item') for e in (S.snap().get('hotbar') or [])}


def classes(name):
    return (I.element(name) or {}).get('classes') or []


def text(name):
    return (I.element(name) or {}).get('text')


def tiles():
    return [e['name'] for e in I.layout()['elements'] if (e.get('name') or '').startswith('inv-') and e.get('visible')
            and 'inventory-tile' in (e.get('classes') or [])]


def open_items():
    I.open_app('inventory', settle=.6)
    settle_open()
    I.click('lattice-app-inventory')
    time.sleep(.4)


def click_tile(name, **kw):
    return I.click(name, scroll='inventory-scroll', **kw)


def pointer_suite(tag):
    open_items()
    # select
    click_tile('inv-medkit')
    ok('selected' in classes('inv-medkit'), '%s: a click selects the medkit' % tag, classes('inv-medkit'))
    ok(text('details-title') == 'Medkit' or (text('details-title') or '').lower().startswith('medkit'), '%s: the card names it' % tag, text('details-title'))
    # lock by right-click, then unlock
    click_tile('inv-scrap_alloy', button=3)
    time.sleep(.3)
    ok('locked' in classes('inv-scrap_alloy'), '%s: right-click locks the item' % tag, classes('inv-scrap_alloy'))
    click_tile('inv-scrap_alloy', button=3)
    time.sleep(.3)
    ok('locked' not in classes('inv-scrap_alloy'), '%s: right-click again unlocks it' % tag, classes('inv-scrap_alloy'))
    # drag onto the hotbar strip
    before = hotbar()
    try:
        I._reach('inv-water_flask', 'inventory-scroll', 12)
        I.drag('inv-water_flask', 'packbar-slot7')
    except I.PointerError as e:
        I.couldnt('%s drag water flask to strip 7' % tag, e)
    time.sleep(.4)
    ok(hotbar().get(7) == 'water_flask', '%s: dragging the water flask onto strip cell 7 puts it on hotbar 7' % tag, {'before': before, 'after': hotbar()})
    # comparison and double-click to wear (the field vest swaps for the worn plate carrier)
    click_tile('inv-field_vest')
    time.sleep(.3)
    cmp = text('details-compare') or ''
    ok('Worn now' in cmp, '%s: a carried vest compares with the worn piece' % tag, cmp)
    worn = chest()
    I.double_click('inv-field_vest', scroll='inventory-scroll')
    time.sleep(.6)
    swapped = chest() == 'field_vest' and worn != 'field_vest'
    ok(swapped, '%s: double-click wears the vest' % tag, {'before': worn, 'after': chest(), 'notice': text('modal-notice')})
    if not swapped:
        I.couldnt('%s drag the carrier back: the vest was not worn, so nothing to drag' % tag)
        return
    # drag the plate carrier back onto the chest box on the figure
    try:
        I._reach('inv-' + worn, 'inventory-scroll', 12)
        I.drag('inv-' + worn, 'pack-worn-armour_chest', steps=20)
    except Exception as e:  # noqa: BLE001
        I.couldnt('%s drag %s to the chest box' % (tag, worn), e)
    time.sleep(.6)
    ok(chest() == worn, '%s: dragging the carrier onto the chest box wears it again' % tag, {'chest': chest(), 'notice': text('modal-notice')})


def keyboard_and_tools(tag):
    # number-key assign
    click_tile('inv-trail_ration')
    qa.tap('8', settle=.4)
    ok(hotbar().get(8) == 'trail_ration', '%s: with the ration selected, 8 puts it on hotbar 8' % tag, hotbar())
    # search: type into the field, then clear it
    I.click('pack-search')
    for c in 'alloy':
        qa.key(c, True)
        time.sleep(.04)
        qa.key(c, False)
        time.sleep(.05)
    time.sleep(.5)
    t = tiles()
    ok(t and all('alloy' in n for n in t), '%s: typing "alloy" leaves only alloy items' % tag, t)
    for _ in range(6):
        qa.tap('BackSpace', settle=.04)
    time.sleep(.4)
    ok(len(tiles()) > 4, '%s: clearing the search shows the pack again' % tag, len(tiles()))
    # a filter chip and back
    I.click('pack-filter-salvage')
    ok(text('pack-filter-name') == 'SALVAGE', '%s: the SALVAGE chip filters' % tag, text('pack-filter-name'))
    I.click('pack-filter-all')
    # order
    before = text('pack-sort')
    I.click('pack-sort')
    ok(text('pack-sort') != before, '%s: the order button changes the order' % tag, {'before': before, 'after': text('pack-sort')})
    for _ in range(3):
        I.click('pack-sort')
    # list view and back
    I.click('pack-view-format')
    ok('pack-ledger' in classes('inventory-grid'), '%s: the list toggle shows the ledger' % tag, classes('inventory-grid'))
    I.click('pack-view-format')
    ok('pack-ledger' not in classes('inventory-grid'), '%s: and back to pictures' % tag, classes('inventory-grid'))


def mods(tag):
    """Equipment page, sidearm: the fitted grip removed with Remove, then fitted again by dragging it onto its socket."""
    I.click('lattice-app-equipment')
    time.sleep(.5)
    I.attempt('secondary tab', I.click, 'character-tab-secondary')
    time.sleep(.5)
    grip = 'grip_stabilised_pistol'
    q0 = quantity(grip)
    # review-2 code review I2: the sockets lie below the fold of character-scroll; a click without scrolling went to the
    # footer and the check reported a product fault. Reach the socket inside its own viewport first.
    if I.attempt('pick the grip socket', I.click, 'socket-grip', scroll='character-scroll') is None:
        return
    time.sleep(.4)
    # Remove takes off what is selected: only go on when the socket's own pane is the selection (inv run 2: the
    # weapon slot stayed selected and Remove took the pistol off instead).
    pane = I.element('weapon-socket-details') or {}
    if not pane.get('visible'):
        ok(False, '%s: a click on the grip socket selects it (its pane shows)' % tag, {'pane': pane.get('visible'), 'socket': classes('socket-grip')})
        I.shot('%s-equipment-sidearm' % tag)
        return
    I.attempt('Remove', I.click, 'character-remove')
    time.sleep(.5)
    q1 = quantity(grip)
    ok(q1 == q0 + 1, '%s: Remove returns the fitted grip to the pack' % tag, {'before': q0, 'after': q1, 'result': text('equipment-result')})
    if q1 != q0 + 1:
        I.shot('%s-equipment-sidearm' % tag)
        return
    try:
        I._reach('socket-grip', 'character-scroll', 12)
        I._reach('inv-' + grip, 'inventory-scroll', 12)
        I.drag('inv-' + grip, 'socket-grip', steps=20)
    except Exception as e:  # noqa: BLE001
        I.couldnt('%s drag the grip onto its socket' % tag, e)
        I.attempt('fit button', I.click, 'fit-mod-' + grip)
    time.sleep(.6)
    q2 = quantity(grip)
    ok(q2 == q0, '%s: dragging the grip onto the socket fits it again' % tag, {'before': q1, 'after': q2})
    I.shot('%s-equipment-sidearm' % tag)


def bounds(name, lay):
    e = I.element(name, lay)
    return (e or {}).get('bounds') if e and e.get('visible') else None


def layout_rules(tag):
    """review-2 (25 Nov 2026): what the frames showed cut or small, asserted on the laid-out workspace (panel units).
    The rig cuts its top-left, top-right and bottom-right corners about 45 units deep; nothing the player reads may sit
    in a cut (with a 10-unit margin), the card's last row stays above its foot, the header's counts are whole or
    hidden, the grid pictures are concept 1's size, the leaders bend."""
    lay = I.layout()
    a = anchor()
    w, h = (a.get('panelSize') or [870, 563])[:2]
    cut = 45 + 10

    def clear(name, corner):
        b = bounds(name, lay)
        if not b:
            return None
        x0, y0, x1, y1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
        if corner == 'tr':
            return (w - x1) + y0
        if corner == 'tl':
            return x0 + y0
        return (w - x1) + (h - y1)  # br
    for name, corner in (('close', 'tr'), ('anchor-close-hint', 'br'), ('anchor-hints', 'br'), ('anchor-status', 'tr'), ('lattice-status', 'tl')):
        c = clear(name, corner)
        ok(c is None or c >= cut, '%s: %s keeps clear of the %s chamfer (%s >= %d)' % (tag, name, corner, c, cut), bounds(name, lay))
    kinds = I.element('pack-kinds', lay) or {}
    if kinds.get('visible'):
        kb, wb = kinds.get('bounds'), bounds('pack-weight-capacity', lay) or bounds('pack-weight-meter', lay)
        ok(not wb or kb[0] + kb[2] <= wb[0] - 4, '%s: the header counts end before the weight (whole, no ellipsis)' % tag, {'kinds': kb, 'weight': wb, 'text': kinds.get('text')})
    else:
        note('%s: header counts hidden (no room)' % tag, kinds.get('text'))
    card, sc = bounds('inventory-details', lay), bounds('details-scroll', lay)
    if card and sc:
        ok(sc[1] + sc[3] <= card[1] + card[3] - 6, '%s: the card facts end at least 6 units above its foot' % tag, {'scroll': sc, 'card': card})
    icons = [e['bounds'] for e in lay['elements'] if e.get('panel') == 'anchor' and e.get('visible') and 'inventory-tile-icon' in (e.get('classes') or [])]
    if icons:
        tall = sorted(b[3] for b in icons)[len(icons) // 2]
        ok(tall >= 40, '%s: grid pictures are about 44 units tall (median %.1f)' % (tag, tall), len(icons))
    # item cells and the free cells drawn up to the pack's capacity (a pack of eight kinds fills two rows of items)
    grid, scroll = [e for e in lay['elements'] if e.get('visible') and e.get('panel') == 'anchor'
                    and ({'inventory-tile', 'pack-cell'} & set(e.get('classes') or []))], bounds('inventory-scroll', lay)
    if grid and scroll:
        # The free cells drawn up to capacity are unnamed and not in the layout, so the viewport is measured instead:
        # tall enough for three rows of cells (pitch from the item cells), and no item cell in it cut at its foot.
        cell = sorted(e['bounds'][3] for e in grid)[len(grid) // 2]
        tops = sorted({round(e['bounds'][1], 1) for e in grid})
        pitch = (tops[1] - tops[0]) if len(tops) > 1 else cell + 4
        rows = [t for t in tops if scroll[1] - 1 <= t <= scroll[1] + scroll[3]]
        cut_rows = [t for t in rows if t + cell > scroll[1] + scroll[3] + 1]
        ok(scroll[3] >= 3 * pitch - (pitch - cell) - 1 and not cut_rows, '%s: the grid shows three whole rows' % tag,
           {'viewport': scroll, 'cell': cell, 'pitch': pitch, 'cut': cut_rows})


def workspace_pass(tag):
    """Task workspace (25 Nov 2026): the two weights are told apart in words (PACK in the header, CARRY in the footer);
    the figure is the still hologram and every worn-kit leader ends at the body's outline (the hidden
    pack-figure-outline label: side, end, the outline at that height); nothing is cut at a scroll foot on the Items page;
    a pack item dropped on the figure away from any box behaves as on main (refused, nothing worn or moved; the
    refusal on the notice line, where this page shows it)."""
    from check_anchor_pages_native import cut_rows, outline_faults
    open_items()
    click_tile('inv-medkit')
    time.sleep(.4)
    lay = I.layout()
    pack, carry = (I.element('pack-weight-capacity', lay) or {}).get('text') or '', (I.element('anchor-carry', lay) or {}).get('text') or ''
    ok(pack.startswith('PACK ') and carry.startswith('CARRY '), '%s: the header says PACK and the footer CARRY' % tag, {'header': pack, 'footer': carry})
    ok('anchor-figure-hologram' in ((I.element('pack-figure-image', lay) or {}).get('classes') or []), '%s: the Items figure is the still hologram' % tag)
    n, faults = outline_faults((I.element('pack-figure-outline', lay) or {}).get('text'))
    ok(n >= 6 and not faults, '%s: every worn-kit leader ends at the body\'s edge (%d checked)' % (tag, n), faults)
    cuts = cut_rows(lay)
    ok(not cuts, '%s: the Items page cuts no lettering at a scroll foot' % tag, cuts)
    # a drop on the figure away from the boxes: main's refusal, nothing worn, nothing lost
    worn, q0 = chest(), quantity('scrap_alloy')
    try:
        _, start, _ = I._reach('inv-scrap_alloy', 'inventory-scroll', 12)
        fig = I.element('pack-figure-image')
        dest = I.screen_point(fig, I.layout())
        I.drag('inv-scrap_alloy', (dest[0], dest[1]), steps=16)
    except Exception as e:  # noqa: BLE001
        I.couldnt('%s drop a pack item on the figure away from the boxes' % tag, e)
    time.sleep(.5)
    said = text('modal-notice') or ''
    ok(chest() == worn and quantity('scrap_alloy') == q0 and 'worn-kit box' in said
       and 'anchor-notice-foreign' not in classes('modal-notice'),
       '%s: a pack item dropped on the figure away from a box changes nothing and the refusal shows on the notice line' % tag,
       {'chest': [worn, chest()], 'alloy': [q0, quantity('scrap_alloy')], 'notice': said, 'result': text('equipment-result')})


def notices(tag):
    """review-2 finding 2: the Anchor's notice line says what concerns the Anchor. A notice raised while it is open
    (Field Pack) shows; the development echo ("Dev") does not (hidden by class anchor-notice-foreign)."""
    click_tile('inv-trail_ration')
    qa.tap('9', settle=.4)  # "Trail Ration on hotbar 9." raised while the Inventory is open
    c = classes('modal-notice')
    ok('anchor-notice-foreign' not in c, '%s: a notice raised in the Anchor shows on its notice line' % tag, {'text': text('modal-notice'), 'classes': c})
    qa.cmd('dev.survival.set')
    time.sleep(.4)
    c = classes('modal-notice')
    ok('anchor-notice-foreign' in c, '%s: the development echo stays off the notice line' % tag, {'text': text('modal-notice'), 'classes': c})


def weapon_card(tag):
    """The worn rifle picked on the figure: the turning view, the five rows, More shows the facts in their place and Back
    returns (review-2 finding 8: the facts lay under the panel)."""
    I.click('pack-worn-primary')
    time.sleep(1.2)
    lay = I.layout()
    ok((I.element('details-view', lay) or {}).get('visible'), '%s: the rifle turns in the card' % tag)
    more = I.element('details-more', lay) or {}
    if not more.get('visible'):
        note('%s: the card has room for its facts (no More)' % tag, bounds('details-scroll', lay))
        return
    I.shot(tag + '-weapon-card')
    I.click('details-more')
    time.sleep(.4)
    lay = I.layout()
    ok((I.element('details-scroll', lay) or {}).get('visible') and not (I.element('details-numbers', lay) or {}).get('visible'),
       '%s: More shows the facts in place of the numbers' % tag, {'scroll': bounds('details-scroll', lay)})
    I.shot(tag + '-weapon-more')
    I.click('details-more')
    time.sleep(.3)
    ok((I.element('details-numbers') or {}).get('visible'), '%s: and Back shows the numbers again' % tag)


def narrow_column(tag):
    """Equipment page: the pack's narrow column filters with one button; the grid sits under the tools, whole rows."""
    I.click('lattice-app-equipment')
    time.sleep(.6)
    lay = I.layout()
    chips = [e for e in lay['elements'] if (e.get('name') or '').startswith('pack-filter-') and e.get('visible') and e['name'] != 'pack-filter-name']
    btn = I.element('pack-cycle-filter', lay) or {}
    ok(btn.get('visible') and not chips, '%s: the narrow column shows one filter button, no chip column' % tag, [c['name'] for c in chips])
    if btn.get('visible'):
        before = text('pack-filter-name')
        I.click('pack-cycle-filter')
        ok(text('pack-filter-name') != before, '%s: the filter button changes the filter' % tag, {'before': before, 'after': text('pack-filter-name')})
        I.click('pack-cycle-filter')
        for _ in range(8):
            if (text('pack-filter-name') or '') == 'ALL ITEMS':
                break
            I.click('pack-cycle-filter')
    lay = I.layout()
    tb, sc = bounds('pack-toolbar', lay), bounds('inventory-scroll', lay)
    ok(tb and sc and sc[1] - (tb[1] + tb[3]) <= 8, '%s: the grid sits directly under the tools' % tag, {'tools': tb, 'grid': sc})
    I.shot(tag + '-equipment-column')
    I.click('lattice-app-inventory')
    time.sleep(.4)


def switching(tag):
    I.click('lattice-app-stats')
    time.sleep(.4)
    ok('pack-stats-view' in classes('inventory-panel'), '%s: a click on STATS opens the Stats page' % tag, classes('inventory-panel'))
    qa.key('Control_L', True)
    try:
        qa.tap('Right', settle=.3)
    finally:
        qa.key('Control_L', False)
    ok('anchor-active' in classes('lattice-app-craft'), '%s: Ctrl+Right walks to Craft' % tag, classes('lattice-app-craft'))
    qa.tap('m', settle=.6)
    ok(I.state() == 'Map', '%s: M switches to the Map' % tag, I.state())
    qa.tap('j', settle=.6)
    ok(I.state() == 'Journal', '%s: J switches to the Journal' % tag, I.state())
    I.click('lattice-app-inventory')
    ok(S.wait_for(lambda: I.state() == 'Inventory', 2, what='Inventory'), '%s: a click on INVENTORY returns to the pack' % tag, I.state())


def escape_order(tag):
    """The order Esc closes things in, as the game has it: Esc during a drag ends the drag cleanly (no ghost, no
    drag-source left) and closes the application in the same press (GameSession.Close: the narrow item details,
    retired in the Anchor, were the only thing closed first); the next Esc, in play, opens the pause menu and a third
    returns to play."""
    _, start, _ = I._reach('inv-medkit', 'inventory-scroll', 12)
    I.move(*start)
    qa.button(1, True)
    try:
        for i in range(1, 9):
            I.move(start[0] - 6 * i, start[1] + 4 * i)
        time.sleep(.2)
        dragging = any('drag-source' in (e.get('classes') or []) for e in I.layout()['elements'])
        # raw key events: qa.tap() focuses the window and recentres the pointer, which would end the drag itself
        qa.key('Escape', True)
        time.sleep(.06)
        qa.key('Escape', False)
        time.sleep(.3)
        st = I.state()
        still = any('drag-source' in (e.get('classes') or []) for e in I.layout()['elements'])
    finally:
        qa.button(1, False)
    ok(dragging, '%s: the drag started' % tag)
    ok(st == 'Play' and not still, '%s: Esc during a drag ends it cleanly and closes the application' % tag, {'state': st, 'stillDragging': still})
    S.report.setdefault('escapeOrder', {})[tag] = {'afterFirstEsc': st, 'dragLeft': still}
    time.sleep(.3)
    qa.tap('Escape', settle=.5)
    paused = I.state()
    qa.tap('Escape', settle=.5)
    ok(paused == 'Paused' and S.wait_for(lambda: I.state() == 'Play', 2, what='Play'), '%s: then Esc pauses and Esc again resumes' % tag, {'second': paused, 'third': I.state()})


def run(tag, full=True):
    I.attempt(tag + ' pointer suite', pointer_suite, tag)
    I.shot(tag + '-after-pointer')
    I.attempt(tag + ' layout rules', layout_rules, tag)
    I.attempt(tag + ' workspace pass', workspace_pass, tag)
    if full:
        I.attempt(tag + ' notices', notices, tag)
    I.attempt(tag + ' weapon card', weapon_card, tag)
    if full:
        I.attempt(tag + ' narrow column', narrow_column, tag)
        I.attempt(tag + ' keyboard and tools', keyboard_and_tools, tag)
        I.attempt(tag + ' mods', mods, tag)
        I.attempt(tag + ' switching', switching, tag)
    I.attempt(tag + ' escape order', escape_order, tag)
    I.close_app()


def save():
    """The fixture with Armour Handling 20 (the field vest asks for it: inv run 2 refused the double-click on that)."""
    import json
    folder = I.fixture_save(extra_items=PACK)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    for k in s['character']['skills']:
        if k['id'] == 'armourHandling':
            k['count'] = 20
    # The fixture wears the Warden Plate Carrier, which asks for Strength 12 to put on again: refine run 1 dragged it
    # back onto the chest box and the model refused it ("Requires Strength 12."), which proved the drop reached
    # CharacterModel.TryEquip but left the wear untested. The colonist gets the strength the carrier asks for.
    for a in s['character'].get('attributes') or []:
        if a['id'] == 'strength':
            a['count'] = max(a.get('count') or 0, 12)
    path.write_text(json.dumps(s, indent=1))
    return folder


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
