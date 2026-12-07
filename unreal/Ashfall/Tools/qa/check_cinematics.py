"""Ashfall Cinematic Intro, Lattice Mini-Tutorial, Cutscenes & Slate Reader QA.

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT -athen-new-game -athen-cinematics on :5:
  - Verifies intro_crash_awakening auto-starts on a new game inside Nanofab 2 Nano-Infirmary
  - Steps through all 10 beats (FPS waking on bed looking up at Dr. Lee -> Stand Up -> Implants & Lattice -> Tab/F -> Exit)
  - Verifies intro:complete flag, in-person Dr. Lee [E] dialogue, and walking out the Nanofab 2 doorway into Ward street
  - Tests gate_first_berms, identity_conflict (signal:identity_conflict discovery + Dr. Lee portrait), and pip_at_the_gate
  - Opens a Berms Field Data Slate in UAshfallSlateReaderWidget and closes it with Esc
  - Verifies [K] remote Lattice Comms opens Dr. Lee with holographic portrait
  - Captures 1920x1080 PNG screenshots at every key beat for visual inspection

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh cine1 unreal/Ashfall/Tools/qa/check_cinematics.py
"""
import json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

ok, cmd, snap, ui, wait, tap, capture, report = L.ok, L.cmd, L.snap, L.ui, L.wait, L.tap, L.capture, L.report
OUT = L.OUT
report['captures'] = []


def cap(name):
    c = capture(name)
    report['captures'].append(c)
    return c


def cine():
    return ui().get('cinematic') or {}


def flags():
    return set(snap().get('interaction', {}).get('flags') or [])


def el(name, lay=None):
    for e in (lay or ui()).get('elements') or []:
        if e.get('name') == name:
            return e
    return None


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler()
    vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-athen-new-game', '-athen-cinematics', '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
        if not ok(s is not None, 'game starts with -athen-cinematics'):
            return
        L.release_all()
        cmd('timeSet', hour=13)
        cmd('timePause', paused=True)

        # ---- Wait for intro_crash_awakening to activate
        c0 = wait(lambda: (lambda c: c if c.get('active') and c.get('id') == 'intro_crash_awakening' else None)(cine()), 15, step=0.25)
        ok(c0 is not None, 'intro_crash_awakening starts automatically on new game', c0)
        if c0 is None:
            return
        time.sleep(1.2)
        cap('c01-intro-crash-title')

        # Step to beat 1 (FPS bed waking looking up at Dr. Lee)
        while (cine().get('beat') or 0) < 1:
            cmd('ui.cinematic.advance')
            time.sleep(0.25)
        b1 = wait(lambda: (lambda c: c if c.get('beat') == 1 else None)(cine()), 5, step=0.15)
        ok(b1 is not None and b1.get('cameraMode') == 'FirstPersonBed' and b1.get('hidesPlayerBody'), 'beat 1 is FirstPersonBed looking up at Dr. Lee', b1)
        time.sleep(1.5)
        cap('c02-intro-infirmary-bed-waking')

        # Beat 2: FPS bed crash reassurance & neural Lattice explanation
        while (cine().get('beat') or 0) < 2:
            cmd('ui.cinematic.advance')
            time.sleep(0.25)
        b2 = wait(lambda: (lambda c: c if c.get('beat') == 2 else None)(cine()), 5, step=0.15)
        ok(b2 is not None and b2.get('cameraMode') == 'FirstPersonBed' and b2.get('speaker') == 'DR. LEE', 'beat 2 is FirstPersonBed with DR. LEE', b2)
        time.sleep(1.0)
        cap('c02b-intro-infirmary-crash-ok')

        # Beat 3: Canonical Lattice Boot on bed
        while (cine().get('beat') or 0) < 3:
            cmd('ui.cinematic.advance')
            time.sleep(0.25)
        wait(lambda: (cine().get('beat') or 0) >= 3, 5, step=0.15)
        time.sleep(0.9)
        cap('c03-intro-lattice-boot')

        # Beat 4: FPS smooth Stand Up beside medical bed
        while (cine().get('beat') or 0) < 4:
            cmd('ui.cinematic.advance')
            time.sleep(0.25)
        b4 = wait(lambda: (lambda c: c if c.get('beat') == 4 else None)(cine()), 5, step=0.15)
        ok(b4 is not None and b4.get('cameraMode') == 'FirstPersonStandUp' and b4.get('hidesPlayerBody'), 'beat 4 is FirstPersonStandUp rising beside bed', b4)
        time.sleep(3.5)
        cap('c03b-intro-stand-up')

        # Beat 5: FPS Standing — implants & Lattice explanation
        while (cine().get('beat') or 0) < 5:
            cmd('ui.cinematic.advance')
            time.sleep(0.25)
        b5 = wait(lambda: (lambda c: c if c.get('beat') == 5 else None)(cine()), 5, step=0.15)
        ok(b5 is not None and b5.get('cameraMode') == 'FirstPersonStanding' and b5.get('speaker') == 'DR. LEE', 'beat 5 is FirstPersonStanding implants explanation', b5)
        time.sleep(1.0)
        cap('c03c-intro-implants-lattice')

        # Beat 6: First Bot Handshake Ping (in-person beside Dr. Lee, no holographic portrait card)
        while (cine().get('beat') or 0) < 6:
            cmd('ui.cinematic.advance')
            time.sleep(0.25)
        b6 = wait(lambda: (lambda c: c if c.get('beat') == 6 else None)(cine()), 5, step=0.15)
        ok(b6 is not None and b6.get('cameraMode') == 'FirstPersonStanding' and not b6.get('showDoctorPortrait'), 'beat 6 is in-person bot handshake ping', b6)
        time.sleep(0.9)
        cap('c03d-intro-bot-ping')

        # Beat 7: Interactive Lattice Capacity [Tab]
        while (cine().get('beat') or 0) < 7:
            cmd('ui.cinematic.advance')
            time.sleep(0.25)
        b7 = wait(lambda: (lambda c: c if c.get('beat') == 7 else None)(cine()), 5, step=0.15)
        ok(b7 is not None and b7.get('interactive'), 'beat 7 is interactive Lattice Capacity step', b7)
        time.sleep(1.0)
        cap('c04-intro-lattice-capacity')
        tap('Tab', settle=0.5)

        # Beat 8: Interactive Lattice Discovery Scan [F]
        b8 = wait(lambda: (lambda c: c if c.get('beat') == 8 else None)(cine()), 6, step=0.15)
        ok(b8 is not None and b8.get('interactive'), 'Tab advances to beat 8 interactive Lattice Scan step', b8)
        time.sleep(1.0)
        cap('c05-intro-lattice-scan')
        tap('f', settle=0.5)

        # Beat 9: Warm partnership & exit toward doorway
        b9 = wait(lambda: (lambda c: c if c.get('beat') == 9 else None)(cine()), 6, step=0.15)
        ok(b9 is not None and b9.get('speaker') == 'DR. LEE' and b9.get('cameraMode') == 'FirstPersonStanding', 'F advances to beat 9 Dr. Lee partnership & exit beat', b9)
        time.sleep(1.2)
        cap('c06-intro-partnership')
        tap('space', settle=0.6)

        done = wait(lambda: (lambda c: c if not c.get('active') else None)(cine()), 8, step=0.25)
        ok(done is not None and 'intro:complete' in flags(), 'intro finishes cleanly and sets intro:complete', {'flags': sorted(f for f in flags() if 'intro' in f)})
        post_s = snap()
        pos = (post_s.get('player') or {}).get('position') or [0, 0, 0]
        ok(not post_s['player']['blocked'] and ui().get('hud', {}).get('layout') == 'play', 'HUD and player movement restore after intro')
        ok(33.0 <= pos[0] <= 43.0 and -37.0 <= pos[2] <= -28.0, 'player finishes intro standing inside Nanofab 2 infirmary', pos)
        time.sleep(0.5)
        cap('c07-infirmary-post-intro')

        # ---- In-person E dialogue with Dr. Lee inside Nanofab 2 & walk out doorway
        ok('lee' in (post_s.get('interaction', {}).get('prompt') or '').lower(), 'in-person Dr. Lee interact prompt visible inside infirmary', post_s.get('interaction'))
        tap('e', settle=0.6)
        ok(wait(lambda: (snap().get('session') or {}).get('state') == 'Dialogue', 5, step=0.2) is not None, 'pressing E beside Dr. Lee opens in-person dialogue')
        spk_ip = el('dialogue-speaker')
        ok(spk_ip is not None and 'LEE' in (spk_ip.get('text') or ''), 'in-person dialogue speaker shows DR. LEE', spk_ip)
        cap('c07b-drlee-inperson-dialogue')
        tap('Escape', settle=0.5)
        ok(wait(lambda: (snap().get('session') or {}).get('state') == 'Play', 5, step=0.2) is not None, 'in-person Dr. Lee dialogue closes cleanly')

        # Walk toward north doorway (Unity x=38.35, z=-30.0) and walk straight out onto Ward street (z > -27.2)
        cmd('teleport', position=[38.35, pos[1], -29.8], yaw=0)
        time.sleep(0.4)
        L.settle_ground(4)
        L.hold_sample(['w'], 2.6)
        time.sleep(0.4)
        out_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        ok(out_pos[2] > -27.2, 'player can walk freely out Nanofab 2 doorway into Ward street', out_pos)
        cap('c07c-infirmary-doorway-exit')

        # ---- Extended Nanofab 2 Science Lab & Interactive Shutter Door
        cmd('teleport', position=[33.4, 0.0, -25.6], yaw=180)
        time.sleep(0.4)
        L.settle_ground(4)
        cap('c07d-nanofab2-shutter-open')

        # Walk straight south through the open shutter bay into the East Science Lab wing
        L.hold_sample(['w'], 2.4)
        time.sleep(0.4)
        lab_east_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        ok(lab_east_pos[2] < -29.5 and 30.5 <= lab_east_pos[0] <= 36.0,
           'player walks freely into East Science Lab via open shutter door', lab_east_pos)
        cap('c07e-science-lab-east-interior')

        # Traverse across the full width of Nanofab 2 from East wing (+32.0) to West wing (> +36.5, near Dr. Lee)
        cmd('teleport', position=[32.0, lab_east_pos[1], -31.8], yaw=90)
        time.sleep(0.4)
        L.settle_ground(4)
        L.hold_sample(['w'], 2.4)
        time.sleep(0.4)
        lab_west_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        ok(lab_west_pos[0] > 36.5, 'player can walk unobstructed across full Nanofab 2 Science Lab width', lab_west_pos)

        # Stand outside facing shutter door, close it with [E], verify collision blocks passage, then re-open
        cmd('teleport', position=[33.4, 0.0, -26.8], yaw=180)
        time.sleep(0.4)
        L.settle_ground(4)
        ok(wait(lambda: (lambda pr: 'close' in pr and 'shutter' in pr)(
            (snap().get('interaction', {}).get('prompt') or '').lower()), 4, step=0.15) is not None,
           'shutter door shows Close prompt when open', snap().get('interaction'))
        tap('e', settle=1.6)
        ok(wait(lambda: (lambda pr: 'open' in pr and 'shutter' in pr)(
            (snap().get('interaction', {}).get('prompt') or '').lower()), 4, step=0.15) is not None,
           'shutter door flips to Open prompt after closing', snap().get('interaction'))
        cap('c07f-nanofab2-shutter-closed')

        # Walking into closed shutter must be blocked outside the bay (z > -28.2)
        L.hold_sample(['w'], 1.8)
        time.sleep(0.3)
        blocked_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        ok(blocked_pos[2] > -28.2, 'closed shutter door blocks player passage', blocked_pos)

        # Re-open with [E] and walk cleanly back inside
        tap('e', settle=1.6)
        ok(wait(lambda: (lambda pr: 'close' in pr and 'shutter' in pr)(
            (snap().get('interaction', {}).get('prompt') or '').lower()), 4, step=0.15) is not None,
           'shutter door flips back to Close prompt after re-opening', snap().get('interaction'))
        L.hold_sample(['w'], 2.2)
        time.sleep(0.3)
        reenter_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        ok(reenter_pos[2] < -29.5, 'player walks back inside Science Lab after re-opening shutter', reenter_pos)

        # ---- West Gate cinematic (from First-Person view -> pull out follow hero -> Osa beckon -> OTS shallow DoF)
        cmd('teleport', position=[-57.5, -0.2, 0.5], yaw=-90)
        time.sleep(0.3)
        L.settle_ground(4)
        cmd('cameraBoom', boom=0)
        time.sleep(0.3)
        ok(snap().get('camera', {}).get('firstPerson') is True, 'player is in First-Person before West Gate cinematic', snap().get('camera'))
        start_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        if not (cine().get('active') and cine().get('id') == 'gate_first_berms'):
            cmd('ui.cinematic.play', sequence='gate_first_berms')
        ok(wait(lambda: cine().get('active') and cine().get('id') == 'gate_first_berms', 5, step=0.2) is not None, 'gate_first_berms plays')
        time.sleep(1.8)
        c_wg0 = cine()
        cam_wg0 = snap().get('camera') or {}
        mid_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        ok(c_wg0.get('cameraMode') == 'PullOutFollowApproach' and not c_wg0.get('hidesPlayerBody') and not cam_wg0.get('playerHidden'),
           'beat 0 pulls out of first-person to follow hero approaching Osa with body visible', {'cine': c_wg0, 'camera': cam_wg0})
        ok(mid_pos[0] < start_pos[0] - 0.8, 'hero visibly walks west toward Osa during beat 0', {'start': start_pos, 'mid': mid_pos})
        cap('c08a-west-gate-approach-beckon')

        b_wg1 = wait(lambda: (lambda c: c if c.get('beat') == 1 and c.get('cameraMode') == 'OverTheShoulder' else None)(cine()), 10, step=0.2)
        cam_wg1 = snap().get('camera') or {}
        ok(b_wg1 is not None and not b_wg1.get('hidesPlayerBody') and not cam_wg1.get('playerHidden') and b_wg1.get('speaker') == 'WARDEN OSSA',
           'beat 1 transitions seamlessly to OverTheShoulder focused on Warden Osa', {'cine': b_wg1, 'camera': cam_wg1})
        time.sleep(1.2)
        ots_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        dist_to_ossa = ((ots_pos[0] + 69.4) ** 2 + (ots_pos[2] + 3.25) ** 2) ** 0.5
        ok(1.2 <= dist_to_ossa <= 3.5, 'hero arrives beside Osa for OTS dialogue shot', {'pos': ots_pos, 'distToOssaM': round(dist_to_ossa, 2)})
        cap('c08b-west-gate-ots-dialogue')
        tap('Escape', settle=0.5)
        ok(wait(lambda: not cine().get('active') and 'cine:west_gate' in flags(), 5, step=0.2) is not None, 'Esc skips/finishes gate_first_berms and grants flag')

        # ---- Identity Conflict cinematic (pulse + Dr. Lee check-in beat)
        cmd('ui.cinematic.play', sequence='identity_conflict')
        ok(wait(lambda: cine().get('active') and cine().get('id') == 'identity_conflict', 5, step=0.2) is not None, 'identity_conflict plays')
        time.sleep(2.2)
        cap('c09-identity-conflict')
        tap('space', settle=0.5)
        ok(wait(lambda: cine().get('beat') == 1 and cine().get('showDoctorPortrait'), 5, step=0.2) is not None, 'identity_conflict advances to Dr. Lee check-in', cine())
        p_el = el('cine-portrait')
        ok(p_el is not None and p_el.get('visible'), 'cine-portrait element visible on Dr. Lee remote beat', p_el)
        time.sleep(1.4)
        cap('c09b-id-lee-check')
        tap('space', settle=0.5)
        ok(wait(lambda: not cine().get('active'), 5, step=0.2) is not None, 'identity_conflict completes cleanly')

        # ---- Pip at the gate cinematic
        cmd('ui.cinematic.play', sequence='pip_at_the_gate')
        ok(wait(lambda: cine().get('active') and cine().get('id') == 'pip_at_the_gate', 5, step=0.2) is not None, 'pip_at_the_gate plays')
        time.sleep(1.2)
        cap('c10-pip-gate')
        tap('Escape', settle=0.5)
        ok(wait(lambda: not cine().get('active') and 'cine:pip_gate' in flags(), 5, step=0.2) is not None, 'pip_at_the_gate skips cleanly')

        # ---- Field Data Slate Reader modal
        cmd('teleport', position=[-96.0, -0.5, 24.4], yaw=0)
        time.sleep(0.4)
        L.settle_ground(4)
        ok(wait(lambda: 'slate' in (snap().get('interaction', {}).get('prompt') or '').lower(), 5, step=0.2) is not None, 'slate prompt appears near northgate slate')
        tap('e', settle=0.6)
        ok(wait(lambda: ui().get('slateReaderOpen') is True, 5, step=0.2) is not None, 'Slate Reader modal opens on E')
        cap('c11-slate-reader')
        tap('Escape', settle=0.5)
        ok(wait(lambda: ui().get('slateReaderOpen') is False, 5, step=0.2) is not None, 'Slate Reader closes cleanly on Esc')

        # ---- Live Lattice Comms via [K] (solo in field, no nearby NPC)
        tap('k', settle=0.6)
        ok(wait(lambda: (snap().get('session') or {}).get('state') == 'Dialogue', 5, step=0.2) is not None, '[K] opens Dr. Lee remote Lattice Comms dialogue in open field')
        lay_comms = ui()
        dp_el = el('dialogue-portrait', lay_comms)
        spk_el = el('dialogue-speaker', lay_comms)
        ok(dp_el is not None and dp_el.get('visible'), 'dialogue-portrait visible during remote Lattice Comms', dp_el)
        ok(spk_el is not None and 'DR. LEE' in (spk_el.get('text') or ''), 'dialogue speaker shows DR. LEE', spk_el)
        time.sleep(0.5)
        cap('c12-drlee-comms')
        tap('k', settle=0.5)
        ok(wait(lambda: (snap().get('session') or {}).get('state') == 'Play', 5, step=0.2) is not None, '[K] closes remote Lattice Comms dialogue cleanly')

        cmd('ui.comms.open', node='found_pip')
        ok(wait(lambda: (snap().get('session') or {}).get('state') == 'Dialogue', 5, step=0.2) is not None, 'ui.comms.open reaches found_pip debrief')
        time.sleep(0.5)
        cap('c13-drlee-pip-comms')
        cmd('ui.comms.close')
        ok(wait(lambda: (snap().get('session') or {}).get('state') == 'Play', 5, step=0.2) is not None, 'ui.comms.close restores Play')

        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base > 0 else None}
        vram_delta = report['vram'].get('gameDeltaMiB')
        ok((vram_delta if vram_delta is not None else report['vram'].get('peakMiB', 0)) <= 6400, 'Game VRAM delta stays within 6.2 GiB RTX 3060 envelope', report['vram'])
    finally:
        vram.stop = True
        report['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base > 0 else None}
        try:
            L.release_all()
        except Exception:
            pass
        try:
            if L.PROC.poll() is None:
                cmd('quit', timeout=5)
                L.PROC.wait(timeout=30)
        except Exception as e:
            print('quit:', e)
        if L.PROC.poll() is None:
            L.PROC.kill()
        report['passed'] = bool(L.checks) and all(c['passed'] for c in L.checks)
        (OUT / 'report.json').write_text(json.dumps(report, indent=1, default=str))


if __name__ == '__main__':
    try:
        main()
    except BaseException as e:
        ok(False, 'ran to completion', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
