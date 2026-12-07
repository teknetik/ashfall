"""Ashfall Unreal: Steady Hands mission end-to-end QA (real input on :5).

Verifies the full player journey for order_steady_hands:
1. Primer complete -> order_steady_hands starts with scavenger_pistol_broken.
2. Talk to Brann -> receive field_toolkit, report broken pistol, open Steady Hands bench (default firstBuild).
3. Stage 'salvage': lift pistol.housing with mouse, verify carry stays on bench (no Z runaway), seat on parts mat.
4. Without servo, bench pauses cleanly for parts (pausedForParts == True, waitingNotice mentions servo).
5. Grant servo + alloy + nanites -> reopen through Brann -> stage 's2' opens with servo.gimbal_cradle active.
6. Complete field.servo:seat and field.grip:fit with real mouse clicks, press Escape on field.holster -> grip fitted, order moves to TestFire.
7. Teleport to Ossa's firing line (-65.47, -1.46, 9.03), verify plates raised, draw pistol, fire 3 real shots -> order_steady_hands completes and advances to order_scavenger_camp.

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh steady-hands-e2e unreal/Ashfall/Tools/qa/check_steady_hands.py
"""
import json, math, os, signal, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import ok, cmd, snap, wait, tap, button, click_at, release_all, capture, good_image, teleport  # noqa: E402

OUT = L.OUT
report = L.report
FINISHING = [False]


def watchdog():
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
            stalled = last_frame >= 0 and time.monotonic() - last_change > 25
            if FINISHING[0]:
                return
            if dead or stalled:
                why = 'game exited (rc %s)' % L.PROC.returncode if dead else 'game stalled (>25 s)'
                try:
                    tail = (OUT / 'game.log').read_text(errors='replace').splitlines()[-25:]
                except OSError:
                    tail = []
                print('\n'.join(tail), flush=True)
                ok(False, why, tail[-5:])
                report['passed'] = False
                (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
                if not dead:
                    try:
                        os.killpg(L.PROC.pid, signal.SIGKILL)
                    except OSError:
                        pass
                print('FAILED %d / %d' % (sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)
                os._exit(1)
    threading.Thread(target=run, daemon=True).start()


def try_cmd(action, **kw):
    try:
        return cmd(action, **kw)
    except RuntimeError as e:
        report.setdefault('setupRefused', []).append([action, kw, str(e)])
        return None


def asm():
    return snap().get('assembly') or {}


def combat():
    return snap().get('combat') or {}


def action_starting(prefix):
    return next((a for a in (asm().get('actions') or []) if a['id'].startswith(prefix)), None)


def move_to(px, py):
    from Xlib import X
    from Xlib.ext import xtest
    d = L.display(); o = d.screen().root.translate_coords(L.window(), 0, 0)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(px), y=o.y + int(py)); d.sync()


def glide(p0, p1, steps=12, duration=0.55):
    for i in range(1, steps + 1):
        t = i / steps
        move_to(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
        time.sleep(duration / steps)


def open_through_brann():
    brann = next((p for p in (snap().get('people') or []) if p.get('id') == 'npc_brann'), None)
    if brann:
        p = brann['position']; teleport(p[0] + 1.6, p[1] + .05, p[2], 270); time.sleep(.6)
    label = lambda c: (c if isinstance(c, str) else (c.get('label') or c.get('text') or '')).lower()
    for _ in range(3):
        tap('e', settle=.6)
        s = wait(lambda: (lambda x: x if x['session']['state'] == 'Dialogue' else None)(snap()), 3)
        if not s:
            continue
        choices = s['interaction'].get('choices') or []
        report.setdefault('brannNodes', []).append([s['interaction'].get('node'), choices])
        for _ in range(5):
            use = ('use the bench.', 'let me use the bench.', 'back to the bench.')
            idx = next((i for i, c in enumerate(choices) if label(c) in use), None)
            if idx is not None:
                tap(str(idx + 1), settle=1.0)
                return bool(wait(lambda: asm().get('open'), 4))
            nxt_labels = (
                "i've brought the servo.",
                'show me the bench.',
                'how does the bench work?',
                'who are you?',
                'back to business.',
                'thanks, brann.',
            )
            nxt = next((i for i, c in enumerate(choices) if label(c) in nxt_labels), None)
            if nxt is None:
                break
            tap(str(nxt + 1), settle=1.0)
            s = snap()
            report['brannNodes'].append([s['session']['state'], s['interaction'].get('node'), s['interaction'].get('choices')])
            if s['session']['state'] != 'Dialogue':
                break
            choices = s['interaction'].get('choices') or []
        tap('Escape', settle=.6)
    return False


def seat_by_mouse(action_prefix, check_carry=False):
    a = wait(lambda: action_starting(action_prefix), 4)
    if not a or not a.get('partAt') or not a.get('targetAt'):
        return False, {'error': 'missing action or coords', 'action': a, 'asm': asm()}
    part_at = a['partAt']
    click_at(*part_at); time.sleep(.25)
    held = asm().get('held') or {}
    if held.get('part') != a['part']:
        return False, {'error': 'part not lifted', 'held': held, 'action': a}
    a2 = action_starting(action_prefix) or a
    target_at = a2.get('targetAt') or a['targetAt']
    glide(part_at, target_at, steps=15, duration=0.6)
    if check_carry:
        # Ensure part is still carried and projected near bench (not stuck or vanished)
        a_mid = action_starting(action_prefix) or {}
        if (asm().get('held') or {}).get('part') != a['part'] or not a_mid.get('partAt'):
            return False, {'error': 'carry lost or part vanished off-screen during move', 'mid': a_mid, 'held': asm().get('held')}
        # Verify carried part screen coords moved reasonably toward target (not clamped to top edge y < 20)
        if a_mid['partAt'][1] < 20:
            return False, {'error': 'carried part flew to top of screen', 'partAt': a_mid['partAt']}
    click_at(*target_at); time.sleep(.6)
    return True, {'action': action_prefix, 'partAt': part_at, 'targetAt': target_at}


def aim_at(p):
    for _ in range(6):
        c = snap()['camera']['position']
        dx, dy, dz = p[0] - c[0], p[1] - c[1], p[2] - c[2]
        yaw = math.degrees(math.atan2(dx, dz)); pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
        cmd('cameraYaw', yaw=yaw); cmd('cameraPitch', pitch=pitch); time.sleep(.15)
        s2 = snap()['camera']
        if abs(L.dyaw(s2['yaw'], yaw)) < .3 and abs(s2['pitch'] - pitch) < .3:
            return True
    return False


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log'), '--athen-new-game']
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['captures'] = []
    watchdog()
    try:
        s = wait(lambda: (lambda x: x if x.get('player') and x['frame'] > 60 else None)(snap()), L.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts for Steady Hands E2E')
        if s is None:
            return
        time.sleep(2.5); release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)

        # Complete primer via save tweak + continue so order_steady_hands starts naturally
        cmd('dev.save', reason='steady-hands-e2e'); time.sleep(.4)
        sp = snap()['session'].get('savePath')
        data = json.loads(Path(sp).read_text())
        data['bermsStep'] = 'Complete'; data['hasPistol'] = True
        Path(sp).write_text(json.dumps(data))
        cmd('dev.save.continue'); time.sleep(2.0)
        try_cmd('dev.combat.grantPistol')

        s = wait(lambda: (lambda x: x if x['session'].get('order') == 'order_steady_hands' else None)(snap()), 5)
        ok(s is not None and (s['session'].get('quantities') or {}).get('scavenger_pistol_broken', 0) >= 1,
           'order_steady_hands starts after primer with scavenger_pistol_broken',
           {'order': s['session'].get('order') if s else None, 'stage': s['session'].get('orderStage') if s else None})

        # First bench visit (no servo yet): opens SteadyHandsFieldFit via Brann
        opened = open_through_brann()
        time.sleep(1.0)
        a = asm()
        ok(opened and a.get('firstBuild') and (a.get('stage') or {}).get('id') == 'salvage',
           'Brann opens Steady Hands first-build job at salvage stage',
           {k: a.get(k) for k in ('open', 'firstBuild', 'stage', 'next')})
        ok((snap()['session'].get('quantities') or {}).get('field_toolkit', 0) >= 1,
           'Brann gave field_toolkit on first visit')
        c1 = capture('sh01-bench-salvage'); report['captures'].append(c1)
        ok(good_image(c1), 'salvage bench frame with reticle captured', c1)

        # Lift & seat housing by real mouse; verify carry stays near bench
        seated_housing, detail_h = seat_by_mouse('field.housing:', check_carry=True)
        ok(seated_housing, 'field.housing lifted without Z runaway and seated by mouse', detail_h)

        paused = wait(lambda: asm() if (not asm().get('open') and asm().get('pausedForParts')) else None, 4)
        ok(paused is not None and 'servo' in (paused.get('waitingNotice') or '').lower(),
           'first build pauses cleanly for missing servo after housing step',
           {k: (paused or asm()).get(k) for k in ('open', 'pausedForParts', 'waitingNotice', 'lastNotice')})

        # Grant servo + alloy + nanites and reopen through Brann
        for item, qty in (('droid_servo_damaged', 1), ('scrap_alloy', 2), ('nanite_residue', 2)):
            try_cmd('dev.item.grant', itemId=item, quantity=qty)
        reopened = open_through_brann()
        time.sleep(1.0)
        a2 = asm()
        servo_act = action_starting('field.servo:')
        ok(reopened and (a2.get('stage') or {}).get('id') == 's2' and servo_act and servo_act.get('partAt') and servo_act.get('targetAt'),
           'reopening through Brann enters stage s2 with servo.gimbal_cradle active and clickable',
           {'stage': a2.get('stage'), 'servoAct': servo_act})
        c2 = capture('sh02-bench-s2-servo'); report['captures'].append(c2)
        ok(good_image(c2), 'stage s2 frame with servo reticle captured', c2)

        seated_s, detail_s = seat_by_mouse('field.servo:')
        ok(seated_s, 'field.servo seated onto grip.core by mouse', detail_s)

        seated_g, detail_g = seat_by_mouse('field.grip:')
        ok(seated_g, 'field.grip fitted onto pistol.frame by mouse', detail_g)

        holster = wait(lambda: action_starting('field.holster:'), 4)
        ok(holster is not None, 'field.holster onLeave step is active', holster)
        tap('Escape', settle=1.5)
        closed = wait(lambda: asm() if not asm().get('open') else None, 4)
        s_after_bench = snap()
        ok(closed is not None and bool(closed.get('lastResult')) and s_after_bench['session'].get('orderStage') == 'TestFire',
           'stepping back finishes first-build job, fits grip, and advances order to TestFire',
           {'lastResult': (closed or {}).get('lastResult'), 'orderStage': s_after_bench['session'].get('orderStage')})

        # Firing line test fire: teleport to (-65.47, -1.46, 9.03), verify plates raised, draw pistol, fire 3 tight shots
        teleport(-65.47, -1.46, 9.03, -90); time.sleep(.8); L.settle_ground(4)
        plates_up = wait(lambda: combat().get('plates') if combat().get('plates') and not any(p['down'] for p in combat()['plates']) else None, 3)
        ok(plates_up is not None, 'arriving at Ossa firing line raises range plates', {'plates': combat().get('plates')})

        tap('2', settle=.6)
        ok(combat().get('armed'), 'pistol drawn at firing line', {'armed': combat().get('armed')})
        if combat().get('plates'):
            aim_at(combat()['plates'][0]['aim'])
        else:
            cmd('cameraYaw', yaw=-90); cmd('cameraPitch', pitch=0); time.sleep(.2)

        L.focus()
        for shot_i in range(3):
            button(3, True); time.sleep(.15)
            button(1, True); time.sleep(.06); button(1, False)
            button(3, False)
            if shot_i == 0:
                report['captures'].append(capture('sh03-test-fire'))
            time.sleep(0.9)  # allow recoil to settle before next shot

        done_s = wait(lambda: (lambda x: x if x['session'].get('order') != 'order_steady_hands' else None)(snap()), 6)
        ok(done_s is not None and done_s['session'].get('order') == 'order_scavenger_camp',
           '3 tight shots from firing line complete order_steady_hands and advance to order_scavenger_camp',
           {'order': (done_s or snap())['session'].get('order'),
            'orderStage': (done_s or snap())['session'].get('orderStage'),
            'notice': (done_s or snap())['session'].get('notice'),
            'shots': combat().get('shotsFired')})
    finally:
        FINISHING[0] = True
        try:
            release_all()
        except Exception:  # noqa: BLE001
            pass
        try:
            if L.PROC and L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception:  # noqa: BLE001
            pass
        if L.PROC and L.PROC.poll() is None:
            os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
            if L.PROC.poll() is None:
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
