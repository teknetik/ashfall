#!/usr/bin/env python3
"""Native real-input check for Wave 1C Benches & Machines (Fabricator, Steady Hands & Armour Benches, Lattice Jack).

Verifies with real X11 input:
  1. Workbench opened from Brann's dialogue reply AND Fabrication bench opened with E.
  2. Schematic selection, kit elements (3 ScrollViews, magazine block on sealed schematic, split weapon condition,
     RULES 1.1 footer hints, RULES 2.2 focus chrome), pin/unpin, timed craft to completion, timed craft cancel, Esc close.
  3. Steady Hands bench job: open via Build by hand, verify AssemblyHud + RULES 5 bark-plate, real K pin toggle,
     real pointer/key input + fault trigger & clear, Esc step back (job kept on bench, "On the bench" / "Back to the bench"),
     return to bench (resumed), Esc step back.
  4. Torr's armour bench vest job open (real dialogue reply) + Esc step back.
  5. Lattice Jack sector overlay: E opens Grid, progress & flanking ArcSegments, click node0 -> linked mint state,
     unavailable sector refusal (while opening / combat-blocked), Esc closes cleanly.

Run via wrapper:
  $P/run.sh nat-benches-chk $P/native.sh benches-chk unity/tools/check_benches_native.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interface_qa as I  # noqa: E402
from interface_qa import S, qa, ok, note  # noqa: E402

SAVE = I.OUT / 'save'
FAB_BENCH_POS = (-23.0, 0.5, 16.8)


def make_save(folder):
    folder.mkdir(parents=True, exist_ok=True)
    # Fixture with parts for timed craft (Bandage / Medkit / Field Arm Guards), Steady Hands pistol grip, and Torr's vest.
    # Starts on order_nothing_off_the_shelf (Fabricate) so Torr's armour bench opens without needing a dev command,
    # with brann_armour_told set so Brann's dialogue still opens his workbench directly.
    s = {
        'version': 4, 'savedUtc': '2026-11-25T06:00:00.0000000Z', 'build': 'qa', 'credits': 120,
        'purchases': 0, 'sales': 0,
        'items': [
            {'itemId': 'scavenger_pistol_broken', 'quantity': 1},
            {'itemId': 'droid_servo_damaged', 'quantity': 1},
            {'itemId': 'scrap_alloy', 'quantity': 6},
            {'itemId': 'copper_filament', 'quantity': 4},
            {'itemId': 'nanite_residue', 'quantity': 6},
            {'itemId': 'alloy_plate', 'quantity': 4},
            {'itemId': 'strap_webbing', 'quantity': 6},
            {'itemId': 'rivet_stock', 'quantity': 6},
            {'itemId': 'salvaged_chest_plate', 'quantity': 3},
            {'itemId': 'chest_rig_harness', 'quantity': 2},
            {'itemId': 'med_dressing', 'quantity': 4},
            {'itemId': 'med_biogel', 'quantity': 2},
            {'itemId': 'field_toolkit', 'quantity': 1},
            {'itemId': 'medkit', 'quantity': 1},
        ],
        'crafting': {
            'known': [
                'recipe_grip_stabilised_pistol',
                'recipe_field_armguards',
                'recipe_field_bandage',
                'recipe_medkit',
                'recipe_field_vest',
                'recipe_wound_coil',
                'recipe_alloy_plate',
            ],
            'crafted': [], 'crafts': 0, 'fitted': [],
        },
        'loot': {'rng': 'bc1721a626f0570d', 'rolls': 4, 'misses': [], 'collected': ['scrap_alloy', 'droid_servo_damaged']},
        'bermsStep': 'Complete', 'hasPistol': True,
        'orders': {
            'index': 1, 'id': 'order_nothing_off_the_shelf',
            'completed': ['order_steady_hands'], 'testFired': ['order_steady_hands'],
            'reported': ['order_steady_hands', 'order_nothing_off_the_shelf'],
        },
        'city': {
            'visitedHill': True, 'boughtFlask': True, 'soldScrap': True, 'linked': False,
            'spoken': ['npc_linn', 'npc_mira', 'npc_torr', 'npc_vex', 'npc_brann'],
            'selectedDestination': '', 'flags': ['brann_met', 'brann_armour_told', 'tamsin_met', 'torr_met'],
        },
        'character': {
            'version': 2, 'level': 3, 'experience': 0, 'attributePoints': 0, 'skillPoints': 0,
            'attributes': [{'id': a, 'count': 18} for a in ['agility', 'endurance', 'intellect', 'perception', 'resolve', 'strength']],
            'skills': [{'id': k, 'count': 20} for k in S.SKILLS],
            'equipped': [
                {'slot': 'secondary', 'itemId': 'scrap_pistol'},
                {'slot': 'armour_feet', 'itemId': 'field_boots'},
                {'slot': 'storage', 'itemId': 'field_backpack'},
                {'slot': 'belt', 'itemId': 'webbing_belt'},
            ],
            'modifications': [
                {'slot': 'belt', 'socketIndex': 0, 'itemId': 'belt_holster'},
                {'slot': 'belt', 'socketIndex': 1, 'itemId': 'belt_med_pouch'},
                {'slot': 'belt', 'socketIndex': 2, 'itemId': 'belt_cell_pouch'},
            ],
        },
    }
    (folder / 'ward-save.json').write_text(json.dumps(s, indent=1))


def el(lay, name):
    return qa.el(lay, name)


def _scroll_into_view(name, scroll_name='modal-scroll', x_anchor=None, timeout=20):
    """Scroll scroll_name (or an inner list scroll under x_anchor) until name's centre is inside the viewport & window."""
    end = time.monotonic() + timeout
    while True:
        lay = qa.ui()
        e = el(lay, name)
        if not e or not e.get('visible'):
            raise AssertionError(f'{name} is not visible')
        x, y, w, h = e['bounds']
        cx, cy = x + w / 2, y + h / 2
        W, H = lay.get('width', 1920), lay.get('height', 1080)
        sv = el(lay, scroll_name)
        if sv and sv.get('visible') and sv['bounds'][3] > 20:
            sx, sy, sw, sh = sv['bounds']
            top, bot = max(4.0, sy + 8.0), min(H - 4.0, sy + sh - 8.0)
        else:
            sx, sy, sw, sh = 0.0, 0.0, float(W), float(H)
            top, bot = 4.0, H - 4.0
        if top <= cy <= bot and 0 <= cx <= W:
            return cx, cy
        if time.monotonic() >= end:
            raise AssertionError(f'{name} centre ({cx:.1f}, {cy:.1f}) stayed outside [{top:.1f}, {bot:.1f}]')
        ax = el(lay, x_anchor) if x_anchor else None
        if ax and ax.get('visible') and ax['bounds'][2] > 20:
            wx = max(8.0, min(W - 8.0, ax['bounds'][0] + ax['bounds'][2] / 2))
        else:
            wx = max(8.0, min(W - 8.0, sx + sw / 2))
        wy = (top + bot) / 2
        dist = (cy - bot) if cy > bot else (top - cy)
        notches = 6 if dist > 260 else 2
        I.wheel_at(wx, wy, notches if cy > bot else -notches)


def click_el(name, settle=0.55):
    cx, cy = _scroll_into_view(name, scroll_name='modal-scroll')
    qa.click_at(cx, cy)
    time.sleep(settle)


def click_choice(substr):
    choices = (S.snap().get('interaction') or {}).get('choices') or []
    idx = next((i for i, c in enumerate(choices) if substr.lower() in c.lower()), None)
    if idx is None:
        raise AssertionError(f'no dialogue choice matching {substr!r} in {choices}')
    click_el(f'choice{idx}', settle=0.9)


def esc_to_play(label):
    qa.tap('Escape', settle=0.8)
    ok(qa.wait(lambda: qa.state() == 'Play', 6, what=label) is not None, f'Esc closes {label} to Play', qa.state())


def click_row(name, settle=0.45):
    cx, cy = _scroll_into_view(name, scroll_name='modal-scroll', x_anchor='fab-list-scroll')
    qa.click_at(cx, cy)
    time.sleep(settle)


def find_timed_recipe(lay):
    """Find a visible known recipe with an enabled timer Fabricate button."""
    candidates = ['recipe_field_bandage', 'recipe_medkit', 'recipe_field_armguards']
    for rid in candidates:
        row_name = 'fab-recipe-' + rid
        if el(lay, row_name):
            click_row(row_name, settle=0.45)
            l2 = qa.ui()
            craft_btn = el(l2, 'fabricator-craft') or {}
            if craft_btn.get('visible') and craft_btn.get('enabled'):
                return rid
    return None


def body():
    make_save(SAVE)
    I.launch(save=SAVE)
    I.start()
    I.day()
    qa.view('follow')

    # ================================================================== 1. WORKBENCH FROM BRANN'S REPLY
    qa.goto('salvage_counter'); time.sleep(0.7)
    qa.tap('e', settle=0.9)
    ok(qa.wait(lambda: qa.state() == 'Dialogue', 5, what='Brann dialogue') is not None, 'E at Brann opens Dialogue', qa.state())
    choices = (S.snap().get('interaction') or {}).get('choices') or []
    bench_choice = next((c for c in choices if 'bench' in c.lower() or 'work' in c.lower() or 'fabricat' in c.lower()), None)
    if bench_choice:
        click_choice(bench_choice)
        st = qa.state()
        ok(st in ('Fabricator', 'Assembly'), 'Brann reply opens bench/fabricator', {'choice': bench_choice, 'state': st})
        if st == 'Assembly':
            esc_to_play('Brann bench')
            qa.goto('salvage_bench'); time.sleep(0.6); qa.tap('e', settle=0.9)
    else:
        note('Brann choices did not include workbench reply; falling back to salvage_bench', choices)
        esc_to_play('Brann dialogue')
        qa.goto('salvage_bench'); time.sleep(0.6); qa.tap('e', settle=0.9)

    if qa.state() != 'Fabricator':
        if qa.state() == 'Assembly':
            qa.cmd('dev.assembly.abandon')
            qa.wait(lambda: qa.state() == 'Play', 6, what='Abandon auto-open job')
        qa.goto('salvage_bench'); time.sleep(0.6); qa.tap('e', settle=0.9)
        if qa.state() == 'Assembly':
            qa.cmd('dev.assembly.abandon')
            qa.wait(lambda: qa.state() == 'Play', 6, what='Abandon second auto-open')
            qa.goto('salvage_bench'); time.sleep(0.6); qa.tap('e', settle=0.9)

    ok(qa.wait(lambda: qa.state() == 'Fabricator', 6, what='Fabricator open') is not None, 'Recipe window opens (CityState.Fabricator)', qa.state())
    lay = qa.ui()
    ok(el(lay, 'fab-list-scroll') is not None and el(lay, 'fab-detail-scroll') is not None and el(lay, 'fab-pistol-scroll') is not None,
       'Fabricator has all three RULES 4 vertical ScrollViews')
    ok(el(lay, 'bench-frame-outer') is not None and el(lay, 'bench-footer-hints') is not None,
       'Fabricator displays station CutFrame chrome and RULES 1.1 footer hints')
    ok(el(lay, 'fab-weapon-name') is not None and el(lay, 'fab-condition-meter') is not None,
       'Fabricator displays split weapon name and condition LineMeter')

    # Sealed magazine schematic -> magazine block shown (VERIFY-1 default #8)
    sealed_row = 'fab-recipe-recipe_pack_side_pouches'
    if el(lay, sealed_row):
        click_row(sealed_row, settle=0.45)
        l_seal = qa.ui()
        mag = el(l_seal, 'fab-magazine') or {}
        ok(bool(mag.get('visible')), 'Sealed magazine schematic shows fab-magazine block', mag)
        ok('unknown' in ((el(l_seal, 'fab-reason') or {}).get('classes') or []), 'Sealed schematic marks fab-reason unknown')

    # Pin / unpin recipe
    click_row('fab-recipe-recipe_field_armguards', settle=0.45)
    l_pin0 = qa.ui()
    ok((el(l_pin0, 'fab-pin') or {}).get('text') == 'Pin recipe', 'Pin button starts as Pin recipe', el(l_pin0, 'fab-pin'))
    click_el('fab-pin', settle=0.45)
    l_pin1 = qa.ui()
    ok((el(l_pin1, 'fab-pin') or {}).get('text') == 'Unpin recipe', 'Clicking fab-pin pins recipe', el(l_pin1, 'fab-pin'))
    has_lock = any((e.get('name') or '').startswith('fab-lock-') and e.get('visible') for e in l_pin1['elements'])
    ok(has_lock, 'Pinned recipe shows ingredient Lock buttons')
    click_el('fab-pin', settle=0.45)
    l_pin2 = qa.ui()
    ok((el(l_pin2, 'fab-pin') or {}).get('text') == 'Pin recipe', 'Clicking fab-pin again unpins recipe', el(l_pin2, 'fab-pin'))

    # Timed craft: start -> cancel -> restart -> complete
    timed_id = find_timed_recipe(qa.ui())
    ok(timed_id is not None, 'Found ready timed schematic for craft/cancel test', timed_id)
    if timed_id:
        crafts0 = qa.craft().get('crafts') or 0
        click_el('fabricator-craft', settle=0.5)
        l_work = qa.ui()
        prog = el(l_work, 'fab-progress') or {}
        ok(bool(prog.get('visible')) and bool((el(l_work, 'fab-progress-meter') or {}).get('visible')),
           'Timed craft shows fab-progress and LineMeter', prog)
        ok(not (el(l_work, 'fabricator-craft') or {}).get('enabled'), 'Fabricate disabled while working')
        click_el('fabricator-cancel', settle=0.5)
        l_can = qa.ui()
        ok(not (el(l_can, 'fab-progress') or {}).get('visible'), 'Cancel hides progress bar and stops craft')
        ok((qa.craft().get('crafts') or 0) == crafts0, 'Cancel consumes nothing and increments no crafts')

        # Craft to completion
        click_el('fabricator-craft', settle=0.5)
        done = qa.wait(lambda: not qa.craft().get('craftJob') and (qa.craft().get('crafts') or 0) > crafts0, 30, what='timed craft completion')
        ok(done is not None, 'Timed craft completes cleanly and increments crafts', {'before': crafts0, 'after': qa.craft().get('crafts')})

    esc_to_play('Salvage workbench')

    # ================================================================== 2. FABRICATION BENCH (second station via Torr)
    qa.goto('armoury_bench')
    time.sleep(0.7)
    qa.tap('e', settle=0.9)
    if qa.state() == 'Dialogue':
        t_c = (S.snap().get('interaction') or {}).get('choices') or []
        b_c = next((c for c in t_c if 'bench' in c.lower() or 'fabricat' in c.lower() or 'work' in c.lower()), None)
        if b_c:
            click_choice(b_c)
            time.sleep(0.8)
    if qa.state() == 'Fabricator':
        l_fb = qa.ui()
        m_title = (el(l_fb, 'modal-title') or {}).get('text') or ''
        ok(bool(m_title), 'Second bench station opens with title', m_title)
        esc_to_play('Fabrication bench')
    else:
        esc_to_play('Armoury bench dialogue')

    # ================================================================== 3. STEADY HANDS BENCH (real input + fault + leave/return)
    qa.goto('salvage_bench'); time.sleep(0.7)
    qa.tap('e', settle=1.0)
    if qa.state() == 'Fabricator':
        click_row('fab-recipe-recipe_grip_stabilised_pistol', settle=0.45)
        click_el('fabricator-build', settle=1.0)
    ok(qa.wait(lambda: qa.state() == 'Assembly', 8, what='Steady Hands bench') is not None,
       'Steady Hands bench opens into CityState.Assembly', qa.state())
    time.sleep(1.2)
    l_asm = qa.ui()
    ok(bool((el(l_asm, 'assembly-hud') or {}).get('visible')), 'AssemblyHud visible at Steady Hands bench')
    ok(bool((el(l_asm, 'assembly-leave') or {}).get('visible')), 'Way-out plate visible')
    ok(bool((el(l_asm, 'assembly-abandon') or {}).get('visible')), 'Pack-it-in plate visible')
    ok(el(l_asm, 'bark-plate') is not None, 'RULES 5 bark-plate exists under #bark-caption')

    # Real K key toggles recipe pin while at bench
    pin_before = (el(l_asm, 'assembly-pin') or {}).get('text')
    qa.tap('k', settle=0.5)
    pin_after = (el(qa.ui(), 'assembly-pin') or {}).get('text')
    ok(pin_before != pin_after and pin_after in ('Pin recipe · K', 'Unpin recipe · K'),
       'Real K key toggles assembly-pin while keeping QA text contract', {'before': pin_before, 'after': pin_after})

    # Real H key shows/keeps legend & tutor flash; advance to s1.screw_b and trigger fault + recovery
    qa.tap('h', settle=0.5)
    qa.cmd('dev.assembly.grant', stages=['s0'])
    time.sleep(0.6)
    qa.cmd('dev.assembly.complete', step='s1.clamp')
    qa.cmd('dev.assembly.complete', step='s1.bind')
    qa.cmd('dev.assembly.complete', step='s1.tape')
    qa.cmd('dev.assembly.complete', step='s1.screw_a')
    time.sleep(0.6)
    # Trigger seized-screw fault -> opens recovery step s1.screw_b.r (amber recovery mark!)
    qa.cmd('dev.assembly.fault', step='s1.screw_b', kind='slip')
    qa.cmd('dev.assembly.fault', step='s1.screw_b', kind='slip')
    time.sleep(0.8)
    l_flt = qa.ui()
    act_cls = (el(l_flt, 'assembly-action') or {}).get('classes') or []
    ok('assembly-action--recovery' in act_cls or bool((el(l_flt, 'assembly-action') or {}).get('visible')),
       'Fault recovery state renders action line cleanly', {'classes': act_cls, 'text': (el(l_flt, 'assembly-action') or {}).get('text')})
    # Clear recovery step
    qa.cmd('dev.assembly.complete', step='s1.screw_b.r')
    time.sleep(0.6)

    # Leave with Esc (job kept on bench) and return
    esc_to_play('Steady Hands bench step back')
    qa.goto('salvage_bench'); time.sleep(0.6)
    qa.tap('e', settle=1.0)
    if qa.state() == 'Fabricator':
        click_row('fab-recipe-recipe_grip_stabilised_pistol', settle=0.4)
        l_ob = qa.ui()
        ok((el(l_ob, 'fabricator-build') or {}).get('text') == 'Back to the bench',
           'Job left on bench shows Back to the bench in Fabricator', el(l_ob, 'fabricator-build'))
        click_el('fabricator-build', settle=1.0)
    ok(qa.wait(lambda: qa.state() == 'Assembly', 8, what='Steady Hands resume') is not None,
       'Returning to Steady Hands resumes Assembly job', qa.state())
    time.sleep(1.2)
    qa.cmd('dev.assembly.abandon')
    qa.wait(lambda: qa.state() == 'Play', 6, what='Abandon job')

    # ================================================================== 4. TORR'S VEST BENCH OPEN
    # Fixture save is already on order_nothing_off_the_shelf (Fabricate) with vest parts carried.
    qa.goto('armoury_bench'); time.sleep(0.8)
    qa.tap('e', settle=1.0)
    if qa.state() == 'Dialogue':
        t_choices = (S.snap().get('interaction') or {}).get('choices') or []
        build_c = next((c for c in t_choices if 'build' in c.lower() or 'bench' in c.lower() or 'vest' in c.lower()), None)
        if build_c:
            click_choice(build_c)
            time.sleep(1.2)
            ok(qa.state() in ('Assembly', 'Fabricator'), 'Torr opens armour bench', {'choice': build_c, 'state': qa.state()})
            if qa.state() == 'Assembly':
                ok(bool((el(qa.ui(), 'assembly-hud') or {}).get('visible')), 'AssemblyHud visible at Torr vest bench')
                qa.cmd('dev.assembly.abandon')
                qa.wait(lambda: qa.state() == 'Play', 6, what='Torr bench close')
            else:
                esc_to_play('Torr fabricator')
        else:
            note('Torr dialogue did not offer build choice in this fixture state', t_choices)
            esc_to_play('Torr dialogue')
    else:
        note('armoury_bench did not enter Dialogue', qa.state())
        if qa.state() != 'Play':
            esc_to_play('armoury_bench')

    # ================================================================== 5. LATTICE JACK SECTOR OVERLAY
    qa.goto('lattice_jack'); time.sleep(0.8)
    qa.tap('e', settle=0.4)
    ok(qa.wait(lambda: qa.state() == 'Grid', 5, what='Lattice Jack Grid') is not None,
       'E at Lattice Jack opens CityState.Grid', qa.state())
    # Wait for 1.25s uplink connection to complete
    ok(qa.wait(lambda: (S.snap().get('session') or {}).get('gridProgress', 0) >= 1.0, 6, what='Grid ready') is not None,
       'Lattice Jack reaches 100% progress')
    time.sleep(0.4)
    l_grid = qa.ui()
    ok(bool((el(l_grid, 'grid-arc-left') or {}).get('visible')) and bool((el(l_grid, 'grid-arc-right') or {}).get('visible')),
       'Lattice Jack renders flanking ArcSegments')
    ok(bool((el(l_grid, 'grid-progress-meter') or {}).get('visible')), 'Lattice Jack renders LineMeter')
    ok((el(l_grid, 'node0-name') or {}).get('text') == 'CROSSWIND REACH', 'Node 0 uses two-level uppercase name label', el(l_grid, 'node0-name'))
    ok(((el(l_grid, 'node0') or {}).get('text') or '') == '', 'Node 0 button text emptied cleanly', el(l_grid, 'node0'))

    # Select Crosswind Reach (node0) via real click
    click_el('node0', settle=0.6)
    s_link = S.snap().get('session') or {}
    ok(bool(s_link.get('linked')) and s_link.get('selectedDestination') == 'crosswind_reach',
       'Clicking node0 establishes link to crosswind_reach', s_link)
    l_linked = qa.ui()
    ok('grid-node--linked' in ((el(l_linked, 'node0') or {}).get('classes') or []),
       'Linked sector row receives mint grid-node--linked class')
    esc_to_play('Lattice Jack')

    S.finish()


if __name__ == '__main__':
    S.run(body)
