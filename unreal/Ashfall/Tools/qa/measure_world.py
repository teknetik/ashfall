"""Whole-world cost (1 Dec 2026, world wave): frame time, VRAM and RAM with the city and the Outer Berms in one level.

A cut-down measure_slice.py for the Unreal game only: one launch, then for each screen-percentage condition (native
100 % and the packaged default, r.ScreenPercentage 0 = auto/TSR) and each hour (13:00 and 20:30, clock paused), 10 s
profiles at three city and three Berms review cameras (3 s settle each), a memorySnapshot and the nvidia-smi system
figure. Positioning only (view, timeSet, timePause, cvar); no input.

Run: ue_native_check.sh NAME unreal/Ashfall/Tools/qa/measure_world.py BUILD    (packaged; or ue_game.sh for uncooked)
Writes measure.json and results.md into $ATHEN_OUT.
"""
import json, os, shutil, signal, statistics, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402
from measure_slice import summarize  # noqa: E402

OUT, cmd, snap, wait, read = L.OUT, L.cmd, L.snap, L.wait, L.read
CITY = ['cam_gate', 'cam_avenue', 'cam_hill']
BERMS = ['cam_bv_long_gate', 'cam_bv_scrapper_waystation', 'cam_nextlevel_reaper_den']
HOURS = [13.0, 20.5]
CONDITIONS = [('native100', '100'), ('default', '0')]
SETTLE, SECONDS = 3.0, 10.0


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler(); vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    res = {'args': args, 'baselineVramMiB': vram.base, 'segments': {}, 'memory': {}, 'vramMiB': {}, 'renderSettings': {}}
    try:
        s = wait(lambda: (lambda x: x if x.get('player') and x['frame'] > 60 and x['qa'].get('shaderJobs', 0) == 0 else None)(snap()),
                 L.START_TIMEOUT, step=1)
        if s is None:
            res['error'] = 'no first snapshot'; return
        time.sleep(3); L.release_all()
        # warm-up: visit every camera once at noon so streaming has seen them
        cmd('timeSet', hour=13); cmd('timePause', paused=True)
        for cam in CITY + BERMS:
            cmd('view', camera=cam); time.sleep(2)
        for cname, value in CONDITIONS:
            cmd('cvar', name='r.ScreenPercentage', value=value); time.sleep(.5)
            cmd('renderSettings'); time.sleep(.3); res['renderSettings'][cname] = read('render-settings.json')
            for hour in HOURS:
                cmd('timeSet', hour=hour); cmd('timePause', paused=True); time.sleep(1)
                for cam in CITY + BERMS:
                    cmd('view', camera=cam); time.sleep(SETTLE)
                    v0 = L.gpu_used()
                    cmd('profileStart'); time.sleep(SECONDS); cmd('profileStop'); time.sleep(.4)
                    name = 'profile-%s-%s-%s' % (cname, str(hour).replace('.', '_'), cam)
                    shutil.copy(OUT / 'profile.json', OUT / (name + '.json'))
                    try:
                        cmd('sceneStats'); time.sleep(.2); stats = read('scene-stats.json')
                    except Exception as e:  # noqa: BLE001
                        stats = {'error': repr(e)}
                    try:
                        cmd('capture', name=name, timeout=20); time.sleep(.6)
                    except Exception:  # noqa: BLE001
                        pass
                    seg = dict(stats=summarize(read(name + '.json')), vramSystemMiB=max(v0, L.gpu_used()),
                               scene={k: stats.get(k) for k in ('visibleInstances', 'renderedInstances', 'lightsOn', 'draws') if isinstance(stats, dict)})
                    res['segments']['%s/%s/%s' % (cname, hour, cam)] = seg
                    print(cname, hour, cam, json.dumps(seg['stats']), flush=True)
                cmd('memorySnapshot'); time.sleep(.3)
                res['memory']['%s/%s' % (cname, hour)] = read('memory.json')
    finally:
        vram.stop = True
        res['peakVramMiB'] = vram.peak
        res['gameVramMiB'] = vram.peak - vram.base if vram.base > 0 else None
        try:
            if L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception:  # noqa: BLE001
            pass
        if L.PROC.poll() is None:
            os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)
        (OUT / 'measure.json').write_text(json.dumps(res, indent=1, default=str))
        lines = ['# Whole-world cost (%s)' % time.strftime('%Y-%m-%d %H:%M'), '',
                 'VRAM: desktop baseline %s MiB, system peak %s MiB, game about %s MiB. Screen percentage resolved: %s.' % (
                     res['baselineVramMiB'], res.get('peakVramMiB'), res.get('gameVramMiB'),
                     {k: (v or {}).get('resolvedScreenPercentage') for k, v in res['renderSettings'].items()}), '',
                 '| condition | hour | camera | mean fps | p50 ms | p95 ms | p99 ms | max ms | >50 ms | GPU p50 ms |',
                 '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
        for k, seg in res['segments'].items():
            c, h, cam = k.split('/'); st = seg.get('stats') or {}
            lines.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (c, h, cam, st.get('meanFps'), st.get('p50'), st.get('p95'),
                                                                               st.get('p99'), st.get('max'), st.get('over50'), st.get('gpuP50')))
        lines += ['', 'RAM (process physical, GB): ' + ', '.join('%s %.2f' % (k, (m.get('usedPhysicalBytes') or 0) / 1e9) for k, m in res['memory'].items())]
        (OUT / 'results.md').write_text('\n'.join(lines) + '\n')
        print('\n'.join(lines), flush=True)


if __name__ == '__main__':
    main()
