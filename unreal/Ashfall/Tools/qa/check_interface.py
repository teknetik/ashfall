"""Ashfall Unreal interface: every ported screen with real input (2 Dec 2026, interface port).

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT -athen-menu on the private display :5 and drives the interface the way a
player does: start menu, Settings (Sound, Video, Controls), Credits, play HUD (day, night, Adaptive quiet, Left Alt),
bark caption, conversation, merchant counter, pause, Interface Scale 125 % and Larger Text. Keys and pointer are real
XTEST input into :5; the QA mailbox only observes (snapshot, uiSnapshot) and positions (teleport, timeSet, view,
dev.credits.set, barkReset). Captures every screen at 1920 x 1080 and, after switching the Interface Scale to 125 %
through Settings, the HUD, conversation and counter again.

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh interface1 unreal/Ashfall/Tools/qa/check_interface.py
Prints numbered PASS/FAIL lines, writes report.json beside the captures, exits 1 on any FAIL.
Helpers (mailbox, X input) come from check_slice_loop.py.
"""
import json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

ok, cmd, snap, ui, el, wait, tap, key, capture, click_element, click_at = L.ok, L.cmd, L.snap, L.ui, L.el, L.wait, L.tap, L.key, L.capture, L.click_element, L.click_at
OUT, report = L.OUT, L.report
report['captures'] = []


def focused():
    return ui().get('focused', '')


def hud():
    return ui().get('hud', {})


def settings():
    return ui().get('settings', {})


def visible(name, lay=None):
    e = el(lay or ui(), name)
    return bool(e and e['visible'])


def cap(name):
    c = capture(name); report['captures'].append(c); return c


def no_leak(what):
    """W held for 0.8 s must not move the player while a screen is up."""
    a = L.pos(); L.hold_sample('w', .8); b = L.pos()
    return ok(L.horiz(a, b) < .05, '%s: W does not move the player (input does not leak)' % what, {'moved m': round(L.horiz(a, b), 3)})


def press(k, settle=.35):
    tap(k, settle=settle)


def shift_tab():
    L.focus(); key('Shift_L', True); time.sleep(.05); key('Tab', True); time.sleep(.06); key('Tab', False); key('Shift_L', False); time.sleep(.35)


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-athen-menu', '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
        if not ok(s is not None, 'game starts with --athen-menu'):
            return
        time.sleep(3); L.release_all()

        # ---- kit
        lay = ui()
        ok(lay.get('fontsLoaded'), 'the four Sofia Sans faces are loaded (not the engine font)')
        ok(lay.get('cuesLoaded', 0) >= 39, 'interface cues loaded', lay.get('cuesLoaded'))

        # ---- start menu
        ok(visible('start-game', lay) and visible('menu-settings', lay) and visible('menu-wordmark', lay), 'start menu shows the wordmark, Start game and Settings')
        has_save = visible('continue-game', lay)
        report['measure']['saveAtStart'] = has_save
        ok(has_save == bool(lay.get('hasSave', has_save)), 'Continue is offered exactly when a save exists', {'continue shown': has_save})
        s = snap()
        ok(s['cursor']['modal'] and s['player']['blocked'] and lay.get('hud', {}).get('layout') == 'hidden', 'menu blocks gameplay and hides the HUD', {'cursor': s['cursor'], 'hud': lay.get('hud', {}).get('layout')})
        first = 'continue-game' if has_save else 'start-game'
        ok(focused() == first, 'keyboard focus starts on the first command (%s)' % first, focused())
        no_leak('start menu')
        cap('i01-menu')
        press('Down'); f0 = focused()
        ok(f0 != first, 'Down moves focus to the next command', f0)
        for _ in range(3):
            if focused() == 'menu-settings':
                break
            press('Down')
        f1 = focused()
        ok(f1 == 'menu-settings', 'Down reaches Settings', f1)
        ok('SystemMove' in ui().get('cues', []), 'moving focus plays the System move cue', ui().get('cues', [])[-5:])
        press('Return', settle=.8)
        ok(visible('sound-tab') and visible('master-volume'), 'Enter opens Settings on the Sound tab')
        cap('i02-settings-sound')

        # ---- settings: sliders, switches, choices, by keyboard and pointer
        ok(focused() == 'master-volume', 'focus starts on the first row (Master)', focused())
        m0 = settings().get('master'); press('Left'); press('Left'); m1 = settings().get('master')
        ok(m0 is not None and m1 is not None and m1 < m0 - .05, 'Left Left lowers Master by two steps', {'before': m0, 'after': m1})
        press('Right'); press('Right')
        ok(abs(settings().get('master', 0) - m0) < .01, 'Right Right puts it back', settings().get('master'))
        press('Down'); press('Return'); mu = settings().get('muted'); press('Return')
        ok(mu is True and settings().get('muted') is False, 'Enter on Mute all audio switches it on and off', {'on': mu, 'off': settings().get('muted')})
        e = el(ui(), 'effects-volume')
        if e:
            x, y, w, h = e['bounds']; click_at(x + (312 + 160) * w / 776, y + h / 2)
        ok(e is not None and abs(settings().get('effects', 0) - .5) < .08, 'a click half way along the Effects track sets about 50 %', settings().get('effects'))
        e2 = el(ui(), 'effects-volume')
        if e2:
            x, y, w, h = e2['bounds']; click_at(x + (312 + 319) * w / 776, y + h / 2)
        rm0 = settings().get('reducedMotion'); click_element('settings-reduced-motion'); rm1 = settings().get('reducedMotion'); click_element('settings-reduced-motion')
        ok(rm1 == (not rm0) and settings().get('reducedMotion') == rm0, 'clicking Reduced motion toggles it', {'before': rm0, 'clicked': rm1})
        click_element('video-tab'); time.sleep(.4)
        ok(visible('resolution') and visible('apply-video'), 'the Video tab opens by pointer')
        cap('i03-settings-video')
        click_element('controls-tab'); time.sleep(.4)
        ok(visible('mouse-sensitivity') and visible('interface-scale'), 'the Controls tab opens by pointer')
        sens0 = settings().get('sensitivity'); click_element('mouse-sensitivity'); press('Right'); press('Right'); sens1 = settings().get('sensitivity')
        ok(sens1 is not None and sens1 > sens0, 'Right raises the look sensitivity', {'before': sens0, 'after': sens1})
        press('Left'); press('Left')
        cap('i04-settings-controls')
        close_before = el(ui(), 'close')
        click_element('interface-text-size'); time.sleep(.3); click_element('popup-interface-text-size-1'); time.sleep(1.0)
        lay = ui(); close_after = el(lay, 'close')
        ok(lay['settings'].get('largerText') and close_after and close_before and close_after['bounds'][2] > close_before['bounds'][2],
           'Larger Text rebuilds the screens with larger lettering (the Back hint grows)', {'before': close_before and close_before['bounds'], 'after': close_after and close_after['bounds']})
        cap('i05-settings-larger-text')
        click_element('interface-text-size'); time.sleep(.3); click_element('popup-interface-text-size-0'); time.sleep(1.0)
        ok(not settings().get('largerText'), 'Larger Text switched back off')
        ok(visible('controls-tab'), 'Settings stays open on its tab after the rebuild')

        # ---- Esc back to the menu, Credits
        press('Escape', settle=.6)
        ok(visible('start-game') and not visible('sound-tab'), 'Esc from Settings returns to the start menu')
        click_element('menu-credits'); time.sleep(.6)
        lay = ui(); cc = el(lay, 'credits-count')
        ok(visible('close', lay) and cc and int((cc.get('text') or '0').split()[0]) > 20, 'Credits open and show the licence text', cc and cc.get('text'))
        cap('i06-credits')
        L.wheel(False, 5)
        press('Escape', settle=.6)
        ok(visible('start-game'), 'Esc from Credits returns to the start menu')

        # ---- New game asks first when a save exists; then start (Continue with a save)
        if has_save:
            click_element('start-game'); time.sleep(.6); lay = ui()
            ok(visible('confirm-new-game', lay) and lay.get('focused') == 'cancel-new-game', 'New game with a save asks first, focus on Keep my save', lay.get('focused'))
            cap('i06b-menu-confirm')
            press('Escape', settle=.6)
            ok(visible('continue-game'), 'Esc from the confirmation returns to the menu')
        click_element('continue-game' if has_save else 'start-game'); time.sleep(1.2)
        s = snap(); lay = ui()
        ok(s['session']['state'] == 'Play' and not s['cursor']['modal'] and lay['hud'].get('layout') == 'play', 'Start game enters play with the HUD', {'state': s['session']['state'], 'hud': lay['hud'].get('layout')})
        a = L.pos(); L.hold_sample('w', .8); b = L.pos()
        ok(L.horiz(a, b) > .5, 'W walks once the menu is gone', round(L.horiz(a, b), 2))

        # ---- HUD by day and night
        cmd('timeSet', hour=13); L.teleport(40.0, 0, 0.0, -90); time.sleep(1.0)
        h = hud()
        ok(h['groups']['frame'] > .99 and h['groups']['compass'] > .99 and h['groups']['hotbar'] > .99, 'play HUD: frame lines, compass and hotbar shown', h['groups'])
        ok(abs(((h['heading'] - 270 + 180) % 360) - 180) < 3, 'compass heading follows the camera (facing -X reads 270)', h['heading'])
        cap('i07-hud-day')
        cmd('timeSet', hour=20.5); time.sleep(1.5); cap('i08-hud-night'); cmd('timeSet', hour=13)
        time.sleep(7.5); h = hud()
        ok(h['groups']['status'] < .05 and h['groups']['vitals'] < .05, 'Adaptive HUD: status and vitals fade after six quiet seconds', h['groups'])
        L.focus(); key('Alt_L', True); time.sleep(.6); h = hud(); key('Alt_L', False)
        ok(h['groups']['status'] > .9 and h['groups']['actions'] > .9 and h['altHeld'], 'Left Alt wakes the HUD and shows the credits row', h['groups'])
        time.sleep(.3)

        # ---- bark caption (walking up to Mira)
        cmd('barkReset'); time.sleep(3.5)
        L.teleport(8.0, .5, 21.5, 180); time.sleep(.3)
        L.hold_sample('w', 1.0)
        got = wait(lambda: (lambda h: h if h.get('barkShown') else None)(hud()), 12, step=.2)
        lay = ui(); bt = el(lay, 'hud-bark-text'); bs = el(lay, 'hud-bark-speaker')
        ok(got is not None and bt and bt.get('text') and bs and bs.get('text'), 'a bark shows its caption with the speaker in capitals', {'speaker': bs and bs.get('text'), 'text': bt and (bt.get('text') or '')[:60]})
        cap('i09-bark')

        # ---- conversation
        L.teleport(8.0, .5, 19.5, 180); L.hold_sample('w', 1.0); time.sleep(.3)
        tap('e', settle=1.0)
        s = wait(lambda: (lambda s: s if s['session']['state'] == 'Dialogue' else None)(snap()), 3)
        lay = ui()
        ok(s is not None and visible('dialogue-line', lay) and visible('dialogue-choice-1', lay) and lay['hud'].get('layout') == 'dialogue', 'E opens the conversation lower third; the HUD gives way', lay.get('hud', {}).get('layout'))
        ok(lay.get('focused') == 'dialogue-choice-1', 'focus starts on the first reply', lay.get('focused'))
        press('Tab'); f = focused()
        ok(f == 'dialogue-choice-2', 'Tab moves to the next reply', f)
        no_leak('conversation')
        cap('i10-dialogue')
        click_at(1700, 300); time.sleep(.3)
        ok(focused().startswith('dialogue-'), 'a click on empty screen keeps focus in the conversation', focused())
        tap('1', settle=1.0)
        s = wait(lambda: (lambda s: s if s['session']['state'] == 'Shop' else None)(snap()), 3)
        ok(s is not None, 'key 1 opens the counter')

        # ---- counter
        time.sleep(.6); lay = ui()
        ok(visible('merchant-title', lay) and visible('merchant-item-water_flask', lay) and lay['hud'].get('layout') == 'station', 'counter shows the ledger; the HUD keeps only the lens frame', lay['hud'].get('layout'))
        sess = snap()['session']; cr0, fl0 = sess['credits'], sess['quantities'].get('water_flask', 0)
        click_element('merchant-item-water_flask'); time.sleep(.3)
        ok(snap()['session']['credits'] == cr0 and focused() == 'merchant-item-water_flask', 'a click selects the Water Flask (no trade yet)', focused())
        cap('i11-trade-buy')
        click_element('merchant-action'); time.sleep(.5); sess = snap()['session']
        ok(sess['credits'] == cr0 - 4 and sess['quantities'].get('water_flask') == fl0 + 1, 'the action buys one: credits -4, flasks +1', {'credits': (cr0, sess['credits'])})
        ok('Trade' in ui().get('cues', []), 'a trade plays the trade cue')
        click_element('merchant-tab-sell'); time.sleep(.4)
        ok(visible('merchant-item-scrap_coil'), 'SELL lists the scrap coil')
        cr1, sc1 = sess['credits'], sess['quantities'].get('scrap_coil', 0)
        click_element('merchant-item-scrap_coil'); press('Return', settle=.6); sess = snap()['session']
        ok(sess['credits'] > cr1 and sess['quantities'].get('scrap_coil') == sc1 - 1, 'Enter on a selected row sells it', {'credits': (cr1, sess['credits']), 'coil': (sc1, sess['quantities'].get('scrap_coil'))})
        cap('i12-trade-sell')
        click_element('merchant-tab-buy'); cmd('dev.credits.set', amount=3); time.sleep(.6)
        click_element('merchant-item-medkit'); time.sleep(.4); lay = ui()
        act, why = el(lay, 'merchant-action'), el(lay, 'merchant-detail-reason')
        ok(act and not act['enabled'] and why and 'need' in (why.get('text') or ''), 'an unaffordable item: the action is disabled and the reason says why', {'reason': why and why.get('text')})
        cap('i13-trade-cannot-afford')
        no_leak('counter')
        press('Escape', settle=.8)
        ok(snap()['session']['state'] == 'Play', 'Esc closes the counter')

        # ---- pause, settings from pause
        press('Escape', settle=.8); lay = ui()
        ok(snap()['session']['state'] == 'Paused' and visible('pause-resume', lay) and lay.get('focused') == 'pause-resume', 'Esc pauses with focus on Resume', lay.get('focused'))
        cap('i14-pause')
        press('Down'); press('Return', settle=.8)
        ok(visible('sound-tab'), 'Settings opens from pause')
        press('Escape', settle=.6)
        ok(visible('pause-resume'), 'Esc returns from Settings to pause')
        click_at(1500, 600); time.sleep(.3)
        ok(focused().startswith('pause-'), 'a click on empty screen keeps focus on the pause column', focused())
        press('Escape', settle=.8)
        ok(snap()['session']['state'] == 'Play', 'Esc resumes')

        # ---- Interface Scale 125 % through Settings (pause > Settings > Controls > Interface scale)
        press('Escape', settle=.8); click_element('pause-settings'); time.sleep(.6); click_element('controls-tab'); time.sleep(.4)
        click_element('interface-scale'); time.sleep(.3); click_element('popup-interface-scale-3'); time.sleep(.6)
        ok(settings().get('interfaceScale') == 125, 'Interface scale set to 125 % by pointer', settings().get('interfaceScale'))
        cap('i15-settings-125')
        cfg_roots = [
            Path(os.environ.get('ASHFALL_PROJECT_DIR', str(Path(__file__).resolve().parents[2]))) / 'Saved' / 'Config',
            Path(L.EXE).resolve().parent / 'Ashfall' / 'Saved' / 'Config',
            Path(L.EXE).resolve().parents[2] / 'Saved' / 'Config',
            Path.home() / '.config' / 'Epic' / 'Ashfall' / 'Saved' / 'Config',
        ]
        cfg = [p for root in cfg_roots if root.exists() for p in root.rglob('GameUserSettings.ini')]
        persisted = any('InterfaceScale=125' in p.read_text(errors='ignore') for p in cfg)
        ok(persisted, 'the setting is written to GameUserSettings.ini', [str(p) for p in cfg])
        press('Escape', settle=.6); press('Escape', settle=.8)
        cap('i16-hud-125')
        L.teleport(8.0, .5, 19.5, 180); L.hold_sample('w', 1.0); tap('e', settle=1.0)
        lay = ui(); ch = el(lay, 'dialogue-choice-1')
        ok(ch and ch['bounds'][3] > 30 * 1.2, 'at 125 % the replies are drawn 1.25 x larger', ch and ch['bounds'])
        cap('i17-dialogue-125')
        tap('1', settle=1.0); time.sleep(.5); cap('i18-trade-125')
        press('Escape', settle=.8)
        press('Escape', settle=.8); click_element('pause-settings'); time.sleep(.6); click_element('controls-tab'); time.sleep(.4)
        click_element('interface-scale'); time.sleep(.3); click_element('popup-interface-scale-1'); time.sleep(.6)
        ok(settings().get('interfaceScale') == 100, 'Interface scale back to 100 %', settings().get('interfaceScale'))
        press('Escape', settle=.6); press('Escape', settle=.8)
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
