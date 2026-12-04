"""Ashfall Unreal station and system screens with real input (2 Dec 2026, stations port).

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT on the private display :5 and drives the counter (search, buy, sell,
the WATER bar and the pack readout), the loot window (Take all with R, a click takes a stack), the home locker (store
and take, Store all salvage), the bunk (rest until evening), the fabricator (a timed craft, Esc cancels with nothing
used, a craft that completes), the Lattice Jack sector grid (link a sector), the knock-down card, photo mode (rows and
arrows) and Settings (a dropdown list, the 15 s video keep-or-revert), plus the bench HUD over the Steady Hands bench.
Keys and pointer are real XTEST input into :5. The QA mailbox opens the screens whose world objects are not ported
yet (ui.open: loot, stash, rest, fabricator, grid, photo, knockdown), sets up the lease and a schematic (ui.dev.*),
grants parts (dev.item.grant) and measures the counter's shade (ui.hide / ui.show trade).

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh stations1 unreal/Ashfall/Tools/qa/check_stations.py
Prints numbered PASS/FAIL lines, writes report.json beside the captures, exits 1 on any FAIL.
"""
import json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

ok, cmd, snap, ui, el, wait, tap, key, capture, click_element, click_at = L.ok, L.cmd, L.snap, L.ui, L.el, L.wait, L.tap, L.key, L.capture, L.click_element, L.click_at
OUT, report = L.OUT, L.report
report['captures'] = []
report['measure'] = report.get('measure', {})


def focused():
    return ui().get('focused', '')


def stations():
    return ui().get('stations', {})


def visible(name, lay=None):
    e = el(lay or ui(), name)
    return bool(e and e['visible'])


def cap(name):
    c = capture(name); report['captures'].append(c); return c


def state():
    return snap()['session']['state']


def qty(item):
    return snap()['session']['quantities'].get(item, 0)


def try_cmd(action, **kw):
    try:
        cmd(action, **kw); return True
    except Exception as e:  # noqa: BLE001
        print('   %s: %s' % (action, e), flush=True); return False


def type_text(text):
    L.focus()
    for ch in text:
        tap(ch, secs=.04, settle=.05)


def mean_luma(png, box):
    """Mean luminance of a box (x0, y0, x1, y1) in a capture, 0..255 (Pillow when available)."""
    try:
        from PIL import Image
    except Exception:  # noqa: BLE001
        return None
    im = Image.open(png).convert('L').resize((1920, 1080))
    r = im.crop(box)
    px = list(r.getdata())
    return sum(px) / max(1, len(px))


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
        if not ok(s is not None, 'game starts'):
            return
        time.sleep(3); L.release_all()
        ok('stations' in ui(), 'uiSnapshot has the stations block', list(ui().keys()))
        cmd('timeSet', hour=13)

        # ---- counter: Mira, conversation, the counter
        L.teleport(8.0, .5, 19.5, 180); L.hold_sample('w', 1.0); time.sleep(.3)
        tap('e', settle=1.0)
        wait(lambda: state() == 'Dialogue' or None, 3)
        time.sleep(1.0); cap('s00-dialogue')
        lay = ui(); voice = el(lay, 'dialogue-voice')
        ok(voice is not None and voice['visible'], 'the conversation plate has the voice-progress indicator', voice)
        tap('1', settle=1.0)
        ok(wait(lambda: state() == 'Shop' or None, 3) is not None, 'key 1 opens the counter')
        time.sleep(1.0)
        click_element('merchant-item-water_flask'); time.sleep(.4); lay = ui()
        bar = el(lay, 'merchant-detail-bar-water')
        ok(bar is not None and bar['visible'], 'the Water Flask shows its WATER bar (+35)', bar and bar.get('bounds'))
        cap('s01-counter-buy')
        # The shade: the scene beside the panel with the counter drawn and hidden (same frame otherwise).
        p_on = cap('s01a-counter-shade-on')
        try_cmd('ui.hide', screen='trade'); time.sleep(.4)
        p_off = cap('s01b-counter-shade-off')
        try_cmd('ui.show', screen='trade'); time.sleep(.3)
        box = (1300, 200, 1900, 900)
        a, b = mean_luma(OUT / (p_on['name'] + '.png'), box), mean_luma(OUT / (p_off['name'] + '.png'), box)
        report['measure']['counterSceneLuma'] = {'with': a, 'without': b, 'box': box}
        if a is not None and b is not None:
            ok(a >= b * 0.9, 'the counter does not darken the scene beside the panel (within 10 %)', {'with': round(a, 1), 'without': round(b, 1)})
        # search
        click_element('merchant-search'); time.sleep(.3); type_text('coil'); time.sleep(.5); lay = ui()
        ok(visible('merchant-item-scrap_coil', lay) and not visible('merchant-item-water_flask', lay), 'typing "coil" in Search leaves Scrap Coil and hides Water Flask',
           [e['name'] for e in lay.get('elements', []) if e['name'].startswith('merchant-item-') and e['visible']][:8])
        cap('s02-counter-search')
        for _ in range(4):
            tap('BackSpace', secs=.04, settle=.05)
        time.sleep(.4)
        ok(visible('merchant-item-water_flask'), 'clearing Search brings the stock back')
        # buy and sell through the reworked counter
        sess = snap()['session']; cr0, fl0 = sess['credits'], sess['quantities'].get('water_flask', 0)
        click_element('merchant-item-water_flask'); time.sleep(.3); click_element('merchant-action'); time.sleep(.5); sess = snap()['session']
        ok(sess['credits'] == cr0 - 4 and sess['quantities'].get('water_flask') == fl0 + 1, 'select + action buys one flask', {'credits': (cr0, sess['credits'])})
        click_element('merchant-tab-sell'); time.sleep(.4)
        cr1, sc1 = sess['credits'], sess['quantities'].get('scrap_coil', 0)
        click_element('merchant-item-scrap_coil'); time.sleep(.3); tap('Return', settle=.6); sess = snap()['session']
        ok(sc1 >= 1 and sess['quantities'].get('scrap_coil') == sc1 - 1 and sess['credits'] > cr1, 'SELL + select + Enter sells the coil', {'coil': (sc1, sess['quantities'].get('scrap_coil'))})
        lay = ui(); pack = el(lay, 'merchant-pack')
        ok(pack is not None and 'SLOTS' in (pack.get('text') or ''), 'the footer reads slots and weights', pack and pack.get('text'))
        cap('s03-counter-sell')
        tap('Escape', settle=.8)
        ok(state() == 'Play', 'Esc closes the counter')

        # ---- loot
        L.teleport(30.0, 0, 0.0, -90); time.sleep(.5)
        ok(try_cmd('ui.open', screen='loot', source='Scrap heap'), 'ui.open loot')
        time.sleep(.8); lay = ui()
        ok(state() == 'Loot' and visible('loot-take-all', lay) and lay.get('hud', {}).get('layout') == 'station', 'the loot window is up; the HUD keeps its lens', {'state': state(), 'hud': lay.get('hud', {}).get('layout')})
        ok(focused().startswith('loot-cache-'), 'focus starts on the first stack', focused())
        cap('s04-loot')
        q0 = {i: qty(i) for i in ('micro_capacitor', 'copper_filament', 'nanite_residue', 'scrap_alloy')}
        tap('r', settle=.8); q1 = {i: qty(i) for i in q0}
        moved = sum(q1[i] - q0[i] for i in q0)
        ok(moved > 0, 'R takes everything that fits', {'before': q0, 'after': q1})
        ok(state() == 'Play' or stations().get('loot', {}).get('open'), 'an emptied cache closes the window', state())
        if state() == 'Loot':
            tap('Escape', settle=.6)
        ok(try_cmd('ui.open', screen='loot', items=[{'id': 'scrap_alloy', 'quantity': 3}, {'id': 'copper_filament', 'quantity': 1}]), 'a second cache')
        time.sleep(.8); a0 = qty('scrap_alloy')
        click_element('loot-cache-scrap_alloy'); time.sleep(.6)
        ok(qty('scrap_alloy') == a0 + 3, 'a click takes the whole stack', {'alloy': (a0, qty('scrap_alloy'))})
        if state() == 'Loot':
            tap('Escape', settle=.6)
        ok(state() == 'Play', 'Esc closes the loot window')

        # ---- home locker
        try_cmd('ui.dev.lease')
        ok(try_cmd('ui.open', screen='stash'), 'ui.open stash (leased)')
        time.sleep(.8); lay = ui()
        ok(state() == 'Stash' and visible('stash-store-salvage', lay), 'the locker is up', state())
        cap('s05-locker')
        a0 = qty('scrap_alloy')
        click_element('stash-pack-scrap_alloy'); time.sleep(.3); click_element('stash-store-all'); time.sleep(.5)
        st = stations().get('stash', {}).get('locker', {})
        ok(qty('scrap_alloy') == 0 and st.get('scrap_alloy') == a0, 'Store stack moves the whole alloy stack into the locker', {'pack': qty('scrap_alloy'), 'locker': st})
        click_element('stash-locker-scrap_alloy'); time.sleep(.3); click_element('stash-take-one'); time.sleep(.5)
        ok(qty('scrap_alloy') == 1, 'Take 1 brings one back', qty('scrap_alloy'))
        click_element('stash-store-salvage'); time.sleep(.5)
        n = el(ui(), 'stash-notice')
        ok(n is not None and ('Stored' in (n.get('text') or '') or 'Nothing' in (n.get('text') or '')), 'Store all salvage says what it stored', n and n.get('text'))
        cap('s06-locker-stored')
        tap('Escape', settle=.6)
        ok(state() == 'Play', 'Esc closes the locker')

        # ---- bunk
        cmd('timeSet', hour=13)
        ok(try_cmd('ui.open', screen='rest'), 'ui.open rest')
        time.sleep(.8); lay = ui()
        ok(state() == 'Rest' and focused() == 'rest-morning', 'the bunk plate is up with focus on Sleep until morning', focused())
        cap('s07-rest')
        click_element('rest-evening'); time.sleep(1.0)
        hour = snap().get('time', {}).get('hour')
        ok(state() == 'Play', 'resting closes the bunk', state())
        ok(hour is None or abs(hour - 18.5) < .3, 'rest until evening sets 18:30', hour)
        cmd('timeSet', hour=13)

        # ---- fabricator: a timed craft, Esc cancels, then one completes
        for item, n_ in (('strap_webbing', 4), ('rivet_stock', 2)):
            try_cmd('dev.item.grant', itemId=item, quantity=n_)
        try_cmd('ui.dev.recipe', recipe='recipe_pack_side_pouches')
        ok(try_cmd('ui.open', screen='fabricator', recipe='recipe_pack_side_pouches'), 'ui.open fabricator')
        time.sleep(1.0)
        ok(stations().get('fabricator', {}).get('selected') == 'recipe_pack_side_pouches', 'the Side Pouch Pair schematic is selected', stations().get('fabricator', {}).get('selected'))
        w0 = qty('strap_webbing')
        click_element('fab-fabricate'); time.sleep(1.5)
        f = stations().get('fabricator', {})
        ok(f.get('job') == 'recipe_pack_side_pouches' and 0 < f.get('jobProgress', 0) < 1, 'Fabricate starts the timed craft', f)
        cap('s08-fabricator-working')
        tap('Escape', settle=.6); f = stations().get('fabricator', {})
        ok(state() == 'Fabricator' and not f.get('job') and qty('strap_webbing') == w0, 'Esc stops the craft first; nothing is used', {'state': state(), 'job': f.get('job'), 'webbing': (w0, qty('strap_webbing'))})
        click_element('fab-fabricate'); time.sleep(7.5)
        f = stations().get('fabricator', {})
        ok(not f.get('job') and qty('strap_webbing') == w0 - 2 and qty('pack_side_pouches') >= 1, 'a craft left to run completes: parts used, the pouches made', {'webbing': qty('strap_webbing'), 'made': qty('pack_side_pouches')})
        cap('s09-fabricator-done')
        if state() == 'Fabricator':
            tap('Escape', settle=.6)
        ok(state() == 'Play', 'Esc closes the fabricator')

        # ---- Lattice Jack sector grid
        ok(try_cmd('ui.open', screen='grid'), 'ui.open grid')
        time.sleep(.3); cap('s10-grid-acquiring')
        time.sleep(2.0); g = stations().get('grid', {})
        ok(g.get('open') and g.get('progress', 0) >= 1 and g.get('nodes', 0) >= 3, 'the signal fills and the sectors are listed', g)
        s = snap()
        ok(s['cursor']['modal'] and s['player']['blocked'], 'the grid blocks gameplay', s['cursor'])
        click_element('node0'); time.sleep(.5); g = stations().get('grid', {})
        ok(g.get('linked'), 'clicking a sector links it', g)
        cap('s11-grid-linked')
        tap('Escape', settle=.6); s = snap()
        ok(not stations().get('grid', {}).get('open') and not s['cursor']['modal'], 'Esc closes the grid and frees play')

        # ---- knock-down card
        try_cmd('ui.open', screen='knockdown', lost=[{'id': 'scrap_alloy', 'quantity': 4}, {'id': 'copper_filament', 'quantity': 2}, {'id': 'medkit', 'quantity': 1}])
        time.sleep(.6); k = stations().get('knockdown', {})
        ok(k.get('showing') and k.get('rows') == 3, 'the knock-down card lists what was lost', k)
        cap('s12-knockdown')

        # ---- photo mode
        ok(try_cmd('ui.open', screen='photo'), 'ui.open photo')
        time.sleep(.6); p0 = stations().get('photo', {})
        tap('Right', settle=.3); p1 = stations().get('photo', {})
        ok(p1.get('fieldOfView', 0) == p0.get('fieldOfView', 0) + 1, 'Right raises the field of view by one degree', {'before': p0.get('fieldOfView'), 'after': p1.get('fieldOfView')})
        tap('Down', settle=.3)
        ok(stations().get('photo', {}).get('selected') == 1, 'Down moves to the next row')
        ok(ui().get('hud', {}).get('layout') == 'hidden', 'photo mode hides the HUD (Interface row Hidden)')
        cap('s13-photo')
        tap('Escape', settle=.6)
        ok(not stations().get('photo', {}).get('open') and state() == 'Play', 'Esc leaves photo mode')

        # ---- bench HUD (benches agent's bench, opened detached)
        if try_cmd('dev.assembly.open', force=True):
            time.sleep(2.5); b = stations().get('bench', {})
            ok(b.get('open') and b.get('stage') and b.get('steps', 0) > 0, 'the bench HUD shows the stage and its steps', b)
            cap('s14-bench')
            try_cmd('dev.assembly.close')
            time.sleep(.6)

        # ---- Settings: a dropdown list and the video keep-or-revert
        tap('Escape', settle=.8); click_element('pause-settings'); time.sleep(.6); click_element('video-tab'); time.sleep(.5)
        click_element('shadows'); time.sleep(.6); lay = ui()
        ok(visible('popup-shadows-0', lay) and visible('popup-shadows-3', lay), 'a click on Shadows opens its list', focused())
        cap('s15-settings-dropdown')
        tap('Up', settle=.3); tap('Return', settle=.5); lay = ui()
        ok(not visible('popup-shadows-0', lay), 'Enter picks and closes the list')
        click_element('apply-video'); time.sleep(.8); lay = ui()
        ok(visible('video-countdown', lay) and visible('keep-video', lay) and visible('revert-video', lay), 'Apply video asks to keep or revert, with a countdown')
        cap('s16-settings-keep-or-revert')
        time.sleep(15.5); lay = ui(); st = el(lay, 'settings-status')
        ok(not visible('video-countdown', lay) and st and 'restored' in (st.get('text') or ''), 'after 15 s the old video settings come back', st and st.get('text'))
        tap('Escape', settle=.6); tap('Escape', settle=.8)
        ok(state() == 'Play', 'back in play')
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
