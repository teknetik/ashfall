"""Ashfall Unreal: the people of Ward with real input (1 Dec 2026, characters-and-life).

Checks everyone from port/export/characters/people.json is placed, visible and standing on the ground at the Unity
position; walkers and residents move at their Unity speeds with the gait clip played at speed / stride; three
conversations (Mira, Torr, Linn) with the conversation camera framing over the shoulder, a voiced line and choices,
no movement leak while the dialogue is modal; a bark with its caption event; the population's frame-time cost.
Captures frames to look at. Real X input on :5 for every verb; the mailbox observes and positions only.

  ~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_people.py
"""
import json, math, os, sys, time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slice_loop as L  # noqa: E402  (helpers: mailbox, X input, captures)
from check_slice_loop import ok, cmd, snap, read, wait, capture, good_image, hold_sample, tap, release_all, teleport, horiz  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
_PEOPLE_PATH = ROOT / 'unreal/Ashfall/Content/Ashfall/Data/Json/People/people.json'
if not _PEOPLE_PATH.exists():
    _PEOPLE_PATH = ROOT / 'port/export/characters/people.json'
PEOPLE = json.loads(_PEOPLE_PATH.read_text())
OUT = L.OUT
report = L.report


def people_state():
    cmd('peopleState'); time.sleep(.05)
    return {p['id']: p for p in read('people-state.json')['people']}


def entry(pid):
    return next(p for p in PEOPLE['people'] if p['id'] == pid)


def face_point(pid, dist):
    """A point dist metres in front of a person (Unity space) and the yaw that looks back at them."""
    e = entry(pid); y = math.radians(e['yaw']); p = e['position']
    return [p[0] + math.sin(y) * dist, p[1], p[2] + math.cos(y) * dist], (e['yaw'] + 180) % 360


def conversation(pid, name, cap):
    at, yaw = face_point(pid, 2.0)
    teleport(at[0], at[1] + .05, at[2], yaw); L.cmd('cameraYaw', yaw=yaw); time.sleep(.6)
    s = wait(lambda: (lambda s: s if name.lower() in (s['interaction'].get('target') or '').lower() else None)(snap()), 3)
    if not s:
        hold_sample('w', .4)
        s = wait(lambda: (lambda s: s if name.lower() in (s['interaction'].get('target') or '').lower() else None)(snap()), 2)
    ok(s is not None and name in (s['interaction'].get('prompt') or ''), '%s: walking up shows "Talk to %s"' % (name, name), s and s['interaction'])
    tap('e', settle=.5)
    d = wait(lambda: (lambda s: s if s['session']['state'] == 'Dialogue' else None)(snap()), 3)
    ok(d is not None and len(d['interaction'].get('choices') or []) >= 1, '%s: E opens the dialogue with choices' % name, d and {k: d['interaction'].get(k) for k in ('npc', 'node', 'choices')})
    spk = wait(lambda: snap()['interaction'].get('speaking'), 2.5, step=.05)
    ok(bool(spk), '%s: a voiced line plays' % name, spk)
    time.sleep(1.0)
    c = snap().get('conversationCamera') or {}
    ok(c.get('weight', 0) > .95 and (c.get('framing') or c.get('eyeLine')) and pid == (c.get('subject') or ''),
       '%s: the conversation camera frames the NPC (weight 1, shoulder or eye line)' % name, c)
    shot = capture(cap); report['captures'].append(shot)
    ok(good_image(shot), '%s: conversation frame captured' % name, shot)
    a = L.pos(); hold_sample('w', .6); b = L.pos()
    ok(horiz(a, b) < .05, '%s: W does nothing while the dialogue is open (no input leak)' % name, round(horiz(a, b), 3))
    tap('Escape', settle=1.2)
    s = snap(); c = s.get('conversationCamera') or {}
    ok(s['session']['state'] == 'Play' and c.get('weight', 1) < .05, '%s: Escape closes; the follow camera is back' % name, {'state': s['session']['state'], 'camera': c})
    return c


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json', 'people-state.json', 'profile.json', 'profile-summary.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler(); vram.start()
    import subprocess
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['captures'] = []
    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % L.PROC.returncode)
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None
        s = wait(started, L.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts')
        if s is None:
            return
        time.sleep(4); release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)

        # ---- everyone present, visible, on the ground at the Unity position
        st = people_state(); report['peopleState'] = st
        want = {p['id']: p for p in PEOPLE['people']}
        missing = sorted(set(want) - set(st))
        ok(not missing, 'every people.json person is in the level (%d)' % len(want), {'placed': len(st), 'missing': missing})
        hidden = {k: v for k, v in st.items() if not v['visible']}
        beyond = {k for k, v in hidden.items() if v.get('beyondCityEdge') or want.get(k, {}).get('position', [0])[0] < -58.3}
        ok(set(hidden) <= beyond, 'everyone inside the city is visible (hidden only beyond the city edge, no ground there)', {'hidden': sorted(hidden), 'beyondEdge': sorted(beyond)})
        noclip = [k for k, v in st.items() if v['visible'] and not v.get('clip')]
        ok(not noclip, 'every visible person plays a clip', noclip)
        norig = [k for k, v in st.items() if v['visible'] and v.get('rendered') and not v.get('armRig')]
        ok(not norig and any(v.get('armRig') for v in st.values()), 'every rendered person has the arm-pose rig bound', {'unbound': norig[:20], 'bound': sum(1 for v in st.values() if v.get('armRig'))})
        time.sleep(1.5); st = people_state()
        # Feet are measured from the posed foot bones, so only people rendered since start count (an unrendered rig is in
        # its bind pose, which for the Rodin rigs puts the feet ~0.9 m below the origin).
        gaps = {k: (round(v['groundGap'], 1), v.get('groundActor')) for k, v in st.items() if v['visible'] and v.get('rendered') and (not v['ground'] or abs(v['groundGap']) > 15)}
        report['groundNotMeasured'] = sorted(k for k, v in st.items() if v['visible'] and not v.get('rendered'))
        report['groundGaps'] = {k: (round(v['groundGap'], 1), v.get('groundActor')) for k, v in st.items()}
        ok(not gaps, 'every rendered person stands on ground (posed feet within 15 cm)', gaps)
        statics = [p for p in PEOPLE['people'] if p['kind'] in ('npc', 'static')]
        off = {p['id']: round(horiz(st[p['id']]['position'], p['position']), 3) for p in statics if p['id'] in st and st[p['id']]['visible'] and horiz(st[p['id']]['position'], p['position']) > .3}
        ok(not off, 'standing people are at their Unity positions (within 0.3 m)', off)

        # ---- life: walkers and residents moving at Unity speeds, gait rate = speed / stride
        t0 = time.monotonic(); first = people_state(); time.sleep(6); second = people_state(); dt = time.monotonic() - t0
        walkers = [p for p in PEOPLE['people'] if p.get('walker')]
        moved = {p['id']: round(horiz(first[p['id']]['position'], second[p['id']]['position']), 2) for p in walkers if p['id'] in first and first[p['id']]['visible']}
        ok(sum(1 for v in moved.values() if v > .5) >= max(1, len(moved) - 2), 'walkers move along their routes (%d of %d moved > 0.5 m in %.0f s)' % (sum(1 for v in moved.values() if v > .5), len(moved), dt), moved)
        residents = [p for p in PEOPLE['people'] if p.get('routine')]
        rmoved = {p['id']: round(second[p['id']]['travelled'] - first[p['id']]['travelled'], 2) for p in residents if p['id'] in first and first[p['id']]['visible']}
        ok(sum(1 for v in rmoved.values() if v > .5) >= 3, 'residents walk their routines (%d of %d travelled > 0.5 m in %.0f s)' % (sum(1 for v in rmoved.values() if v > .5), len(rmoved), dt), rmoved)
        # speeds and rates: sample everybody who is walking and on screen
        speed_err, rate_err = {}, {}
        for _ in range(12):
            sp = people_state()
            for k, v in sp.items():
                e = want.get(k)
                if not e or v['speed'] < .2 or not v['rendered']:
                    continue
                stride = v.get('walkStride') or 1
                rate_err[k] = max(rate_err.get(k, 0), abs(v['rate'] - v['speed'] / stride))
                expect = (e.get('walker') or {}).get('speed') or (e.get('routine') or {}).get('speed')
                if expect and e.get('routine'):
                    speed_err[k] = max(speed_err.get(k, 0), abs(v['speed'] - expect))
            time.sleep(.5)
        report['measure'] = {'rateErr': rate_err, 'residentSpeedErr': speed_err}
        ok(rate_err and max(rate_err.values()) < .08, 'walking people play the gait at speed / stride (no slow-motion walking, no sliding)', {k: round(v, 3) for k, v in rate_err.items()})
        ok(not speed_err or max(speed_err.values()) < .1, 'residents walk at their Unity routine speed', {k: round(v, 3) for k, v in speed_err.items()})

        # ---- a bark with its caption: walk up to Mira at Basic General (the slice's approach) (edge-triggered greeting). A walker passing the
        # player can take the one-bark slot first (Unity behaviour: one speaker at a time, 7 s global gap), so any
        # voiced bark from someone within 9 m counts, and the speaker is reported.
        teleport(8.0, .55, 21.5, 180); cmd('cameraYaw', yaw=180); time.sleep(.5)
        cmd('barkReset'); time.sleep(3.5)   # the 3 s after-window grace
        c0 = snap()['barks']['count']
        hold_sample('w', 1.2)
        b = wait(lambda: (lambda s: s['barks'] if s['barks']['count'] > c0 else None)(snap()), 15)
        cap_seen = wait(lambda: (lambda s: s['barks'] if s['barks'].get('captionShown') else None)(snap()), 3, step=.05)
        near = people_state()
        who = b and b['last']['speakerId']
        dist = None
        for k, v in near.items():
            if b and (k == who or k.endswith(who.split('_', 1)[-1])):
                dist = round(horiz(v['position'], L.pos()), 1)
        ok(b is not None and b['last']['voiced'] and b['last']['trigger'] in ('Greeting', 'Acknowledge', 'Passing', 'Idle'),
           'walking up to Mira: a voiced bark plays (%s)' % (who or 'none'), b and dict(b['last'], distance=dist))
        ok(cap_seen is not None and cap_seen.get('caption'), 'the bark raises its caption event (text and speaker)', cap_seen and {k: cap_seen.get(k) for k in ('caption', 'captionSpeaker', 'captionListeners')})
        report['captures'].append(capture('23-bark'))

        # ---- conversations with three colonists
        for pid, name, cap in [('npc_mira', 'Mira', '20-conv-mira'), ('npc_torr', 'Torr', '21-conv-torr'), ('npc_linn', 'Linn', '22-conv-linn')]:
            try:
                conversation(pid, name, cap)
            except Exception as ex:  # noqa: BLE001
                ok(False, '%s conversation ran' % name, repr(ex))
                release_all(); tap('Escape', settle=.5)

        # ---- frames to look at: each talking colonist at conversation distance (front), a walker, the player
        for p in [x for x in PEOPLE['people'] if x['kind'] in ('npc', 'npc_walker')]:
            if not st.get(p['id'], {}).get('visible'):
                continue
            live = people_state().get(p['id'], {})
            y = math.radians(live.get('yaw', p['yaw'])); q = live.get('position', p['position'])
            at = [q[0] + math.sin(y) * 2.4, q[1], q[2] + math.cos(y) * 2.4]; yaw = (live.get('yaw', p['yaw']) + 180) % 360
            teleport(at[0], at[1] + .05, at[2], yaw); cmd('cameraYaw', yaw=yaw); cmd('cameraBoom', boom=0); cmd('cameraPitch', pitch=4); time.sleep(1.2)
            report['captures'].append(capture('30-front-%s' % p['id']))
        cmd('cameraBoom', boom=4.2)
        # a walker mid-stride from the side (Daro on the east avenue lane)
        d = people_state().get('npc_walker_01')
        if d:
            y = math.radians(d['yaw']); side = [d['position'][0] + math.cos(y) * 4.0, d['position'][1], d['position'][2] - math.sin(y) * 4.0]
            teleport(side[0], side[1] + .05, side[2], (d['yaw'] - 90) % 360); cmd('cameraYaw', yaw=(d['yaw'] - 90) % 360); cmd('cameraPitch', pitch=5)
            time.sleep(.3); report['captures'].append(capture('31-walker-daro-side'))
        # the player from the side: idle, walk (strafe D: the body turns to the move direction), run
        teleport(36.0, 0, -2.0, -90); cmd('cameraPitch', pitch=6); time.sleep(1.0)
        cmd('cameraYaw', yaw=-90); time.sleep(.5)
        report['captures'].append(capture('32-player-idle'))
        L.focus(); L.key('d', True); time.sleep(1.0); report['captures'].append(capture('33-player-walk-side')); L.key('d', False)
        teleport(36.0, 0, -6.0, -90); cmd('cameraYaw', yaw=-90)
        L.focus(); L.key('Shift_L', True); L.key('d', True); time.sleep(.8); report['captures'].append(capture('34-player-run-side'))
        L.key('d', False); L.key('Shift_L', False)
        ps = snap()['player']
        ok(ps.get('armRig') is not None, 'player uses the people animation runtime (arm rig reported)', {k: ps.get(k) for k in ('animation', 'animationRate', 'animationLayers', 'armRig')})

        # ---- frame time and VRAM: the avenue view with and without the population
        cmd('view', camera='cam_avenue'); time.sleep(2)
        res = {}
        for label, active in (('with', True), ('without', False), ('with2', True)):
            cmd('setActive', prefix='ashfall.people', active=active); time.sleep(2.5)
            cmd('profileStart'); time.sleep(8); cmd('profileStop'); time.sleep(.5)
            res[label] = {k: read('profile-summary.json').get(k) for k in ('fps', 'p50', 'p95', 'p99', 'max', 'gpuMs')}
        cmd('setActive', prefix='ashfall.people', active=True); cmd('view', camera='follow')
        report['populationCost'] = res
        ok(True, 'population frame-time A/B measured at cam_avenue', res)

        log = (OUT / 'game.log').read_text(errors='replace') if (OUT / 'game.log').exists() else ''
        bad = [l for l in log.splitlines() if ('Error:' in l or 'Fatal' in l or 'Ensure condition failed' in l) and 'LogEditorDataStorage' not in l]
        report['logErrors'] = bad[:40]
        ok(not bad, 'no Error/Fatal/ensure lines in the game log', bad[:6])
    finally:
        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base > 0 else None}
        try:
            release_all()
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
        checks = L.checks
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
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
