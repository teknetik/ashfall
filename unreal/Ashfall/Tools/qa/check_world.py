"""Ashfall Unreal world port: the Outer Berms beyond the city edge (1 Dec 2026, world wave).

Launches $ATHEN_EXE with -athen-qa=$ATHEN_OUT on the private display :5 (same harness as check_slice_loop.py, whose
mailbox and X input helpers it imports) and checks that the whole world is there and walkable:

  * real input: from inside the West Gate (the -X portal) the player walks out with W, through the gate and onto the
    Berms, then runs on across the bowl, without falling through or getting stuck;
  * goto at every Berms landmark of the main sites (and some burn-zone and next-level ones): lands, stands on ground,
    does not keep falling;
  * a hole survey: drops from 40 m on a grid over the bowl wherever Unity has blocking ground; each must come to rest
    above -10 m (Unity Y);
  * review cameras beyond the edge render (cam_bv_*, cam_nextlevel_*, the range) and the log has no errors.

Movement is real XTEST input only; the mailbox only positions (goto, teleport, view) and observes (snapshot).
Run: ue_game.sh TAG unreal/Ashfall/Tools/qa/check_world.py (uncooked) or
     ue_native_check.sh NAME unreal/Ashfall/Tools/qa/check_world.py BUILD (packaged).
"""
import json, math, os, signal, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_slice_loop as L  # noqa: E402  (mailbox, X input, ok(), report; main() is not run on import)

OUT, ok, cmd, snap, wait = L.OUT, L.ok, L.cmd, L.snap, L.wait
L.report['check'] = 'world'

LANDMARKS = ['checkpoint_road', 'depot_yard', 'berms_first_contact', 'berms_scrapper_camp', 'berms_caravan',
             'berms_waystation', 'berms_scrapyard', 'berms_relay_knoll', 'berms_derrick', 'berms_mesa_roost',
             'berms_tube_pylon', 'berms_south_ridge', 'berms_north_dunes', 'berms_west_outpost',
             'nextlevel_reaper_den', 'nextlevel_southern_cache', 'nextlevel_ironclad_camp', 'bz_cinderline_post',
             'bz_bloomworks_post', 'journey_outpost', 'rifle_stand']
CAMERAS = ['cam_bv_long_gate', 'cam_bv_scrapper_waystation', 'cam_bv_relay_scrapyard', 'cam_nextlevel_reaper_den',
           'cam_range_line', 'cam_berms_road']


def landmark_positions():
    p = L.OUT / 'environment.json'
    sc = Path(os.environ.get('ATHEN_SCENE_JSON', Path(__file__).resolve().parents[4] / 'port/export/scene.json'))
    try:
        d = json.loads(sc.read_text())
        return {l['id']: l['position'] for l in d['landmarks']}, sorted(c['name'] for c in d['cameras'])
    except Exception:  # noqa: BLE001
        return {}, []


def _glb_world_xz(path, matrix):
    """World XZ of every vertex of a geometry-only exporter GLB (X negated back to Unity local), pure Python."""
    import struct
    b = Path(path).read_bytes()
    jl = struct.unpack('<I', b[12:16])[0]; js = json.loads(b[20:20 + jl]); blob = b[20 + jl + 8:]
    out = []
    for prim in js['meshes'][0]['primitives']:
        a = js['accessors'][prim['attributes']['POSITION']]; v = js['bufferViews'][a['bufferView']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        m = matrix
        for i in range(a['count']):
            x, y, z = struct.unpack_from('<3f', blob, o + 12 * i); x = -x
            out.append((m[0] * x + m[1] * y + m[2] * z + m[3], m[8] * x + m[9] * y + m[10] * z + m[11]))
    return out


def collider_cover(points, radius=3.0):
    """Unity-space (x, z) points with blocking ground under them in Unity: inside a box collider's oriented XZ
    footprint, or within `radius` m of a vertex of a mesh collider (ground tiles have holes cut where the bowl ends).
    Points with neither are outside the playable ground in Unity too, so they are not drops."""
    sc = Path(os.environ.get('ATHEN_SCENE_JSON', Path(__file__).resolve().parents[4] / 'port/export/scene.json'))
    root = sc.parents[2]
    d = json.loads(sc.read_text()); meshes = {m['key']: m for m in d['meshes']}
    covered = set()
    for c in d['colliders']:
        if c.get('isTrigger') or c['type'] not in ('box', 'mesh'):
            continue
        m = c['matrix']
        left = [p for p in points if p not in covered]
        if not left:
            break
        if c['type'] == 'box':
            # oriented footprint: solve the 3x3 linear part for the local point at the world XZ (any y)
            cx, cy, cz = c['center']; sx, sy, sz = c['size']
            ax = (m[0], m[8]); az = (m[2], m[10]); det = ax[0] * az[1] - ax[1] * az[0]
            if abs(det) < 1e-9:
                continue
            for p in left:
                wx, wz = p[0] - (m[1] * cy + m[3]), p[1] - (m[9] * cy + m[11])
                lx = (wx * az[1] - wz * az[0]) / det; lz = (ax[0] * wz - ax[1] * wx) / det
                if abs(lx - cx) <= sx / 2 and abs(lz - cz) <= sz / 2:
                    covered.add(p)
        else:
            mm = meshes.get(c.get('mesh'))
            if not mm or not mm.get('file'):
                continue
            bc = mm['boundsCenter']   # cheap reject by the transformed bounds centre +- the largest extent
            ccx = m[0] * bc[0] + m[1] * bc[1] + m[2] * bc[2] + m[3]
            ccz = m[8] * bc[0] + m[9] * bc[1] + m[10] * bc[2] + m[11]
            r = max(mm['boundsSize']) * max(abs(m[0]), abs(m[1]), abs(m[2]), abs(m[8]), abs(m[9]), abs(m[10]), 1.0)
            near = [p for p in left if abs(p[0] - ccx) <= r + radius and abs(p[1] - ccz) <= r + radius]
            if not near:
                continue
            vs = _glb_world_xz(root / mm['file'], m)
            for p in near:
                if any(abs(vx - p[0]) <= radius and abs(vz - p[1]) <= radius for vx, vz in vs):
                    covered.add(p)
    return covered


def _glb_world_tris(path, matrix):
    """World-space triangles of an exporter GLB (Unity space), pure Python."""
    import struct
    b = Path(path).read_bytes()
    jl = struct.unpack('<I', b[12:16])[0]; js = json.loads(b[20:20 + jl]); blob = b[20 + jl + 8:]
    m = matrix; out = []
    for prim in js['meshes'][0]['primitives']:
        a = js['accessors'][prim['attributes']['POSITION']]; v = js['bufferViews'][a['bufferView']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        P = []
        for i in range(a['count']):
            x, y, z = struct.unpack_from('<3f', blob, o + 12 * i); x = -x
            P.append((m[0] * x + m[1] * y + m[2] * z + m[3], m[4] * x + m[5] * y + m[6] * z + m[7], m[8] * x + m[9] * y + m[10] * z + m[11]))
        ia = js['accessors'][prim['indices']]; iv = js['bufferViews'][ia['bufferView']]
        io = iv.get('byteOffset', 0) + ia.get('byteOffset', 0)
        fmt, sz = {5125: ('<I', 4), 5123: ('<H', 2)}[ia['componentType']]
        idx = [struct.unpack_from(fmt, blob, io + sz * i)[0] for i in range(ia['count'])]
        out += [(P[idx[i]], P[idx[i + 1]], P[idx[i + 2]]) for i in range(0, len(idx) - 2, 3)]
    return out


def unity_ground_heights(points, radius=0.4):
    """As _unity_heights_at, but the highest surface within the player capsule's radius (centre and 8 points on the
    circle): a drop rests on whatever the capsule touches first."""
    offs = [(0.0, 0.0)] + [(radius * math.cos(a * math.pi / 4), radius * math.sin(a * math.pi / 4)) for a in range(8)]
    samples = [(p[0] + ox, p[1] + oz) for p in points for ox, oz in offs]
    h = _unity_heights_at(samples)
    out = {}
    for p in points:
        vals = [v for v in (h.get((p[0] + ox, p[1] + oz)) for ox, oz in offs) if v is not None]
        out[p] = (min(vals), max(vals)) if vals else None
    return out


def _unity_heights_at(points):
    """Highest Unity blocking surface (mesh collider triangles, oriented box tops) under each (x, z), from scene.json
    and the exported collider GLBs: the height a drop from above should come to rest on in Unity."""
    sc = Path(os.environ.get('ATHEN_SCENE_JSON', Path(__file__).resolve().parents[4] / 'port/export/scene.json'))
    root = sc.parents[2]
    d = json.loads(sc.read_text()); meshes = {m['key']: m for m in d['meshes']}
    best = {p: None for p in points}
    unknown = set()
    for c in d['colliders']:
        if c.get('isTrigger') or c['type'] not in ('box', 'mesh'):
            continue
        m = c['matrix']
        if c['type'] == 'box':
            cx, cy, cz = c['center']; sx, sy, sz = c['size']
            ax = (m[0], m[8]); az = (m[2], m[10]); det = ax[0] * az[1] - ax[1] * az[0]
            up = (m[1] ** 2 + m[5] ** 2 + m[9] ** 2) ** .5
            if abs(det) < 1e-9 or up < 1e-9 or abs(m[5]) / up < .5:      # only upright boxes have a meaningful top
                continue
            for p in points:
                wx, wz = p[0] - (m[1] * cy + m[3]), p[1] - (m[9] * cy + m[11])
                lx = (wx * az[1] - wz * az[0]) / det; lz = (ax[0] * wz - ax[1] * wx) / det
                if abs(lx - cx) <= sx / 2 and abs(lz - cz) <= sz / 2:
                    top = m[4] * lx + m[5] * (cy + sy / 2) + m[6] * lz + m[7]
                    if best[p] is None or top > best[p]:
                        best[p] = top
            continue
        mm = meshes.get(c.get('mesh'))
        if not mm or not mm.get('file'):
            continue
        bc = mm['boundsCenter']
        ccx = m[0] * bc[0] + m[1] * bc[1] + m[2] * bc[2] + m[3]; ccz = m[8] * bc[0] + m[9] * bc[1] + m[10] * bc[2] + m[11]
        r = max(mm['boundsSize']) * max(abs(m[0]), abs(m[1]), abs(m[2]), abs(m[8]), abs(m[9]), abs(m[10]), 1.0)
        near = [p for p in points if abs(p[0] - ccx) <= r and abs(p[1] - ccz) <= r]
        if not near:
            continue
        if c.get('convex'):
            # Unity collides with the convex hull (Unreal with the triangles): height unknown here, point not compared
            for p in near:
                unknown.add(p)
            continue
        for a, b, cc in _glb_world_tris(root / mm['file'], m):
            for p in near:
                if p[0] < min(a[0], b[0], cc[0]) or p[0] > max(a[0], b[0], cc[0]) or p[1] < min(a[2], b[2], cc[2]) or p[1] > max(a[2], b[2], cc[2]):
                    continue
                v0 = (cc[0] - a[0], cc[2] - a[2]); v1 = (b[0] - a[0], b[2] - a[2]); v2 = (p[0] - a[0], p[1] - a[2])
                den = v0[0] * v1[1] - v1[0] * v0[1]
                if abs(den) < 1e-12:
                    continue
                u = (v2[0] * v1[1] - v1[0] * v2[1]) / den; w = (v0[0] * v2[1] - v2[0] * v0[1]) / den
                if u >= -1e-6 and w >= -1e-6 and u + w <= 1 + 1e-6:
                    y = a[1] + u * (cc[1] - a[1]) + w * (b[1] - a[1])
                    if best[p] is None or y > best[p]:
                        best[p] = y
    for p in unknown:
        best[p] = None
    return best


def settled(timeout=6):
    """Wait until grounded and still vertically; returns the snapshot or None."""
    return wait(lambda: (lambda s: s if s['player']['grounded'] and abs(s['player'].get('verticalSpeed', 0)) < .05 else None)(snap()),
                timeout, what='grounded')


def main():
    for n in ['command.json', 'ack.json', 'snapshot.json', 'environment.json', 'ui-layout.json']:
        (OUT / n).unlink(missing_ok=True)
    vram = L.VramSampler(); vram.start()
    env = dict(os.environ, SDL_AUDIO_DRIVER='dummy', SDL_AUDIODRIVER='dummy')
    args = [L.EXE, '-athen-qa=%s' % OUT, '-windowed', '-ResX=1920', '-ResY=1080', '-abslog=%s' % (OUT / 'game.log')]
    t_launch = time.monotonic()
    L.PROC = subprocess.Popen(args, stdout=open(OUT / 'stdout.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    rep = L.report
    rep['args'] = args
    lms, cams = landmark_positions()
    try:
        def started():
            if L.PROC.poll() is not None:
                raise SystemExit('game exited during start: rc %s' % L.PROC.returncode)
            s = snap()
            return s if s.get('player') and s['frame'] > 60 and s['qa'].get('shaderJobs', 0) == 0 else None
        s = wait(started, L.START_TIMEOUT, step=1, what='first snapshot')
        rep['measure']['startSeconds'] = round(time.monotonic() - t_launch, 1)
        ok(s is not None, 'game starts with the whole world loaded', {'seconds': rep['measure']['startSeconds']})
        if s is None:
            return
        time.sleep(3); L.release_all()
        cmd('timeSet', hour=13); cmd('timePause', paused=True)

        # ---- real-input walk out of the West Gate (-X portal) onto the Berms
        L.teleport(-50.0, 0.0, 1.0, -90)
        a = L.pos()
        smp = L.hold_sample('w', 9.0)
        b = L.pos()
        ys = [x['player']['position'][1] for t, x in smp]
        stuck = [t for (t, x), (t2, y) in zip(smp, smp[1:]) if t > 1.0 and abs(x['player']['speed']) < .3]
        ok(b[0] < -70 and min(ys) > -5,
           'W from inside the West Gate walks out through the gate onto the Berms (x < -70, never below -5 m)',
           {'from': a, 'to': b, 'minY': round(min(ys), 2), 'stoppedSamples': len(stuck)})
        st = settled(4)
        ok(st is not None and st['player']['grounded'], 'standing on the Berms ground after the walk', (st or snap())['player']['position'])
        L.capture('01-west-gate-out')
        # keep going: run on west along the road for 8 s
        smp = L.hold_sample(['Shift_L', 'w'], 8.0)
        c = L.pos(); ys = [x['player']['position'][1] for t, x in smp]
        ok(c[0] < b[0] - 25 and min(ys) > -6, 'Shift+W runs on across the Berms without falling through',
           {'from': b, 'to': c, 'minY': round(min(ys), 2)})
        rep['measure']['walkOut'] = {'start': a, 'gate': b, 'run': c}

        # ---- goto at Berms landmarks
        rep['landmarks'] = {}
        for lm in LANDMARKS:
            try:
                cmd('goto', landmark=lm); time.sleep(.5)
            except Exception as e:  # noqa: BLE001
                ok(False, 'goto %s' % lm, repr(e)); continue
            g = settled(6); time.sleep(1.0); g2 = snap()
            p1 = (g or g2)['player']['position']; p2 = g2['player']['position']
            exp = lms.get(lm)
            near = exp is None or (L.horiz(p1, exp) < 3.0 and abs(p1[1] - exp[1]) < 2.5)
            rep['landmarks'][lm] = {'pos': p1, 'later': p2, 'expected': exp}
            ok(g is not None and near and abs(p2[1] - p1[1]) < .05 and p2[1] > -10,
               'goto %s stands on ground at the landmark (no fall-through)' % lm, {'position': p1, 'expected': exp, 'later': p2})

        # ---- hole survey: drops over the bowl
        holes, rests = [], []
        grid = [(x, z) for x in range(-470, -79, 40) for z in range(-170, 141, 40)]
        covered = collider_cover(grid)
        rep['holeSurveyUncovered'] = sorted(set(grid) - covered)
        for x, z in grid:
            if (x, z) not in covered:
                continue
            if True:
                # from 40 m: above the highest ground and edge-wall tops (a 15 m start began inside a raised tile)
                cmd('teleport', position=[float(x), 40.0, float(z)], yaw=0)
                g = settled(6)
                p = (g or snap())['player']['position']
                rests.append((x, z, round(p[1], 2), bool(g)))
                if g is None or p[1] < -10:
                    holes.append((x, z, p))
        rep['holeSurvey'] = rests
        ok(not holes, 'hole survey: %d drops over the Berms bowl all come to rest on ground' % len(rests), holes[:10])
        # ground height against Unity: the drop's resting height versus Unity's highest collider surface there
        uh = unity_ground_heights([(x, z) for x, z, y, g in rests])
        # Unity's highest surface under the capsule footprint (0.4 m) gives a [low, high] band; a resting drop must sit
        # inside it +-15 cm. Footprints rising more than 0.8 m (45 degrees) are steep (the capsule slides), so they are not compared.
        diffs, steep = [], []
        for x, z, y, g in rests:
            b = uh.get((x, z))
            if b is None:
                continue
            if b[1] - b[0] > 0.8:   # steeper than 45 deg across the 0.8 m footprint: unwalkable, the capsule slides
                steep.append((x, z)); continue
            err = 0.0 if b[0] - .15 <= y <= b[1] + .15 else round(min(abs(y - b[0]), abs(y - b[1])), 3)
            diffs.append((x, z, y, round(b[0], 3), round(b[1], 3), err))
        off = [t for t in diffs if t[5] > 0]
        rep['groundVsUnity'] = {'compared': diffs, 'steepNotCompared': steep}
        ok(diffs and not off,
           'ground height matches Unity colliders (within 15 cm of the footprint band) at %d of %d drop points (%d steep not compared)'
           % (len(diffs) - len(off), len(diffs), len(steep)), {'off': off[:8]})
        # information for the people area: Unity's own collider height under the two West Gate Wardens
        rep['wardenGroundInUnity'] = {n: {'unityRootY': y, 'unityColliderY': round(h, 3), 'rootBelowGroundM': round(h - y, 3)}
                                      for (n, y), h in zip((('npc_rell', -0.4239), ('npc_ossa', -1.5924)),
                                                           _unity_heights_at([(-61.6, -1.3), (-69.4, -3.25)]).values())}

        # ---- review cameras beyond the edge
        rep['captures'] = []
        present = [c for c in CAMERAS if not cams or c in cams]
        for cam in present:
            try:
                cmd('view', camera=cam); time.sleep(1.5)
                c = L.capture('02-' + cam); rep['captures'].append(c)
                ok(L.good_image(c), 'view %s renders (1920x1080, not black)' % cam, c)
            except Exception as e:  # noqa: BLE001
                ok(False, 'view %s' % cam, repr(e))
        cmd('view', camera='follow')

        log = (OUT / 'game.log').read_text(errors='replace') if (OUT / 'game.log').exists() else ''
        bad = [l for l in log.splitlines() if ('Error:' in l or 'Fatal' in l or 'Ensure condition failed' in l) and 'LogEditorDataStorage' not in l]
        rep['logErrors'] = bad[:40]
        ok(not bad, 'no Error/Fatal/ensure lines in the game log', bad[:5])
        for pat in ('missing usage flag', 'Default Material', 'overflow', 'oversubscribed'):
            n = sum(1 for l in log.splitlines() if pat.lower() in l.lower())
            rep.setdefault('logPatterns', {})[pat] = n
        ok(rep['logPatterns'].get('missing usage flag', 0) == 0, 'no "missing usage flag" lines in the game log', rep['logPatterns'])
    finally:
        vram.stop = True
        rep['vram'] = {'baselineMiB': vram.base, 'peakMiB': vram.peak, 'gameDeltaMiB': vram.peak - vram.base if vram.base > 0 else None}
        try:
            L.release_all()
        except Exception:  # noqa: BLE001
            pass
        try:
            if L.PROC.poll() is None:
                cmd('quit', timeout=5); L.PROC.wait(timeout=30)
        except Exception as e:  # noqa: BLE001
            print('quit:', e)
        if L.PROC.poll() is None:
            os.killpg(L.PROC.pid, signal.SIGTERM); time.sleep(5)
            if L.PROC.poll() is None:
                os.killpg(L.PROC.pid, signal.SIGKILL)
        rep['passed'] = bool(L.checks) and all(c['passed'] for c in L.checks)
        (OUT / 'report.json').write_text(json.dumps(rep, indent=1, default=str))
        print('VRAM: baseline %s MiB, peak %s MiB, game ~%s MiB' % (vram.base, vram.peak, rep['vram']['gameDeltaMiB']))
        print('%s %d / %d' % ('PASSED' if rep['passed'] else 'FAILED', sum(c['passed'] for c in L.checks), len(L.checks)), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:  # noqa: BLE001
        import traceback; traceback.print_exc()
        ok(False, 'check script ran to the end', repr(e))
    sys.exit(0 if L.checks and all(c['passed'] for c in L.checks) else 1)
