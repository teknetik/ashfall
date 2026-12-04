"""Ashfall Unreal port: the Outer Berms combat loop with real input (combat runtime, 2 Dec 2026).

Reuses the harness of check_slice_loop.py (launch, mailbox, XTEST keys and buttons on :5). Real input: E (locker,
salvage, cache), 2 (draw), left mouse (fire), Escape (pause), W (movement leak test). The mailbox only positions
(teleport, goto, cameraYaw/Pitch/Boom to aim from the camera at a Unity point), observes (snapshot "combat"),
and sets up the knock-down (dev.combat.damage/health, which go through the same Health.Damage as a droid's blow).

Run: ~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_combat.py
Prints numbered PASS/FAIL lines, writes report.json and captures beside them, exits 1 on any FAIL.
"""
import json, math, os, signal, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as h  # noqa: E402

ok, cmd, snap, wait, capture, tap, key, button, report = h.ok, h.cmd, h.snap, h.wait, h.capture, h.tap, h.key, h.button, h.report
OUT = h.OUT
WORLD = json.loads((Path(__file__).resolve().parents[2] / 'Content/Ashfall/Data/Json/Combat/world.json').read_text())


def combat():
    return snap().get('combat') or {}


def aim_at(p):
    """Turn the camera to look at a Unity point (yaw 0 = +Z, positive pitch looks down), until the view has settled."""
    for _ in range(6):
        c = snap()['camera']['position']
        dx, dy, dz = p[0] - c[0], p[1] - c[1], p[2] - c[2]
        yaw = math.degrees(math.atan2(dx, dz)); pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
        cmd('cameraYaw', yaw=yaw); cmd('cameraPitch', pitch=pitch); time.sleep(.15)
        s2 = snap()['camera']
        if abs(h.dyaw(s2['yaw'], yaw)) < .25 and abs(s2['pitch'] - pitch) < .25 and math.dist(s2['position'], c) < .03:
            return True
    return False


def click(hold=.06, aim=True):
    """Left mouse, with right mouse held to aim (halves the cone) when aim is set."""
    h.focus()
    if aim:
        button(3, True); time.sleep(.12)
    button(1, True); time.sleep(hold); button(1, False); time.sleep(.05)
    if aim:
        button(3, False)


def stand(x, y, z, yaw=-90):
    cmd('teleport', position=[x, y, z], yaw=yaw); time.sleep(.4); h.settle_ground(4)


def to_state(want, tries=3):
    for _ in range(tries):
        if snap()['session'].get('state') == want:
            return True
        tap('Escape', settle=.4)
        if wait(lambda: snap()['session'].get('state') == want, 2) is not None:
            return True
    return snap()['session'].get('state') == want


def take_loot():
    """The interface's loot window opens on a cache (modal Loot): R takes everything, Escape closes it."""
    w = wait(lambda: snap()['session'].get('modal') not in (None, 'None'), 3)
    report.setdefault('lootModal', []).append(snap()['session'].get('modal'))
    if w is None:
        return False
    tap('r', settle=.5)
    for _ in range(3):
        if snap()['session'].get('modal') in (None, 'None'):
            break
        tap('Escape', settle=.6)
    return True


def frames():
    """Frames for the Unity comparison: pistol in hand, droids idle and aiming (laser), a bolt in flight; 13:00 and 20:30."""
    cmd('dev.combat.activate', path='Gunner nest')
    enc = next((e for e in WORLD['encounters'] if 'Gunner nest' in e['path']), None)
    if not enc:
        return
    gunner = next(s for s in enc['spawns'] if s['droid'] == 'FeralGunnerDroid')['point']['position']
    to_state('Play')
    for hour, tag in ((13, '13'), (20.5, '2030')):
        cmd('timeSet', hour=hour); cmd('timePause', paused=True)
        cmd('dev.combat.health', value=100)
        stand(gunner[0] + 40, gunner[1] + .5, gunner[2], -90)
        if not combat()['armed']:
            tap('2'); time.sleep(.4)
        cmd('cameraBoom', boom=2.2); cmd('cameraYaw', yaw=90); cmd('cameraPitch', pitch=8); time.sleep(.8)
        report['captures'].append(capture('f%s-pistol-in-hand' % tag))
        near = lambda: sorted([d for d in combat()['droids'] if d['id'] == 'FeralGunnerDroid' and h.horiz(d['position'], gunner) < 15], key=lambda d: h.horiz(d['position'], snap()['player']['position']))
        g = wait(near, 30)
        if g:
            cmd('cameraBoom', boom=0); aim_at(g[0]['aim']); time.sleep(.3)
            report['captures'].append(capture('f%s-gunner-idle' % tag))
            cmd('dev.combat.health', value=100)
            launched0 = combat()['bolts']['launched']
            stand(gunner[0] + 20, gunner[1] + .5, gunner[2], -90); aim_at((near() or g)[0]['aim'])
            w = wait(lambda: any(d['state'] in ('Windup', 'Firing') for d in combat()['droids']) or combat()['bolts']['launched'] > launched0, 20, step=.05)
            report['captures'].append(capture('f%s-gunner-laser' % tag))
            wait(lambda: combat()['bolts']['inFlight'] > 0 or combat()['bolts']['launched'] > launched0, 6, step=.03)
            report['captures'].append(capture('f%s-bolt-in-flight' % tag))
            ok(w is not None and combat()['bolts']['launched'] > launched0, 'gunner aims (laser tell) and fires bolts at %s' % hour, combat()['bolts'])
            cmd('dev.combat.health', value=100)
    cmd('timePause', paused=False)


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = h.VramSampler(); vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [h.EXE, '-athen-qa=%s' % OUT, '-athen-new-game', '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    h.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args; report['captures'] = []
    try:
        def started():
            if h.PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % h.PROC.returncode)
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 and s.get('combat', {}).get('bound') else None
        s = wait(started, h.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts and the combat runtime binds to the player', s and s.get('combat', {}).get('dataError'))
        if s is None:
            return
        time.sleep(2); h.release_all(); cmd('timeSet', hour=13); cmd('timePause', paused=True)
        c = combat()
        exp = {'encounters': len(WORLD['encounters']), 'salvageNodes': len(WORLD['salvageNodes']), 'plates': len(WORLD['rangeTargets'])}
        ok(c['encounterActors'] == exp['encounters'] and c['salvageNodes'] == exp['salvageNodes'] and len(c['plates']) == exp['plates']
           and len(c['waystations']) == 1 and not c['dataError'],
           'combat places exist: 26 encounters, 42 salvage nodes, 3 plates, 1 waystation', {'got': {k: c.get(k) for k in ('encounterActors', 'salvageNodes', 'runtimeSpawned')}, 'expected': exp})
        ok(not c['hasPistol'] and c['primer']['step'] == 'Approach', 'new game: no pistol, primer at Approach', c['primer'])

        # ---- inside the walls the weapon stays holstered
        tap('2'); time.sleep(.3)
        ok(not combat()['armed'], 'hotbar 2 in the city does not draw (no pistol yet)', snap()['session'].get('notice'))

        # ---- primer: gate marker, ARMS LOCKER, draw
        stand(-61, 0, 1)
        ok(wait(lambda: combat()['primer']['step'] == 'TakePistol', 5) is not None, 'reaching the gate marker starts the primer (TakePistol)', combat()['primer'])
        warm = wait(lambda: combat().get('assetsWarm') and combat().get('assetsPending') == 0, 180, step=1)
        ok(warm is not None, 'combat meshes and materials load once past the gate and finish compiling', {k: combat().get(k) for k in ('assetsWarm', 'assetsPending', 'assetsPendingNames')})
        lk = combat()['primer'].get('locker') or [-72.3, -1.54, -4.36]
        stand(lk[0], lk[1] + .1, lk[2] + 1.0, 180)
        pr = wait(lambda: 'ARMS LOCKER' in (snap()['interaction'].get('prompt') or ''), 4)
        ok(pr is not None, 'the ARMS LOCKER prompt shows at the locker', snap()['interaction'])
        tap('e'); time.sleep(.5)
        c = combat()
        ok(c['hasPistol'] and c['primer']['step'] == 'Draw', 'E takes the scrap pistol (step Draw)', c['primer'])
        tap('2'); time.sleep(.5)
        c = combat()
        report['notices'] = [snap()['session'].get('notice')]
        ok(c['armed'] and c['activeSlot'] == 'secondary' and c['primer']['step'] == 'Targets', 'hotbar 2 draws the pistol outside the walls (step Targets)', {k: c[k] for k in ('armed', 'activeSlot', 'nano')})
        report['captures'].append(capture('c01-drawn'))

        # ---- range plates (real left mouse)
        cmd('cameraBoom', boom=0); time.sleep(.3)
        fp_ok = wait(lambda: combat().get('fpViewVisible') and combat().get('fpDrawBlend', 0) > 0.5, 2, step=.05)
        ok(fp_ok is not None, 'first-person weapon view model draws when armed in first person',
           {k: combat().get(k) for k in ('fpViewVisible', 'fpDrawBlend', 'fpWeapon')})
        stand(-69.5, -1.5, 15.5, -90)
        for i in range(3):
            plates = combat()['plates']
            target = next((p for p in plates if not p['down']), None)
            if target is None:
                break
            for _ in range(10):
                aim_at(target['aim']); click(); time.sleep(.35)
                report.setdefault('shots', []).append({k: combat().get(k) for k in ('lastShotEnd', 'lastShotActor', 'hits', 'shotIgnores')})
                if combat()['plates'][plates.index(target)]['down']:
                    break
            if i == 0:
                report['captures'].append(capture('c02-plate-shot'))
        time.sleep(.6)
        c = combat()
        ok(all(p['down'] for p in c['plates']) and c['hits'] >= 3, 'left mouse knocks down all three range plates', {'shots': c['shotsFired'], 'hits': c['hits'], 'fx': c['fx']})
        report['captures'].append(capture('c03-plates-down'))
        ok(c['primer']['step'] == 'FirstContact' and len(c['droids']) >= 2, 'plates down -> first contact: the service road drones spawn', {'step': c['primer']['step'], 'droids': [d['id'] for d in c['droids']]})

        # ---- fire at a droid: hit, kill, experience by tier, cache
        drones = [d for d in combat()['droids'] if d['id'] == 'FeralScrapDrone']
        if drones:
            stand(-80.0, -0.5, -20.0, 0)
            cmd('cameraBoom', boom=0); aim_at(drones[0]['aim']); time.sleep(.3)
            report['captures'].append(capture('c04-droid-idle'))
            cmd('timePause', paused=False)
            kills0 = combat()['kills']; t0 = time.monotonic()
            while time.monotonic() - t0 < 60 and combat()['kills'] < kills0 + len(drones):
                c0 = combat()
                if c0['health'] < 50:
                    cmd('dev.combat.health', value=100)
                if not c0['armed']:
                    tap('2'); time.sleep(.3)
                live = [d for d in c0['droids'] if d['state'] != 'Dead']
                if not live:
                    break
                s0 = snap()
                me = s0['player']['position']
                cam = s0['camera']['position']
                tgt = min(live, key=lambda d: h.horiz(me, d['position']))
                p = tgt['aim']
                dx, dy, dz = p[0] - cam[0], p[1] - cam[1], p[2] - cam[2]
                yaw = math.degrees(math.atan2(dx, dz))
                pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
                cmd('cameraYaw', yaw=yaw); cmd('cameraPitch', pitch=pitch); time.sleep(.06)
                click(hold=.05, aim=True); time.sleep(.28)
                if combat()['nano'] < 12:
                    time.sleep(2.5)
            c = combat()
            ok(c['hits'] > 3 and c['kills'] > kills0, 'shots hit and kill a scrap drone', {'hits': c['hits'], 'kills': c['kills'], 'lastHit': c.get('lastHit'), 'tier': c.get('lastKillTier')})
            ok((c['experienceEarned'] > 0) == (c['lastKillTier'] != 'Easy'), 'experience follows the threat tier (Easy 0)', {'xp': c['experienceEarned'], 'tier': c['lastKillTier']})
            cmd('dev.combat.health', value=100)
            cw = wait(lambda: [x for x in combat()['caches'] if 'drone' in x['source'].lower()], 8)
            ok(bool(cw), 'the wreck drops a salvage cache (LootSource)', {'caches': combat()['caches'], 'lastLoot': combat()['lastLoot']})
            report['captures'].append(capture('c05-droid-dead-cache'))
            if cw:
                cp = cw[0]['position']
                q0 = dict(snap()['session'].get('quantities', {}))
                stand(cp[0] + .9, cp[1] + .1, cp[2], -90)
                wait(lambda: 'salvage' in (snap()['interaction'].get('prompt') or '').lower(), 3)
                tap('e'); time.sleep(.3); take_loot(); time.sleep(.3)
                q1 = snap()['session'].get('quantities', {})
                ok(combat()['cachesCollected'] >= 1 and sum(q1.values()) > sum(q0.values()), 'E collects the cache into the pack', {'lastLoot': combat()['lastLoot']})
        else:
            ok(False, 'first contact drones present')

        # ---- salvage node: search with E, loot into the pack
        node = next((n for n in WORLD['salvageNodes'] if 'Scrapper skip' in n['path']), WORLD['salvageNodes'][0])
        np_ = node['position']; q0 = dict(snap()['session'].get('quantities', {}))
        searches0 = combat()['salvageSearches']
        stand(np_[0] + 1.0, np_[1] + .3, np_[2], -90)
        wait(lambda: 'search' in (snap()['interaction'].get('prompt') or '').lower(), 3)
        tap('e'); time.sleep(float(node['fields'].get('searchSeconds', 1.2)) + 1.0); take_loot()
        q1 = snap()['session'].get('quantities', {})
        ok(combat()['salvageSearches'] == searches0 + 1, 'E searches a scrap heap to completion', {'prompt': snap()['interaction'].get('prompt'), 'lastLoot': combat()['lastLoot'], 'packDelta': sum(q1.values()) - sum(q0.values())})

        # ---- damage, knock-down at the post, waystation found, knock-down there
        hp0 = combat()['health']
        cmd('dev.combat.damage', amount=20); time.sleep(.3)
        ok(combat()['health'] < hp0, 'taking a hit lowers vitality (armour mitigation applied)', {'before': hp0, 'after': combat()['health']})
        stand(-90, -1, 0, -90)
        report['beforeDown'] = snap()['player']['position']
        downs0 = combat()['downs']
        cmd('dev.combat.health', value=1); cmd('dev.combat.damage', amount=80); time.sleep(.6)
        c = combat(); p = snap()['player']['position']; report['captures'].append(capture('c06-after-down'))
        ok(c['downs'] == downs0 + 1 and h.horiz(p, [-68.6, -1.6, -1.2]) < 2.0 and c['health'] == c['healthMax'], 'knocked down out past the gate: back at the West Gate post, vitality restored', {'position': p, 'health': c['health']})
        ws = c['waystations'][0]
        stand(ws['position'][0] + 2, ws['position'][1] + .3, ws['position'][2], -90)
        report['atWaystation'] = [(round(time.monotonic(), 1), snap()['player']['position'], combat()['waystations'][0].get('lastDistance')) for _ in range(6) if time.sleep(.5) is None]
        ok(wait(lambda: combat()['waystations'][0]['found'], 4) is not None, 'walking into the Warden waystation finds it', combat()['waystations'])
        stand(ws['position'][0] - 15, ws['position'][1] + .5, ws['position'][2] + 5, -90)
        cmd('dev.combat.health', value=1); cmd('dev.combat.damage', amount=80); time.sleep(.6)
        p = snap()['player']['position']
        ok(h.horiz(p, ws['respawn']) < 2.0, 'knocked down near it: back at the waystation', {'position': p, 'respawn': ws['respawn']})

        # ---- no input leak while a window is open
        tap('2'); time.sleep(.3)
        if not combat()['armed']:
            tap('2'); time.sleep(.3)
        shots0 = combat()['shotsFired']; p0 = snap()['player']['position']
        to_state('Paused')
        modal = snap()['session'].get('state')
        h.focus(); button(1, True); key('w', True); time.sleep(.8); key('w', False); button(1, False); time.sleep(.3)
        p1 = snap()['player']['position']
        ok(modal == 'Paused' and combat()['shotsFired'] == shots0 and h.horiz(p0, p1) < .05, 'with the pause window open neither fire nor W leaks', {'modal': modal, 'shots': [shots0, combat()['shotsFired']], 'moved': round(h.horiz(p0, p1), 3)})
        ok(to_state('Play', 3), 'Escape closes the pause window')
        # ---- combat verbs: Dodge (C) and Shove (V)
        d_before = combat().get('dodges', 0)
        tap('c', settle=.4)
        ok(combat().get('dodges', 0) == d_before + 1, 'C triggers a combat dodge', {'before': d_before, 'after': combat().get('dodges', 0)})
        s_before = combat().get('shoves', 0)
        tap('v', settle=.4)
        ok(combat().get('shoves', 0) == s_before + 1, 'V triggers a combat shove', {'before': s_before, 'after': combat().get('shoves', 0)})
        # ---- combat verbs: EMP Pulse (Q) and Nano Overcharge (X)
        wait(lambda: combat().get('nano', 0) >= 45, 6)
        e_before = combat().get('empPulses', 0)
        tap('q', settle=.5)
        ok(combat().get('empPulses', 0) == e_before + 1, 'Q triggers an EMP disruptor pulse', {'before': e_before, 'after': combat().get('empPulses', 0)})
        wait(lambda: combat().get('nano', 0) >= 45, 6)
        o_before = combat().get('overcharges', 0)
        tap('x', settle=.5)
        ok(combat().get('overcharges', 0) == o_before + 1, 'X triggers Nano Overcharge', {'before': o_before, 'after': combat().get('overcharges', 0)})
        frames()
    finally:
        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base >= 0 else None}
        try:
            h.release_all(); button(1, False)
        except Exception:  # noqa: BLE001
            pass
        try:
            if h.PROC and h.PROC.poll() is None:
                cmd('quit', timeout=5); h.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if h.PROC and h.PROC.poll() is None:
            os.killpg(h.PROC.pid, signal.SIGTERM); time.sleep(5)
            if h.PROC.poll() is None:
                os.killpg(h.PROC.pid, signal.SIGKILL)
        report['passed'] = bool(h.checks) and all(c['passed'] for c in h.checks)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))
        print('%s %d / %d' % ('PASSED' if report['passed'] else 'FAILED', sum(c['passed'] for c in h.checks), len(h.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    sys.exit(0 if h.checks and all(c['passed'] for c in h.checks) else 1)
