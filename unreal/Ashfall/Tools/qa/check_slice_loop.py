"""Ashfall Unreal slice: the city loop with real input (1 Dec 2026, game-run integration).

Launches $ATHEN_EXE (the uncooked launcher Tools/qa/run_uncooked.sh, or a packaged Ashfall.sh) with -athen-qa=$ATHEN_OUT
on the private display :5 and checks the slice the way a player meets it. Every verb (walk, run, jump, look, zoom,
interact, choose, buy, sell, close, pause) is real X input through XTEST into :5; the QA mailbox is used only to
observe (snapshot, uiSnapshot, timeState, profile files) and to position (goto, teleport, view, reset, timeSet,
cameraYaw, dev.credits.set for the unaffordable-buy setup).

Mouse: on the private display a uinput device would move the desktop owner's own pointer (it goes through the
compositor), so look is driven by relative XTEST motion inside :5 (unity/tools/check_mouse_look_native.py does the same
there). That covers the game's handling of relative motion, not libinput.

Run through the wrappers (locks, caps, display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_slice_loop.py          (uncooked)
  ~/.local/state/ward-programme/unreal-slice/ue_native_check.sh NAME unreal/Ashfall/Tools/qa/check_slice_loop.py BUILD
Prints numbered PASS/FAIL lines, writes report.json beside the captures, exits 1 on any FAIL.
"""
import json, math, os, signal, statistics, subprocess, sys, threading, time, uuid
from pathlib import Path

OUT = Path(os.environ['ATHEN_OUT']).resolve()
EXE = os.environ['ATHEN_EXE']
BUILD = os.environ.get('ATHEN_BUILD', 'packaged')
START_TIMEOUT = float(os.environ.get('ATHEN_START_TIMEOUT', '1500'))
OUT.mkdir(parents=True, exist_ok=True)

checks = []
report = {'checks': checks, 'build': BUILD, 'exe': EXE, 'measure': {}}
_n = [0]


def ok(cond, what, detail=None):
    _n[0] += 1
    checks.append({'n': _n[0], 'check': what, 'passed': bool(cond), 'detail': detail})
    print('%2d %s %s%s' % (_n[0], 'PASS' if cond else 'FAIL', what, '' if detail is None else ' :: ' + json.dumps(detail, default=str)[:400]), flush=True)
    return bool(cond)


# ------------------------------------------------------------------ VRAM sampler (system figure minus the baseline)
def gpu_used():
    try:
        return int(subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5).stdout.split()[0])
    except Exception:  # noqa: BLE001
        return -1


class VramSampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True); self.base = gpu_used(); self.peak = self.base; self.samples = []; self.stop = False

    def run(self):
        while not self.stop:
            v = gpu_used(); self.samples.append((round(time.monotonic(), 1), v)); self.peak = max(self.peak, v); time.sleep(2)


# ------------------------------------------------------------------ mailbox
def read(name, tries=60):
    p = OUT / name
    for _ in range(tries):
        try:
            return json.loads(p.read_text())
        except (json.JSONDecodeError, FileNotFoundError):
            time.sleep(.03)
    return json.loads(p.read_text())


def cmd(action, timeout=15, **kw):
    j = dict(kw, action=action, id=uuid.uuid4().hex[:24])
    tmp = OUT / ('command-%s.tmp' % j['id']); tmp.write_text(json.dumps(j)); tmp.rename(OUT / 'command.json')
    t = time.monotonic() + timeout
    while time.monotonic() < t:
        try:
            ack = json.loads((OUT / 'ack.json').read_text())
            if ack.get('id') == j['id']:
                if not ack.get('success'):
                    raise RuntimeError('bridge rejected %s: %s' % (action, ack.get('error')))
                time.sleep(.1)
                return ack
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        time.sleep(.03)
    raise TimeoutError('bridge did not acknowledge %s' % action)


def snap():
    return read('snapshot.json')


def fresh_snap():
    f = snap()['frame']
    t = time.monotonic() + 5
    while time.monotonic() < t:
        s = snap()
        if s['frame'] > f + 1:
            return s
        time.sleep(.05)
    return snap()


def ui():
    cmd('uiSnapshot'); time.sleep(.05)
    return read('ui-layout.json')


def el(layout, name):
    return next((e for e in layout.get('elements', []) if e['name'] == name), None)


def wait(pred, timeout=10, step=.1, what='condition'):
    t = time.monotonic() + timeout; last = None
    while time.monotonic() < t:
        try:
            last = pred()
            if last:
                return last
        except (KeyError, TypeError, IndexError, FileNotFoundError, json.JSONDecodeError):
            pass
        time.sleep(step)
    return None


def state():
    return snap()['session']['state']


def pos():
    return snap()['player']['position']


def capture(name):
    from PIL import Image, ImageStat
    path = OUT / (name + '.png'); path.unlink(missing_ok=True)
    cmd('capture', name=name, timeout=20)
    for _ in range(100):
        try:
            with Image.open(path) as im:
                im.load(); g = im.convert('L'); st = ImageStat.Stat(g)
                return {'name': name, 'size': im.size, 'mean': round(st.mean[0], 1), 'stddev': round(st.stddev[0], 1)}
        except (FileNotFoundError, OSError, SyntaxError):
            time.sleep(.1)
    return {'name': name, 'size': None}


def good_image(c):
    return c.get('size') == (1920, 1080) and c.get('mean', 0) > 8 and c.get('stddev', 0) > 6


# ------------------------------------------------------------------ X input on :5
_d = None; _w = None; PROC = None


def display():
    global _d
    if _d is None:
        from Xlib import display as xd
        _d = xd.Display()
    return _d


def descendants(pid):
    out = {pid}
    try:
        changed = True
        table = [tuple(map(int, l.split())) for l in subprocess.run(['ps', '-e', '-o', 'pid=,ppid='], capture_output=True, text=True).stdout.splitlines()]
        while changed:
            changed = False
            for p, pp in table:
                if pp in out and p not in out:
                    out.add(p); changed = True
    except Exception:  # noqa: BLE001
        pass
    return out


def window():
    global _w
    if _w is not None:
        return _w
    from Xlib import X
    d = display(); root = d.screen().root; pids = descendants(PROC.pid)
    best = None
    for c in root.query_tree().children:
        try:
            a = c.get_attributes(); g = c.get_geometry()
        except Exception:  # noqa: BLE001
            continue
        if a.map_state != X.IsViewable or g.width < 640:
            continue
        p = c.get_full_property(d.intern_atom('_NET_WM_PID'), X.AnyPropertyType)
        if p is not None and int(p.value[0]) in pids:
            _w = c; return c
        best = best or c
    if best is None:
        raise RuntimeError('game window not found on ' + os.environ.get('DISPLAY', '?'))
    _w = best
    return best


def focus():
    from Xlib import X
    w = window()
    try:
        w.raise_window(); w.set_input_focus(X.RevertToParent, X.CurrentTime)
    except Exception:  # noqa: BLE001
        pass
    display().sync(); time.sleep(.04)


def key(name, down):
    from Xlib import X, XK
    from Xlib.ext import xtest
    d = display(); code = d.keysym_to_keycode(XK.string_to_keysym(name))
    if not code:
        raise ValueError('unknown key ' + name)
    xtest.fake_input(d, X.KeyPress if down else X.KeyRelease, code); d.sync()


def tap(name, secs=.08, settle=.25):
    focus(); key(name, True)
    try:
        time.sleep(secs)
    finally:
        key(name, False)
    time.sleep(settle)


def hold_sample(names, secs, period=.1):
    """Hold keys for secs, sampling snapshots; returns [(t, snapshot)]."""
    names = [names] if isinstance(names, str) else names
    focus(); out = []
    for n in names:
        key(n, True)
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < secs:
            try:
                out.append((time.monotonic() - t0, snap()))
            except Exception:  # noqa: BLE001
                pass
            time.sleep(period)
    finally:
        for n in reversed(names):
            key(n, False)
    time.sleep(.1)
    return out


def button(b, down):
    from Xlib import X
    from Xlib.ext import xtest
    d = display(); xtest.fake_input(d, X.ButtonPress if down else X.ButtonRelease, b); d.sync()


def wheel(up, notches):
    focus()
    for _ in range(notches):
        b = 4 if up else 5
        button(b, True); button(b, False); time.sleep(.08)
    time.sleep(.3)


def rel_move(dx, dy, steps=20, pause=.015):
    from Xlib import X
    from Xlib.ext import xtest
    d = display(); focus()
    for _ in range(steps):
        xtest.fake_input(d, X.MotionNotify, detail=1, x=dx, y=dy); d.sync(); time.sleep(pause)


def click_at(px, py):
    from Xlib import X
    from Xlib.ext import xtest
    d = display(); w = window(); focus()
    o = d.screen().root.translate_coords(w, 0, 0)
    xtest.fake_input(d, X.MotionNotify, x=o.x + int(px), y=o.y + int(py)); d.sync(); time.sleep(.12)
    button(1, True); time.sleep(.07); button(1, False); time.sleep(.35)


def click_element(name):
    e = el(ui(), name)
    if not e or not e['visible']:
        return None
    x, y, w, h = e['bounds']; click_at(x + w / 2, y + h / 2)
    return e


def release_all():
    for k in ['w', 'a', 's', 'd', 'e', 'Shift_L', 'space', 'Escape', 'Alt_L', '1', '2', '3', '4']:
        try:
            key(k, False)
        except Exception:  # noqa: BLE001
            pass


# ------------------------------------------------------------------ geometry (Unity space)
def fwd(yaw):
    r = math.radians(yaw); return (math.sin(r), math.cos(r))


def horiz(a, b):
    return math.hypot(b[0] - a[0], b[2] - a[2])


def moving_speeds(samples, after=.6):
    return [s['player']['speed'] for t, s in samples if t >= after]


def dyaw(a, b):
    return (b - a + 180) % 360 - 180


def settle_ground(timeout=4):
    return wait(lambda: (lambda s: s if s['player']['grounded'] and abs(s['player'].get('verticalSpeed', 0)) < .05 else None)(snap()), timeout, what='grounded')


def teleport(x, y, z, yaw):
    cmd('teleport', position=[x, y, z], yaw=yaw); cmd('cameraPitch', pitch=17); time.sleep(.3); settle_ground()


# ================================================================== run
def main():
    global PROC
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json', 'ui-layout.json', 'profile.json', 'profile-summary.json', 'time-state.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = VramSampler(); vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    t_launch = time.monotonic()
    PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args
    try:
        # ---- start
        def started():
            if PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % PROC.returncode)
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None
        s = wait(started, START_TIMEOUT, step=1, what='first snapshot')
        report['measure']['startSeconds'] = round(time.monotonic() - t_launch, 1)
        env_json = read('environment.json') if (OUT / 'environment.json').exists() else {}
        report['environment'] = env_json
        ok(s is not None and (OUT / 'environment.json').exists(), 'game starts: environment.json and snapshot.json written, no shader jobs pending',
           {'seconds': report['measure']['startSeconds'], 'api': env_json.get('api'), 'cvars': env_json.get('cvars')})
        if s is None:
            return
        time.sleep(3); release_all()
        s = fresh_snap()
        ok((s['width'], s['height']) == (1920, 1080) and s['triangles'] > 1000, 'renders at 1920x1080 and draws the city', {'size': (s['width'], s['height']), 'triangles': s['triangles'], 'draws': s['draws'], 'fps': round(s['fps'], 1)})

        # ---- spawn
        p = s['player']; y0 = p['position'][1]; time.sleep(1.5); p2 = snap()['player']
        ok(horiz(p['position'], [43, 0, 0]) < 1.0 and abs(y0) < .15 and p['grounded'] and abs(p2['position'][1] - y0) < .02,
           'spawn: near Unity (43, 0, 0), on the ground, not falling or floating', {'position': p['position'], 'later': p2['position'], 'grounded': p['grounded'], 'mode': p.get('movementMode')})
        ok(abs(p.get('height', 0) - 1.80) < .01, 'player capsule height 1.80 m', p.get('height'))
        ok(p.get('meshVisible') and 'idle' in (p.get('animation') or ''), 'player mesh visible and playing idle', {'animation': p.get('animation'), 'visible': p.get('meshVisible')})
        # Unity R17 shows "E · Talk to Vex" at the spawn: GameSession.Nearest takes any colonist within interactionRange
        # 2.4 m (3D, no view test), and Vex stands at (41.7, 0, -1.5), 1.98 m from playerSpawn (43, 0, 0). Since the
        # people port Vex has a body here too, so expect exactly that prompt.
        prompt = s['interaction'].get('prompt') or ''
        ok('Vex' in prompt and horiz(p['position'], [41.7, 0, -1.5]) <= 2.4, 'the spawn offers "Talk to Vex" as Unity does (Vex 1.98 m away, range 2.4 m)',
           {'interaction': s['interaction'], 'distanceToVex': round(horiz(p['position'], [41.7, 0, -1.5]), 2)})
        report['captures'] = [capture('01-spawn')]

        # ---- landmarks
        for lm, expect in [('basic_general', [8, .5, 16]), ('hill_tree', [4, 1.5, 0]), ('lattice_jack', [0, .5, 32.85]), ('west_gate', [43, 0, 0])]:
            cmd('goto', landmark=lm); time.sleep(.4); g = settle_ground(4)
            pp = (g or snap())['player']
            ok(g is not None and horiz(pp['position'], expect) < 1.2 and abs(pp['position'][1] - expect[1]) < 1.0,
               'goto %s lands at the landmark and stands on the ground' % lm, {'position': pp['position'], 'expected': expect, 'grounded': pp['grounded']})

        # ---- review cameras + captures
        for cam in ['cam_gate', 'cam_avenue', 'cam_hill']:
            cmd('view', camera=cam); time.sleep(1.2)
            c = capture('02-' + cam); report['captures'].append(c)
            ok(snap()['camera']['view'] == cam and good_image(c), 'view %s and capture it (file, 1920x1080, not black)' % cam, c)
        cmd('view', camera='follow'); time.sleep(.3)
        ok(snap()['camera']['view'] == 'follow', 'view follow returns to the player camera')

        # ---- time of day
        lum = {}
        for hour in (13, 20.5):
            cmd('timeSet', hour=hour); cmd('timeState'); ts = read('time-state.json'); time.sleep(1.5)
            cmd('view', camera='cam_avenue'); time.sleep(1.5); c = capture('03-avenue-%s' % str(hour).replace('.', '_')); report['captures'].append(c)
            lum[hour] = c.get('mean')
            ok(abs(ts['hour'] - hour) < .05 and good_image(c), 'timeSet %s then timeState reports it' % hour, {'timeState': ts, 'capture': c})
        ok(lum[20.5] is not None and lum[13] is not None and lum[20.5] < lum[13] * .8, 'night (20:30) frame is darker than noon (13:00)', lum)
        cmd('timeSet', hour=13); cmd('view', camera='follow')

        # ---- walking, running, strafing (open apron inside the East Gate)
        X0, Z0 = 36.0, -2.0
        teleport(X0, 0, Z0, -90)
        a = pos(); smp = hold_sample('w', 2.2); b = pos()
        sp = moving_speeds(smp); med = statistics.median(sp) if sp else 0
        report['measure']['walk'] = {'median': med, 'samples': len(sp)}
        f = fwd(-90); along = (b[0] - a[0]) * f[0] + (b[2] - a[2]) * f[1]
        ok(abs(med - 3.4) < .25 and along > 5, 'W walks forward at about 3.4 m/s', {'median m/s': round(med, 2), 'forward m': round(along, 2)})
        walk_anim = [s['player'].get('animation') for t, s in smp if t > .6]
        ok(any('walk' in (x or '') for x in walk_anim), 'walk clip plays while walking', {'animations': sorted(set(walk_anim))})

        teleport(X0, 0, Z0, -90)
        a = pos(); smp = hold_sample(['Shift_L', 'w'], 2.2); b = pos()
        sp = moving_speeds(smp); med = statistics.median(sp) if sp else 0
        report['measure']['run'] = {'median': med, 'samples': len(sp)}
        ok(abs(med - 6.0) < .4 and any(s['player']['sprinting'] for t, s in smp), 'Shift+W runs at about 6 m/s', {'median m/s': round(med, 2)})
        run_anim = [s['player'].get('animation') for t, s in smp if t > .6]
        ok(any('run' in (x or '') for x in run_anim), 'run clip plays while running', {'animations': sorted(set(run_anim))})

        for k, dirn in [('a', 'left'), ('d', 'right'), ('s', 'back')]:
            teleport(X0, 0, Z0, -90)
            a = pos(); hold_sample(k, 1.0); b = pos()
            f = fwd(-90); r = (f[1], -f[0])  # Unity right of the camera yaw
            dx, dz = b[0] - a[0], b[2] - a[2]
            along = dx * f[0] + dz * f[1]; side = dx * r[0] + dz * r[1]
            good = {'left': side < -2 and abs(along) < .5, 'right': side > 2 and abs(along) < .5, 'back': along < -2 and abs(side) < .5}[dirn]
            ok(good, '%s moves the player %s relative to the camera' % (k.upper(), dirn), {'forward m': round(along, 2), 'right m': round(side, 2)})
        teleport(X0, 0, Z0, -90)
        yaw_before = snap()['player']['yaw']; hold_sample('d', .8); yaw_after = snap()['player']['yaw']
        ok(abs(dyaw(yaw_after, 0)) < 15, 'the body turns to face the movement direction (D: Unity yaw 0 when the camera looks -90)', {'before': yaw_before, 'after': yaw_after})

        # ---- jump
        teleport(X0, 0, Z0, -90); y_start = pos()[1]
        focus(); key('space', True); time.sleep(.08); key('space', False)
        ys = []; t0 = time.monotonic(); left_ground = False
        while time.monotonic() - t0 < 1.6:
            s = snap(); ys.append(s['player']['position'][1]); left_ground |= not s['player']['grounded']; time.sleep(.03)
        landed = settle_ground(3)
        rise = max(ys) - y_start
        ok(left_ground and 1.0 < rise < 1.4 and landed is not None and abs(landed['player']['position'][1] - y_start) < .05,
           'Space jumps about 1.2 m and lands', {'rise m': round(rise, 3), 'landed y': landed and landed['player']['position'][1]})

        # ---- mouse look (relative motion; see the module note)
        teleport(X0, 0, Z0, -90); time.sleep(.5)
        c0 = snap()['camera']; rel_move(6, 0, steps=30); time.sleep(.3); c1 = snap()['camera']
        turned = dyaw(c0['yaw'], c1['yaw'])
        ok(snap()['cursor']['lockState'] == 'Locked' and turned > 5, 'mouse motion to the right turns the camera right (yaw increases)', {'yaw before': c0['yaw'], 'after': c1['yaw']})
        time.sleep(1.0); c2 = snap()['camera']
        ok(abs(dyaw(c1['yaw'], c2['yaw'])) < .3, 'the camera stops when the mouse stops', {'drift': dyaw(c1['yaw'], c2['yaw'])})
        rel_move(0, 5, steps=20); time.sleep(.3); c3 = snap()['camera']
        ok(c3['pitch'] > c2['pitch'] + 2, 'mouse motion down pitches the camera down (Unity pitch increases)', {'before': c2['pitch'], 'after': c3['pitch']})
        report['measure']['lookDegreesPerCount'] = round(turned / 180.0, 4)

        # ---- wheel zoom
        cmd('cameraYaw', yaw=-90); cmd('cameraPitch', pitch=17); time.sleep(.3)
        wheel(True, 7); s = snap()['camera']
        ok(s['firstPerson'] and s['playerHidden'], 'wheel up zooms into first person and hides the body', s)
        report['captures'].append(capture('04-first-person'))
        wheel(False, 6); time.sleep(1.2); s = snap()['camera']
        ok(not s['firstPerson'] and abs(s['boom'] - 4.2) < .05 and not s['playerHidden'], 'wheel down zooms back out to 4.2 m', s)

        # ---- walls
        teleport(44.2, 0, 6.0, 90); a = pos(); hold_sample('w', 2.5); b = pos()
        ok(b[0] < 46.3 and b[0] - a[0] < 2.2, 'W into the gatehouse wall (box x 46.5-49.5) stops at the wall', {'from': a, 'to': b})
        teleport(42.0, 0, 0.0, 90); a = pos(); hold_sample('w', 3.0); b = pos()
        report['measure']['eastGateA'] = {'from': a, 'to': b}
        print('   note: walking +X through East Gate arch A (open in Unity R17) went from x %.2f to %.2f' % (a[0], b[0]), flush=True)

        # ---- hill stairs
        teleport(13.0, 0, 0.0, -90); a = pos(); smp = hold_sample('w', 4.5); b = pos()
        top = max(s['player']['position'][1] for t, s in smp) if smp else 0
        ok(top > 1.2 and b[0] < 8, 'W up the hill stairs from the avenue climbs onto the hill (y > 1.2 m)', {'from': a, 'to': b, 'max y': top})
        report['captures'].append(capture('05-hill-top'))

        # ---- Mira
        teleport(8.0, .5, 19.5, 180); time.sleep(.5)
        p0 = snap()['interaction']
        far_prompt = p0.get('prompt')
        smp = hold_sample('w', 1.0)
        got = wait(lambda: (lambda s: s if s['interaction'].get('target') and 'mira' in s['interaction']['target'].lower() else None)(snap()), 3)
        if not got:  # step closer
            hold_sample('w', .5); got = wait(lambda: (lambda s: s if 'mira' in (s['interaction'].get('target') or '').lower() else None)(snap()), 2)
        lay = ui(); hp = el(lay, 'hud-prompt')
        ok(got is not None and 'Mira' in (got['interaction'].get('prompt') or '') and hp and hp['visible'] and 'Mira' in hp.get('text', ''),
           'walking up to Mira shows the "Talk to Mira" prompt on the HUD', {'far prompt': far_prompt, 'prompt': got and got['interaction'].get('prompt'), 'hud': hp, 'at': pos()})
        report['captures'].append(capture('06-mira-prompt'))
        ok(horiz(pos(), [8, .5, 15.8]) > .55, 'the player stops at Mira instead of walking into her', {'player': pos(), 'distance m': round(horiz(pos(), [8, .5, 15.8]), 2)})
        tap('e', settle=.6)
        s = wait(lambda: (lambda s: s if s['session']['state'] == 'Dialogue' else None)(snap()), 3)
        ok(s is not None and s['interaction'].get('node') == 'greeting' and len(s['interaction'].get('choices') or []) >= 2,
           'E opens the dialogue at the greeting node with choices', s and {k: s['interaction'].get(k) for k in ('npc', 'node', 'choices')})
        spk = wait(lambda: snap()['interaction'].get('speaking'), 2, step=.05)
        ok(bool(spk), 'Mira\'s voiced greeting line plays', {'speaking': spk})
        s = snap()
        ok(s['cursor']['modal'] and s['player']['blocked'] and s['cursor']['lockState'] == 'None' and s['cursor']['visible'],
           'dialogue is modal: cursor free and visible, gameplay input blocked', s['cursor'])
        lay = ui()
        line, ch1 = el(lay, 'dialogue-line'), el(lay, 'dialogue-choice-1')
        ok(line and line['visible'] and 'Basic General' in line.get('text', '') and ch1 and ch1['visible'], 'dialogue panel shows the line and the numbered choices', {'line': line and line.get('text', '')[:80], 'choice1': ch1 and ch1['bounds']})
        report['captures'].append(capture('07-mira-dialogue'))
        for cam in ('cam_lb_mira', 'cam_audit_basic_general_front'):  # Mira herself, from the slice's review cameras
            try:
                cmd('view', camera=cam); time.sleep(1.0); report['captures'].append(capture('07-' + cam))
            except Exception as e:  # noqa: BLE001
                print('   note: view %s: %s' % (cam, e), flush=True)
        cmd('view', camera='follow'); time.sleep(.3)
        a = pos(); hold_sample('w', .8); b = pos()
        ok(horiz(a, b) < .05, 'W does nothing while the dialogue is open', {'moved m': round(horiz(a, b), 3)})
        tap('1', settle=.8)
        s = wait(lambda: (lambda s: s if s['session']['state'] == 'Shop' else None)(snap()), 3)
        ok(s is not None and s['interaction'].get('shop') == 'Basic General', 'key 1 ("Show me your stock.") opens the Basic General counter', s and s['session']['state'])
        time.sleep(.5); report['captures'].append(capture('08-trade'))

        # The counter follows Unity (stations owner, 2 Dec): a click on a row selects it, the trade is the action button
        # (merchant-action), Enter or a double click; selling needs the SELL tab first.
        sess = snap()['session']; cr0, fl0 = sess['credits'], sess['quantities'].get('water_flask', 0)
        e = click_element('merchant-item-water_flask'); time.sleep(.5); sess = snap()['session']; lay = ui()
        ok(e is not None and sess['credits'] == cr0 and lay.get('focused') == 'merchant-item-water_flask',
           'a click on Water Flask selects it (nothing bought yet)', {'credits': (cr0, sess['credits']), 'focused': lay.get('focused')})
        e = click_element('merchant-action'); time.sleep(.5); sess = snap()['session']
        ok(e is not None and sess['credits'] == cr0 - 4 and sess['quantities'].get('water_flask') == fl0 + 1 and sess['boughtFlask'],
           'the action button buys one Water Flask: credits -4, flasks +1', {'credits': (cr0, sess['credits']), 'flasks': (fl0, sess['quantities'].get('water_flask'))})
        cr1, sc1 = sess['credits'], sess['quantities'].get('scrap_coil', 0)
        click_element('merchant-tab-sell'); time.sleep(.4)
        e = click_element('merchant-item-scrap_coil'); time.sleep(.3); tap('Return', settle=.6); sess = snap()['session']
        ok(e is not None and sc1 >= 1 and sess['credits'] > cr1 and sess['quantities'].get('scrap_coil') == sc1 - 1 and sess['soldScrap'],
           'SELL tab, select Scrap Coil, Enter sells it: credits up, coil -1', {'credits': (cr1, sess['credits']), 'coil': (sc1, sess['quantities'].get('scrap_coil'))})
        report['captures'].append(capture('09-trade-after'))
        click_element('merchant-tab-buy'); time.sleep(.3)
        cmd('dev.credits.set', amount=3); time.sleep(.6)
        sess = snap()['session']; cr2, mk2 = sess['credits'], sess['quantities'].get('medkit', 0)
        click_element('merchant-item-medkit'); time.sleep(.4); lay = ui(); act = el(lay, 'merchant-action')
        e = click_element('merchant-action'); tap('Return', settle=.5); sess = snap()['session']
        ok(act is not None and not act['enabled'] and sess['credits'] == cr2 and sess['quantities'].get('medkit', 0) == mk2,
           'an unaffordable buy (Medkit 9 cr with 3 cr): the action is disabled and changes nothing', {'enabled': act and act['enabled'], 'credits': (cr2, sess['credits'])})
        tap('Escape', settle=.8); s = snap()
        ok(s['session']['state'] == 'Play' and not s['cursor']['modal'] and not s['player']['blocked'] and s['cursor']['lockState'] == 'Locked',
           'Escape closes the counter; cursor locked and movement restored', {'state': s['session']['state'], 'cursor': s['cursor']})
        a = pos(); cmd('cameraYaw', yaw=0); hold_sample('w', .8); b = pos()
        ok(horiz(a, b) > 1.5, 'W walks again after the counter closes', {'moved m': round(horiz(a, b), 2)})

        # ---- pause
        tap('Escape', settle=.8); s = snap(); lay = ui(); res = el(lay, 'pause-resume')
        ok(s['session']['state'] == 'Paused' and res and res['visible'] and s['cursor']['visible'], 'Escape in play opens the pause screen', {'state': s['session']['state'], 'resume': res})
        report['captures'].append(capture('10-pause'))
        tap('Escape', settle=.8); s = snap()
        ok(s['session']['state'] == 'Play' and s['cursor']['lockState'] == 'Locked', 'Escape again resumes', {'state': s['session']['state']})
        tap('Escape', settle=.8); click_element('pause-resume'); time.sleep(.5)
        ok(snap()['session']['state'] == 'Play', 'the Resume button resumes too')

        # ---- profile over a 20 s walk
        cmd('timeSet', hour=13); teleport(40.0, 0, 0.0, -90)
        cmd('profileStart'); t0 = time.monotonic()
        hold_sample('w', 6); hold_sample(['Shift_L', 'w'], 4); cmd('cameraYaw', yaw=90); hold_sample('w', 6); hold_sample(['Shift_L', 'w'], 4)
        cmd('profileStop'); time.sleep(.5)
        prof = read('profile.json') if (OUT / 'profile.json').exists() else []
        summ = read('profile-summary.json') if (OUT / 'profile-summary.json').exists() else {}
        report['profile'] = summ
        ok(len(prof) > 200 and summ.get('frames', 0) > 200 and summ.get('seconds', 0) > 18, 'profileStart/profileStop over a 20 s walk writes profile.json and profile-summary.json',
           {k: summ.get(k) for k in ('frames', 'seconds', 'fps', 'p50', 'p95', 'p99', 'max', 'over50', 'over100', 'gpuMs')})

        # ---- memory and logs
        cmd('memorySnapshot'); report['memory'] = read('memory.json')
        log = (OUT / 'game.log').read_text(errors='replace') if (OUT / 'game.log').exists() else ''
        bad = [l for l in log.splitlines() if ('Error:' in l or 'Fatal' in l or 'Ensure condition failed' in l) and 'LogEditorDataStorage' not in l]
        report['logErrors'] = bad[:40]
        ok(not bad, 'no Error/Fatal/ensure lines in the game log', bad[:5])
        tick = sum(1 for l in log.splitlines() if 'LogTick: Warning' in l)
        ok(tick == 0, 'no tick-prerequisite cycle warnings', tick)
    finally:
        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base > 0 else None}
        try:
            release_all()
        except Exception:  # noqa: BLE001
            pass
        try:
            if PROC.poll() is None:
                cmd('quit', timeout=5)
                PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if PROC.poll() is None:
            os.killpg(PROC.pid, signal.SIGTERM); time.sleep(5)
            if PROC.poll() is None:
                os.killpg(PROC.pid, signal.SIGKILL)
        report['passed'] = bool(checks) and all(c['passed'] for c in checks)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
        print('VRAM: baseline %s MiB, peak %s MiB, game ~%s MiB' % (vram.base, vram.peak, report['vram']['gameDeltaMiB']))
        print('%s %d / %d' % ('PASSED' if report['passed'] else 'FAILED', sum(c['passed'] for c in checks), len(checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
        print('FAILED', sum(c['passed'] for c in checks), '/', len(checks))
    sys.exit(0 if checks and all(c['passed'] for c in checks) else 1)
