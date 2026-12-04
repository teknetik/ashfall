"""Ashfall Unreal: the Karaveen vehicles and "A Load for Freight" with real input (vehicles area, 2 Dec 2026).

Real X input on :5 for every verb (E to enter/step out/use posts and crates, W/S/A/D to drive, Space to brake, H to
recharge). The mailbox only observes (snapshot.session.vehicles) and positions the player (teleport); the Mule is moved
by nothing: the yard loop and the 147 m Growers delivery are both driven with W/S/A/D/Space.

  ~/.local/state/ward-programme/unreal-slice/ue_game.sh vehicles1 unreal/Ashfall/Tools/qa/check_vehicles.py
The loaded Mule is driven over the full Growers route (port/export/vehicles/growers_route.json) with real keys.
Prints numbered PASS/FAIL lines, writes report.json, exits 1 on any FAIL. Pip's live helper is never started (QA).
"""
import json, math, os, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as Q  # noqa: E402  (mailbox, X input and capture helpers)

class GameGone(RuntimeError):
    pass


def alive():
    """Raise at once when the game exited or its snapshot stopped advancing for 20 s (do not hold the job lock)."""
    if Q.PROC is not None and Q.PROC.poll() is not None:
        raise GameGone('game exited rc=%s' % Q.PROC.returncode)
    try:
        age = time.time() - (Q.OUT / 'snapshot.json').stat().st_mtime
    except FileNotFoundError:
        return
    if age > 20:
        raise GameGone('game stopped answering (snapshot %.0f s old)' % age)


_cmd = Q.cmd


def cmd(action, timeout=15, **kw):
    alive()
    try:
        return _cmd(action, timeout=min(timeout, 20), **kw)
    except TimeoutError:
        alive()
        raise


_wait = Q.wait


def wait(pred, timeout=10, step=.1, what='condition'):
    def guarded():
        alive()
        return pred()
    try:
        return _wait(guarded, timeout, step, what)
    except GameGone:
        raise


Q.cmd = cmd
ok, snap, tap, hold_sample, capture = Q.ok, Q.snap, Q.tap, Q.hold_sample, Q.capture


def veh():
    return snap()['session'].get('vehicles') or {}


def mule(s=None):
    s = s or snap()
    return (s['session'].get('vehicles') or {}).get('vehicle') or {}


def mission():
    return veh().get('mission') or {}


def near(p, dx=-1.6, dz=0.0):
    return [p[0] + dx, p[1] + .05, p[2] + dz]


def drive(keys, secs):
    samples = hold_sample(keys, secs, .1)
    return [(t, mule(s)) for t, s in samples]


ROUTE = Path(__file__).resolve().parents[2] / 'Content/Ashfall/Data/Json/Vehicles/growers_route.json'


def decide(route, target, pos, fwd, speed, fuel):
    c = route['controller']
    dx, dz = target[0] - pos[0], target[1] - pos[2]
    d = math.hypot(dx, dz)
    if d < c['arriveRadius']:
        return 'arrived', []
    if fuel < c['rechargeBelowMetres']:
        return 'recharge', ['space']
    err = (math.degrees(math.atan2(dx, dz)) - math.degrees(math.atan2(fwd[0], fwd[2])) + 180) % 360 - 180
    ceiling = min(c['maxSpeed'], max(c['minCeiling'], (d - .3) * c['slowdownGain']))
    if abs(err) > c['turnErrorDegrees']:
        ceiling = min(ceiling, c['turnCeiling'])
    keys = ['space'] if speed >= ceiling else ['w']
    if abs(err) > c['steerDeadbandDegrees']:
        keys.append('d' if err > 0 else 'a')
    return 'drive', keys


def drive_route(route, timeout=420):
    held = set()
    def set_keys(keys):
        for k in list(held - set(keys)):
            Q.key(k, False); held.discard(k)
        for k in set(keys) - held:
            Q.focus(); Q.key(k, True); held.add(k)
    out = {'arrived': False, 'minWheels': 9, 'minClearance': None, 'overlaps': [], 'minY': 99, 'samples': 0, 'recharges': 0}
    t_end = time.monotonic() + timeout
    i = 0
    try:
        while time.monotonic() < t_end and i < len(route['waypoints']):
            alive()
            m = mule()
            out['samples'] += 1
            if m['groundedWheelCount'] < out['minWheels']:
                out['minWheelsAt'] = {'position': m.get('position'), 'speed': m.get('speedMps'), 'waypoint': i, 'sample': out['samples'], 'wheels': m.get('wheels'), 'clearance': m.get('clearance')}
            out['minWheels'] = min(out['minWheels'], m['groundedWheelCount'])
            if m['groundedWheelCount'] < 3:
                out['lowWheelSamples'] = out.get('lowWheelSamples', 0) + 1
            c = m['clearance'].get('minUnderbodyClearance')
            if c is not None:
                out['minClearance'] = c if out['minClearance'] is None else min(out['minClearance'], c)
            if m['clearance']['bodyOverlapPaths']:
                out['overlaps'].append(m['clearance']['bodyOverlapPaths'])
            out['minY'] = min(out['minY'], m['position'][1])
            state, keys = decide(route, route['waypoints'][i], m['position'], m['forward'], m['speedMps'], m['expedition']['fuelMetres'])
            if state == 'arrived':
                i += 1
                continue
            if state == 'recharge':
                set_keys(['space']); time.sleep(1.5); set_keys([]); Q.tap('h'); out['recharges'] += 1
                continue
            set_keys(keys)
            time.sleep(.06)
        out['arrived'] = i >= len(route['waypoints'])
        out['reachedWaypoints'] = i
        out['end'] = mule()['position']
    finally:
        set_keys(['space']); time.sleep(2.5); set_keys([])
    return out


def launch():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json']:
        (Q.OUT / n).unlink(missing_ok=True)
    import subprocess
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [Q.EXE, '-athen-qa=%s' % Q.OUT, '-athen-new-game', '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (Q.OUT / 'game.log')]
    Q.PROC = subprocess.Popen(args, stdout=open(Q.OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    t = time.monotonic() + Q.START_TIMEOUT
    while time.monotonic() < t:
        if Q.PROC.poll() is not None:
            raise GameGone('game exited during start rc=%s' % Q.PROC.returncode)
        try:
            if mule():
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1)
    return False


def main():
    try:
        if not ok(launch(), 'game up with session.vehicles in the snapshot'):
            return finish()
        cmd('timeSet', hour=13.0); cmd('timePause', paused=True)  # daylight frames, comparable with Unity R17 13:00
        m0 = mule()
        ok(m0.get('id') == 'yard_mule' and len(m0.get('wheels', [])) == 4, 'Yard Mule present with four wheels', {'id': m0.get('id')})
        ok(any(v.get('id', '').startswith('road_hauler') and len(v.get('wheels', [])) == 6 for v in veh().get('vehicles', [])), 'Road Hauler present with six wheels')
        ok(wait(lambda: mule()['groundedWheelCount'] == 4, 10), 'parked Mule rests on all four tyres', mule().get('clearance'))
        start = mule()['position']
        # ---- enter with E beside the cab
        Q.teleport(*near(m0['points']['entryApproach'], 0, 0), m0['yaw'])
        tap('e')
        ok(wait(lambda: mule()['occupied'], 4), 'E enters the Mule', mule().get('entryDiagnostics'))
        time.sleep(.8)
        capture('mule_seated')
        # ---- drive out, brake, reverse back (measured: speed cap, tyre support, clearance, overlaps)
        out = drive('w', 6.0)
        speeds = [m['speedMps'] for _, m in out]
        ok(max(speeds) > 2.0, 'W accelerates the Mule', {'max': max(speeds)})
        lim = out[-1][1].get('expedition', {}).get('forwardSpeedLimit', 6)
        ok(max(speeds) <= lim * 1.2, 'forward speed stays within the governor', {'max': max(speeds), 'limit': lim})
        ok(all(m['groundedWheelCount'] >= 3 for _, m in out[5:]), 'tyres stay supported while driving', [m['groundedWheelCount'] for _, m in out][::10])
        clear = [m['clearance'].get('minUnderbodyClearance') for _, m in out if m['clearance'].get('minUnderbodyClearance') is not None]
        ok(clear and min(clear) > .25, 'underbody clearance above 0.25 m', {'min': min(clear) if clear else None})
        ok(all(not m['clearance']['bodyOverlapPaths'] for _, m in out), 'no body overlaps on the route', [m['clearance']['bodyOverlapPaths'] for _, m in out if m['clearance']['bodyOverlapPaths']][:3])
        capture('mule_driving')
        braked = drive('space', 4.0)
        ok(braked[-1][1]['speedMps'] < .4, 'Space brakes to a stop', {'speed': braked[-1][1]['speedMps']})
        travelled = Q.horiz(start, mule()['position'])
        ok(travelled > 4, 'the Mule left its bay', {'metres': round(travelled, 2)})
        drive('s', 6.0); drive('space', 3.0)
        drive(['w', 'a'], 2.5); drive('space', 3.0)
        fuel = mule().get('expedition', {}).get('fuelMetres')
        ok(fuel is not None and fuel < 240, 'driving uses charge', {'fuelMetres': fuel})
        # ---- step out with E
        tap('e')
        ok(wait(lambda: not mule()['occupied'], 4), 'E steps out when parked')
        s = snap()
        ok(s['player']['grounded'] and Q.horiz(s['player']['position'], mule()['position']) < 4, 'player stands beside the Mule', {'player': s['player']['position']})
        # ---- recharge with H (two dispatch cells come with the run; grant one more first)
        cmd('dev.item.grant', itemId='nano_cell', quantity=1)
        before = mule()['expedition']['fuelMetres']
        tap('h')
        ok(wait(lambda: mule()['expedition']['fuelMetres'] > before, 3), 'H fits a nano cell beside the Mule', {'before': before, 'after': mule()['expedition']['fuelMetres']})
        # ---- Road Hauler: parked, power bay (C# RoadHaulerMechanisms.ToggleService)
        hauler = lambda: next((v for v in veh().get('vehicles', []) if 'hauler' in v.get('id', '')), {})
        h = hauler()
        ok(bool(h), 'Road Hauler present', {'id': h.get('id')})
        if h:
            ok(h.get('groundedWheelCount', 0) >= 5, 'Hauler stands on its tyres', {'grounded': h.get('groundedWheelCount')})
            Q.teleport(85.4, .05, -3.6, -90)
            time.sleep(.5)
            capture('hauler_parked')
            tap('e')
            ok(wait(lambda: (hauler().get('entryDiagnostics') or {}).get('serviceWeight', 0) > .9, 4), 'E opens the Hauler power bay', {'serviceWeight': (hauler().get('entryDiagnostics') or {}).get('serviceWeight'), 'stance': mission().get('lastStance')})
            capture('hauler_power_bay_open')
            tap('e')
            ok(wait(lambda: (hauler().get('entryDiagnostics') or {}).get('serviceWeight', 1) < .05, 4), 'E closes the power bay', {'serviceWeight': (hauler().get('entryDiagnostics') or {}).get('serviceWeight'), 'stance': mission().get('lastStance')})
        # ---- A Load for Freight
        mi = mission()
        Q.teleport(*near(mi['dispatch']['position'], 0, -1.0), 0)
        credits0 = snap()['session'].get('credits')
        tap('e')
        ok(wait(lambda: mission()['accepted'], 3), 'dispatch E takes the freight run', mission().get('objective'))
        for i in range(3):
            crate = next(c for c in mission()['crates'] if c['index'] == i)
            Q.teleport(crate['position'][0] - 1.1, .05, crate['position'][2], 90)
            time.sleep(.4)
            tap('e')
            ok(wait(lambda: mission()['carriedIndex'] == i and not mission()['handlingCargo'], 12), 'E lifts crate %d' % i)
            m = mule()
            lp = mission()['loadingPoint']['position']
            fwd = m.get('forward') or [0, 0, 1]
            stand = [lp[0] - fwd[0] * 1.4, m['position'][1] + .05, lp[2] - fwd[2] * 1.4]
            face_lp = math.degrees(math.atan2(lp[0] - stand[0], lp[2] - stand[2]))
            Q.teleport(stand[0], stand[1], stand[2], face_lp)
            time.sleep(.4)
            if i == 0:
                time.sleep(.4)
                capture('crate_carried')
            tap('e')
            ok(wait(lambda: mission()['loadedCount'] == i + 1 and not mission()['handlingCargo'], 12), 'E seats crate %d on the Mule' % i, {'objective': mission().get('objective'), 'stance': mission().get('lastStance')})
        capture('mule_loaded')
        # Drive the full Growers route with real keys (C# drive_to rules, Vehicles/growers_route.json).
        Q.teleport(*near(mule()['points']['entryApproach'], 0, 0), mule()['yaw'])
        time.sleep(.3)
        tap('e')
        ok(wait(lambda: mule()['occupied'], 4), 'E enters the loaded Mule')
        route = json.loads((ROUTE).read_text())
        trace = drive_route(route)
        ok(trace['arrived'], 'drove the %.1f m Growers route with real keys' % route['lengthMetres'], {k: v for k, v in trace.items() if k != 'samples'})
        ok(trace['minWheels'] >= 3, 'tyres supported over the route and its ground repairs', {'minWheels': trace['minWheels'], 'at': trace.get('minWheelsAt'), 'lowSamples': trace.get('lowWheelSamples', 0), 'samples': trace['samples']})
        ok(trace['minClearance'] is not None and trace['minClearance'] > .25, 'loaded underbody clearance above 0.25 m', {'min': trace['minClearance']})
        ok(not trace['overlaps'], 'no body overlaps on the route', trace['overlaps'][:3])
        ok(trace['minY'] > -3, 'never fell through the repaired Growers shoulder', {'minY': trace['minY']})
        time.sleep(.5)
        tap('e')
        ok(wait(lambda: not mule()['occupied'], 6), 'step out at Growers')
        ok(wait(lambda: mission()['vehicleAtReceiver'] and mission()['vehicleParked'], 6), 'Mule parked in the receiving bay')
        capture('growers_arrival')
        unloaded = set()
        for step in range(3):
            m = mule()
            lp = mission()['loadingPoint']['position']
            fwd = m.get('forward') or [0, 0, 1]
            stand = [lp[0] - fwd[0] * 1.4, m['position'][1] + .05, lp[2] - fwd[2] * 1.4]
            face_lp = math.degrees(math.atan2(lp[0] - stand[0], lp[2] - stand[2]))
            Q.teleport(stand[0], stand[1], stand[2], face_lp)
            time.sleep(.4)
            tap('e')
            ok(wait(lambda: mission()['carriedIndex'] >= 0 and mission()['carriedIndex'] not in unloaded and not mission()['handlingCargo'], 12), 'E lifts bed crate %d' % step, {'carried': mission().get('carriedIndex'), 'stance': mission().get('lastStance')})
            if mission()['carriedIndex'] >= 0:
                unloaded.add(mission()['carriedIndex'])
            Q.teleport(*near(mission()['receiver']['position'], 0, -1.0), 0)
            time.sleep(.4)
            tap('e')
            ok(wait(lambda: mission()['deliveredCount'] == step + 1 and not mission()['handlingCargo'], 12), 'E places bed crate %d on the pallet' % step, {'stance': mission().get('lastStance')})
        ok(wait(lambda: mission()['paid'], 4), 'the run is paid once all three are received', mission())
        ok(snap()['session'].get('credits', 0) >= (credits0 or 0) + 30, 'reward credited', {'before': credits0, 'after': snap()['session'].get('credits')})
        capture('freight_received')
        log = (Q.OUT / 'game.log').read_text(errors='replace') if (Q.OUT / 'game.log').exists() else ''
        ok('pip_companion_bridge' not in log, 'Pip live helper not started in QA')
    except Exception as e:  # noqa: BLE001
        ok(False, 'run aborted', repr(e))
    return finish()


def log_tail(n=25):
    p = Q.OUT / 'game.log'
    if not p.exists():
        return []
    return p.read_text(errors='replace').splitlines()[-n:]


def finish():
    if Q.PROC is not None and Q.PROC.poll() is not None and any(not c['passed'] for c in Q.checks):
        print('--- game log tail ---'); print('\n'.join(log_tail()))
    Q.release_all()
    try:
        cmd('quit', timeout=5)
    except Exception:  # noqa: BLE001
        pass
    time.sleep(2)
    if Q.PROC and Q.PROC.poll() is None:
        Q.PROC.terminate()
    (Q.OUT / 'report.json').write_text(json.dumps(Q.report, indent=1, default=str))
    failed = [c for c in Q.checks if not c['passed']]
    print('%d/%d passed' % (len(Q.checks) - len(failed), len(Q.checks)))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
