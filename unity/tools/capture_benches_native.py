#!/usr/bin/env python3
"""Visual captures for Wave 1C Benches & Machines across day, dusk, Larger Text and 1280x720.

Captures every screen to compare beside boards/benches/sheet-1.png and sheet-2.png:
  Day (13:00, 1080p):
    01-fab-ready, 02-fab-short, 03-fab-working, 04-fab-sealed, 05-fab-pinned, 06-fab-on-bench,
    07-asm-first-use, 08-asm-fault, 09-asm-vest,
    10-jack-opening, 11-jack-choose, 12-jack-linked
  Dusk (20:30, 1080p):
    13-dusk-fab, 14-dusk-jack-linked
  Larger Text (13:00, 1080p):
    15-large-fab, 16-large-asm, 17-large-jack
  720p (13:00, 1280x720):
    18-720-fab, 19-720-asm, 20-720-jack

Run via wrapper:
  $P/run.sh nat-benches-cap $P/native.sh benches-cap unity/tools/capture_benches_native.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interface_qa as I  # noqa: E402
from interface_qa import S, qa, ok, note  # noqa: E402

SAVE = I.OUT / 'save'


def make_save(folder):
    folder.mkdir(parents=True, exist_ok=True)
    s = {
        'version': 4, 'savedUtc': '2026-11-25T06:00:00.0000000Z', 'build': 'qa', 'credits': 120,
        'purchases': 0, 'sales': 0,
        'items': [
            {'itemId': 'scavenger_pistol_broken', 'quantity': 1},
            {'itemId': 'droid_servo_damaged', 'quantity': 1},
            {'itemId': 'scrap_alloy', 'quantity': 14},
            {'itemId': 'copper_filament', 'quantity': 10},
            {'itemId': 'nanite_residue', 'quantity': 12},
            {'itemId': 'alloy_plate', 'quantity': 4},
            {'itemId': 'strap_webbing', 'quantity': 2},
            {'itemId': 'rivet_stock', 'quantity': 4},
            {'itemId': 'salvaged_chest_plate', 'quantity': 2},
            {'itemId': 'chest_rig_harness', 'quantity': 2},
            {'itemId': 'cloth_scrap', 'quantity': 6},
            {'itemId': 'antiseptic_gel', 'quantity': 3},
            {'itemId': 'field_toolkit', 'quantity': 1},
            {'itemId': 'medkit', 'quantity': 1},
            {'itemId': 'optic_lens_cracked', 'quantity': 1},
            {'itemId': 'optic_visor_lens', 'quantity': 1},
        ],
        'crafting': {
            'known': [
                'recipe_grip_stabilised_pistol',
                'recipe_grip_gyro_braced',
                'recipe_barrel_lattice_focused',
                'recipe_field_armguards',
                'recipe_field_bandage',
                'recipe_field_vest',
                'recipe_wound_coil',
                'recipe_alloy_plate',
            ],
            'crafted': [{'id': 'recipe_grip_stabilised_pistol', 'count': 1}],
            'crafts': 1,
            'fitted': [{'slot': 'grip', 'itemId': 'grip_stabilised_pistol', 'quality': 'Fine'}],
            'weapons': [{
                'weaponId': 'weapon_scrap_pistol',
                'fitted': [{'slot': 'grip', 'itemId': 'grip_stabilised_pistol', 'quality': 'Fine'}],
                'conditionVersion': 1, 'durability': 84, 'maxDurability': 100, 'repairs': 0,
            }],
        },
        'loot': {'rng': 'bc1721a626f0570d', 'rolls': 4, 'misses': [], 'collected': ['scrap_alloy', 'droid_servo_damaged']},
        'bermsStep': 'Complete', 'hasPistol': True,
        'orders': {'index': 0, 'id': 'order_steady_hands', 'completed': [], 'testFired': [], 'reported': ['order_steady_hands']},
        'city': {
            'visitedHill': True, 'boughtFlask': True, 'soldScrap': True, 'linked': False,
            'spoken': ['npc_linn', 'npc_mira', 'npc_torr', 'npc_vex', 'npc_brann'],
            'selectedDestination': '', 'flags': ['brann_met', 'tamsin_met', 'torr_met'],
        },
        'character': {
            'version': 2, 'level': 3, 'experience': 0, 'attributePoints': 0, 'skillPoints': 0,
            'attributes': [{'id': a, 'count': 12} for a in ['agility', 'endurance', 'intellect', 'perception', 'resolve', 'strength']],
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


def click_el(name, settle=0.45):
    lay = qa.ui()
    e = qa.el(lay, name)
    if not e or not e.get('visible'):
        return False
    x, y, w, h = e['bounds']
    qa.click_at(x + w / 2, y + h / 2)
    time.sleep(settle)
    return True


def open_fab():
    if qa.state() != 'Play':
        qa.tap('Escape', settle=0.7)
    qa.goto('salvage_bench'); time.sleep(0.6)
    qa.tap('e', settle=0.9)
    if qa.state() == 'Assembly':
        qa.tap('Escape', settle=0.7)
        qa.cmd('teleport', x=-23.0, y=0.5, z=16.8, yaw=270); time.sleep(0.6)
        qa.tap('e', settle=0.9)
    qa.wait(lambda: qa.state() == 'Fabricator', 6, what='Fabricator')
    time.sleep(0.4)


def set_large_text(on):
    qa.cmd('dev.ui.largeText', enabled=bool(on))
    time.sleep(0.5)


def body():
    make_save(SAVE)
    I.launch(save=SAVE)
    I.start()
    I.day()
    qa.view('follow')

    # ---- Day 1080p: Fabricator boards (r1-r10) ----
    open_fab()
    click_el('fab-recipe-recipe_field_bandage')
    I.shot('01-fab-ready')

    # Short / missing parts (r2)
    click_el('fab-recipe-recipe_field_armguards')
    I.shot('02-fab-short')

    # Working timed craft (r3)
    if click_el('fab-recipe-recipe_field_bandage') and click_el('fabricator-craft', settle=0.6):
        I.shot('03-fab-working')
        click_el('fabricator-cancel', settle=0.4)

    # Sealed magazine schematic (r4)
    if click_el('fab-recipe-recipe_side_pouches'):
        I.shot('04-fab-sealed')

    # Pinned with named tag lock buttons (r8)
    if click_el('fab-recipe-recipe_barrel_lattice_focused'):
        click_el('fab-pin', settle=0.4)
        I.shot('05-fab-pinned-tags')
        click_el('fab-pin', settle=0.4)

    # ---- Day 1080p: Bench overlay (a1, a3, a6) ----
    if click_el('fab-recipe-recipe_grip_stabilised_pistol') and click_el('fabricator-build', settle=1.4):
        if qa.wait(lambda: qa.state() == 'Assembly', 8, what='Steady Hands') is not None:
            time.sleep(1.2)
            I.shot('06-asm-first-use')
            # Trigger recovery fault + Brann caption
            qa.cmd('dev.assembly.grant', stages=['s0']); time.sleep(0.4)
            qa.cmd('dev.assembly.complete', step='s1.clamp')
            qa.cmd('dev.assembly.complete', step='s1.bind')
            qa.cmd('dev.assembly.complete', step='s1.tape')
            qa.cmd('dev.assembly.complete', step='s1.screw_a')
            time.sleep(0.4)
            qa.cmd('dev.assembly.fault', step='s1.screw_b', kind='slip')
            qa.cmd('dev.assembly.fault', step='s1.screw_b', kind='slip')
            time.sleep(0.8)
            I.shot('07-asm-fault')
            # Step back -> show "On the bench" in Fabricator (r10)
            qa.tap('Escape', settle=0.8)
            open_fab()
            click_el('fab-recipe-recipe_grip_stabilised_pistol')
            I.shot('08-fab-on-bench')
            qa.tap('Escape', settle=0.7)
            # Clean up open bench job
            qa.goto('salvage_bench'); time.sleep(0.5); qa.tap('e', settle=1.0)
            if qa.state() == 'Fabricator':
                click_el('fab-recipe-recipe_grip_stabilised_pistol'); click_el('fabricator-build', settle=1.0)
            if qa.state() == 'Assembly':
                qa.cmd('dev.assembly.abandon'); qa.wait(lambda: qa.state() == 'Play', 6, what='Abandon')

    # ---- Day 1080p: Lattice Jack (j1, j2, j3) ----
    qa.goto('lattice_jack'); time.sleep(0.7)
    qa.tap('e', settle=0.35)
    if qa.state() == 'Grid':
        I.shot('09-jack-opening')
        qa.wait(lambda: (S.snap().get('session') or {}).get('gridProgress', 0) >= 1.0, 6, what='Grid ready')
        time.sleep(0.4)
        qa.tap('Tab', settle=0.3)
        qa.tap('Tab', settle=0.3)
        I.shot('10-jack-choose')
        click_el('node0', settle=0.5)
        I.shot('11-jack-linked')
        qa.tap('Escape', settle=0.7)

    # ---- Dusk 1080p (20:30) ----
    I.night()
    open_fab()
    click_el('fab-recipe-recipe_field_bandage')
    I.shot('12-dusk-fab')
    qa.tap('Escape', settle=0.7)

    qa.goto('lattice_jack'); time.sleep(0.7)
    qa.tap('e', settle=0.5)
    qa.wait(lambda: (S.snap().get('session') or {}).get('gridProgress', 0) >= 1.0, 6, what='Grid dusk ready')
    time.sleep(0.4)
    click_el('node0', settle=0.5)
    I.shot('13-dusk-jack-linked')
    qa.tap('Escape', settle=0.7)

    # ---- Larger Text (13:00, 1080p) ----
    I.day()
    set_large_text(True)
    open_fab()
    click_el('fab-recipe-recipe_barrel_lattice_focused')
    click_el('fab-pin', settle=0.4)
    I.shot('14-large-fab')
    click_el('fab-pin', settle=0.4)
    if click_el('fab-recipe-recipe_grip_stabilised_pistol') and click_el('fabricator-build', settle=1.2):
        if qa.wait(lambda: qa.state() == 'Assembly', 8, what='Bench large text') is not None:
            time.sleep(1.0)
            I.shot('15-large-asm')
            qa.cmd('dev.assembly.abandon'); qa.wait(lambda: qa.state() == 'Play', 6, what='Abandon large')
    else:
        qa.tap('Escape', settle=0.7)

    qa.goto('lattice_jack'); time.sleep(0.7)
    qa.tap('e', settle=0.5)
    qa.wait(lambda: (S.snap().get('session') or {}).get('gridProgress', 0) >= 1.0, 6, what='Grid large ready')
    time.sleep(0.4)
    qa.tap('Tab', settle=0.3)
    I.shot('16-large-jack')
    qa.tap('Escape', settle=0.7)
    set_large_text(False)

    # ---- 1280x720 (13:00) ----
    qa.cmd('dev.video.resize', width=1280, height=720)
    time.sleep(0.8)
    open_fab()
    click_el('fab-recipe-recipe_field_bandage')
    I.shot('17-720-fab')
    if click_el('fab-recipe-recipe_grip_stabilised_pistol') and click_el('fabricator-build', settle=1.2):
        if qa.wait(lambda: qa.state() == 'Assembly', 8, what='Bench 720p') is not None:
            time.sleep(1.0)
            I.shot('18-720-asm')
            qa.cmd('dev.assembly.abandon'); qa.wait(lambda: qa.state() == 'Play', 6, what='Abandon 720')
    else:
        qa.tap('Escape', settle=0.7)

    qa.goto('lattice_jack'); time.sleep(0.7)
    qa.tap('e', settle=0.5)
    qa.wait(lambda: (S.snap().get('session') or {}).get('gridProgress', 0) >= 1.0, 6, what='Grid 720 ready')
    time.sleep(0.4)
    qa.tap('Tab', settle=0.3)
    I.shot('19-720-jack')
    qa.tap('Escape', settle=0.7)

    ok(len(S.report.get('manifest') or []) >= 12, 'Captured bench & machine frames', len(S.report.get('manifest') or []))
    S.finish()


if __name__ == '__main__':
    S.run(body)
