"""Start-up stability: launch the uncooked game, wait until frame >= 600 with the combat runtime bound to the player,
then quit. Optional ATHEN_BERMS=1 also teleports past the West Gate (so the combat assets load and compile) and holds
until frame 1200. Written for the 2 Dec 2026 frame-3 renderer crash (port/NOTES-combat.md).

Run: ~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_startup.py [ATHEN_BERMS=1]
"""
import os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as h  # noqa: E402

BERMS = os.environ.get('ATHEN_BERMS') == '1'


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json']:
        (h.OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [h.EXE, '-athen-qa=%s' % h.OUT, '-athen-new-game', '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (h.OUT / 'game.log')]
    h.PROC = subprocess.Popen(args, stdout=open(h.OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    try:
        def at(frame):
            def f():
                if h.PROC.poll() is not None:
                    raise SystemExit('game exited: rc %s' % h.PROC.returncode)
                s = h.snap()
                return s if s['frame'] >= frame and s.get('combat', {}).get('bound') else None
            return f
        s = h.wait(at(600), h.START_TIMEOUT, step=1)
        h.ok(s is not None, 'reaches frame 600 with the combat runtime bound', s and {'frame': s['frame'], 'warm': s['combat'].get('assetsWarm')})
        if BERMS and s is not None:
            h.cmd('teleport', position=[-70, -1.2, 5], yaw=-90)
            f0 = h.snap()['frame']
            s2 = h.wait(at(f0 + 600), 600, step=1)
            h.ok(s2 is not None and s2['combat'].get('assetsWarm'), 'past the gate: combat assets load, 600 more frames', s2 and {k: s2['combat'].get(k) for k in ('assetsWarm', 'assetsPending')})
    finally:
        try:
            if h.PROC.poll() is None:
                h.cmd('quit', timeout=5); h.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if h.PROC.poll() is None:
            h.PROC.kill()
        print('%s %d / %d' % ('PASSED' if h.checks and all(c['passed'] for c in h.checks) else 'FAILED', sum(c['passed'] for c in h.checks), len(h.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except BaseException as e:  # noqa: BLE001
        h.ok(False, 'ran to the end', repr(e))
    sys.exit(0 if h.checks and all(c['passed'] for c in h.checks) else 1)
