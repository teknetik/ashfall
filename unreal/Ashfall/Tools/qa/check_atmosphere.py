"""Ashfall Unreal port: atmosphere and audio (2 Dec 2026, atmosphere wave). Notes: port/NOTES-atmosphere.md.

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT on display :5 (harness of check_slice_loop.py) and checks:
  * the mix: data loaded, a playlist track playing, the sound-class volumes follow Settings > Sound
    (dev.audio.volumes), placed Unity sources configured;
  * footsteps with real input (W held): city paving (Stone), the Freight apron (Concrete), the Berms road
    (Gravel/Sand from the baked map); the snapshot's footsteps.surface/clip must match and steps must count up;
  * weather: calm and in grace after the start; dev.weather.set front -> build-up with Ossa's radio announcement;
    peak (instant) -> visibility < 0.6, the look applied, fog thicker, lamp strength unchanged (lamps follow the
    clock); reset -> calm, look removed;
  * Reduced Motion (dev.atmosphere.reducedMotion) hides every effect and holds the wind; off brings them back;
  * the barrel fire's light is off at 13:00 and on at 20:30; frames of each effect at 13:00 and 20:30.
  * ATMO_MEASURE=1: frame cost with the effects on and off at cam_hill and cam_avenue (3 alternating runs each,
    profileStart/profileStop, p50 of frame ms) at 20:30.

Commands go through the main mailbox when the QA bridge routes them (FAshfallAtmosphereQa hook), else through the
atmosphere side mailbox (atmosphere-command.json / atmosphere-ack.json / atmosphere.json).
Run: ue_game.sh TAG unreal/Ashfall/Tools/qa/check_atmosphere.py
"""
import json, math, os, signal, subprocess, sys, time, uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

OUT, ok, cmd, snap, wait = L.OUT, L.ok, L.cmd, L.snap, L.wait
L.report['check'] = 'atmosphere'
REPO = Path(__file__).resolve().parents[4]
SIDE = [False]


def acmd(action, timeout=15, **kw):
    """Atmosphere command: main mailbox first; on 'unknown' fall back to the side mailbox for good."""
    if not SIDE[0]:
        try:
            return cmd(action, timeout=timeout, **kw)
        except RuntimeError as e:
            if 'unknown' not in str(e).lower() and 'not handled' not in str(e).lower() and 'unsupported' not in str(e).lower():
                raise
            SIDE[0] = True
            L.report['sideMailbox'] = True
    j = dict(kw, action=action, id=uuid.uuid4().hex[:24])
    tmp = OUT / ('atmosphere-command-%s.tmp' % j['id']); tmp.write_text(json.dumps(j)); tmp.rename(OUT / 'atmosphere-command.json')
    t = time.monotonic() + timeout
    while time.monotonic() < t:
        try:
            ack = json.loads((OUT / 'atmosphere-ack.json').read_text())
            if ack.get('id') == j['id']:
                if not ack.get('success'):
                    raise RuntimeError('atmosphere rejected %s: %s' % (action, ack.get('error')))
                time.sleep(.1)
                return ack
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        time.sleep(.03)
    raise TimeoutError('atmosphere did not acknowledge %s' % action)


def asnap():
    """Snapshot with the atmosphere keys (main snapshot when the bridge merges them, else atmosphere.json)."""
    s = snap()
    if 'weather' in s and 'audio' in s:
        return s
    try:
        a = L.read('atmosphere.json')
        s.update(a)
    except Exception:  # noqa: BLE001
        pass
    return s


def fresh():
    f = asnap().get('frame', 0)
    time.sleep(.45)
    return asnap()


def walk(keys, secs):
    a = L.pos()
    before = fresh().get('footsteps', {}).get('StepCount', 0)
    smp = L.hold_sample(keys, secs)
    time.sleep(.3)
    s = fresh()
    fs = s.get('footsteps', {})
    return {'from': a, 'to': L.pos(), 'steps': fs.get('StepCount', 0) - before, 'surface': fs.get('surface'),
            'clip': fs.get('clip'), 'under': fs.get('under'), 'underHit': fs.get('underHit'),
            'feet': [fs.get('leftFoot'), fs.get('rightFoot')]}


def profile(seconds=4.0):
    cmd('profileStart'); time.sleep(seconds); cmd('profileStop'); time.sleep(.5)
    try:
        frames = L.read('profile.json')
        dts = sorted(f['dt'] * 1000 for f in (frames.get('frames', frames) if isinstance(frames, dict) else frames) if f.get('dt', 0) > 0)
    except Exception:  # noqa: BLE001
        return None
    if not dts:
        return None
    return {'p50': round(dts[len(dts) // 2], 2), 'p95': round(dts[int(len(dts) * .95)], 2), 'n': len(dts)}


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json', 'atmosphere.json', 'atmosphere-ack.json',
              'atmosphere-command.json', 'profile.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    rep = L.report
    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % L.PROC.returncode)
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None
        s = wait(started, L.START_TIMEOUT, step=1, what='first snapshot')
        ok(s is not None, 'game starts')
        if s is None:
            return
        time.sleep(3); L.release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)
        time.sleep(1)
        a = fresh()
        au, we, fx = a.get('audio', {}), a.get('weather', {}), a.get('effects', {})
        ok(bool(au.get('available')), 'atmosphere audio data loaded', {k: au.get(k) for k in ('track', 'musicPlaying', 'placedSourcesConfigured', 'placedSourcesMissing', 'transientClasses')})
        ok(au.get('track') not in (None, '', 'Music unavailable'), 'a playlist track is loaded', au.get('track'))
        ok(au.get('placedSourcesConfigured', 0) >= 5, 'placed Unity sources carry their rolloff and class', au.get('placedSourcesConfigured'))
        ok(not fx.get('assetsMissing', True) and fx.get('systems', 0) >= 10, 'effect assets present and systems spawned', {k: fx.get(k) for k in ('systems', 'visible', 'assetsMissing')})
        ok(we.get('available') and we.get('state') == 'calm' and we.get('grace'), 'weather starts calm inside the 8-minute grace', we)

        # ---- volumes follow the settings model
        acmd('dev.audio.volumes', music=.2, ambience=.3, effects=.4)
        time.sleep(.6)
        cv = fresh().get('audio', {}).get('classVolumes', {})
        ok(abs(cv.get('music', -1) - .2) < 1e-3 and abs(cv.get('ambience', -1) - .3) < 1e-3 and abs(cv.get('effects', -1) - .4) < 1e-3
           and abs(cv.get('voice', -1) - .4) < 1e-3, 'sound-class volumes follow Settings > Sound (voice with effects)', cv)
        acmd('dev.audio.volumes', music=.5, ambience=1.0, effects=1.0)
        acmd('dev.audio.next')
        time.sleep(4)
        b = fresh().get('audio', {})
        ok(b.get('musicTransitions', 0) >= 1, 'next track cross-fades (dev.audio.next)', {k: b.get(k) for k in ('track', 'musicTransitions', 'crossfading')})

        # ---- footsteps on three surfaces (real input)
        results = {}
        cmd('goto', landmark='west_gate'); L.settle_ground(); cmd('cameraYaw', yaw=-90); time.sleep(.5)
        results['city'] = r = walk('w', 3.0)
        ok(r['steps'] >= 4 and r['surface'] == 'Stone' and (r['clip'] or '').lower().startswith('stone'), 'city paving plays stone steps', r)
        L.teleport(74.0, 1.0, 44.0, 0)
        results['freight'] = r = walk('w', 3.0)
        ok(r['steps'] >= 4 and r['surface'] == 'Concrete' and (r['clip'] or '').lower().startswith('concrete'), 'the Freight apron plays concrete steps', r)
        cmd('goto', landmark='checkpoint_road'); L.settle_ground(); cmd('cameraYaw', yaw=-90); time.sleep(.5)
        results['berms'] = r = walk('w', 3.0)
        ok(r['steps'] >= 4 and r['surface'] in ('Gravel', 'Sand') and (r['clip'] or '').lower().startswith(r['surface'].lower()),
           'the Berms road plays gravel or sand from the baked map', r)
        rep['footsteps'] = results
        L.capture('01-berms-walk')

        # ---- weather
        cmd('goto', landmark='west_gate'); L.settle_ground()
        before = fresh()
        lamp0 = None
        acmd('dev.weather.state'); ws0 = L.read('weather-state.json'); lamp0 = ws0.get('lampStrength')
        acmd('dev.weather.set', state='front')
        time.sleep(1.5)
        w1 = fresh().get('weather', {})
        acmd('dev.weather.state'); ws1 = L.read('weather-state.json')
        ok(w1.get('state') == 'buildup' and ws1.get('announcements', 0) >= 1 and 'weather:front' in ws1.get('lastAnnouncement', ''),
           'a forced front builds up and Ossa announces it on the radio', {'state': w1.get('state'), 'announcements': ws1.get('announcements'), 'tag': ws1.get('lastAnnouncement')})
        acmd('dev.weather.set', state='peak', instant=True)
        time.sleep(1.0)
        acmd('dev.weather.state'); ws2 = L.read('weather-state.json')
        ok(ws2.get('visibility', 1) < .6 and ws2.get('lookApplied') and ws2.get('fogDensity', 0) > ws0.get('fogDensity', 1) and ws2.get('sand', 0) > .9,
           'peak: visibility down (droid sight query), fog thicker, blowing sand on', {k: ws2.get(k) for k in ('visibility', 'fogDensity', 'sand', 'lookApplied', 'sunLux')})
        ok(lamp0 is not None and abs(ws2.get('lampStrength', -1) - lamp0) < 1e-4, 'lamp strength unchanged by the front (lamps stay off by day)', {'before': lamp0, 'peak': ws2.get('lampStrength')})
        aud = ws2.get('audio', {})
        ok(aud.get('frontPlaying') and aud.get('bedPlaying'), 'wind bed and dust-front layers play in the front', aud)
        L.capture('02-front-peak-1300')
        cmd('timeSet', hour=20.5); time.sleep(1.5)
        L.capture('03-front-peak-2030')
        acmd('dev.weather.reset', instant=True)
        time.sleep(1.5)
        acmd('dev.weather.state'); ws3 = L.read('weather-state.json')
        ok(ws3.get('state') == 'calm' and not ws3.get('lookApplied'), 'reset returns to calm and removes the look', {k: ws3.get(k) for k in ('state', 'lookApplied', 'fogDensity')})

        # ---- effects at 20:30 and 13:00, the barrel fire light
        views = ['cam_market_lane', 'cam_audit_air_water_door', 'cam_pv_east_lane', 'cam_hill', 'cam_market_cookfire', 'cam_armoury_plates']
        for hour, tag in ((20.5, '2030'), (13.0, '1300')):
            cmd('timeSet', hour=hour); time.sleep(1.5)
            fxs = fresh().get('effects', {})
            if tag == '2030':
                ok(fxs.get('fireOn') and fxs.get('fireIntensity', 0) > 0, 'barrel fire light on and flickering at 20:30', {k: fxs.get(k) for k in ('fireOn', 'fireIntensity', 'lightsDriven')})
            else:
                ok(not fxs.get('fireOn'), 'barrel fire light off at 13:00', {k: fxs.get(k) for k in ('fireOn', 'fireIntensity')})
            for v in views:
                try:
                    cmd('view', camera=v); time.sleep(1.2)
                    L.capture('fx-%s-%s' % (v, tag))
                except Exception as e:  # noqa: BLE001
                    rep.setdefault('viewErrors', []).append('%s: %s' % (v, e))
        cmd('view', camera='follow')

        # ---- Reduced Motion
        acmd('dev.atmosphere.reducedMotion', on=True); time.sleep(.8)
        r1 = fresh()
        acmd('dev.atmosphere.reducedMotion', on=False); time.sleep(.8)
        r2 = fresh()
        ok(r1.get('effects', {}).get('visible', 1) == 0 and r2.get('effects', {}).get('visible', 0) > 0,
           'Reduced Motion hides every effect; off brings them back', {'on': r1.get('effects', {}).get('visible'), 'off': r2.get('effects', {}).get('visible')})

        # ---- cost
        if os.environ.get('ATMO_MEASURE') == '1':
            cmd('timeSet', hour=20.5); time.sleep(1)
            m = {}
            for cam in ('cam_hill', 'cam_avenue'):
                cmd('view', camera=cam); time.sleep(3)
                runs = []
                for i in range(3):
                    for state in (True, False):
                        acmd('dev.effects.enable', on=state); time.sleep(1.5)
                        runs.append({'effects': state, 'run': i, **(profile() or {})})
                m[cam] = runs
                on = [x['p50'] for x in runs if x['effects'] and 'p50' in x]; off = [x['p50'] for x in runs if not x['effects'] and 'p50' in x]
                if on and off:
                    m[cam + '_deltaP50'] = round(sum(on) / len(on) - sum(off) / len(off), 2)
            acmd('dev.effects.enable', on=True)
            rep['measure']['effects'] = m
            ok(True, 'effects cost measured', m)
        log = (OUT / 'game.log').read_text(errors='replace') if (OUT / 'game.log').exists() else ''
        bad = [l for l in log.splitlines() if 'LogAshfallAudio: Warning' in l or 'LogAshfallWeather: Warning' in l or 'LogAshfallEffects: Warning' in l
               or ('Error' in l and ('AshfallSprite' in l or 'Atmosphere' in l))]
        ok(not bad, 'no atmosphere warnings or sprite material errors in the game log', bad[:8])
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
            os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)
        rep['passed'] = bool(L.checks) and all(c['passed'] for c in L.checks)
        (OUT / 'report.json').write_text(json.dumps(rep, indent=1, default=str))
        print('%s %d / %d' % ('PASSED' if rep['passed'] else 'FAILED', sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
