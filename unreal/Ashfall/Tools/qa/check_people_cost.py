"""Frame-time cost of the 54 people (2 Dec 2026): cam_hill and cam_avenue at 13:00 and 20:30, people on/off
(setActive prefix ashfall.people), three alternating pairs of 6 s profiles each. Writes cost.json and prints medians.
  ~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_people_cost.py"""
import json, os, statistics, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slice_loop as L  # noqa: E402
from check_slice_loop import ok, cmd, snap, read, wait, release_all  # noqa: E402

OUT = L.OUT


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'profile-summary.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler(); vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    L.PROC = subprocess.Popen([L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')],
                              stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    res = {}
    try:
        s = wait(lambda: (lambda s: s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None)(snap()), L.START_TIMEOUT, step=1)
        ok(s is not None, 'game starts')
        if s is None:
            return
        time.sleep(5); release_all(); cmd('timePause', paused=True)
        for hour in (13, 20.5):
            cmd('timeSet', hour=hour)
            for cam in ('cam_hill', 'cam_avenue'):
                cmd('view', camera=cam); time.sleep(3)
                key = '%s@%s' % (cam, hour); res[key] = {'on': [], 'off': [], 'onGpu': [], 'offGpu': []}
                for _ in range(3):
                    for state in ('on', 'off'):
                        cmd('setActive', prefix='ashfall.people', active=state == 'on'); time.sleep(2)
                        cmd('profileStart'); time.sleep(6); cmd('profileStop'); time.sleep(.4)
                        summ = read('profile-summary.json')
                        res[key][state].append(summ.get('p50')); res[key][state + 'Gpu'].append((summ.get('gpuMs') or {}).get('p50'))
                cmd('setActive', prefix='ashfall.people', active=True)
                r = res[key]; r['deltaP50'] = round(statistics.median(r['on']) - statistics.median(r['off']), 3)
                ok(True, '%s: p50 on %s / off %s ms (median delta %+.2f ms)' % (key, [round(x, 2) for x in r['on']], [round(x, 2) for x in r['off']], r['deltaP50']), r)
    finally:
        vram.stop = True
        (OUT / 'cost.json').write_text(json.dumps({'results': res, 'vram': {'baseline': vram.base, 'peak': vram.peak}}, indent=1))
        try:
            if L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if L.PROC.poll() is None:
            import signal
            os.killpg(L.PROC.pid, signal.SIGKILL)
        print('%s %d / %d' % ('PASSED' if all(c['passed'] for c in L.checks) else 'FAILED', sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc(); ok(False, 'script ran to the end', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
