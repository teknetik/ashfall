"""Real-input city loop over the rebuilt hall district (merchant update: 2 Oct 2026).

  unity/tools/run_native.sh <native-dir> check_hall_district_city_loop.py

Attaches only to the existing QA player identified by <native-dir>/pid; never launches or stops a player.

Carl asked for the rest of the loop to be re-checked after the Vanguard Hall rebuild (only Vex had been): Mira, Torr and
Linn, trading at Basic General and Lattice travel. Everything here is walked with real X11 W presses (camera yaw set
through the development bridge each step); E, Tab, Return and Escape are real key events. Bridge commands only read state or set
view/camera/reset/time/resolution/capture. Per stop: prompt, E -> Dialogue, movement blocked while modal, first choice, Escape.
Basic General: E -> Dialogue -> choice0 -> Shop; use merchant tabs/filters, arrow-select a water flask and a scrap coil,
then Tab to the explicit trade action. Exact credit and inventory deltas are asserted. The route also steps onto the rebuilt Field Supply, Air + Water, Relay Works and Tool Exchange
porches and into two door recesses (collision/access check). Lattice: E -> Grid, wait for the link, node0 -> linked.
Writes city-loop.json (+ captures) into the native dir; raises on any failed check or a stall (6 steps without progress).
"""
import asyncio, json, math, os, time
from pathlib import Path
from native_client import Client, select_merchant_item
from desktop_input import focus, focus_window, key
from Xlib import X
from Xlib.ext import xtest

OUT = Path(os.environ['ATHEN_NATIVE_DIR'])


def snap():
    for _ in range(20):
        try: return json.loads((OUT / 'snapshot.json').read_text())
        except (json.JSONDecodeError, FileNotFoundError): time.sleep(.05)
    raise RuntimeError('snapshot unreadable')


ROUTES = {
    'torr': [('avenue_west_stair', (12, 0, 0)), ('avenue_mid_north', (12.6, 0, 4)), ('repairs_lane', (12.8, 0, 7.65)),
             ('repairs_step', (15.2, .5, 7.65)), ('repairs_bay', (19.2, .5, 7.65)), ('torr_approach', (22.45, .5, 8.4))],
    'field_supply_porch': [('repairs_bay_out', (19.2, .5, 7.65)), ('repairs_off', (12.8, 0, 7.65)), ('avenue_cross', (12.6, 0, 0)),
                           ('field_supply_step', (13.1, 0, -9.0)), ('field_supply_porch', (15.2, .5, -9.0)),
                           ('field_supply_door_recess', (17.9, .5, -11.2)), ('field_supply_back_out', (13.0, 0, -11.2))],
    'linn': [('avenue_west_stair_2', (12, 0, 0)), ('hill_tree', (4, 1.5, 0)), ('linn_approach', (3.6, 1.5, 3.2))],
    'mira': [('hill_southwest', (4, 1.5, 4)), ('south_stair_top', (0, 1.5, 4)), ('south_stair_bottom', (0, 0, 12)),
             ('general_clear_lane', (0, 0, 21)), ('general_front_lane', (8, 0, 21)), ('general_approach', (8, 0, 19)),
             ('general_porch', (8, .5, 16.8))],
    'west_row': [('general_back_off', (8, 0, 20.5)), ('lane_west', (-6, 0, 20.5)), ('east_row_lane', (-12.8, 0, 13.5)),
                 ('tool_exchange_step', (-13.1, 0, 9.5)), ('tool_exchange_display', (-16.9, .5, 10.4)),
                 ('tool_exchange_door_recess', (-18.2, .5, 7.45)), ('tool_exchange_off', (-12.8, 0, 7.5)),
                 ('east_lane_south', (-12.8, 0, -4.5)), ('air_water_step', (-13.1, 0, -9.0)),
                 ('air_water_door_recess', (-18.2, .5, -10.35)), ('air_water_off', (-12.8, 0, -10.35)),
                 ('relay_step', (-13.1, 0, -18.0)), ('relay_porch_shutter', (-16.9, .5, -17.3)), ('relay_off', (-12.8, 0, -20.0))],
    'lattice': [('plaza_west', (-6, 0, -22)), ('hall_front_step', (-10, .25, -23.9)), ('hall_terrace', (-10, .5, -25.3)),
                # 3 Oct 2026: one Lattice Jack, the Meshy ring in the north court (the old Jack behind the hall is retired)
                ('hall_back_off', (-12.8, 0, -20.0)), ('east_lane_north', (-12.8, 0, 13.5)), ('lane_west_2', (-6, 0, 20.5)),
                ('ring_clear_lane', (0, 0, 21)), ('ring_plaza', (0, 0, 28)), ('lattice_ring_step', (0, .25, 32.8))],
}


async def main():
    d = focus(); c = Client(); log = []; t0 = time.time(); rec = dict(utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), legs={}, stops={})
    milestone_only = os.environ.get('ATHEN_LATTICE_MILESTONE_ONLY') == '1'

    async def tap(name, seconds=.1, settle=.35, shift=False):
        # Match the inventory harness: input always targets this run's exact PID.
        nonlocal d
        d, window = focus_window()
        window.set_input_focus(X.RevertToParent, X.CurrentTime)
        d.sync()
        if shift:
            key(d, 'Shift_L', True)
            await asyncio.sleep(.045)
        key(d, name, True)
        try:
            await asyncio.sleep(seconds)
        finally:
            key(d, name, False)
            if shift:
                key(d, 'Shift_L', False)
        await asyncio.sleep(settle)

    def note(label, **extra):
        s = snap(); e = dict(label=label, t=round(time.time() - t0, 2), state=s['session']['state'], player=s['player']['position'],
                             credits=s['session'].get('credits'), prompt=s.get('interaction', {}).get('prompt'), **extra)
        log.append(e); print(json.dumps(e), flush=True); return s

    async def walk_to(name, target, tol=.3, limit=60):
        started = time.monotonic(); last = 999; stalls = 0; ys = []
        while True:
            p = snap()['player']['position']; ys.append(p[1]); dx = target[0] - p[0]; dz = target[2] - p[2]; dist = math.hypot(dx, dz)
            if dist < tol:
                r = dict(reached=True, position=p, minY=min(ys), maxY=max(ys), seconds=round(time.monotonic() - started, 1))
                if len(target) > 1: r['heightOk'] = abs(p[1] - target[1]) < .15
                rec['legs'][name] = r; return r
            if time.monotonic() - started > limit: raise RuntimeError('timeout walking to %s %s at %s' % (name, target, p))
            stalls = stalls + 1 if abs(last - dist) < .01 else 0
            if stalls >= 6: raise RuntimeError('BLOCKED before %s %s at %s' % (name, target, p))
            last = dist
            await c.command({'action': 'cameraYaw', 'yaw': math.degrees(math.atan2(dx, dz))}); await asyncio.sleep(.06)
            key(d, 'w', True)
            try: await asyncio.sleep(min(1.6, max(.025, (dist - .1) / 3.4)))
            finally: key(d, 'w', False)
            await asyncio.sleep(.08)

    async def route(key_):
        for name, target in ROUTES[key_]:
            await walk_to(name, target); note('walked ' + name)

    focus_trace = []

    async def focus_control(name):
        for attempt in range(40):
            current = await c.snapshot()
            focused = current['session']['focused']
            focus_trace.append(dict(target=name, attempt=attempt, frame=current['frame'], focused=focused))
            (OUT / 'city-loop-focus.json').write_text(json.dumps(focus_trace, indent=1))
            if focused == name:
                return
            await tap('Tab', settle=.2, shift=current['session']['state'] == 'Inventory')
        raise RuntimeError('could not keyboard-focus %s; observed %s' % (name, [x['focused'] for x in focus_trace[-40:]]))

    async def focus_and_press(name):
        await focus_control(name)
        await tap('Return')

    async def capture(name, layout=False):
        if layout:
            await c.command({'action': 'uiSnapshot'})
            await asyncio.sleep(.15)
            (OUT / (name + '-layout.json')).write_bytes((OUT / 'ui-layout.json').read_bytes())
        await c.command({'action': 'capture', 'name': name}); await asyncio.sleep(1.0)

    async def talk(npc, who):
        s = note('before ' + npc); prompt = s.get('interaction', {}).get('prompt', '')
        assert ('Talk to ' + who) in prompt, 'prompt for %s: %r' % (who, prompt)
        await tap('e'); s = note('E ' + npc); assert s['session']['state'] == 'Dialogue', s['session']
        assert npc in s['session']['spoken'], s['session']['spoken']
        before = s['player']['position']; await tap('w', .4); moved = math.dist(before, snap()['player']['position'])
        assert moved < .04, 'modal movement leak %.3f' % moved
        await capture('dialogue_' + npc)
        await focus_and_press('choice0'); s = note('choice0 ' + npc)
        stop = dict(prompt=prompt, afterChoice=s['session']['state'], modalMoveM=round(moved, 4))
        return stop, s

    # ---------------------------------------------------------------- start
    if snap()['session']['state'] == 'MainMenu':
        for _ in range(8):
            await tap('Return', .12, 1.5)
            if snap()['session']['state'] != 'MainMenu': break
    for _ in range(100):
        if snap()['session']['state'] == 'Play': break
        await asyncio.sleep(.1)
    assert snap()['session']['state'] == 'Play', snap()['session']
    await c.command({'action': 'resize', 'width': 1920, 'height': 1080}); await asyncio.sleep(1.5)
    await c.command({'action': 'timeReset'}); await c.command({'action': 'timePause', 'paused': True})
    await c.command({'action': 'view', 'camera': 'follow'}); await c.command({'action': 'cameraBoom', 'boom': 4}); await c.command({'action': 'reset'}); await asyncio.sleep(1)
    s0 = note('start'); rec['start'] = dict(credits=s0['session']['credits'], quantities=s0['session']['quantities'])
    if milestone_only:
        await asyncio.sleep(7)
        await capture('hud_quiet_1080', layout=True)

    if milestone_only:
        for name, target in ROUTES['linn'][:2]:
            await walk_to(name, target)
            note('walked ' + name)
    else:
        # Gate conversation, Repairs and the Field Supply porch, then Linn on the hill.
        rec['stops']['vex'], s = await talk('npc_vex', 'Vex'); await tap('Escape'); assert snap()['session']['state'] == 'Play'
        await route('torr')
        rec['stops']['torr'], s = await talk('npc_torr', 'Torr'); await tap('Escape'); assert snap()['session']['state'] == 'Play'
        await route('field_supply_porch'); await capture('field_supply_recess_leg')
        await route('linn')
        rec['stops']['linn'], s = await talk('npc_linn', 'Linn'); await tap('Escape'); assert snap()['session']['state'] == 'Play'
    # Mira, Basic General trade
    await route('mira')
    stop, s = await talk('npc_mira', 'Mira')
    assert s['session']['state'] == 'Shop', 'Mira choice0 should open the shop: %s' % s['session']['state']
    before = dict(credits=s['session']['credits'], q=dict(s['session']['quantities']))
    await capture('shop_open', layout=True)
    await focus_and_press('merchant-tab-buy')
    await focus_and_press('merchant-filter-supplies')
    await select_merchant_item(c, 'water_flask', tap)
    await focus_and_press('merchant-trade'); s = note('buy water flask')
    after_buy = dict(credits=s['session']['credits'], q=dict(s['session']['quantities']))
    assert after_buy['q'].get('water_flask', 0) == before['q'].get('water_flask', 0) + 1, (before, after_buy)
    assert after_buy['credits'] == before['credits'] - 4, (before, after_buy)
    assert after_buy['q'] == dict(before['q'], water_flask=before['q'].get('water_flask', 0) + 1), (before, after_buy)
    await focus_and_press('merchant-tab-sell')
    await focus_and_press('merchant-filter-all')
    await select_merchant_item(c, 'scrap_coil', tap)
    await focus_and_press('merchant-trade'); s = note('sell scrap coil')
    after_sell = dict(credits=s['session']['credits'], q=dict(s['session']['quantities']))
    assert after_sell['q'].get('scrap_coil', 0) == after_buy['q'].get('scrap_coil', 0) - 1, (after_buy, after_sell)
    assert after_sell['credits'] == after_buy['credits'] + 1, (after_buy, after_sell)
    assert after_sell['q'] == dict(after_buy['q'], scrap_coil=after_buy['q'].get('scrap_coil', 0) - 1), (after_buy, after_sell)
    assert s['session']['boughtFlask'] and s['session']['soldScrap'], s['session']
    await capture('shop_after_trade', layout=True)
    stop.update(before=before, afterBuy=after_buy, afterSell=after_sell, boughtFlask=s['session'].get('boughtFlask'), soldScrap=s['session'].get('soldScrap'))
    rec['stops']['mira'] = stop
    await tap('Escape'); await asyncio.sleep(.3)
    if snap()['session']['state'] != 'Play': await tap('Escape')
    assert snap()['session']['state'] == 'Play', snap()['session']
    await capture('basic_general_sign_after_trade', layout=True)
    await tap('Tab', settle=.65)
    assert snap()['session']['state'] == 'Inventory', snap()['session']
    await focus_and_press('pack-view-browse')
    await focus_and_press('inv-water_flask')
    await capture('pack_purchased_flask_1080', layout=True)
    layout = json.loads((OUT / 'pack_purchased_flask_1080-layout.json').read_text())
    get_ui = lambda data, name: next((item for item in data['elements'] if item.get('name') == name), {})
    def physical_size(data, name):
        hud_width, hud_height = get_ui(data, 'hud')['bounds'][2:]
        width, height = get_ui(data, name)['bounds'][2:]
        return width * data['width'] / hud_width, height * data['height'] / hud_height

    inspector = get_ui(layout, 'details-title')
    assert inspector.get('visible') and inspector.get('text') == 'Water Flask', inspector
    pack_size = physical_size(layout, 'modal')
    assert abs(pack_size[0] - 1000) < 70 and abs(pack_size[1] - 512) < 75, pack_size
    shop_layout = json.loads((OUT / 'shop_open-layout.json').read_text())
    shop_size = physical_size(shop_layout, 'modal')
    assert abs(shop_size[0] - 860) < 70 and abs(shop_size[1] - 440) < 60, shop_size
    assert physical_size(shop_layout, 'merchant-scroll')[1] >= 100, 'The merchant stock rows are clipped'
    assert physical_size(shop_layout, 'merchant-detail-scroll')[1] >= 90, 'The merchant inspector is clipped'
    assert physical_size(layout, 'inventory-scroll')[1] >= 75, 'The pack list is clipped'
    await c.command({'action':'resize','width':1280,'height':720}); await asyncio.sleep(1.1)
    await focus_and_press('pack-view-stats')
    await focus_and_press('character-stat-group-derived')
    await c.command({'action': 'uiSnapshot'})
    tab_stops = json.loads((OUT / 'ui-layout.json').read_text())['modalTabStops']
    selected_stat = next(name for name in tab_stops if (name or '').startswith('breakdown-'))
    await focus_control(selected_stat)
    for _ in range(20):
        if snap()['session']['focused'] == 'breakdown-movementSpeed':
            break
        await tap('Down', settle=.15)
    assert snap()['session']['focused'] == 'breakdown-movementSpeed', snap()['session']['focused']
    await tap('Return', settle=.2)
    await capture('pack_stats_720', layout=True)
    stats_layout = json.loads((OUT / 'pack_stats_720-layout.json').read_text())
    details = get_ui(stats_layout, 'character-stat-details')
    viewport = get_ui(stats_layout, 'modal-scroll')['bounds']
    assert details['bounds'][1] + details['bounds'][3] <= viewport[1] + viewport[3] + 2, 'The selected stat explanation is clipped'
    stats_size = physical_size(stats_layout, 'modal')
    assert abs(stats_size[0] - 784) < 65 and abs(stats_size[1] - 432) < 55, stats_size
    assert details.get('visible') and all(word in details.get('text', '') for word in ('Movement', 'Base', 'Growth', 'Dependencies', 'Agility', '%')), details
    await tap('Escape')
    assert snap()['session']['state'] == 'Play' and not snap()['cursor']['visible'], snap()
    start = snap()['player']['position']
    await walk_to('leave_basic_general', ROUTES['west_row'][0][1])
    assert math.dist(start, snap()['player']['position']) > 1, 'movement stayed blocked after closing Stats'
    yaw = snap()['camera']['yaw']
    for _ in range(5):
        xtest.fake_input(d, X.MotionNotify, detail=1, x=14, y=0)
        d.sync()
        await asyncio.sleep(.06)
    await asyncio.sleep(.25)
    turned = abs((snap()['camera']['yaw'] - yaw + 180) % 360 - 180)
    assert turned > 1, 'real mouse input did not turn the camera after Stats closed'
    stop['pack'] = {'item': inspector['text'], 'stat': details['text'], 'mouseLookChange': turned,
                   'packSize': pack_size, 'statsSize': stats_size, 'merchantSize': shop_size}
    if milestone_only:
        await asyncio.sleep(7)
        await capture('hud_quiet_720', layout=True)
        rec['quietHudCoverage'] = {}
        for width in (1080, 720):
            data = json.loads((OUT / f'hud_quiet_{width}-layout.json').read_text())
            bounds = get_ui(data, 'hud')['bounds']
            names = ('identity', 'compass', 'objective-box', 'top-actions', 'radio', 'chat',
                     'hotbar', 'notice', 'interaction', 'key-hints')
            rectangles = []
            for name in names:
                node = get_ui(data, name)
                if not node.get('visible'):
                    continue
                x, y, w, h = node['bounds']
                rectangles.append((max(0, x), max(0, y), min(bounds[2], x + w), min(bounds[3], y + h)))
            # Sum disjoint cells in the grid of rectangle edges so overlaps count once.
            xs = sorted({x for x1, _, x2, _ in rectangles for x in (x1, x2)})
            ys = sorted({y for _, y1, _, y2 in rectangles for y in (y1, y2)})
            union = sum((x2 - x1) * (y2 - y1)
                        for x1, x2 in zip(xs, xs[1:]) for y1, y2 in zip(ys, ys[1:])
                        if any(a <= x1 and x2 <= c and b <= y1 and y2 <= d for a, b, c, d in rectangles))
            coverage = union / (bounds[2] * bounds[3])
            rec['quietHudCoverage'][width] = coverage
            assert coverage < .05, f'Quiet HUD at {width}p covered {coverage:.1%}'
        rec.update(complete=True, log=log)
        (OUT / 'lattice-trade.json').write_text(json.dumps(rec, indent=1))
        print('LATTICE TRADE PASS', flush=True)
        return
    await c.command({'action': 'resize', 'width': 1920, 'height': 1080}); await asyncio.sleep(.6)
    # West row: Tool Exchange display and door, Air + Water door, Relay Works porch
    await route('west_row'); await capture('relay_leg')
    # Lattice travel
    await route('lattice')
    s = note('at lattice'); lat_prompt = s.get('interaction', {}).get('prompt', '')
    await tap('e'); s = note('E lattice'); assert s['session']['state'] == 'Grid', s['session']
    for _ in range(120):
        if snap()['session'].get('gridProgress', 0) >= .999: break
        await asyncio.sleep(.1)
    assert snap()['session']['gridProgress'] >= .999, 'lattice never became ready'
    await focus_and_press('node0'); s = note('node0')
    assert s['session']['linked'], s['session']
    rec['stops']['lattice'] = dict(prompt=lat_prompt, selectedDestination=s['session'].get('selectedDestination'), linked=s['session']['linked'])
    await capture('lattice_linked')
    await tap('Escape'); await asyncio.sleep(.3)
    if snap()['session']['state'] != 'Play': await tap('Escape')
    s = note('end')
    rec['final'] = dict(state=s['session']['state'], spoken=s['session']['spoken'], boughtFlask=s['session'].get('boughtFlask'),
                        soldScrap=s['session'].get('soldScrap'), linked=s['session'].get('linked'), visitedHill=s['session'].get('visitedHill'),
                        objective=s['session'].get('objective'), credits=s['session']['credits'], quantities=s['session']['quantities'])
    assert set(['npc_vex', 'npc_torr', 'npc_linn', 'npc_mira']) <= set(s['session']['spoken']), s['session']['spoken']
    rec['complete'] = True; rec['log'] = log
    (OUT / 'city-loop.json').write_text(json.dumps(rec, indent=1)); print('CITY LOOP PASS', flush=True)

if __name__ == '__main__':
    if not os.environ.get('ATHEN_NATIVE_PID'):
        raise SystemExit('Run through unity/tools/run_native.sh with the existing QA run directory.')
    try:
        asyncio.run(main())
    finally:
        d = focus()
        for k in ['w', 'a', 's', 'd', 'e', 'Return', 'Escape', 'Tab', 'Shift_L']: key(d, k, False)
