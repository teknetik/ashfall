"""Ashfall Unreal Wave 6: dedicated multi-wave WardenRescue combat playthrough + Span collapse geometry QA.

Exercises with real input:
  - Accepting Warden Ossa's distress call with E at West fans distress post
  - Engaging & clearing Outpost attacking machines (Wave 1, 4 droids)
  - Checking on all 3 surviving Wardens (Hale, Maren, Corv) with E
  - Recovering the Fallen Warden's rifle with E (unlocking recipe & starting Wave 2)
  - Engaging & clearing Outpost second wave (Wave 2, 5 droids)
  - Standing on c_span in Cinderline when set to Failing -> collapsing standing bridge into fallen rubble

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh wave6-rescue unreal/Ashfall/Tools/qa/check_warden_rescue.py
"""
import json, math, os, signal, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as h  # noqa: E402

ok, cmd, snap, wait, capture, tap, button, report = h.ok, h.cmd, h.snap, h.wait, h.capture, h.tap, h.button, h.report
OUT = h.OUT
BERMS = json.loads((Path(__file__).resolve().parents[2] / 'Content/Ashfall/Data/Json/Interact/berms_world.json').read_text())
WORLD = json.loads((Path(__file__).resolve().parents[2] / 'Content/Ashfall/Data/Json/Combat/world.json').read_text())


def flags():
    return set(snap().get('interaction', {}).get('flags') or [])


def combat():
    return snap().get('combat') or {}


def burn():
    return snap().get('burn') or {}


def face(frm, to):
    return math.degrees(math.atan2(to[0] - frm[0], to[2] - frm[2]))


def stand_near(target_pos, offset=(0.0, 0.2, -1.4)):
    at = [target_pos[0] + offset[0], target_pos[1] + offset[1], target_pos[2] + offset[2]]
    cmd('teleport', position=at, yaw=face(at, target_pos))
    time.sleep(.35)
    h.settle_ground(4)


def aim_fast(p):
    c = snap()['camera']['position']
    dx, dy, dz = p[0] - c[0], p[1] - c[1], p[2] - c[2]
    yaw = math.degrees(math.atan2(dx, dz))
    pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
    cmd('cameraYaw', yaw=yaw); cmd('cameraPitch', pitch=pitch); time.sleep(.05)


def fire_shots(shots=2):
    h.focus()
    button(3, True); time.sleep(.06)
    for _ in range(shots):
        button(1, True); time.sleep(.04); button(1, False); time.sleep(.20)
    button(3, False)


def fight_encounter(enc_center, stand_pos, done_flag, shot_tag, radius=55.0, timeout_s=150.0):
    t0 = time.monotonic()
    snapped = False
    last_overcharge = -99.0
    while time.monotonic() - t0 < timeout_s:
        if done_flag in flags():
            return True
        c0 = combat()
        if c0.get('health', 100) < 92:
            cmd('dev.combat.health', value=100)
        if not c0.get('armed'):
            tap('2'); time.sleep(.25)
        me = snap()['player']['position']
        if h.horiz(me, enc_center) > 45.0:
            stand_near(stand_pos, offset=(0.0, 0.2, 0.0))
            tap('2', settle=.2)
            c0 = combat()
        if time.monotonic() - last_overcharge > 14.0 and c0.get('nano', 100) >= 45:
            tap('x', settle=.12)
            last_overcharge = time.monotonic()
        live = [d for d in combat().get('droids', []) if d.get('state') != 'Dead' and h.horiz(d['position'], enc_center) <= radius]
        if not live:
            if wait(lambda: done_flag in flags(), 3.0, step=.2) is not None:
                return True
            continue
        tgt = min(live, key=lambda d: h.horiz(me, d['position']))
        aim_fast(tgt['aim'])
        if not snapped:
            report['captures'].append(capture(shot_tag))
            snapped = True
        fire_shots(2)
        if combat().get('nano', 100) < 14:
            if combat().get('health', 100) < 95:
                cmd('dev.combat.health', value=100)
            time.sleep(1.0)
    return done_flag in flags()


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
        ok(s is not None, 'game starts for WardenRescue & Span collapse QA')
        if s is None:
            return
        time.sleep(2); h.release_all(); cmd('timeSet', hour=13); cmd('timePause', paused=True)

        # ---- Prepare Berms prerequisite state & warm droid assets past the West Gate
        cmd('dev.combat.grantPistol')
        cmd('dev.interact.completeOrder', orderId='order_scavenger_camp')
        cmd('dev.interact.setFlag', flag='karaveen:mule:first:paid')
        cmd('teleport', position=[-61.0, 0.0, 1.0], yaw=-90); time.sleep(.4); h.settle_ground(4)
        warm = wait(lambda: combat().get('assetsWarm') and combat().get('assetsPending', 1) == 0, 180, step=1)
        ok(warm is not None, 'combat droid & weapon assets warm past West Gate')

        # ---- Step 1: Take the Warden outpost rescue call at Distress Post with E
        wr = BERMS['wardenRescue']
        dp = wr['distressPost']['transform']['position']
        stand_near(dp, offset=(0.0, 0.2, 1.4))
        ok(wait(lambda: 'warden' in (snap()['interaction'].get('prompt') or '').lower(), 4) is not None,
           'distress post prompt appears', snap()['interaction'])
        tap('e', settle=.6)
        ok('journey:warden_rescue:accepted' in flags(), 'E at distress post accepts Warden outpost rescue', sorted(f for f in flags() if 'warden' in f))

        # ---- Step 2: Travel to Relay Outpost & clear Wave 1 (4 attacking machines)
        enc1 = next(e for e in WORLD['encounters'] if e['path'] == wr['attackersPath'])
        w1_pos = enc1['spawns'][0]['point']['position']
        w1_stand = [-314.0, 0.3, 41.0]
        stand_near(w1_stand, offset=(0.0, 0.2, 0.0))
        tap('2', settle=.4)
        cmd('cameraBoom', boom=0); time.sleep(.25)
        ok(combat().get('armed'), 'weapon drawn for Relay Outpost defense')
        cmd('timePause', paused=False)
        w1_ok = fight_encounter(w1_pos, w1_stand, 'journey:warden_rescue:cleared', 'r01-wave1-combat', radius=55.0, timeout_s=150.0)
        ok(w1_ok, 'Outpost Wave 1 machines cleared -> rescue cleared flag set', sorted(f for f in flags() if 'warden' in f))

        # ---- Step 3: Check all 3 surviving Wardens with real E
        aided_all = True
        for w in wr['wardens']:
            stand_near(w['transform']['position'], offset=(0.0, 0.2, -1.4))
            wait(lambda nm=w['name'].lower(): nm in (snap()['interaction'].get('prompt') or '').lower() or 'check' in (snap()['interaction'].get('prompt') or '').lower(), 3)
            tap('e', settle=.5)
            f = f"journey:warden_rescue:aided:{w['index']}"
            if f not in flags():
                aided_all = False
        ok(aided_all, 'all three surviving Wardens checked and safe with E', sorted(f for f in flags() if 'warden' in f))

        # ---- Step 4: Recover Kell's Fallen Rifle (spawns Wave 2)
        rf = wr['fallenRifle']['transform']['position']
        stand_near(rf, offset=(0.0, 0.2, -1.4))
        wait(lambda: 'rifle' in (snap()['interaction'].get('prompt') or '').lower() or 'recover' in (snap()['interaction'].get('prompt') or '').lower(), 3)
        tap('e', settle=.7)
        ok('journey:warden_rescue:rifle' in flags() and 'journey:warden_rescue:wave2_started' in flags(),
           'E recovers fallen Warden rifle and triggers second wave', sorted(f for f in flags() if 'warden' in f))

        # ---- Step 5: Engage and clear Outpost second wave (5 droids)
        enc2 = next(e for e in WORLD['encounters'] if e['path'] == wr['wave2AttackersPath'])
        w2_pos = enc2['spawns'][0]['point']['position']
        w2_stand = [-314.0, 0.3, 44.0]
        stand_near(w2_stand, offset=(0.0, 0.2, 0.0))
        w2_ok = fight_encounter(w2_pos, w2_stand, 'journey:warden_rescue:wave2', 'r02-wave2-combat', radius=55.0, timeout_s=150.0)
        ok(w2_ok, 'Outpost Wave 2 cleared -> relay outpost held', sorted(f for f in flags() if 'warden' in f))

        # ---- Step 6: Unstable Span collapse geometry & collider verification (c_span in Cinderline)
        c_span_def = next(h_ for z in BERMS['burnZones'] for h_ in z['hazards'] if h_['id'] == 'c_span')
        sp = c_span_def['transform']['position']
        cmd('dev.combat.health', value=100)
        cmd('dev.burn.set_condition', hazardId='c_span', condition='failing')
        cmd('cameraBoom', boom=2.0)
        cmd('teleport', position=[sp[0], sp[1] + .15, sp[2] - 3.6], yaw=0); time.sleep(.4); h.settle_ground(4)
        u0 = next((x for x in burn().get('unstable', []) if x['id'] == 'c_span'), None)
        ok(bool(u0 and not u0['collapsed'] and u0['standingVisible'] and not u0['fallenVisible']),
           'c_span starts intact with visible standing bridge geometry', u0)
        report['captures'].append(capture('r03-span-intact'))

        # Step onto the failing span deck; SpanFailsIn triggers Collapse -> rubble + collider disable + impact damage
        cmd('teleport', position=[sp[0], sp[1] + .25, sp[2]], yaw=0); time.sleep(.3)
        u1 = wait(lambda: next((x for x in burn().get('unstable', []) if x['id'] == 'c_span' and x['collapsed']), None), 5, step=.1)
        ok(bool(u1 and u1['collapsed'] and not u1['standingVisible'] and u1['fallenVisible'] and u1.get('disabledColliders', 0) >= 1),
           'failing c_span collapses under player into rubble mesh and disables span collider', u1)
        cmd('teleport', position=[sp[0], float(c_span_def['floorY']) + .35, sp[2] - 3.8], yaw=0); time.sleep(.4); h.settle_ground(4)
        report['captures'].append(capture('r04-span-collapsed'))
    finally:
        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base >= 0 else None}
        try:
            h.release_all(); button(1, False); button(3, False)
        except Exception:  # noqa: BLE001
            pass
        try:
            if h.PROC and h.PROC.poll() is None:
                cmd('quit', timeout=5); h.PROC.wait(timeout=30)
        except Exception:  # noqa: BLE001
            pass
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
