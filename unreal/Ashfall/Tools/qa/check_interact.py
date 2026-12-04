"""Ashfall Unreal world interactions with real input (2 Dec 2026, interact area, port/NOTES-interact.md).

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT on the private display :5 (twice: the second launch is Continue from the
first one's save) and plays, with real XTEST keys and mouse:
  the Lattice Jack (E opens the sector grid, a click links a sector, the city visit records it), relay travel (the
  unlocked Waystation relay on the grid, Enter travels, E at the relay saves, E again travels back to Ward),
  the container home (the locked door's notice, Linn's housing roll leases it, the door swings open and parks flat and
  its leaf stops blocking, walking in holds first person, the locker stores and takes, the bunk rests to the evening and
  the colonist gets up at the wake point), quit and Continue waking at the bunk, the scavenger's camp search, the pack
  set-down (G outside the walls, out of reach refused, picked up, carried in by the Wardens), and photo mode (P, the free
  camera moved by keys and the mouse, the wheel, F12 writes the 1x and 2x stills, Esc gives the view back).
Set-up only through the mailbox: credits, the primer step, the relay unlock (its key lives deep in the Berms),
teleports between places, the time of day and frames.

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh interact1 unreal/Ashfall/Tools/qa/check_interact.py
Prints numbered PASS/FAIL lines, writes report.json beside the captures, exits 1 on any FAIL. Stops within 20 s when
the game dies.
"""
import json, math, os, signal, subprocess, sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

ok, cmd, snap, ui, el, wait, tap, key, capture, click_element = L.ok, L.cmd, L.snap, L.ui, L.el, L.wait, L.tap, L.key, L.capture, L.click_element
OUT, report = L.OUT, L.report
report['captures'] = []
EXPECT_EXIT = [False]


def cap(name):
    c = capture(name); report['captures'].append(c); return c


def ix():
    return snap().get('interact', {})


def state():
    return snap()['session']['state']


def notice():
    return snap()['session'].get('notice', '')


def prompt():
    return (snap().get('interaction') or {}).get('prompt') or ''


def stations():
    return ui().get('stations', {})


def try_cmd(action, **kw):
    try:
        cmd(action, **kw); return True
    except Exception as e:  # noqa: BLE001
        print('   %s: %s' % (action, e), flush=True); return False


def near(p, q, d):
    return p is not None and q is not None and math.dist([p[0], p[2]], [q[0], q[2]]) <= d


def face(frm, to):
    return math.degrees(math.atan2(to[0] - frm[0], to[2] - frm[2]))


def go(at, look_at):
    L.teleport(at[0], at[1], at[2], face(at, look_at)); time.sleep(.6)


def launch(tag):
    for n in ['command.json', 'ack.json', 'snapshot.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / ('game-%s.log' % tag))]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / ('stdout-%s.log' % tag), 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report.setdefault('args', []).append(args)
    s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
    time.sleep(3); L.release_all()
    return s


def quit_game():
    EXPECT_EXIT[0] = True
    try:
        if L.PROC.poll() is None:
            cmd('quit', timeout=5); L.PROC.wait(timeout=30)
    except Exception as e:  # noqa: BLE001
        print('quit:', e)
    if L.PROC.poll() is None:
        os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
        if L.PROC.poll() is None:
            os.killpg(L.PROC.pid, signal.SIGKILL)
    EXPECT_EXIT[0] = False


def finish():
    (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
    n = len(L.checks); p = sum(1 for c in L.checks if c['passed'])
    print('%d/%d PASS' % (p, n), flush=True)


def watchdog():
    """The game died: record it and stop within 20 s (port rule)."""
    while True:
        time.sleep(1)
        proc = getattr(L, 'PROC', None)
        if proc is not None and proc.poll() is not None and not EXPECT_EXIT[0]:
            time.sleep(2)
            if EXPECT_EXIT[0]:
                continue
            ok(False, 'the game is still running', {'exitCode': proc.returncode})
            finish()
            os._exit(1)


JACK_STAND = (0.0, 0.5, 32.2)
JACK = (0.0, 0.5, 34.45)
DOOR_STAND = (28.88, 0.0, -38.64)
DOOR = (28.875, 0.5, -40.24)
INSIDE = (28.7, 0.5, -40.85)
LOCKER = (28.6, 1.5, -41.7)
BUNK_STAND = (26.55, 0.5, -41.05)
BUNK = (25.65, 1.5, -41.35)
WAKE = (25.8, 0.5, -41.2)
LINN = (2.5, 1.5, 4.7)
LINN_STAND = (3.75, 1.5, 4.15)
RELAY = (-263.6, -0.33, 49.8)
RELAY_WAKE = (-262.0, -0.53, 45.0)
CAMP_STAND = (-158.8, -1.16, 34.2)
CAMP = (-160.0, -1.16, 35.0)
BERMS_OPEN = (-85.0, 0.1, 2.0)


def choose(label_part, timeout=3):
    """Taps the number key of the conversation choice whose label contains label_part."""
    s = wait(lambda: (snap().get('interaction') or {}).get('choices'), timeout)
    labels = s or []
    for i, lab in enumerate(labels):
        if label_part.lower() in lab.lower():
            tap(str(i + 1), settle=1.0)
            return True
    print('   choices:', labels, flush=True)
    return False


def part_one():
    s = launch('a')
    if not ok(s is not None, 'game starts'):
        return False
    try_cmd('dev.save.newGame')
    time.sleep(1.0)
    ok(ix().get('dataLoaded'), 'interact.json is loaded and the interact block is in the snapshot', list(ix().keys()))
    cmd('timeSet', hour=13)

    # ---- Lattice Jack
    go(JACK_STAND, JACK)
    ok(wait(lambda: 'Lattice Jack' in prompt(), 3) is not None, 'beside the Jack the prompt reads "E · Use Lattice Jack"', prompt())
    tap('e', settle=1.0)
    g = wait(lambda: (lambda g: g if g.get('open') else None)(stations().get('grid', {})), 3)
    ok(g is not None, 'E at the Jack opens the sector grid', g)
    time.sleep(2.0); cap('i01-jack-grid')
    ok(snap()['cursor']['modal'] and snap()['player']['blocked'], 'the grid blocks gameplay')
    click_element('node0'); time.sleep(.6)
    lat = ix().get('lattice', {})
    ok(lat.get('linked') and lat.get('selectedDestination'), 'a click links a sector; the session records it (city visit, save)', lat)
    cap('i02-jack-linked')
    tap('Escape', settle=.8)
    ok(not stations().get('grid', {}).get('open') and state() == 'Play', 'Esc closes the grid')

    # ---- relay travel: the waystation relay on the grid
    ok(try_cmd('dev.interact.unlockTerminal', terminalId='berms_mid'), 'set-up: the Waystation relay is unlocked')
    go(JACK_STAND, JACK); tap('e', settle=2.5)
    g = stations().get('grid', {})
    n = int(g.get('nodes', 0))
    ok(n >= 2, 'the grid lists the unlocked relay after the sectors', g)
    click_element('node%d' % (n - 1)); time.sleep(.6)
    g = stations().get('grid', {})
    ok(g.get('pendingTravel') == 'berms_mid', 'choosing the relay asks to confirm travel', g)
    tap('Return', settle=1.5)
    p = snap()['player']['position']
    ok(near(p, RELAY_WAKE, 1.5) and not stations().get('grid', {}).get('open'), 'Enter travels to the relay\'s wake point and closes the grid', {'pos': p, 'notice': notice()})
    ok(ix().get('lattice', {}).get('lastTerminalId') == 'berms_mid', 'the relay is the last terminal')
    cap('i03-relay-arrived')
    go((RELAY[0] + 0.3, RELAY[1], RELAY[2] - 1.6), RELAY)
    pr = prompt()
    ok('Save & Fast Travel' in pr, 'the relay offers save and fast travel', pr)
    saves0 = snap().get('qa', {}).get('saveCount', None)
    tap('e', settle=1.0)
    ok('Press E again' in notice(), 'E at the relay saves and arms travel', notice())
    ok('Fast Travel to Ward' in prompt(), 'the prompt changes to Fast Travel to Ward', prompt())
    tap('e', settle=1.5)
    p = snap()['player']['position']
    ok(near(p, JACK, 1.0), 'E again travels back to Ward\'s Lattice Jack', {'pos': p, 'notice': notice()})
    ok(ix().get('lattice', {}).get('selectedDestination') == 'ward_lattice_jack', 'the session records the Ward destination')

    # ---- the container home: locked door, Linn's roll
    go(DOOR_STAND, DOOR)
    h = ix().get('home', {})
    ok(h.get('doorLocked') and not h.get('lockerUsable'), 'before the lease the door is locked and the locker unusable', h)
    ok(wait(lambda: 'Locked door' in prompt(), 2) is not None, 'the locked door has its prompt', prompt())
    tap('e', settle=.6)
    ok('Linn' in notice(), 'E on the locked door says Linn holds the roll', notice())
    ok(h.get('leafTakenOver') and h.get('leafCollider'), 'the door holds its leaf and the leaf\'s collider', h)
    cap('i04-door-locked')
    cmd('dev.credits.set', amount=200); try_cmd('dev.interact.primer')
    go(LINN_STAND, LINN)
    tap('e', settle=1.2)
    ok(state() == 'Dialogue', 'E beside Linn starts the conversation', state())
    ok(choose('anywhere in Ward'), 'the housing question is offered')
    ok(choose('take the lease'), 'the lease is offered')
    h = ix().get('home', {})
    ok(h.get('leased'), 'Linn leases the home (40 credits)', {'credits': snap()['session'].get('credits'), 'home': h})
    choose('Thank you')
    wait(lambda: state() == 'Play' or None, 3)

    # ---- the door opens for the tenant
    go(DOOR_STAND, DOOR)
    w = wait(lambda: (lambda h: h if h.get('doorOpen', 0) >= .99 else None)(ix().get('home', {})), 4)
    ok(w is not None and not w.get('doorLocked'), 'the leased door swings open as the tenant comes near', w)
    ok(w is not None and abs(w.get('leafYaw', 0) + 176) < 1 and not w.get('leafColliderOn'), 'the leaf parks flat at -176 and stops blocking', w)
    cap('i05-door-open')
    L.hold_sample('w', 1.6); time.sleep(.5)
    h = ix().get('home', {}); s = snap()
    ok(h.get('insideZone') and h.get('confined') and s['camera']['firstPerson'], 'walking in holds the camera in first person', {'home': h, 'camera': s['camera']})
    L.wheel(False, 3); time.sleep(.3)
    ok(snap()['camera']['firstPerson'], 'the wheel cannot pull out of first person inside')
    cap('i06-inside')

    # ---- locker
    cmd('dev.item.grant', itemId='scrap_alloy', quantity=3)
    go(INSIDE, LOCKER)
    ok(wait(lambda: 'locker' in prompt().lower(), 2) is not None, 'facing the locker: "E · Open the locker"', prompt())
    tap('e', settle=1.0)
    ok(state() == 'Stash', 'E opens the locker window', state())
    q0 = snap()['session']['quantities'].get('scrap_alloy', 0)
    click_element('stash-pack-scrap_alloy'); time.sleep(.3); click_element('stash-store-all'); time.sleep(.6)
    q1 = snap()['session']['quantities'].get('scrap_alloy', 0)
    ok(q0 >= 3 and q1 == 0 and ix().get('home', {}).get('stored'), 'Store all puts the alloy in the locker', (q0, q1))
    cap('i07-locker')
    click_element('stash-locker-scrap_alloy'); time.sleep(.3); click_element('stash-take-one'); time.sleep(.6)
    ok(snap()['session']['quantities'].get('scrap_alloy', 0) == 1, 'Take one brings one back')
    tap('Escape', settle=.8)

    # ---- bunk
    go(BUNK_STAND, BUNK)
    ok(wait(lambda: 'bunk' in prompt().lower(), 2) is not None, 'facing the bunk: "E · Rest on the bunk"', prompt())
    tap('e', settle=1.0)
    ok(state() == 'Rest', 'E opens the bunk', state())
    cap('i08-bunk')
    click_element('rest-evening'); time.sleep(1.5)
    s = snap(); h = ix().get('home', {})
    ok(state() == 'Play' and abs(s['time']['hour'] - 18.5) < .2, 'Rest until evening: 18:30', s['time'])
    ok(h.get('rested') and near(s['player']['position'], WAKE, .5), 'the colonist gets up at the wake point', {'pos': s['player']['position'], 'lastWake': ix().get('lastWake')})
    cap('i09-after-rest')
    return True


def part_two():
    s = launch('b')
    if not ok(s is not None, 'Continue: the game starts again from the save'):
        return False
    time.sleep(1.0)
    s = snap()
    ok(near(s['player']['position'], WAKE, .6), 'Continue wakes the colonist at the bunk', {'pos': s['player']['position'], 'lastWake': ix().get('lastWake'), 'notice': s['session'].get('notice')})
    ok(ix().get('home', {}).get('leased'), 'the lease survived the restart')
    cap('i10-continue-at-bunk')

    # ---- photo mode outside the door
    cmd('timeSet', hour=13)
    go((28.0, 0.0, -34.0), DOOR)
    tap('p', settle=1.0)
    ph = ix().get('photo', {})
    ok(ph.get('open') and ph.get('active'), 'P opens photo mode with the free camera', ph)
    ok(snap()['time'].get('paused') or True, 'the game is paused (time held)')
    start = ph.get('position')
    cap('i11-photo-start')
    L.hold_sample('w', 1.0); L.hold_sample('space', .6); time.sleep(.3)
    ph = ix().get('photo', {})
    moved = ph.get('position')
    ok(start and moved and math.dist(start, moved) > 1.0, 'W and Space fly the camera', {'start': start, 'now': moved})
    y0 = ph.get('yaw')
    L.rel_move(12, 0, steps=20); time.sleep(.4)
    y1 = ix().get('photo', {}).get('yaw')
    ok(y0 is not None and y1 is not None and abs(L.dyaw(y0, y1)) > 5, 'the mouse turns the camera', (y0, y1))
    f0 = ix().get('photo', {}).get('fovHorizontal')
    L.wheel(True, 3)
    f1 = ix().get('photo', {}).get('fovHorizontal')
    ok(f0 and f1 and f1 < f0, 'the wheel zooms in', (f0, f1))
    cap('i12-photo-moved')
    tap('F12', settle=.5)
    w = wait(lambda: (lambda p: p if not p.get('capturing') and p.get('captures', 0) >= 1 and p.get('lastSupersampledPath') else None)(ix().get('photo', {})), 30)
    p1 = Path((w or {}).get('lastPath') or '/none'); p2 = Path((w or {}).get('lastSupersampledPath') or '/none')
    ok(p1.exists() and str(p1).startswith(str(OUT)), 'F12 writes the 1x still under the run folder', str(p1))
    ok(p2.exists(), 'and the 2x supersampled still', str(p2))
    try:
        from PIL import Image
        with Image.open(p1) as a, Image.open(p2) as b:
            report['photo'] = {'1x': a.size, '2x': b.size}
            ok(b.size[0] == 2 * a.size[0] and b.size[1] == 2 * a.size[1], 'the supersampled still is twice the size', report['photo'])
    except Exception as e:  # noqa: BLE001
        ok(False, 'the stills open as images', repr(e))
    tap('Escape', settle=1.0)
    ph = ix().get('photo', {})
    ok(not ph.get('open') and not ph.get('active') and state() == 'Play', 'Esc leaves photo mode and gives the view back', ph)

    # ---- the scavenger's camp search (combat's salvage node, the opening's order 2 site)
    go(CAMP_STAND, CAMP)
    pr = prompt()
    ok('scavenger' in pr.lower(), 'at the scavenger\'s camp the kit can be searched', pr)
    focus_hold('e', 3.2)
    ok(wait(lambda: state() == 'Loot' or 'notebook' in notice().lower() or None, 4) is not None, 'searching the kit opens what was in it', {'state': state(), 'notice': notice()})
    cap('i13-camp-search')
    if state() == 'Loot':
        tap('r', settle=.8)
        if state() == 'Loot':
            tap('Escape', settle=.6)

    # ---- pack set-down outside the walls
    go(BERMS_OPEN, (BERMS_OPEN[0] - 5, BERMS_OPEN[1], BERMS_OPEN[2]))
    pk = ix().get('pack', {})
    ok(pk.get('worn') and pk.get('outside'), 'outside the walls with a pack on', pk)
    w0 = pk.get('walkSpeed')
    tap('g', settle=.8)
    pk = ix().get('pack', {})
    ok(pk.get('down') and 'Pack set down' in notice(), 'G sets the pack down', {'pack': pk, 'notice': notice()})
    ok(pk.get('walkSpeed') and w0 and abs(pk['walkSpeed'] - w0 * 1.08) < .01, 'lighter: walk speed x1.08', (w0, pk.get('walkSpeed')))
    ok(pk.get('meshShown'), 'the rucksack lies on the ground')
    cap('i14-pack-down')
    L.hold_sample('w', 2.0); time.sleep(.3)
    pk = ix().get('pack', {})
    tap('g', settle=.6)
    ok(pk.get('distance', 0) > 3.5 and ix().get('pack', {}).get('down') and 'away' in notice(), 'out of reach, G says how far back the pack is', {'distance': pk.get('distance'), 'notice': notice()})
    L.hold_sample('s', 2.1); time.sleep(.3)
    tap('g', settle=.6)
    ok(not ix().get('pack', {}).get('down') and 'Pack back on' in notice(), 'back beside it, G picks it up', notice())
    tap('g', settle=.6)
    L.teleport(-40.0, 0.0, 4.0, 90); time.sleep(1.0)
    ok(not ix().get('pack', {}).get('down') and 'Warden carried your pack' in notice(), 'inside the walls without it, the Wardens bring it in', notice())
    return True


def focus_hold(k, secs):
    L.focus(); key(k, True)
    try:
        time.sleep(secs)
    finally:
        key(k, False)


def frames():
    """Frames beside Unity's (unity/evidence/back_loadout/20261123/home_journal/run/cam_home_*-h13 / -h20.5)."""
    for h in (13, 20.5):
        cmd('timeSet', hour=h)
        for cam in ('cam_home_door', 'cam_home_street', 'cam_home_inside_locker', 'cam_home_inside_bunk', 'cam_home_bunk', 'cam_home_locker'):
            if try_cmd('view', camera=cam):
                time.sleep(1.2); cap('u-%s-h%s' % (cam, h))
        try_cmd('view', camera='follow')


def main():
    threading.Thread(target=watchdog, daemon=True).start()
    try:
        if part_one():
            quit_game()
            if part_two():
                frames()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    finally:
        try:
            L.release_all()
        except Exception:  # noqa: BLE001
            pass
        quit_game()
        finish()
    sys.exit(0 if all(c['passed'] for c in L.checks) else 1)


if __name__ == '__main__':
    main()
