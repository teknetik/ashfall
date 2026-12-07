"""Ashfall West Gate Osa Cinematic Live QA.

Verifies the player experience when exiting Ward through the West Gate in First-Person view:
  - Walking out the West Gate triggers gate_first_berms automatically
  - Camera pulls out of First-Person (body & backpack visible) to follow the hero walking toward Osa
  - Osa hails and beckons the hero over
  - Camera transitions smoothly into an over-the-shoulder dialogue shot focused on Osa with shallow DoF
  - Finishing/skipping restores gameplay cleanly right in front of Osa

Run (GPU job, private display :5):
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh cine_westgate unreal/Ashfall/Tools/qa/check_west_gate_cinematic.py
"""
import json
import os
import subprocess
import sys
import time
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


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler()
    vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [
        L.EXE,
        '-athen-qa=%s' % OUT,
        '-athen-new-game',
        '-athen-cinematics',
        '-windowed',
        '-ResX=1920',
        '-ResY=1080',
        '-abslog=%s' % (OUT / 'game.log'),
    ]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    report['args'] = args
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
        if not ok(s is not None, 'game starts with -athen-cinematics'):
            return
        L.release_all()
        cmd('timeSet', hour=13)
        cmd('timePause', paused=True)

        # Skip auto-started intro_crash_awakening if active so we can walk straight out the West Gate
        intro = wait(lambda: (lambda c: c if c.get('active') else None)(cine()), 6, step=0.25)
        if intro is not None:
            tap('Escape', settle=0.6)
        ok(wait(lambda: not cine().get('active'), 6, step=0.2) is not None, 'ready in gameplay before West Gate test')

        # Position hero inside the West Gate arch facing west (-90) and switch to First-Person (boom=0)
        cmd('teleport', position=[-55.0, 0.0, 0.2], yaw=-90)
        time.sleep(0.3)
        L.settle_ground(4)
        cmd('cameraBoom', boom=0)
        time.sleep(0.4)
        cam0 = snap().get('camera') or {}
        ok(cam0.get('firstPerson') is True and cam0.get('playerHidden') is True,
           'player starts in First-Person inside West Gate', cam0)
        cap('wg00-fp-before-gate')

        # Walk west out of the West Gate with real W input until proximity trigger fires gate_first_berms
        L.key('w', True)
        try:
            trig = wait(lambda: (lambda c: c if c.get('active') and c.get('id') == 'gate_first_berms' else None)(cine()), 6.0, step=0.12)
        finally:
            L.key('w', False)
        ok(trig is not None, 'walking out West Gate in First-Person triggers gate_first_berms automatically', trig)
        if trig is None:
            return

        start_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]

        # Beat 0: PullOutFollowApproach — camera pulls out of First-Person, body visible, hero walks toward beckoning Osa
        time.sleep(1.7)
        c0 = cine()
        cam_b0 = snap().get('camera') or {}
        mid_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        ok(c0.get('cameraMode') == 'PullOutFollowApproach' and not c0.get('hidesPlayerBody') and not cam_b0.get('playerHidden'),
           'beat 0 pulls out of First-Person with hero body visible', {'cine': c0, 'camera': cam_b0})
        ok(c0.get('activeNpcSpeaker') == 'npc_ossa', 'Osa is active speaking NPC during hail beat', c0)
        ok(mid_pos[0] < start_pos[0] - 0.6, 'hero walks west toward Osa during beat 0', {'start': start_pos, 'mid': mid_pos})
        cap('wg01-pullout-approach-beckon')

        time.sleep(1.4)
        cap('wg02-approach-mid')

        # Beat 1: OverTheShoulder — camera frames Osa over the hero's shoulder with shallow DoF
        b1 = wait(lambda: (lambda c: c if c.get('beat') == 1 and c.get('cameraMode') == 'OverTheShoulder' else None)(cine()), 10.0, step=0.15)
        ok(b1 is not None, 'beat 1 transitions to OverTheShoulder', b1)
        if b1 is None:
            return
        time.sleep(1.5)
        b1_live = cine()
        cam_b1 = snap().get('camera') or {}
        ots_pos = (snap().get('player') or {}).get('position') or [0, 0, 0]
        dist_to_ossa = ((ots_pos[0] + 69.4) ** 2 + (ots_pos[2] + 3.25) ** 2) ** 0.5
        ok(not b1_live.get('hidesPlayerBody') and not cam_b1.get('playerHidden') and b1_live.get('speaker') == 'WARDEN OSSA',
           'beat 1 keeps hero shoulder visible and focuses on Warden Osa', {'cine': b1_live, 'camera': cam_b1})
        ok(1.2 <= dist_to_ossa <= 3.5, 'hero arrives beside Osa for over-the-shoulder shot', {'pos': ots_pos, 'distToOssaM': round(dist_to_ossa, 2)})
        cap('wg03-ots-dialogue-ossa')

        # Finish/skip cinematic and verify clean restoration facing Osa
        tap('Escape', settle=0.6)
        done = wait(lambda: (lambda c: c if not c.get('active') else None)(cine()), 5.0, step=0.2)
        post = snap()
        ok(done is not None and 'cine:west_gate' in flags() and not post['player']['blocked'],
           'gate_first_berms completes cleanly, sets cine:west_gate, and restores player control', {'flags': sorted(f for f in flags() if 'cine' in f)})
        ok('ossa' in (post.get('interaction', {}).get('prompt') or '').lower(),
           'hero finishes standing right in front of Osa with talk prompt', post.get('interaction'))
        cap('wg04-post-cinematic')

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
