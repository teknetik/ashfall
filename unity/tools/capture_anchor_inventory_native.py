"""Frames of the Anchor's Inventory application for matching concept 1 (24 Nov 2026, match pass; owner: the inventory
builder, art/ashfall_interface_20261124/evidence/match-reference/inventory/README.md).

First person at a street landmark with the fixture kit plus a pack of about fifteen kinds, so the grid has rows:
  <hhmm>-inv-weapon      the worn primary (field rifle) picked on the figure: the turning view, rows, bars, mod slots
  <hhmm>-inv-consumable  a medkit picked in the grid
at 13:00 and 20:30; then at 13:00 the other eight applications (equipment, implants, stats, craft by the bar; map,
journal, diagnostics, assistant by their keys), Larger Text (weapon), and 1280 x 720 (weapon and consumable).
Every capture writes its layout JSON and a row in report.json with the Anchor block of the snapshot at that moment
(corners in viewport coordinates, y up; panel size), which the rectifier in the evidence folder reads.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/capture_anchor_inventory_native.py
     [STREET=basic_general] [ONLY_DAY=1] [SKIP_APPS=1] [SKIP_LARGE=1] [SKIP_720=1]
"""
import json
import os
import time

import interface_qa as I
from interface_qa import S, qa, note

STREET = os.environ.get('STREET', 'basic_general')
PACK = [('scrap_alloy', 12), ('copper_filament', 6), ('micro_capacitor', 8), ('droid_servo_damaged', 2), ('lattice_shard', 1),
        ('water_flask', 2), ('trail_ration', 4), ('nano_cell', 3), ('field_bandage', 2), ('alloy_plate', 3),
        ('optic_lens_cracked', 1), ('grip_gyro_braced', 1), ('wound_coil', 2), ('karaveen_flatbread', 2)]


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


def place():
    I.close_app()
    I.holster()
    I.follow(STREET)
    I.first_person()
    time.sleep(1.0)


def open_inventory():
    I.open_app('inventory', settle=1.2)
    # the Items page (the bar's first entry) whatever page the pack last showed
    if (I.element('lattice-app-inventory') or {}).get('visible'):
        I.attempt('items page', I.click, 'lattice-app-inventory')
    time.sleep(.4)


def weapon_and_consumable(tag):
    open_inventory()
    I.attempt(tag + ' pick the worn rifle', I.click, 'pack-worn-primary')
    time.sleep(1.4)  # the item camera starts and the leaders follow it
    shot(tag + '-inv-weapon', note='worn primary picked on the figure')
    # review-2 finding 8: More shows the weapon's facts and description in place of its numbers
    if (I.element('details-more') or {}).get('visible') and not tag.endswith('720'):
        if I.attempt(tag + ' more', I.click, 'details-more') is not None:
            time.sleep(.5)
            shot(tag + '-inv-weapon-more', note='More pressed: the facts in place of the numbers')
            I.attempt(tag + ' back', I.click, 'details-more')
    I.attempt(tag + ' pick the medkit', I.click, 'inv-medkit', scroll='inventory-scroll')
    time.sleep(.6)
    shot(tag + '-inv-consumable', note='medkit picked in the grid')


def notice_frame():
    """review-2 finding 2: the pistol is drawn in play (its notice shows), then the Anchor opens: the notice line must
    stay empty, the weapon notice is not the Anchor's."""
    I.close_app()
    if I.attempt('draw the pistol', I.armed, '2', 'scrap_pistol'):
        time.sleep(.3)
        open_inventory()
        time.sleep(.6)
        shot('1300-notice-after-draw', note='pistol drawn before opening: no weapon notice on the workspace')
    I.attempt('close', I.close_app)
    I.attempt('holster', I.holster)


def other_apps():
    open_inventory()
    for entry in ('equipment', 'implants', 'stats', 'craft'):
        if I.attempt('bar ' + entry, I.click, 'lattice-app-' + entry) is not None:
            time.sleep(.9)
            shot('1300-app-' + entry)
    I.close_app()
    for name in ('map', 'journal', 'diagnostics', 'assistant'):
        if I.attempt('open ' + name, I.open_app, name, 1.2) is not None:
            shot('1300-app-' + name)
        I.attempt('close ' + name, I.close_app)


def larger():
    qa.cmd('largeText', on=True)
    time.sleep(1.0)
    try:
        open_inventory()
        I.attempt('large pick the rifle', I.click, 'pack-worn-primary')
        time.sleep(1.2)
        shot('1300-large-inv-weapon', note='Larger Text')
        I.attempt('large pick the medkit', I.click, 'inv-medkit', scroll='inventory-scroll')
        time.sleep(.6)
        shot('1300-large-inv-consumable', note='Larger Text')
        I.close_app()
    finally:
        qa.cmd('largeText', on=False)
        time.sleep(.6)


def small_window():
    I.attempt('resize 1280x720', qa.cmd, 'resize', width=1280, height=720)
    qa.PARK = (1255, 360)
    time.sleep(1.5)
    try:
        I.attempt('720 place', place)
        weapon_and_consumable('1300-720')
        I.close_app()
    finally:
        I.attempt('resize 1920x1080', qa.cmd, 'resize', width=1920, height=1080)
        qa.PARK = I.PARK_PIXEL
        time.sleep(1.5)


def body():
    I.launch(save=I.fixture_save(extra_items=PACK))
    I.start()
    S.full_condition()
    S.report['street'] = STREET
    hours = (I.DAY,) if os.environ.get('ONLY_DAY') == '1' else (I.DAY, I.NIGHT)
    for hour in hours:
        h = I.hour_tag(hour)
        I.at(hour)
        I.attempt(h + ' place', place)
        I.attempt(h + ' weapon and consumable', weapon_and_consumable, h)
        I.attempt(h + ' close', I.close_app)
    I.at(I.DAY)
    I.attempt('notice after a draw', notice_frame)
    I.attempt('place again', place)
    if os.environ.get('SKIP_APPS') != '1':
        I.attempt('other applications', other_apps)
    if os.environ.get('SKIP_LARGE') != '1':
        I.attempt('Larger Text', larger)
    if os.environ.get('SKIP_720') != '1':
        small_window()
    names = [r['name'] for r in S.report['manifest']]
    I.attempt('contact sheet', lambda: note('contact sheet', str(I.contact(names, 'contact.png', title='Anchor inventory'))))
    note('could not do %d step(s)' % len(S.report.get('couldNot', [])), [c['step'] for c in S.report.get('couldNot', [])][:20])


if __name__ == '__main__':
    S.run(body)
