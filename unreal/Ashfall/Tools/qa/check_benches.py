"""Ashfall Unreal: the assembly benches with real input (benches agent, 2 Dec 2026). NOT RUN YET.

Brann's Steady Hands bench opened through his dialogue ("Use the bench."), the first actions of the pistol grip job done
with real mouse and keys (lay the pistol: press it, press its place), one fault made and cleared by hand (the wrong
screwdriver bit cams out; R flips the bit; the screw turns out by mouse circles), stepping back with Escape and coming
back (the job is kept, the step in progress resets), a short job finished and its item received (wound coil), a timed
fabrication started and cancelled (expected FAIL until the fabricator screen wires FAshfallCraftTimer), and one frame
per cam_bench_* shot for the comparison with Unity's bench review cameras.

The QA mailbox positions and observes (teleport, cameraYaw, dev.item.grant, dev.recipe.identify, dev.assembly.grant /
finish / shot for setup and captures); every verb under test is XTEST input into :5.

  ~/.local/state/ward-programme/unreal-slice/ue_game.sh benches1 unreal/Ashfall/Tools/qa/check_benches.py
Prints numbered PASS/FAIL lines, writes report.json, exits 1 on any FAIL.
"""
import json, math, os, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import ok, cmd, snap, wait, tap, key, button, click_at, release_all, capture, good_image, teleport, read  # noqa: E402,F401

OUT = L.OUT
report = L.report
GRIP = 'recipe_grip_stabilised_pistol'


FINISHING = [False]


def watchdog():
    """Gives up within 20 s when the game has exited or stopped answering (no new snapshot frame): prints the end of the
    game log, writes the report and exits non-zero, so a dead game never holds the job lock."""
    import threading
    def run():
        last_frame, last_change = -1, time.monotonic()
        while True:
            time.sleep(2)
            dead = L.PROC is not None and L.PROC.poll() is not None
            try:
                f = json.loads((OUT / 'snapshot.json').read_text()).get('frame', -1)
            except Exception:  # noqa: BLE001
                f = last_frame
            if f != last_frame:
                last_frame, last_change = f, time.monotonic()
            stalled = last_frame >= 0 and time.monotonic() - last_change > 20
            if FINISHING[0]:
                return
            if dead or stalled:
                why = 'the game exited (rc %s)' % L.PROC.returncode if dead else 'the game stopped answering (no snapshot for 20 s)'
                try:
                    tail = (OUT / 'game.log').read_text(errors='replace').splitlines()[-25:]
                except OSError:
                    tail = []
                print('\n'.join(tail), flush=True)
                ok(False, why, tail[-5:])
                report['passed'] = False
                (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
                if not dead:
                    import signal
                    try:
                        os.killpg(L.PROC.pid, signal.SIGKILL)
                    except OSError:
                        pass
                print('FAILED %d / %d' % (sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)
                os._exit(1)
    threading.Thread(target=run, daemon=True).start()


def try_cmd(action, **kw):
    """Setup commands that may already hold (a full stack, a known recipe): recorded, not fatal."""
    try:
        return cmd(action, **kw)
    except RuntimeError as e:
        report.setdefault('setupRefused', []).append([action, kw, str(e)])
        return None


def asm():
    return snap().get('assembly') or {}


def action(prefix):
    return next((a for a in asm().get('actions', []) if a['id'].startswith(prefix)), None)


def move_to(px, py):
    from Xlib import X
    from Xlib.ext import xtest
    d = L.display(); o = d.screen().root.translate_coords(L.window(), 0, 0)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(px), y=o.y + int(py)); d.sync(); time.sleep(.03)


def circle(cx, cy, turns, clockwise=True, radius=70, per_turn=24):
    """Hold the left button and circle the pointer round (cx, cy) on the screen."""
    move_to(cx + radius, cy); button(1, True)
    for i in range(int(turns * per_turn) + 1):
        a = (1 if clockwise else -1) * 2 * math.pi * i / per_turn
        move_to(cx + math.cos(a) * radius, cy + math.sin(a) * radius); time.sleep(.016)
    button(1, False); time.sleep(.3)


def open_through_brann():
    """Walk up to Brann, E, and take "Use the bench." (its number key). On a first visit his greeting is the first-visit
    node: step back and talk again, as a player would."""
    brann = next((p for p in (snap().get('people') or []) if p.get('id') == 'npc_brann'), None)
    if brann:
        p = brann['position']; teleport(p[0] + 1.6, p[1] + .05, p[2], 270); time.sleep(.6)
    label = lambda c: (c if isinstance(c, str) else (c.get('label') or c.get('text') or '')).lower()
    for attempt in range(3):
        tap('e', settle=.6)
        s = wait(lambda: (lambda s: s if s['session']['state'] == 'Dialogue' else None)(snap()), 3)
        if not s:
            continue
        choices = s['interaction'].get('choices') or []
        report.setdefault('brannChoices', []).append(choices)
        # first visit: "Who are you?" -> "Back to business." brings his usual greeting with the bench on it
        for _ in range(4):
            use = ('use the bench.', 'let me use the bench.', 'back to the bench.')
            idx = next((i for i, c in enumerate(choices) if label(c) in use), None)
            if idx is not None:
                tap(str(idx + 1), settle=1.0)
                return bool(wait(lambda: asm().get('open'), 4))
            # "Show me the bench." (the servo report) and "Who are you?" lead on to a node that offers the bench
            nxt = next((i for i, c in enumerate(choices) if label(c) in ('show me the bench.', 'how does the bench work?', 'who are you?', 'back to business.')), None)
            if nxt is None:
                break
            tap(str(nxt + 1), settle=1.2)
            s = snap()
            report.setdefault('brannNodes', []).append([s['session']['state'], s['interaction'].get('node')])
            if s['session']['state'] != 'Dialogue':
                break
            choices = s['interaction'].get('choices') or []
            report['brannChoices'].append(choices)
        tap('Escape', settle=.8)
    return False


FINISHING = [False]


def watchdog():
    """Gives up within 20 s when the game has exited or stopped answering (no new snapshot frame): prints the end of the
    game log, writes the report and exits non-zero, so a dead game never holds the job lock."""
    import threading
    def run():
        last_frame, last_change = -1, time.monotonic()
        while True:
            time.sleep(2)
            dead = L.PROC is not None and L.PROC.poll() is not None
            try:
                f = json.loads((OUT / 'snapshot.json').read_text()).get('frame', -1)
            except Exception:  # noqa: BLE001
                f = last_frame
            if f != last_frame:
                last_frame, last_change = f, time.monotonic()
            stalled = last_frame >= 0 and time.monotonic() - last_change > 20
            if FINISHING[0]:
                return
            if dead or stalled:
                why = 'the game exited (rc %s)' % L.PROC.returncode if dead else 'the game stopped answering (no snapshot for 20 s)'
                try:
                    tail = (OUT / 'game.log').read_text(errors='replace').splitlines()[-25:]
                except OSError:
                    tail = []
                print('\n'.join(tail), flush=True)
                ok(False, why, tail[-5:])
                report['passed'] = False
                (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
                if not dead:
                    import signal
                    try:
                        os.killpg(L.PROC.pid, signal.SIGKILL)
                    except OSError:
                        pass
                print('FAILED %d / %d' % (sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)
                os._exit(1)
    threading.Thread(target=run, daemon=True).start()


def try_cmd(action, **kw):
    """Setup commands that may already hold (a full stack, a known recipe): recorded, not fatal."""
    try:
        return cmd(action, **kw)
    except RuntimeError as e:
        report.setdefault('setupRefused', []).append([action, kw, str(e)])
        return None


def asm():
    return snap().get('assembly') or {}


def action(prefix):
    return next((a for a in asm().get('actions', []) if a['id'].startswith(prefix)), None)


def move_to(px, py):
    from Xlib import X
    from Xlib.ext import xtest
    d = L.display(); o = d.screen().root.translate_coords(L.window(), 0, 0)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(px), y=o.y + int(py)); d.sync(); time.sleep(.03)


def circle(cx, cy, turns, clockwise=True, radius=70, per_turn=24):
    """Hold the left button and circle the pointer round (cx, cy) on the screen."""
    move_to(cx + radius, cy); button(1, True)
    for i in range(int(turns * per_turn) + 1):
        a = (1 if clockwise else -1) * 2 * math.pi * i / per_turn
        move_to(cx + math.cos(a) * radius, cy + math.sin(a) * radius); time.sleep(.016)
    button(1, False); time.sleep(.3)


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json']:
        (OUT / n).unlink(missing_ok=True)
    import subprocess
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log'), '--athen-new-game']
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['captures'] = []
    watchdog()
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 else None)(snap()), L.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts')
        if s is None:
            return
        time.sleep(3); release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)
        a = asm()
        ok(a.get('available') and a.get('bench') == 'Steady Hands bench', 'the Steady Hands bench is in the level with its data', a)

        # ---- what the job needs (a fresh colonist has none of it)
        for item, n in (('scavenger_pistol_broken', 1), ('field_toolkit', 1), ('scrap_alloy', 2)):
            try_cmd('dev.item.grant', itemId=item, quantity=n)
        try_cmd('dev.recipe.identify', recipeId=GRIP)

        # ---- the colonist has finished the primer (Brann offers the bench only once the pistol is carried): set up through
        # the save, as a player arriving from the Berms would have it
        try:
            cmd('dev.save', reason='bench-check'); time.sleep(.5)
            sp = snap()['session'].get('savePath')
            data = json.loads(Path(sp).read_text())
            data['bermsStep'] = 'Complete'; data['hasPistol'] = True
            Path(sp).write_text(json.dumps(data))
            cmd('dev.save.continue'); time.sleep(2)
            report['primerSetup'] = {'savePath': sp, 'bermsStep': snap()['session'].get('bermsStep'), 'order': snap()['session'].get('order')}
        except Exception as e:  # noqa: BLE001
            report['primerSetup'] = repr(e)
        try_cmd('dev.combat.grantPistol')   # the pistol carried, as at the end of the primer (Brann offers the bench only then)
        for item, n in (('scavenger_pistol_broken', 1), ('field_toolkit', 1), ('scrap_alloy', 2)):
            try_cmd('dev.item.grant', itemId=item, quantity=n)
        try_cmd('dev.recipe.identify', recipeId=GRIP)

        # ---- open through Brann (falls back to E at the bench, then to a detached QA job)
        opened = open_through_brann()
        a = asm()
        ok(opened, 'Brann: "Use the bench." opens the bench', {k: a.get(k) for k in ('open', 'detached', 'firstBuild', 'stage', 'lastNotice')})
        if opened:
            # never finished at the bench: the first build is the short field fitting, with Brann's help
            ok(a.get('firstBuild') and not a.get('detached') and (a.get('stage') or {}).get('id') == 'salvage', 'the first build opens the short field fitting on a real ticket', a.get('stage'))
            c = capture('bench_first_build'); report['captures'].append(c)
            try_cmd('dev.assembly.abandon'); time.sleep(1.5)
            ok(not asm().get('open'), 'packing the job in closes the bench', asm().get('lastNotice'))
        # the full grip job by hand for the rest (QA turns the first-build help off, as Unity's FirstBuildOverride)
        if not try_cmd('dev.assembly.open', firstBuild=False):
            try_cmd('dev.assembly.open', force=True, firstBuild=False)
        time.sleep(1)
        a = asm()
        ok(a.get('open') and a.get('stage', {}).get('id') == 's0', 'the grip job is laid out at stage s0', {k: a.get(k) for k in ('open', 'stage', 'detached', 'firstBuild')})
        ok(snap()['session']['state'] == 'Assembly', 'the game is in the bench state (modal)', snap()['session']['state'])
        shot = capture('bench_enter'); report['captures'].append(shot); ok(good_image(shot), 'bench view captured', shot)

        # ---- the first action by mouse: lay the pistol on the vise pad
        lay = action('s0.pistol:')
        ok(lay is not None and lay.get('partAt') and lay.get('targetAt'), 'the first action (lay the pistol) is open and on screen', lay)
        if lay:
            click_at(*lay['partAt']); time.sleep(.4)
            ok(asm().get('held', {}).get('part') == lay['part'], 'pressing the pistol takes it in the hand', asm().get('held'))
            t = action('s0.pistol:') or lay
            click_at(*t['targetAt']); time.sleep(.6)
            ok(not action('s0.pistol:'), 'pressing its place seats it: the action is done', asm().get('next'))
            ok(asm().get('blobLength', 0) > 0, 'the job is saved after the action', asm().get('blobLength'))

        # ---- a fault and its way back: the wrong bit cams out, R flips it, the screw comes out by circles
        cmd('dev.assembly.grant', stages=['s0'], precision=.95); time.sleep(.5)
        sa = wait(lambda: action('s1.screw_a:turn'), 6)
        if not sa:
            # earlier actions of s1 by QA until the first screw is open
            for _ in range(10):
                n = asm().get('next') or ''
                if n.startswith('s1.screw_a:turn'):
                    break
                step, k = n.split(':') if ':' in n else (n, '')
                cmd('dev.assembly.complete', step=step, key=k, precision=.95); time.sleep(.2)
            sa = action('s1.screw_a:turn')
        ok(sa is not None, 'the first grip screw is open to turn', asm().get('next'))
        if sa:
            time.sleep(1.5); sa = action('s1.screw_a:turn') or sa   # the camera moves to the shot the work wants: positions after it
            report['screwAction'] = sa
            if not sa.get('toolInHand') and sa.get('toolAt'):
                click_at(*sa['toolAt']); time.sleep(1.5)
            sa = action('s1.screw_a:turn') or sa
            held = asm().get('held', {})
            ok(held.get('tool') == 'tools.screwdriver', 'the screwdriver is taken from the roll by mouse', held)
            faults = asm().get('faults', 0)
            if (asm().get('held', {}).get('toolMode') or '') == sa.get('toolMode'):
                tap('r', settle=.3)   # the other bit
            click_at(*sa['at']); time.sleep(.5)
            ok(asm().get('faults', 0) == faults + 1, 'the wrong bit cams out: one fault', {'before': faults, 'after': asm().get('faults'), 'held': asm().get('held'), 'want': sa.get('toolMode')})
            tap('r', settle=.3)   # back to the right bit
            sa = action('s1.screw_a:turn') or sa
            click_at(*sa['at']); time.sleep(.4)
            report['verbAfterPress'] = {k: asm().get(k) for k in ('verb', 'verbGauge', 'held')}
            circle(*sa['at'], turns=7, clockwise=False)
            report['verbAfterCircles'] = {k: asm().get(k) for k in ('verb', 'verbGauge', 'held', 'next')}
            ok(not action('s1.screw_a:turn'), 'the screw backs out under anticlockwise circles', asm().get('next'))

        # ---- step back and return: the job stays, the step in progress resets
        stage = asm().get('stage', {}).get('id')
        tap('Escape', settle=1.5)
        ok(not asm().get('open') and snap()['session']['state'] == 'Play', 'Escape steps back from the bench', {'open': asm().get('open'), 'state': snap()['session']['state']})
        reopened = open_through_brann() or (try_cmd('dev.assembly.open', firstBuild=False) and wait(lambda: asm().get('open'), 4))
        a = asm()
        ok(bool(reopened) and a.get('stage', {}).get('id') == stage, 'coming back reopens the same job at the same stage', {'stage': a.get('stage'), 'voice': a.get('voiceSaid')})
        ok('session.enter.resume' in (a.get('voiceSaid') or []), 'Brann greets a resumed job', a.get('voiceSaid'))

        # ---- every shot of the bench, for the side-by-side with Unity's cam_bench_* frames
        for name in (a.get('camera') or {}).get('shots', []):
            cmd('dev.assembly.shot', shot=name); time.sleep(.9)
            c = capture('bench_shot_' + name); report['captures'].append(c)
            ok(good_image(c), 'shot %s captured' % name, c)
        cmd('dev.assembly.shot', shot='auto')
        # ---- camera zoom (Z) and reset (G)
        L.focus(); key('z', True); time.sleep(.45); key('z', False); time.sleep(.2)
        z1 = (asm().get('camera') or {}).get('zoom', 0)
        ok(z1 > 0.05, 'Z zooms the bench camera in', z1)
        tap('g', settle=.3)
        z2 = (asm().get('camera') or {}).get('zoom', -1)
        ok(z2 == 0, 'G resets the bench camera zoom', z2)
        tap('Escape', settle=1.5)

        # ---- a short job finished: the wound coil (the item reaches the pack); the grip job is packed in first (one ticket at a time)
        if try_cmd('dev.assembly.open', firstBuild=False):
            time.sleep(1); try_cmd('dev.assembly.abandon'); time.sleep(1)
        try_cmd('dev.item.grant', itemId='copper_filament', quantity=3); try_cmd('dev.recipe.identify', recipeId='recipe_wound_coil')
        before = (snap()['session'].get('quantities') or {}).get('wound_coil', 0)
        try:
            cmd('dev.assembly.open', bench='recipe_wound_coil'); time.sleep(1)
            ok(asm().get('open') and asm().get('recipe') == 'assembly_wound_coil', 'the wound coil bench opens', asm().get('lastNotice'))
            cmd('dev.assembly.finish', quality='Standard'); time.sleep(1)
        except RuntimeError as e:
            ok(False, 'the wound coil bench opens', str(e))
        after = (snap()['session'].get('quantities') or {}).get('wound_coil', 0)
        ok(after == before + 1, 'finishing the short job puts the coil in the pack', {'before': before, 'after': after, 'last': asm().get('lastResult')})

        # ---- the other benches open on their own jobs: Torr's vest and plate-repair benches, his helmet job, Brann's short
        # jobs and the fabrication bench (detached QA sittings: one frame each from the shot the job opens on)
        if asm().get('open'):
            tap('Escape', settle=1.2)
        for bench in ('Repairs armoury interior/Armour bench (vest)', 'Repairs armoury interior/Armour bench (plate repair)',
                      'Torr bench jobs/FieldHelmetBench', 'Brann bench jobs/AlloyPlateBench', 'Brann bench jobs/CapacitorCellBench',
                      'Brann bench jobs/ChargeCellCoreBench', 'Fabrication bench/FabricationBenchBarrel'):
            name = bench.split('/')[-1].replace(' ', '_').replace('(', '').replace(')', '')
            r = try_cmd('dev.assembly.open', bench=bench, force=True, firstBuild=False); time.sleep(1.5)
            a = asm()
            ok(r is not None and a.get('open') and a.get('bench') == bench and a.get('next'), '%s opens on its job with work to do' % bench, {k: a.get(k) for k in ('bench', 'recipe', 'stage', 'next', 'lastNotice')})
            c = capture('bench_open_' + name); report['captures'].append(c)
            ok(good_image(c), '%s frame captured' % bench, c)
            try_cmd('dev.assembly.close'); time.sleep(1.2)

        # ---- timed fabrication with a cancel, by mouse on the fabricator screen (stations agent's widget, FAshfallCraftTimer)
        if asm().get('open'):
            tap('Escape', settle=1.2)
        try_cmd('dev.item.grant', itemId='raw_cable_bundle', quantity=2)
        try_cmd('dev.recipe.identify', recipeId='recipe_process_cable_bundle')
        q = lambda i: (snap()['session'].get('quantities') or {}).get(i, 0)
        dressings, bandages = q('raw_cable_bundle'), q('copper_filament')
        fab = lambda: (L.ui().get('stations') or {}).get('fabricator') or {}
        try:
            cmd('ui.open', screen='fabricator', station='station_field_fabricator'); time.sleep(1)
            L.click_element('fab-recipe-recipe_process_cable_bundle'); time.sleep(.5)
            lay = L.ui()
            report['fabDetail'] = {n: (L.el(lay, n) or {}).get('text') for n in ('fab-detail-name', 'fab-detail-reason', 'fab-notice')}
            report['fabButton'] = L.el(lay, 'fab-fabricate')
            L.click_element('fab-fabricate'); time.sleep(1.0)
            f = fab()
            ok(f.get('job') == 'recipe_process_cable_bundle' and 0 < f.get('jobProgress', 0) < 1, 'Fabricate starts a timed craft', f)
            L.click_element('fab-cancel'); time.sleep(.6)
            f = fab()
            ok(not f.get('job') and q('raw_cable_bundle') == dressings and q('copper_filament') == bandages, 'Cancel stops it with nothing used', {'fab': f, 'bundles': q('raw_cable_bundle'), 'was': dressings})
            L.click_element('fab-fabricate'); time.sleep(8.5)
            ok(q('copper_filament') > bandages and q('raw_cable_bundle') == dressings - 1, 'a craft left to finish uses its parts only at the end and makes the filament (7 s)', {'filament': q('copper_filament'), 'bundles': q('raw_cable_bundle')})
        except Exception as e:  # noqa: BLE001
            ok(False, 'timed fabrication by mouse', repr(e))
    finally:
        FINISHING[0] = True
        try:
            if L.PROC and L.PROC.poll() is None:
                cmd('quit', timeout=5)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(2)
        if L.PROC and L.PROC.poll() is None:
            import signal
            os.killpg(L.PROC.pid, signal.SIGKILL)
        report['passed'] = bool(L.checks) and all(c['passed'] for c in L.checks)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
        print('%s %d / %d' % ('PASSED' if report['passed'] else 'FAILED', sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
