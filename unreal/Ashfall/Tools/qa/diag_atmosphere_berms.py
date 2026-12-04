"""Atmosphere defect hunt (2 Dec 2026): the white spiky shape over the Berms horizon in the combat frames.
At the combat view (40 m east of the relay-knoll gunner nest, looking west, first person) and two city views, captures
13:00 and 20:30 frames with everything on, the sky layer off, the sprite effects off, and both off; writes
diag.json with the effects/weather snapshot per frame. Run: ue_game.sh TAG unreal/Ashfall/Tools/qa/diag_atmosphere_berms.py
ATMO_DIAG_PREFIX names the frames (before / after).
"""
import json, os, signal, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402
import check_atmosphere as A  # noqa: E402

OUT, ok, cmd, snap, wait = L.OUT, L.ok, L.cmd, L.snap, L.wait
PFX = os.environ.get('ATMO_DIAG_PREFIX', 'diag')
GUNNER = (-329.71, 4.305, 3.069)
STATES = os.environ.get('ATMO_DIAG_STATES', 'all,nosky,nofx,none').split(',')
TOGGLE = {'all': dict(on=True, sky=True), 'nosky': dict(on=True, sky=False), 'nofx': dict(on=False, sky=True), 'none': dict(on=False, sky=False)}


def dead():
    return L.PROC.poll() is not None


def shot(name, rec):
    if dead():
        raise SystemExit('game died')
    time.sleep(1.2)
    c = L.capture(name)
    s = A.asnap()
    rec.append({'frame': name, 'capture': c, 'effects': {k: v for k, v in (s.get('effects') or {}).items() if k != 'list'},
                'weather': s.get('weather'), 'camera': s.get('camera', {}).get('position'), 'player': s.get('player', {}).get('position')})


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'atmosphere.json', 'atmosphere-ack.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    rec = []
    try:
        def started():
            if dead():
                raise SystemExit('game exited during start')
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None
        if wait(started, L.START_TIMEOUT, step=1) is None:
            ok(False, 'game starts'); return
        time.sleep(3); L.release_all()
        views = [('berms', lambda: (cmd('teleport', position=[GUNNER[0] + 40, GUNNER[1] + .5, GUNNER[2]], yaw=-90), L.settle_ground(4),
                                    cmd('cameraBoom', boom=0), cmd('cameraYaw', yaw=-90), cmd('cameraPitch', pitch=-2))),
                 ('hill', lambda: cmd('view', camera='cam_hill')),
                 ('avenue', lambda: cmd('view', camera='cam_avenue'))]
        for hour, tag in ((13, '1300'), (20.5, '2030')):
            cmd('timeSet', hour=hour); cmd('timePause', paused=True)
            for vname, setup in views:
                cmd('view', camera='follow')
                setup(); time.sleep(1.5)
                for st in STATES:
                    A.acmd('dev.effects.enable', **TOGGLE[st])
                    shot('%s-%s-%s-%s' % (PFX, vname, tag, st), rec)
                A.acmd('dev.effects.enable', on=True, sky=True)
        ok(True, 'frames captured', len(rec))
    finally:
        (OUT / 'diag.json').write_text(json.dumps(rec, indent=1, default=str))
        try:
            if not dead():
                cmd('quit', timeout=5); L.PROC.wait(timeout=20)
        except Exception:  # noqa: BLE001
            pass
        if not dead():
            os.killpg(L.PROC.pid, signal.SIGKILL)


if __name__ == '__main__':
    try:
        main()
    except BaseException as e:  # noqa: BLE001
        ok(False, 'diag ran to the end', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
