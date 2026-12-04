"""Ashfall Unreal port: interior light levels against stored targets (look pass 2, 2 Dec 2026; port/NOTES-look2.md).

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT (harness of check_slice_loop.py), then at 13:00 and 20:30 (clock paused)
views every camera in look_interiors_targets.json, captures it and measures the mean luminance (Rec.709 luma of the
8-bit sRGB frame, 0-255) of fixed regions: `all` (whole frame), `room` (the centre 40 % x 60 %) and, where the targets
name one, `face` (a box on the keeper's face, 1920x1080 pixels). Each region must stay within the stored band
[lo, hi] around the accepted Unreal value, so a later change that darkens an interior (or blows it out) fails here.
The Unity R17 value of the same region is reported beside it (ratio Unreal / Unity) for information.

Env: LOOK2_CAMS=a,b (subset), LOOK2_HOURS=13,20.5, LOOK2_RECORD=1 (write measured values to targets-measured.json
in $ATHEN_OUT instead of failing on bands), LOOK2_MEASURE=1 (frame cost: three alternating runs,
r.SubsurfaceScattering 1/0 for the skin, at the worst interior view and cam_hill 20:30; skylight leaking and the
lamp changes cannot be switched at run time and are measured across launches, see the notes). LOOK2_BENCHES=0 skips
the bench phase.
Run: ~/.local/state/ward-programme/unreal-slice/ue_game.sh TAG unreal/Ashfall/Tools/qa/check_look_interiors.py
"""
import json, os, signal, statistics, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402

OUT, ok, cmd, snap = L.OUT, L.ok, L.cmd, L.snap
L.report['check'] = 'look_interiors'
TARGETS = Path(__file__).resolve().parent / 'look_interiors_targets.json'
RECORD = os.environ.get('LOOK2_RECORD') == '1'
MEASURE = os.environ.get('LOOK2_MEASURE') == '1'
# Benches (check_benches.py list): Brann's Steady Hands bench (default open), Torr's vest, plate-repair and helmet
# benches, Brann's three short-job benches and the fabrication bench.
BENCHES = ('steady_hands', 'Repairs armoury interior/Armour bench (vest)', 'Repairs armoury interior/Armour bench (plate repair)',
           'Torr bench jobs/FieldHelmetBench', 'Brann bench jobs/AlloyPlateBench', 'Brann bench jobs/CapacitorCellBench',
           'Brann bench jobs/ChargeCellCoreBench', 'Fabrication bench/FabricationBenchBarrel')


def regions(spec):
    r = {'all': (0, 0, 1920, 1080), 'room': (576, 216, 1344, 864)}
    if spec.get('face'):
        r['face'] = tuple(spec['face'])
    return r


def luma(path, boxes):
    from PIL import Image, ImageStat
    with Image.open(path) as im:
        g = im.convert('RGB').convert('L', (0.2126, 0.7152, 0.0722, 0))
        return {k: round(ImageStat.Stat(g.crop(b)).mean[0], 1) for k, b in boxes.items()}


def wait_shaders(limit=600):
    t = time.monotonic()
    while snap().get('qa', {}).get('shaderJobs', 0) > 0 and time.monotonic() - t < limit:
        time.sleep(1)


def shoot(cam, hour):
    cmd('view', camera=cam); time.sleep(3); wait_shaders(); time.sleep(1.5)
    name = '%s-%02d%02d' % (cam, int(hour), round((hour % 1) * 60))
    c = L.capture(name)
    return name, c


def frame_ms(seconds=6):
    cmd('profileStart'); time.sleep(seconds); cmd('profileStop'); time.sleep(.6)
    try:
        frames = L.read('profile.json')
        dts = sorted(f['dt'] * 1000 for f in (frames.get('frames', frames) if isinstance(frames, dict) else frames) if f.get('dt', 0) > 0)
    except Exception:  # noqa: BLE001
        return None
    return round(statistics.median(dts), 2) if dts else None


def main():
    targets = json.loads(TARGETS.read_text())
    cams = [c for c in os.environ.get('LOOK2_CAMS', ','.join(targets['cameras'])).split(',') if c]
    hours = [float(h) for h in os.environ.get('LOOK2_HOURS', '13,20.5').split(',') if h]
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json', 'profile.json']:
        (OUT / n).unlink(missing_ok=True)
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    L.PROC = L.subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=L.subprocess.STDOUT, env=env, start_new_session=True)
    rep = L.report; rep['measured'] = {}
    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % L.PROC.returncode)
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None
        s = L.wait(started, L.START_TIMEOUT, step=1, what='first snapshot')
        ok(s is not None, 'game starts and draws (no shader jobs pending)')
        if s is None:
            return
        try:
            cmd('resize', width=1920, height=1080)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(2)
        for h in hours:
            cmd('timeSet', hour=h); cmd('timePause', paused=True); time.sleep(2)
            for cam in cams:
                spec = targets['cameras'].get(cam, {})
                try:
                    name, c = shoot(cam, h)
                except Exception as e:  # noqa: BLE001
                    ok(False, 'view and capture %s at %s' % (cam, h), repr(e)); continue
                vals = luma(OUT / (name + '.png'), regions(spec))
                rep['measured'][name] = vals
                if RECORD:
                    print('measured', name, vals, flush=True); continue
                band = (targets.get('bands') or {}).get(name) or {}
                unity = (targets.get('unity') or {}).get(name) or {}
                for reg, v in vals.items():
                    if reg not in band:
                        continue
                    lo, hi = band[reg]
                    ok(lo <= v <= hi, '%s %s luminance %.1f within [%.1f, %.1f]' % (name, reg, v, lo, hi),
                       {'unity': unity.get(reg), 'ratioToUnity': round(v / unity[reg], 2) if unity.get(reg) else None})
        # ---- every bench in use (dev.assembly.open, detached QA sitting, the bench's own camera): frame luminance
        if os.environ.get('LOOK2_BENCHES', '1') == '1':
            for h in hours:
                cmd('timeSet', hour=h); cmd('timePause', paused=True); time.sleep(1)
                for bench in BENCHES:
                    name = 'bench_%s-%02d%02d' % (bench.split('/')[-1].replace(' ', '_').replace('(', '').replace(')', ''), int(h), round((h % 1) * 60))
                    try:
                        if bench == 'steady_hands':
                            cmd('dev.assembly.open', force=True, firstBuild=False)
                        else:
                            cmd('dev.assembly.open', bench=bench, force=True, firstBuild=False)
                        time.sleep(2.0); wait_shaders(); time.sleep(.5)
                        asm = snap().get('assembly') or {}
                        L.capture(name)
                        vals = luma(OUT / (name + '.png'), {'all': (0, 0, 1920, 1080), 'room': (576, 216, 1344, 864)})
                        vals['open'] = bool(asm.get('open')); rep['measured'][name] = vals
                        band = (targets.get('bands') or {}).get(name) or {}
                        if RECORD or not band:
                            print('measured', name, vals, flush=True)
                        for reg, (lo, hi) in band.items():
                            ok(lo <= vals[reg] <= hi, '%s %s luminance %.1f within [%.1f, %.1f]' % (name, reg, vals[reg], lo, hi))
                    except Exception as e:  # noqa: BLE001
                        ok(False, 'bench %s opens and is captured at %s' % (bench, h), repr(e))
                    try:
                        cmd('dev.assembly.close'); time.sleep(1.0)
                    except Exception:  # noqa: BLE001
                        pass
        if MEASURE:
            res = {}
            cmd('timeSet', hour=20.5); cmd('timePause', paused=True)
            for cam in [targets.get('worstView', 'cam_lb_mira'), 'cam_hill']:
                cmd('view', camera=cam); time.sleep(4); wait_shaders()
                runs = []
                for _ in range(3):
                    cmd('cvar', name='r.SubsurfaceScattering', value='1'); time.sleep(1.5); on = frame_ms()
                    cmd('cvar', name='r.SubsurfaceScattering', value='0'); time.sleep(1.5); off = frame_ms()
                    runs.append({'on': on, 'off': off})
                cmd('cvar', name='r.SubsurfaceScattering', value='1')
                res[cam] = {'runs': runs, 'medianOn': statistics.median([r['on'] for r in runs if r['on']] or [0]),
                            'medianOff': statistics.median([r['off'] for r in runs if r['off']] or [0])}
                print('cost', cam, res[cam], flush=True)
            rep['cost'] = res
            ok(True, 'frame cost recorded (skin subsurface on/off, 3 alternating runs)', res)
    finally:
        try:
            if L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if L.PROC.poll() is None:
            os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)
        if RECORD:
            (OUT / 'targets-measured.json').write_text(json.dumps(rep['measured'], indent=1))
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
