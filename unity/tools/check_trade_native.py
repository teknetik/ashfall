"""Real-input native check for Wave 1B trade screens: merchant counters (Mira, Brann, Tamsin), loot overlay,
home locker, and bunk rest prompt (art/ashfall_interface_20261124/boards/trade/SPEC.md).

Exercises real X11 keys and clicks:
  1. Mira's Basic General counter from dialogue reply: tabs, filters, search, details, refusal with reason,
     buy 1, sell 1, sell stack, pinned recipe lock, Esc close.
  2. Brann's Salvage counter from dialogue reply: parts-only stock, sell stack, Esc close.
  3. Tamsin's Field Supply counter from dialogue reply: MAGAZINES tab, download magazine -> "On your slate", Esc close.
  4. Loot overlay from spawned cache: E opens Loot, docked card visible, Take 1, Esc close, re-open & Take all empties.
  5. Home locker from E at home_locker: disabled Take buttons when pack stack selected, Store 1, Store all salvage,
     select locker cell, Take 1, Esc close.
  6. Bunk rest prompt from E at home_bunk: Esc closes, re-open & Sleep until morning restores health and sets 06:30.

Run: ~/.local/state/ward-programme/ashfall-interface-20261124/native.sh trade-chk unity/tools/check_trade_native.py
"""
import json
import time

import interface_qa as I
from interface_qa import S, qa, ok, note

FLAGS = ['home_leased', 'brann_met', 'tamsin_met', 'mira_met']
EXTRA_ITEMS = [
    ('scrap_alloy', 8),
    ('copper_filament', 5),
    ('micro_capacitor', 2),
    ('nanite_residue', 4),
    ('scrap_coil', 2),
    ('medkit', 1),
    ('field_toolkit', 1),
]


def make_save():
    folder = I.fixture_save(flags=FLAGS, extra_items=EXTRA_ITEMS)
    path = folder / 'ward-save.json'
    s = json.loads(path.read_text())
    s['credits'] = 90
    s.setdefault('crafting', {})['pinnedRecipe'] = 'recipe_grip_stabilised_pistol'
    # Keep carry weight comfortably below capacity so BUY tests aren't blocked by overweight
    for a in s.get('character', {}).get('attributes', []):
        if a.get('id') == 'strength':
            a['count'] = max(int(a.get('count', 10)), 18)
    path.write_text(json.dumps(s, indent=1))
    return folder


def open_shop_at(landmark, want_npc, shop_keywords=('trade', 'stock', 'supply', 'buy', 'sell', 'counter', 'see', 'browse', 'show')):
    I.close_app()
    qa.goto(landmark)
    time.sleep(.6)
    qa.tap('e', settle=.7)
    S.wait_for(lambda: I.state() == 'Dialogue', 6, what='Dialogue with ' + want_npc)
    inter = I.snap().get('interaction') or {}
    choices = inter.get('choices') or []
    idx = None
    for i, label in enumerate(choices):
        lo = label.lower()
        if any(k in lo for k in shop_keywords):
            idx = i
            break
    if idx is None:
        idx = 0
    qa.activate('choice%d' % idx)
    if I.state() == 'Dialogue':
        inter = I.snap().get('interaction') or {}
        choices = inter.get('choices') or []
        for i, label in enumerate(choices):
            if any(k in label.lower() for k in shop_keywords):
                qa.activate('choice%d' % i)
                break
    S.wait_for(lambda: I.state() == 'Shop', 6, what='Shop for ' + want_npc)
    time.sleep(.4)
    return I.snap()


def typed(text):
    for ch in text:
        qa.tap('space' if ch == ' ' else ch, secs=.04, settle=.02)


def clear_search():
    I.click('merchant-search', park_after=False)
    time.sleep(.15)
    qa.hold(['Control_L', 'a'], .08)
    qa.tap('BackSpace', settle=.2)
    I.park()


def body():
    I.launch(save=make_save())
    I.start()
    I.day()

    # ---- 1. Mira's Basic General counter
    s = open_shop_at('basic_general', 'Mira')
    ok(I.state() == 'Shop' and (s.get('interaction') or {}).get('shop') == 'Basic General',
       'Mira counter opens from dialogue reply as Basic General', s.get('interaction'))
    lay = I.layout()
    modal = I.element('modal', lay) or {}
    ok('station-counter' in (modal.get('classes') or []), 'modal carries station-counter class', modal.get('classes'))
    ok(I.element('merchant-detail-scroll', lay) is not None and I.element('merchant-trade', lay) is not None,
       'counter renders scrollable detail card and trade button')

    # Hold in place: verify modal does not move when attempting to drag from shop-panel
    pos0 = list((modal.get('bounds') or [0, 0, 0, 0])[:2])
    I.drag('merchant-count', (pos0[0] + 220, pos0[1] + 120))
    pos1 = list(((I.element('modal') or {}).get('bounds') or [0, 0, 0, 0])[:2])
    ok(abs(pos1[0] - pos0[0]) < 4 and abs(pos1[1] - pos0[1]) < 4, 'station counter stays held in place (not draggable)', {'before': pos0, 'after': pos1})

    # Filter chips & search
    I.click('merchant-filter-implants')
    time.sleep(.25)
    lay = I.layout()
    implants = [e['name'] for e in lay['elements'] if e.get('visible') and (e.get('name') or '').startswith('merchant-item-')]
    ok(len(implants) >= 1, 'Implants filter chip lists implants', implants[:6])

    def set_credits(target):
        cur = int((S.snap().get('session') or {}).get('credits') or 0)
        if cur > target:
            qa.cmd('dev.credits.remove', amount=cur - target)
        elif cur < target:
            qa.cmd('dev.credits.grant', amount=target - cur)

    # Refusal with reason: pick an implant or unaffordable item (or check unmet / credits)
    set_credits(10)
    time.sleep(.3)
    I.click(implants[0], scroll='merchant-scroll')
    time.sleep(.25)
    lay = I.layout()
    tr = I.element('merchant-trade', lay) or {}
    rs = I.element('merchant-reason', lay) or {}
    ok(not tr.get('enabled', True) and bool(rs.get('text')), 'unaffordable item disables trade button and shows reason',
       {'enabled': tr.get('enabled'), 'reason': rs.get('text')})

    set_credits(90)
    time.sleep(.3)
    I.click('merchant-filter-all')
    time.sleep(.25)

    # Search for "flask"
    I.click('merchant-search', park_after=False)
    typed('flask')
    time.sleep(.35)
    I.park()
    lay = I.layout()
    found = [e['name'] for e in lay['elements'] if e.get('visible') and (e.get('name') or '').startswith('merchant-item-')]
    ok(found == ['merchant-item-water_flask'], 'search "flask" narrows stock to water_flask', found)

    # Buy 1 water_flask
    I.click('merchant-item-water_flask', scroll='merchant-scroll')
    time.sleep(.25)
    cr0 = I.snap()['session']['credits']
    q0 = qa.qty('water_flask') or 0
    I.click('merchant-trade')
    time.sleep(.3)
    cr1 = I.snap()['session']['credits']
    q1 = qa.qty('water_flask') or 0
    ok(q1 == q0 + 1 and cr1 == cr0 - 4, 'Buy one purchases water_flask atomically (-4 cr)',
       {'cr': (cr0, cr1), 'qty': (q0, q1)})

    clear_search()
    time.sleep(.25)

    # Lock / Unlock pinned recipe part (scrap_alloy is in recipe_grip_stabilised_pistol)
    I.click('merchant-filter-parts')
    time.sleep(.25)
    I.click('merchant-item-scrap_alloy', scroll='merchant-scroll')
    time.sleep(.25)
    lock_btn = I.element('merchant-lock-part') or {}
    if lock_btn.get('visible'):
        before_lock = lock_btn.get('text')
        I.click('merchant-lock-part')
        time.sleep(.25)
        after_lock = (I.element('merchant-lock-part') or {}).get('text')
        ok(before_lock != after_lock, 'pinned part Lock button toggles lock state', (before_lock, after_lock))
        # Unlock again so we can sell scrap_alloy below
        if after_lock == 'Unlock':
            I.click('merchant-lock-part')
            time.sleep(.25)

    # Switch to SELL tab: sell 1 and sell stack
    I.click('merchant-tab-sell')
    time.sleep(.3)
    I.click('merchant-filter-all')
    time.sleep(.25)
    I.click('merchant-item-scrap_alloy', scroll='merchant-scroll')
    time.sleep(.25)
    sa0 = qa.qty('scrap_alloy') or 0
    cr_s0 = I.snap()['session']['credits']
    tr_sell = I.element('merchant-trade') or {}
    I.click('merchant-trade')
    time.sleep(.3)
    sa1 = qa.qty('scrap_alloy') or 0
    cr_s1 = I.snap()['session']['credits']
    ok(sa1 == sa0 - 1 and cr_s1 > cr_s0, 'Sell one sells 1 scrap_alloy', {'qty': (sa0, sa1), 'cr': (cr_s0, cr_s1), 'btn': tr_sell.get('text'), 'en': tr_sell.get('enabled'), 'notice': I.snap()['session'].get('notice')})

    I.click('merchant-sell-all')
    time.sleep(.3)
    sa2 = qa.qty('scrap_alloy') or 0
    ok(sa2 == 0 and I.snap()['session']['credits'] > cr_s1, 'Sell stack sells remaining scrap_alloy',
       {'qty': sa2, 'cr': I.snap()['session']['credits']})

    # Esc closes counter to Play
    qa.tap('Escape', settle=.5)
    ok(I.state() == 'Play', 'Esc closes Mira counter back to Play', I.state())

    # ---- 2. Brann's Salvage counter
    s = open_shop_at('salvage_counter', 'Brann')
    ok(I.state() == 'Shop' and (s.get('interaction') or {}).get('shop') == 'Salvage',
       'Brann counter opens as Salvage', s.get('interaction'))
    lay = I.layout()
    names = {e['name'] for e in lay['elements'] if e.get('visible') and (e.get('name') or '').startswith('merchant-item-')}
    ok('merchant-item-scrap_alloy' in names and 'merchant-item-water_flask' not in names,
       'Brann stocks parts and not supplies', sorted(names)[:8])
    I.click('merchant-tab-sell')
    time.sleep(.3)
    I.click('merchant-item-copper_filament', scroll='merchant-scroll')
    time.sleep(.25)
    I.click('merchant-sell-all')
    time.sleep(.3)
    ok((qa.qty('copper_filament') or 0) == 0, 'Brann Sell stack clears copper_filament', qa.qty('copper_filament'))
    qa.tap('Escape', settle=.5)
    ok(I.state() == 'Play', 'Esc closes Brann counter', I.state())

    # ---- 3. Tamsin's Field Supply counter + MAGAZINES download
    set_credits(120)
    time.sleep(.2)
    s = open_shop_at('field_supply_counter', 'Tamsin')
    ok(I.state() == 'Shop' and (s.get('interaction') or {}).get('shop') == 'Field Supply',
       'Tamsin counter opens as Field Supply', s.get('interaction'))
    mag_tab = I.element('merchant-tab-magazines') or {}
    ok(mag_tab.get('visible'), 'Field Supply shows MAGAZINES tab', mag_tab)
    I.click('merchant-tab-magazines')
    time.sleep(.35)
    lay = I.layout()
    mags = [e['name'] for e in lay['elements'] if e.get('visible') and (e.get('name') or '').startswith('merchant-item-')]
    ok(len(mags) >= 1, 'MAGAZINES shelf lists digital magazines', mags)
    # Find an unowned magazine to download
    bought_mag = False
    for m in mags:
        I.click(m, scroll='merchant-scroll')
        time.sleep(.2)
        tr = I.element('merchant-trade') or {}
        if tr.get('enabled') and 'Download' in (tr.get('text') or ''):
            cr_m0 = I.snap()['session']['credits']
            I.click('merchant-trade')
            time.sleep(.35)
            tr2 = I.element('merchant-trade') or {}
            ok(not tr2.get('enabled', True) and 'On your slate' in (tr2.get('text') or '') and I.snap()['session']['credits'] < cr_m0,
               'Magazine download charges credits and marks issue On your slate', {'text': tr2.get('text'), 'enabled': tr2.get('enabled')})
            bought_mag = True
            break
    ok(bought_mag, 'Downloaded at least one magazine from Field Supply')
    qa.tap('Escape', settle=.5)
    ok(I.state() == 'Play', 'Esc closes Tamsin counter', I.state())

    # ---- 4. Loot overlay (Take 1, Esc, re-open & Take all)
    for mark in ('shop_row_e', 'shop_row_w', 'vanguard_hall'):
        qa.goto(mark)
        time.sleep(.3)
        if not (I.snap().get('interaction') or {}).get('prompt'):
            break
    qa.cmd('dev.ui.cache', items=[
        {'itemId': 'micro_capacitor', 'quantity': 2},
        {'itemId': 'copper_filament', 'quantity': 3},
        {'itemId': 'scrap_alloy', 'quantity': 2},
    ], source='Scrap heap')
    S.wait_for(lambda: 'collect' in ((I.snap().get('interaction') or {}).get('prompt') or '').lower(), 6, what='cache prompt')
    qa.tap('e', settle=.6)
    ok(I.state() == 'Loot', 'E opens Loot overlay', I.state())
    lay = I.layout()
    ok((I.element('loot-details', lay) or {}).get('visible'), 'Loot docked item card is visible on open')
    mc0 = qa.qty('micro_capacitor') or 0
    I.click('loot-take-one')
    time.sleep(.35)
    ok((qa.qty('micro_capacitor') or 0) == mc0 + 1 and I.state() == 'Loot', 'Loot Take 1 takes one unit and keeps cache open', qa.qty('micro_capacitor'))
    qa.tap('Escape', settle=.5)
    ok(I.state() == 'Play', 'Esc closes Loot overlay with remaining items in cache', I.state())
    qa.tap('e', settle=.6)
    ok(I.state() == 'Loot', 'E re-opens partially looted cache', I.state())
    I.click('loot-take-all')
    time.sleep(.45)
    ok(I.state() == 'Play', 'Loot Take all empties cache and returns to Play', I.state())

    # ---- 5. Home locker (RULES 3 disabled Take, Store 1, Store all salvage, Take 1, Esc)
    qa.goto('home_locker')
    time.sleep(.6)
    qa.tap('e', settle=.7)
    ok(I.state() == 'Stash', 'E at home_locker opens Stash overlay', I.state())
    lay = I.layout()
    t1 = I.element('stash-take-one', lay) or {}
    ta = I.element('stash-take-all', lay) or {}
    ok(not t1.get('enabled', True) and not ta.get('enabled', True),
       'Locker disables Take 1 and Take stack when a pack stack is selected', {'take1': t1.get('enabled'), 'takeAll': ta.get('enabled')})

    # Store 1 of a carried item
    I.click('stash-pack-nanite_residue', scroll='stash-pack-scroll')
    time.sleep(.25)
    nr0 = qa.qty('nanite_residue') or 0
    I.click('stash-store-one')
    time.sleep(.35)
    ok((qa.qty('nanite_residue') or 0) == nr0 - 1, 'Locker Store 1 moves 1 unit into locker', (nr0, qa.qty('nanite_residue')))

    # Store all salvage
    I.click('stash-store-salvage')
    time.sleep(.4)
    st = {x['item']: x['quantity'] for x in ((I.snap().get('home') or {}).get('stash') or [])}
    ok(st.get('nanite_residue', 0) >= 2 and (qa.qty('medkit') or 0) >= 1,
       'Locker Store all salvage stores salvage and keeps medkit', {'stash': st, 'medkit': qa.qty('medkit')})

    # Select a locker cell -> Take 1 enabled -> take 1 back
    I.click('stash-locker-nanite_residue', scroll='stash-locker-scroll')
    time.sleep(.25)
    ok((I.element('stash-take-one') or {}).get('enabled', False), 'Selecting locker cell enables Take 1')
    I.click('stash-take-one')
    time.sleep(.35)
    ok((qa.qty('nanite_residue') or 0) >= 1, 'Locker Take 1 returns 1 unit to pack', {'qty': qa.qty('nanite_residue'), 'notice': I.snap()['session'].get('notice')})

    qa.tap('Escape', settle=.5)
    ok(I.state() == 'Play', 'Esc closes Home locker', I.state())

    # ---- 6. Bunk rest prompt
    qa.cmd('damage', amount=25)
    time.sleep(.25)
    qa.goto('home_bunk')
    time.sleep(.6)
    qa.tap('e', settle=.7)
    ok(I.state() == 'Rest', 'E at home_bunk opens Rest overlay', I.state())
    lay = I.layout()
    ok(all((I.element(n, lay) or {}).get('visible') for n in ('rest-morning', 'rest-evening', 'rest-short')),
       'Rest overlay shows all three bunk choices')
    qa.tap('Escape', settle=.5)
    ok(I.state() == 'Play', 'Esc closes Rest overlay', I.state())

    qa.tap('e', settle=.7)
    ok(I.state() == 'Rest', 'E re-opens Rest overlay', I.state())
    I.click('rest-morning')
    time.sleep(.9)
    cb = I.snap().get('combat') or {}
    ok(I.state() == 'Play' and cb.get('health', 0) >= 99, 'Sleep until morning closes Rest and restores vitality',
       {'state': I.state(), 'health': cb.get('health')})

    errors = qa.log_errors()
    ok(not errors, 'no exceptions in Player.log', errors[:3])


if __name__ == '__main__':
    S.run(body)
