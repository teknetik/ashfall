"""Native captures for Wave 1B trade screens (merchant counters, loot, home locker, bunk) across
day (13:00), dusk (20:30), 1280x720, and Larger Text. Writes contact sheets for inspection beside
art/ashfall_interface_20261124/boards/trade/sheet-1.png and sheet-2.png.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh trade-cap unity/tools/capture_trade_native.py
     [ONLY=1300,2030,720,large]
"""
import json
import os
import time

import interface_qa as I
from interface_qa import S, qa, note

ONLY = set((os.environ.get('ONLY') or '1300,2030,720,large').split(','))
FLAGS = ['home_leased', 'brann_met', 'tamsin_met', 'mira_met']
EXTRA_ITEMS = [
    ('scrap_alloy', 14),
    ('copper_filament', 6),
    ('micro_capacitor', 2),
    ('nanite_residue', 5),
    ('droid_servo_damaged', 2),
    ('scrap_coil', 2),
    ('optic_lens_cracked', 1),
    ('medkit', 2),
    ('water_flask', 1),
    ('field_toolkit', 1),
]


def make_save():
    folder = I.fixture_save(flags=FLAGS, extra_items=EXTRA_ITEMS)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    s['credits'] = 212
    s['stash'] = [
        {'itemId': 'scrap_alloy', 'quantity': 6},
        {'itemId': 'copper_filament', 'quantity': 12},
        {'itemId': 'nanite_residue', 'quantity': 20},
        {'itemId': 'strap_webbing', 'quantity': 3},
        {'itemId': 'padded_liner', 'quantity': 4},
        {'itemId': 'nano_cell', 'quantity': 1},
    ]
    s['lockedItems'] = ['scrap_coil']
    s.setdefault('crafting', {})['pinnedRecipe'] = 'recipe_grip_stabilised_pistol'
    path.write_text(json.dumps(s, indent=1))
    return folder


def open_shop_at(landmark, keywords=('trade', 'stock', 'supply', 'buy', 'sell', 'counter', 'see', 'browse', 'show')):
    I.close_app()
    qa.goto(landmark)
    time.sleep(.6)
    qa.tap('e', settle=.7)
    S.wait_for(lambda: I.state() == 'Dialogue', 6, what='Dialogue at ' + landmark)
    choices = (I.snap().get('interaction') or {}).get('choices') or []
    idx = next((i for i, c in enumerate(choices) if any(k in c.lower() for k in keywords)), 0)
    qa.activate('choice%d' % idx)
    if I.state() == 'Dialogue':
        choices = (I.snap().get('interaction') or {}).get('choices') or []
        idx = next((i for i, c in enumerate(choices) if any(k in c.lower() for k in keywords)), 0)
        qa.activate('choice%d' % idx)
    S.wait_for(lambda: I.state() == 'Shop', 6, what='Shop at ' + landmark)
    time.sleep(.45)


def capture_counters(tag, full=False):
    open_shop_at('basic_general')
    I.park()
    I.shot(tag + '-counter-mira-buy')
    if full or tag.endswith('large'):
        I.attempt(tag + ' implants filter', I.click, 'merchant-filter-implants')
        time.sleep(.3)
        lay = I.layout()
        implants = [e['name'] for e in lay['elements'] if e.get('visible') and (e.get('name') or '').startswith('merchant-item-')]
        pick = 'merchant-item-reinforced_myofibre_implant' if 'merchant-item-reinforced_myofibre_implant' in implants else (implants[0] if implants else None)
        if pick:
            I.attempt(tag + ' select implant', I.click, pick, scroll='merchant-scroll')
            time.sleep(.3)
            # Scroll detail card down slightly on Larger Text so REQUIRES + unmet warning are verified in frame
            if tag.endswith('large'):
                I.attempt(tag + ' scroll card', I.wheel, 'merchant-detail-scroll', 4, park_after=True)
                time.sleep(.25)
        I.park()
        I.shot(tag + '-counter-mira-implants')
    I.close_app()

    if full:
        open_shop_at('salvage_counter')
        I.attempt(tag + ' brann sell', I.click, 'merchant-tab-sell')
        time.sleep(.3)
        I.attempt(tag + ' brann alloy', I.click, 'merchant-item-scrap_alloy', scroll='merchant-scroll')
        time.sleep(.3)
        I.park()
        I.shot(tag + '-counter-brann-sell')
        I.close_app()

        open_shop_at('field_supply_counter')
        I.attempt(tag + ' tamsin mag', I.click, 'merchant-tab-magazines')
        time.sleep(.35)
        I.park()
        I.shot(tag + '-counter-tamsin-mag')
        I.close_app()


def capture_overlays(tag):
    # Loot overlay
    I.close_app()
    for mark in ('shop_row_e', 'shop_row_w', 'vanguard_hall'):
        qa.goto(mark)
        time.sleep(.3)
        if not (I.snap().get('interaction') or {}).get('prompt'):
            break
    I.first_person()
    qa.pitch(16)
    qa.cmd('dev.ui.cache', items=[
        {'itemId': 'micro_capacitor', 'quantity': 1},
        {'itemId': 'copper_filament', 'quantity': 2},
        {'itemId': 'nanite_residue', 'quantity': 1},
        {'itemId': 'scrap_alloy', 'quantity': 2},
    ], source='Scrap heap')
    S.wait_for(lambda: 'collect' in ((I.snap().get('interaction') or {}).get('prompt') or '').lower(), 6, what='cache prompt')
    qa.tap('e', settle=.6)
    I.park()
    I.shot(tag + '-loot')
    I.close_app()

    # Home locker
    qa.goto('home_locker')
    time.sleep(.6)
    qa.tap('e', settle=.7)
    I.attempt(tag + ' locker alloy', I.click, 'stash-pack-scrap_alloy', scroll='stash-pack-scroll')
    time.sleep(.3)
    I.park()
    I.shot(tag + '-locker')
    I.close_app()

    # Bunk rest
    qa.goto('home_bunk')
    time.sleep(.6)
    qa.tap('e', settle=.7)
    I.park()
    I.shot(tag + '-rest')
    I.close_app()


def body():
    I.launch(save=make_save())
    I.start()

    if '1300' in ONLY:
        I.at(I.DAY)
        I.attempt('1300 counters', capture_counters, '1300', True)
        I.attempt('1300 overlays', capture_overlays, '1300')

    if '2030' in ONLY:
        I.at(I.NIGHT)
        I.attempt('2030 counters', capture_counters, '2030', False)
        I.attempt('2030 overlays', capture_overlays, '2030')

    I.at(I.DAY)
    if 'large' in ONLY:
        qa.cmd('largeText', on=True)
        time.sleep(.8)
        try:
            I.attempt('large counters', capture_counters, '1300-large', False)
            I.attempt('large overlays', capture_overlays, '1300-large')
        finally:
            qa.cmd('largeText', on=False)
            time.sleep(.5)

    if '720' in ONLY:
        I.attempt('resize 720', qa.cmd, 'resize', width=1280, height=720)
        qa.PARK = (1255, 360)
        time.sleep(1.2)
        try:
            I.attempt('720 counters', capture_counters, '1300-720', False)
            I.attempt('720 overlays', capture_overlays, '1300-720')
        finally:
            I.attempt('resize 1080', qa.cmd, 'resize', width=1920, height=1080)
            qa.PARK = I.PARK_PIXEL
            time.sleep(1.0)

    names = [r['name'] for r in S.report['manifest'] if r.get('name')]
    counters = [n for n in names if '-counter-' in n]
    overlays = [n for n in names if '-counter-' not in n]
    if counters:
        I.attempt('counters sheet', lambda: note('contact-counters', str(I.contact(counters, 'contact-counters.png', title='Wave 1B Trade: Merchant Counters'))))
    if overlays:
        I.attempt('overlays sheet', lambda: note('contact-overlays', str(I.contact(overlays, 'contact-overlays.png', title='Wave 1B Trade: Loot, Locker, Bunk'))))


if __name__ == '__main__':
    S.run(body)
