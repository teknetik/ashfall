"""Frames of the Anchor's character pages and Diagnostics (24 Nov 2026; owner: the pages task,
art/ashfall_interface_20261124/evidence/match-reference/final/pages/README.md).

First person at a street landmark with the fixture kit plus carried mods, augmentations and two program chips, so every
page has data behind it:
  <tag>-eq-primary     Equipment, PRIMARY (field rifle: numbers, bars, mod sockets, statistics)
  <tag>-eq-secondary   Equipment, SECONDARY (scrap pistol)
  <tag>-eq-armour      Equipment, ARMOUR & KIT (body map with the live colonist)
  <tag>-implants       Implants (scan, augmentation network, the Lattice line)
  <tag>-stats          Stats (head, Derived values by default)
  <tag>-craft          Craft (the pack's schematics page)
  <tag>-diagnostics    Diagnostics (F1)
for tag 1300 (13:00), 2030 (20:30), 1300-720 (1280 x 720) and 1300-large (Larger Text); at 13:00 also a selected
weapon socket, a selected implant socket and the Attributes group. Every capture writes its layout JSON and
<name>-anchor.json (the snapshot's corners and panel size) for the rectifier.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh NAME unity/tools/capture_anchor_pages_native.py
     [STREET=basic_general] [ONLY=1300,2030,720,large] [PAGES=eq-primary,...]
"""
import json
import os
import time

import interface_qa as I
from interface_qa import S, qa, note

STREET = os.environ.get('STREET', 'basic_general')
ONLY = set((os.environ.get('ONLY') or '1300,2030,720,large').split(','))
PAGES = [p for p in (os.environ.get('PAGES') or 'eq-primary,eq-secondary,eq-armour,implants,stats,craft,diagnostics').split(',') if p]
# carried things each page can show: weapon mods, a vest, augmentations, program chips
PACK = [('scrap_alloy', 4), ('copper_filament', 2), ('water_flask', 2), ('nano_cell', 1), ('field_vest', 1),
        ('grip_gyro_braced', 1), ('aug_cognition', 1), ('aug_reflex', 1), ('aug_sighting', 1),
        ('field_scan_chip', 1), ('nano_repair_chip', 1)]


def save():
    """The fixture with Armour Handling 20 (the field vest asks for it) and the pack above."""
    folder = I.fixture_save(extra_items=PACK)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    for k in s['character']['skills']:
        if k['id'] == 'armourHandling':
            k['count'] = 20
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


def place():
    I.close_app()
    I.holster()
    I.follow(STREET)
    I.first_person()
    time.sleep(1.0)


def settle_open(timeout=3):
    return S.wait_for(lambda: (S.snap().get('anchor') or {}).get('phase') == 'Open', timeout, what='Anchor open')


def open_inventory():
    I.open_app('inventory', settle=1.0)
    settle_open()


def bar(entry, settle=.9):
    I.click('lattice-app-' + entry)
    time.sleep(settle)


def page(tag, p, extra=True):
    """Show page p and capture it; at 13:00 (full size) also the selected variants."""
    if p == 'diagnostics':
        I.close_app()
        I.open_app('diagnostics', settle=1.2)
        settle_open()
        time.sleep(.4)
        shot(tag + '-diagnostics')
        I.close_app()
        return
    if I.state() != 'Inventory':
        open_inventory()
    if p.startswith('eq-'):
        bar('equipment')
        I.click('character-tab-' + p[3:])
        time.sleep(1.0 if p == 'eq-armour' else .6)
        shot(tag + '-' + p)
        if extra and p == 'eq-secondary':
            I.attempt(tag + ' select the grip socket', I.click, 'socket-grip')
            time.sleep(.6)
            shot(tag + '-eq-secondary-socket', note='grip socket clicked')
        if extra and p == 'eq-armour':
            I.attempt(tag + ' select the chest box', I.click, 'equipment-armour_chest')
            time.sleep(.6)
            shot(tag + '-eq-armour-chest', note='chest box clicked')
    elif p == 'implants':
        bar('implants', 1.0)
        shot(tag + '-implants')
        if extra:
            I.attempt(tag + ' select the head slot', I.click, 'equipment-implant_head')
            time.sleep(.5)
            I.attempt(tag + ' select augmentation socket 1', I.click, 'modification-socket-0', scroll='equipment-inspector-scroll')
            time.sleep(.6)
            shot(tag + '-implants-socket', note='head core, augmentation socket 1')
    elif p == 'stats':
        bar('stats')
        shot(tag + '-stats')
        if extra:
            I.attempt(tag + ' attributes group', I.click, 'character-stat-group-attributes')
            time.sleep(.5)
            shot(tag + '-stats-attributes')
            I.attempt(tag + ' skills group', I.click, 'character-stat-group-skills')
            time.sleep(.5)
            shot(tag + '-stats-skills')
            I.attempt(tag + ' derived group', I.click, 'character-stat-group-derived')
    elif p == 'craft':
        bar('craft')
        shot(tag + '-craft')


def all_pages(tag, extra):
    for p in PAGES:
        I.attempt('%s %s' % (tag, p), page, tag, p, extra)
    I.attempt(tag + ' close', I.close_app)


def larger():
    qa.cmd('largeText', on=True)
    time.sleep(1.0)
    try:
        all_pages('1300-large', False)
    finally:
        qa.cmd('largeText', on=False)
        time.sleep(.6)


def small_window():
    I.attempt('resize 1280x720', qa.cmd, 'resize', width=1280, height=720)
    qa.PARK = (1255, 360)
    time.sleep(1.5)
    try:
        I.attempt('720 place', place)
        all_pages('1300-720', False)
    finally:
        I.attempt('resize 1920x1080', qa.cmd, 'resize', width=1920, height=1080)
        qa.PARK = I.PARK_PIXEL
        time.sleep(1.5)


def body():
    I.launch(save=save())
    I.start()
    S.full_condition()
    S.report['street'] = STREET
    for hour, tag in ((I.DAY, '1300'), (I.NIGHT, '2030')):
        if tag not in ONLY:
            continue
        I.at(hour)
        I.attempt(tag + ' place', place)
        all_pages(tag, tag == '1300')
    I.at(I.DAY)
    if 'large' in ONLY:
        I.attempt('Larger Text', larger)
    if '720' in ONLY:
        small_window()
    names = [r['name'] for r in S.report['manifest']]
    I.attempt('contact sheet', lambda: note('contact sheet', str(I.contact(names, 'contact.png', title='Anchor pages'))))
    note('could not do %d step(s)' % len(S.report.get('couldNot', [])), [c['step'] for c in S.report.get('couldNot', [])][:20])


if __name__ == '__main__':
    S.run(body)
