"""Unity R17 versus the Unreal slice: the same real-input route and the same fixed cameras, alternated (1 Dec 2026).

Per run (one game launch): wait for the first snapshot, one warm-up lap, then for each condition of that engine and each
hour (13:00, 20:30, clock paused): the route (profiled), then 10 s at cam_gate, cam_avenue and cam_hill (each after 3 s
settling). Runs alternate Unity, Unreal, Unity, Unreal ... (--runs pairs), because this desktop drifts 1-1.5 ms between
runs. Conditions:
  unity  shipped        R17 as installed, High preset (URP TAA, render scale 100 %), everything on
  unity  likeforlike    QA setActive switches off what the Unreal slice does not have (LIKE_FOR_LIKE below)
  unreal native         r.ScreenPercentage 100, TSR at full resolution
  unreal default        r.ScreenPercentage 0: what the package runs by default (auto, BasedOnDisplayResolution: 72.9 %
                        at 1080p, TSR upscale; resolved value recorded per run)
Both games: 1920x1080 windowed on the private display :5, vsync off, frame rate uncapped, sound muted (Unity prefs /
SDL dummy audio). Unity runs with the private texture-streaming budget the recent Unity evidence used
(ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072).

Real input: the route is W held for fixed times from one ROUTE table, identical for both games; the camera yaw for each
leg is set through the mailbox (cameraYaw, Unity FollowCamera convention in both). Everything else is observation.

Run only through measure_slice.sh (locks, capped scope, display :5):
  ~/.local/state/ward-programme/unreal-slice/measure_slice.sh OUTNAME UNREAL_BUILD [RUNS]
"""
import argparse, asyncio, json, math, os, re, shutil, signal, statistics, subprocess, sys, threading, time, uuid
from pathlib import Path

ROOT = Path('/home/teknetik/code/ao2')
sys.path.insert(0, str(ROOT / 'unreal/Ashfall/Tools/qa'))

HOURS = [13.0, 20.5]
CAMS = ['cam_gate', 'cam_avenue', 'cam_hill']
CAM_SETTLE, CAM_SECONDS = 3.0, 10.0
# (camera yaw, keys held, seconds). West along the avenue from the spawn, up the hill stairs onto the hill, north off
# the hill on its west side, east along the shop row, south to Mira's counter.
ROUTE = [(-90, ('w',), 11.0), (0, ('w',), 1.2), (-90, ('w',), 1.6), (0, ('w',), 4.6), (90, ('w',), 2.3), (180, ('w',), 0.95)]
MIRA = (8.0, 15.8)
# Unity objects (GameObject name prefixes, QA setActive) that the Unreal slice does not contain. Worked out from
# port/export/scene.json (counts.omittedBerms, skinned, npcs) and the Unity scene roots (unity-roots.json).
LIKE_FOR_LIKE = [
    ('Outer Berms', 'Berms beyond the city edge (4,423 renderers omitted by the exporter; also its review cameras)'),
    ('Freight investigation', 'Berms scavenger camp chapter (no exported renderers)'),
    ('Warden range proof post', 'Berms range post'),
    ('Ward mining droid', 'Berms droid'), ('Mining droid route', 'its route'),
    ('Pip at', 'Pip robot'),
    ('Ward residents', '50 ordinary residents (Ward residents (20261129)) and Nadje/Pell/Oren (Ward residents), with review cameras'),
    ('Courtyard residents', 'four Rodin courtyard residents in the residential block'),
    ('npc_linn', 'Linn'), ('npc_torr', 'Torr'), ('npc_vex', 'Vex'), ('npc_walker_0', 'walkers Daro, Sel, Anso and their routes'),
    ('npc_tamsin', 'Tamsin'), ('npc_brann', 'Brann'), ('npc_yard_mechanic', 'yard mechanic'), ('Yard mechanic route', 'its route'),
    ('Karaveen working freight crew', 'two Karaveen dock workers'),
    ('Ward weather', 'wind and dust-front particles'), ('Windborne dust', 'dust particles'),
]
KEPT_NOTE = ('Kept on in Unity although they differ: the parked vehicles (the Unreal slice draws the Yard Mule and Road '
             'Hauler as static meshes), Basin expanse and the city-side Outer Berms/Berms-journey pieces the Unreal slice '
             'imported are NOT kept: Outer Berms is switched off whole, so ~63 city-side Berms renderers Unreal draws are '
             'missing in Unity; City Atmosphere (sky), Ward night life (smoke and fire), the light budget and lamp pools, '
             'Character preview, First-person view models (inactive unless first person).')


# ------------------------------------------------------------------ generic
def pct(values, q):
    v = sorted(values)
    return v[min(len(v) - 1, max(0, math.ceil(q * len(v)) - 1))] if v else None


def summarize(frames):
    dt = [f['dt'] * 1000 for f in frames if f.get('dt', 0) > 0]
    if not dt:
        return None
    gpu = [f['gpuMs'] for f in frames if (f.get('gpuMs') or -1) > 0]
    r = dict(frames=len(dt), seconds=round(sum(dt) / 1000, 2), meanFps=round(len(dt) * 1000 / sum(dt), 2), p50=round(pct(dt, .5), 3),
             p95=round(pct(dt, .95), 3), p99=round(pct(dt, .99), 3), max=round(max(dt), 3), over50=sum(x > 50 for x in dt),
             over100=sum(x > 100 for x in dt), gpuP50=round(pct(gpu, .5), 3) if gpu else 'unavailable')
    for k in ('draws', 'tris', 'batches', 'setPass'):
        vals = [f[k] for f in frames if (f.get(k) or -1) > 0]
        r[k] = round(statistics.median(vals)) if vals else 'unavailable'
    return r


class Mailbox:
    def __init__(self, folder):
        self.folder = Path(folder)

    def read(self, name, tries=60):
        p = self.folder / name
        for _ in range(tries):
            try:
                return json.loads(p.read_text())
            except (json.JSONDecodeError, FileNotFoundError):
                time.sleep(.03)
        return json.loads(p.read_text())

    def cmd(self, action, timeout=20, **kw):
        j = dict(kw, action=action, id=uuid.uuid4().hex[:24])
        tmp = self.folder / ('command-%s.tmp' % j['id']); tmp.write_text(json.dumps(j)); tmp.rename(self.folder / 'command.json')
        t = time.monotonic() + timeout
        while time.monotonic() < t:
            try:
                ack = json.loads((self.folder / 'ack.json').read_text())
                if ack.get('id') == j['id']:
                    if not ack.get('success'):
                        raise RuntimeError('rejected %s: %s' % (action, ack.get('error')))
                    time.sleep(.05)
                    return ack
            except (FileNotFoundError, json.JSONDecodeError):
                pass
            time.sleep(.02)
        raise TimeoutError('not acknowledged: %s' % action)

    def snap(self):
        return self.read('snapshot.json')


# ------------------------------------------------------------------ process tree, VRAM, RAM
def tree(pid):
    out = {pid}
    try:
        table = [tuple(map(int, l.split())) for l in subprocess.run(['ps', '-e', '-o', 'pid=,ppid='], capture_output=True, text=True).stdout.splitlines()]
        changed = True
        while changed:
            changed = False
            for p, pp in table:
                if pp in out and p not in out:
                    out.add(p); changed = True
    except Exception:  # noqa: BLE001
        pass
    return out


def nvidia_processes():
    """{pid: MiB} from the nvidia-smi process table (lists graphics 'G' processes, which --query-compute-apps omits)."""
    rows = {}
    try:
        txt = subprocess.run(['nvidia-smi'], capture_output=True, text=True, timeout=5).stdout
        for m in re.finditer(r'^\|\s+\d+\s+\S+\s+\S+\s+(\d+)\s+(?:C\+G|G|C)\s+.*?(\d+)MiB\s*\|$', txt, re.M):
            rows[int(m.group(1))] = int(m.group(2))
        used = re.search(r'(\d+)MiB\s*/\s*\d+MiB', txt)
        rows['system'] = int(used.group(1)) if used else -1
    except Exception:  # noqa: BLE001
        pass
    return rows


class Sampler(threading.Thread):
    def __init__(self, pid, base):
        super().__init__(daemon=True); self.pid = pid; self.stop = False
        self.base = base
        self.vram_proc = 0; self.vram_sys = self.base; self.rss = 0; self.proc_seen = False

    def run(self):
        while not self.stop:
            pids = tree(self.pid); rows = nvidia_processes()
            mine = sum(v for k, v in rows.items() if k != 'system' and k in pids)
            if mine:
                self.proc_seen = True
            self.vram_proc = max(self.vram_proc, mine); self.vram_sys = max(self.vram_sys, rows.get('system', -1))
            rss = 0
            for p in pids:
                try:
                    rss += int(re.search(r'VmRSS:\s+(\d+)', Path('/proc/%d/status' % p).read_text()).group(1))
                except Exception:  # noqa: BLE001
                    pass
            self.rss = max(self.rss, rss)
            time.sleep(1.0)

    def result(self):
        return dict(vramProcessPeakMiB=self.vram_proc if self.proc_seen else 'unavailable', vramSystemPeakMiB=self.vram_sys,
                    vramSystemBaselineMiB=self.base, vramSystemDeltaMiB=self.vram_sys - self.base,
                    vramSource='nvidia-smi per-process table (graphics process)' if self.proc_seen else 'system delta only',
                    rssPeakMiB=round(self.rss / 1024))


# ------------------------------------------------------------------ X input on :5
class Keys:
    def __init__(self, pid):
        from Xlib import display
        self.d = display.Display(); self.pid = pid; self.w = None

    def window(self):
        if self.w is not None:
            return self.w
        from Xlib import X
        pids = tree(self.pid); best = None
        for c in self.d.screen().root.query_tree().children:
            try:
                if c.get_attributes().map_state != X.IsViewable or c.get_geometry().width < 640:
                    continue
            except Exception:  # noqa: BLE001
                continue
            p = c.get_full_property(self.d.intern_atom('_NET_WM_PID'), X.AnyPropertyType)
            if p is not None and int(p.value[0]) in pids:
                self.w = c; return c
            best = best or c
        self.w = best
        return best

    def focus(self):
        from Xlib import X
        w = self.window()
        try:
            w.raise_window(); w.set_input_focus(X.RevertToParent, X.CurrentTime)
        except Exception:  # noqa: BLE001
            pass
        self.d.sync()

    def key(self, name, down):
        from Xlib import X, XK
        from Xlib.ext import xtest
        xtest.fake_input(self.d, X.KeyPress if down else X.KeyRelease, self.d.keysym_to_keycode(XK.string_to_keysym(name))); self.d.sync()

    def release_all(self):
        for k in ('w', 'a', 's', 'd', 'Shift_L', 'space', 'e', 'Escape', 'Return'):
            try:
                self.key(k, False)
            except Exception:  # noqa: BLE001
                pass


# ------------------------------------------------------------------ one run
class GameRun:
    def __init__(self, engine, folder, exe, conditions):
        self.engine, self.folder, self.exe, self.conditions = engine, Path(folder), exe, conditions
        self.mb = Mailbox(folder); self.proc = None; self.keys = None
        self.result = dict(engine=engine, exe=str(exe), conditions={}, errors=[], checks=[])

    # -- launch
    def launch(self):
        base = nvidia_processes().get('system', -1)  # before the game exists
        t0 = time.monotonic()
        if self.engine == 'unity':
            import lookbook as L
            self.proc = L.launch(self.folder, Path(self.exe))
            asyncio.run(self._unity_start(L))
        else:
            env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
            self.proc = subprocess.Popen([str(self.exe), '-athen-qa=%s' % self.folder, '-windowed', '-ResX=1920', '-ResY=1080',
                                          '-abslog=%s' % (self.folder / 'game.log')], stdout=open(self.folder / 'stdout.log', 'w'),
                                         stderr=subprocess.STDOUT, env=env, start_new_session=True)
        self.sampler = Sampler(self.proc.pid, base); self.sampler.start()
        t_first = None
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError('%s exited during start (%s)' % (self.engine, self.proc.returncode))
            try:
                s = self.mb.snap()
                if t_first is None and s.get('player'):
                    t_first = time.monotonic() - t0
                if s.get('player') and (s.get('session') or {}).get('state') == 'Play' and s['frame'] > 30:
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(.1)
        self.result['launchToFirstSnapshotSeconds'] = round(t_first, 1) if t_first else None
        self.result['launchToPlaySeconds'] = round(time.monotonic() - t0, 1)
        self.keys = Keys(self.proc.pid); self.keys.focus(); self.keys.release_all()
        time.sleep(4)
        self.result['environment'] = self.mb.read('environment.json')
        if self.engine == 'unity':
            self.mb.cmd('settingsSnapshot'); time.sleep(.3); self.result['settings'] = self.mb.read('settings.json')
        else:
            self.mb.cmd('renderSettings'); time.sleep(.3); self.result['renderSettingsDefault'] = self.mb.read('render-settings.json')

    async def _unity_start(self, L):
        await L.start_play(L.Run(self.folder), self.proc)

    # -- helpers
    def set_view(self, yaw, pitch=17):
        self.mb.cmd('cameraYaw', yaw=float(yaw) % 360 if self.engine == 'unity' else float(yaw)); self.mb.cmd('cameraPitch', pitch=float(pitch))

    def settle_ground(self, timeout=5):
        t = time.monotonic() + timeout
        while time.monotonic() < t:
            s = self.mb.snap()
            if s['player'].get('grounded') and s['player'].get('speed', 0) < .05:
                return s
            time.sleep(.1)
        return self.mb.snap()

    def to_spawn(self):
        self.mb.cmd('view', camera='follow'); self.mb.cmd('goto', landmark='west_gate'); time.sleep(.4)
        self.set_view(ROUTE[0][0]); time.sleep(.4); self.settle_ground()

    def route(self, profile_name=None):
        """Drive ROUTE with real keys; returns the sampled path (position, state, modal, camera yaw)."""
        self.to_spawn(); time.sleep(1.0)
        path = []; stop = threading.Event()

        def sample():
            while not stop.is_set():
                try:
                    s = self.mb.snap()
                    path.append(dict(t=round(time.monotonic(), 2), p=s['player']['position'], state=(s.get('session') or {}).get('state'),
                                     modal=(s.get('cursor') or {}).get('modal', False), yaw=s['camera'].get('yaw'), view=s['camera'].get('view')))
                except Exception:  # noqa: BLE001
                    pass
                time.sleep(.1)
        th = threading.Thread(target=sample, daemon=True); th.start()
        if profile_name:
            self.mb.cmd('profileStart')
        try:
            for yaw, keys, secs in ROUTE:
                self.set_view(yaw); self.keys.focus()
                for k in keys:
                    self.keys.key(k, True)
                time.sleep(secs)
                for k in reversed(keys):
                    self.keys.key(k, False)
                time.sleep(.15)
        finally:
            self.keys.release_all()
        time.sleep(.5)
        if profile_name:
            self.mb.cmd('profileStop'); time.sleep(.4)
            shutil.copy(self.folder / 'profile.json', self.folder / (profile_name + '.json'))
        stop.set(); th.join(2)
        return path

    def fixed(self, cam, name):
        self.mb.cmd('view', camera=cam); time.sleep(CAM_SETTLE)
        self.mb.cmd('profileStart'); time.sleep(CAM_SECONDS); self.mb.cmd('profileStop'); time.sleep(.4)
        shutil.copy(self.folder / 'profile.json', self.folder / (name + '.json'))
        try:
            self.mb.cmd('capture', name=name); time.sleep(.8)
        except Exception as e:  # noqa: BLE001
            self.result['errors'].append('capture %s: %r' % (name, e))
        if self.engine == 'unreal':
            try:
                self.mb.cmd('sceneStats'); time.sleep(.2)
                return self.mb.read('scene-stats.json')
            except Exception as e:  # noqa: BLE001
                self.result['errors'].append('sceneStats %s: %r' % (name, e))
        return None

    def apply(self, condition):
        applied = []
        if condition == 'likeforlike':
            for prefix, why in LIKE_FOR_LIKE:
                self.mb.cmd('setActive', prefix=prefix, active=False); time.sleep(.1)
                applied.append(dict(prefix=prefix, why=why, changed=self.mb.read('set-active.json').get('changed')))
            time.sleep(2)
        elif condition in ('native', 'default'):
            value = '100' if condition == 'native' else '0'
            self.mb.cmd('cvar', name='r.ScreenPercentage', value=value); applied.append(self.mb.read('cvar.json'))
            time.sleep(1.5)
            self.mb.cmd('renderSettings'); time.sleep(.2); applied.append({'renderSettings': self.mb.read('render-settings.json')})
        return applied

    def measure(self):
        self.result['warmup'] = path_summary(self.route())
        for cond in self.conditions:
            c = self.result['conditions'][cond] = dict(applied=self.apply(cond), segments={})
            if self.engine == 'unity':
                try:
                    self.mb.cmd('actorSnapshot'); time.sleep(.3); c['actors'] = self.mb.read('actors.json')
                except Exception as e:  # noqa: BLE001
                    self.result['errors'].append('actorSnapshot: %r' % e)
            for hour in HOURS:
                self.mb.cmd('timeSet', hour=hour); self.mb.cmd('timePause', paused=True); time.sleep(2)
                tag = '%s-%s' % (cond, str(hour).replace('.', '_'))
                path = self.route('profile-%s-route' % tag)
                c['segments']['%s/route' % hour] = dict(stats=summarize(self.mb.read('profile-%s-route.json' % tag)), path=path_summary(path))
                for cam in CAMS:
                    stats = self.fixed(cam, 'profile-%s-%s' % (tag, cam))
                    snap = self.mb.snap()
                    c['segments']['%s/%s' % (hour, cam)] = dict(stats=summarize(self.mb.read('profile-%s-%s.json' % (tag, cam))),
                                                               scene=stats, view=snap['camera'].get('view'),
                                                               state=(snap.get('session') or {}).get('state'))
                self.mb.cmd('view', camera='follow')

    def finish(self):
        try:
            self.mb.cmd('memorySnapshot'); time.sleep(.3); self.result['memory'] = self.mb.read('memory.json')
        except Exception:  # noqa: BLE001
            pass
        try:
            self.keys and self.keys.release_all(); self.mb.cmd('quit', timeout=5)
        except Exception:  # noqa: BLE001
            pass
        try:
            self.proc.wait(timeout=30)
        except Exception:  # noqa: BLE001
            os.killpg(self.proc.pid, signal.SIGTERM); time.sleep(5)
            if self.proc.poll() is None:
                os.killpg(self.proc.pid, signal.SIGKILL)
        self.sampler.stop = True
        self.result['resources'] = self.sampler.result()


def path_summary(path):
    if not path:
        return None
    pts = [p['p'] for p in path]
    length = sum(math.hypot(b[0] - a[0], b[2] - a[2]) for a, b in zip(pts, pts[1:]))
    end = pts[-1]
    return dict(samples=len(path), lengthM=round(length, 2), start=[round(v, 2) for v in pts[0]], end=[round(v, 2) for v in end],
                maxY=round(max(p[1] for p in pts), 2), endToMiraM=round(math.hypot(end[0] - MIRA[0], end[2] - MIRA[1]), 2),
                states=sorted({str(p['state']) for p in path}), modalSeen=any(p['modal'] for p in path),
                views=sorted({str(p['view']) for p in path}), yaws=sorted({round(p['yaw'] or 0) % 360 for p in path}))


def du(path):
    try:
        return int(subprocess.run(['du', '-sb', str(path)], capture_output=True, text=True).stdout.split()[0])
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ report
def median_spread(values):
    v = [x for x in values if isinstance(x, (int, float))]
    if not v:
        return 'unavailable'
    return '%.2f (%.2f-%.2f)' % (statistics.median(v), min(v), max(v)) if len(v) > 1 else '%.2f' % v[0]


def write_results(out, runs, meta):
    lines = ['# Unity R17 versus Unreal slice: measurement %s' % meta['name'], '',
             'Generated %s by `unreal/Ashfall/Tools/qa/measure_slice.py`. Raw per-frame data: `runs/*/profile-*.json`; '
             'per-run summaries: `measure.json`.' % meta['utc'], '',
             '## Setup', '',
             '- Unity: `%s` (%s bytes on disk), OpenGL Core, High preset as shipped: URP TAA (video antiAliasing 32, GameSettings High; NOT MSAA 4x: that value is only in the Sep 2026 settings file lookbook overrides), render scale 100 %%, vsync off, '
             'frame limit off. Private texture-streaming budget `ATHEN_TEXSTREAM_PROBE=1 ATHEN_TEXSTREAM_BUDGET=3072` (the recent '
             'Unity evidence convention).' % (meta['unityExe'], meta['unitySize']),
             '- Unreal: `%s` (%s bytes on disk), packaged Development, Vulkan SM6.' % (meta['unrealExe'], meta['unrealSize']),
             '- Both 1920x1080 windowed on the private display :5 (no compositor in the path), muted. Each run: launch, warm-up lap, '
             'then per condition and hour: route (profiled) and 10 s at %s after %.0f s settling. Clock set and paused.' % (', '.join(CAMS), CAM_SETTLE),
             '- Route (identical key timings; camera yaw per leg set through the mailbox): ' + '; '.join('yaw %d, %s %.2f s' % (y, '+'.join(k), s) for y, k, s in ROUTE),
             '- Order: ' + ', '.join('%s' % r['engine'] for r in runs) + ' (alternating).', '',
             '- Unity like-for-like switched off (QA setActive, prefix: objects changed in run 1):', '']
    first_u = next((r for r in runs if r['engine'] == 'unity' and 'likeforlike' in r['conditions']), None)
    if first_u:
        for a in first_u['conditions']['likeforlike']['applied']:
            lines.append('    - `%s`: %s (%s objects)' % (a['prefix'], a['why'], a['changed']))
    lines += ['', '  ' + KEPT_NOTE, '']
    first_e = next((r for r in runs if r['engine'] == 'unreal'), None)
    if first_e:
        rs = first_e.get('renderSettingsDefault', {})
        lines += ['- Unreal as packaged (render-settings.json before any change): resolved screen percentage %s, %s.' % (
            rs.get('resolvedScreenPercentage'), ', '.join('%s=%s' % kv for kv in sorted((rs.get('cvars') or {}).items()))), '']
    lines += ['## Frame time (median of runs, range in brackets; ms unless stated)', '']
    conds = [('unity', 'shipped'), ('unity', 'likeforlike'), ('unreal', 'native'), ('unreal', 'default')]
    segs = ['%s/%s' % (h, s) for h in HOURS for s in ['route'] + CAMS]
    for eng, cond in conds:
        rr = [r for r in runs if r['engine'] == eng and cond in r['conditions']]
        if not rr:
            continue
        lines += ['### %s / %s (%d runs)' % (eng, cond, len(rr)), '',
                  '| segment | p50 | p95 | p99 | max | >50 ms | >100 ms | mean fps | GPU p50 | draws | tris |', '|---|---|---|---|---|---|---|---|---|---|---|']
        for seg in segs:
            st = [r['conditions'][cond]['segments'].get(seg, {}).get('stats') or {} for r in rr]
            g = lambda k: median_spread([s.get(k) for s in st])
            gpu = [s.get('gpuP50') for s in st]
            lines.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                seg, g('p50'), g('p95'), g('p99'), g('max'), g('over50'), g('over100'), g('meanFps'),
                median_spread(gpu) if any(isinstance(x, (int, float)) for x in gpu) else 'unavailable', g('draws'), g('tris')))
        lines.append('')
    lines += ['## What is drawn', '']
    if first_e:
        for cond in ('native',):
            for seg, v in first_e['conditions'].get(cond, {}).get('segments', {}).items():
                if v.get('scene'):
                    sc = v['scene']
                    lines.append('- Unreal %s %s: %s rendered instances of %s visible, %s skinned, %s lights on (%s local, %s casting shadows), %s actors, %s draws.' % (
                        cond, seg, sc['renderedMeshInstances'], sc['visibleMeshInstances'], sc['renderedSkinnedMeshes'], sc['lightsOn'],
                        sc['localLightsOn'], sc['shadowCastingLightsOn'], sc['actors'], sc['drawsLastFrame']))
    lines += ['- Unity per-frame draws/batches/SetPass/triangles are in the tables (Unity profiler counters). Unity has no QA '
              'command for renderer or light counts; its scene (city side, exported) has 6,644 active static renderers, 108 '
              'skinned, 234 lights (10 shadow-casting), and the light budget keeps at most 28 local lights per view. '
              'Unity actorSnapshot is in measure.json.', '']
    lines += ['## Resources per run', '', '| run | engine | launch to first snapshot s | launch to Play s | VRAM process peak MiB | VRAM system delta MiB | RSS peak MiB | source |', '|---|---|---|---|---|---|---|---|']
    for i, r in enumerate(runs, 1):
        res = r.get('resources', {})
        lines.append('| %d | %s | %s | %s | %s | %s | %s | %s |' % (i, r['engine'], r.get('launchToFirstSnapshotSeconds'), r.get('launchToPlaySeconds'),
                                                         res.get('vramProcessPeakMiB'), res.get('vramSystemDeltaMiB'), res.get('rssPeakMiB'), res.get('vramSource')))
    lines += ['', '## Sanity', '', '| run | engine | condition | hour | route length m | end | end to Mira m | max y | states | modal | camera yaws |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for i, r in enumerate(runs, 1):
        for cond, c in r['conditions'].items():
            for seg, v in c['segments'].items():
                if seg.endswith('/route') and v.get('path'):
                    p = v['path']
                    lines.append('| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (i, r['engine'], cond, seg.split('/')[0], p['lengthM'], p['end'],
                                                                                p['endToMiraM'], p['maxY'], ','.join(p['states']), p['modalSeen'], p['yaws']))
    lines += ['', '## Errors', ''] + ['- run %d %s: %s' % (i, r['engine'], e) for i, r in enumerate(runs, 1) for e in r['errors']] + ['']
    lines += ['## Commands', '', '```', meta['command'], '```', '']
    (out / 'results.md').write_text('\n'.join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--unreal-build', type=Path, required=True, help='folder holding Ashfall.sh')
    ap.add_argument('--unity-exe', type=Path, default=ROOT / 'unity/AthenHill/Builds/batch-final-20261127/AthenHill.x86_64')
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--command', default='')
    a = ap.parse_args()
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True); (out / 'runs').mkdir(exist_ok=True)
    unreal_exe = next(a.unreal_build.rglob('Ashfall.sh'))
    os.environ.update(ATHEN_QA_MUTE='1', ATHEN_TEXSTREAM_PROBE='1', ATHEN_TEXSTREAM_BUDGET='3072')
    meta = dict(name=out.name, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), unityExe=str(a.unity_exe), unrealExe=str(unreal_exe),
                unitySize=du(a.unity_exe.parent), unrealSize=du(a.unreal_build), command=a.command or ' '.join(sys.argv), route=ROUTE,
                likeForLike=LIKE_FOR_LIKE, hours=HOURS, cams=CAMS)
    runs = []
    order = []
    for i in range(a.runs):
        order += [('unity', ['shipped', 'likeforlike']), ('unreal', ['native', 'default'])]
    for n, (engine, conds) in enumerate(order, 1):
        folder = out / 'runs' / ('%02d-%s' % (n, engine))
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True) if engine == 'unreal' else None
        g = GameRun(engine, folder, a.unity_exe if engine == 'unity' else unreal_exe, conds)
        print('run %d %s %s' % (n, engine, time.strftime('%H:%M:%S')), flush=True)
        t0 = time.monotonic()
        try:
            g.launch(); g.measure()
        except Exception as e:  # noqa: BLE001
            import traceback; traceback.print_exc(); g.result['errors'].append(repr(e))
        finally:
            if g.proc:
                g.finish()
        g.result['wallSeconds'] = round(time.monotonic() - t0, 1)
        runs.append(g.result)
        (out / 'measure.json').write_text(json.dumps(dict(meta=meta, runs=runs), indent=1, default=str))
        print('  done in %.0f s, errors %s' % (g.result['wallSeconds'], g.result['errors'][:3]), flush=True)
    write_results(out, runs, meta)
    bad = sum(len(r['errors']) for r in runs)
    print('MEASURED %d runs, %d errors -> %s' % (len(runs), bad, out / 'results.md'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
