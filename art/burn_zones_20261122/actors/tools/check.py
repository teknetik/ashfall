"""Offline twin of BurnActorsBuilder20261122.Verify on the shipped files, plus what Unity cannot see: planted-foot
speed against the stride speed, the skin's worst stretch and the tangent handedness.
uv run --with numpy python check.py [root]  (default build/out/Actors; also writes check.json there)"""
import sys, json
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Shipped, CLIPS, OUT
from anim import qrot, norm

H = Path(__file__).resolve().parents[1]
root = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
LOOPS = ('idle', 'aim', 'walk', 'run', 'strafe_left', 'strafe_right')
KEY = dict(CinderHound='hound', ScavengerGun='gun', ScavengerBlade='blade')
problems, report, actors = [], {}, {}
for name, clips in CLIPS.items():
    s = Shipped(name, root)
    r, K = s.rig, s.rig.ix
    src = json.loads((H / f'build/{KEY[name]}/clips.json').read_text())
    dog = name == 'CinderHound'
    speed = dict(walk=src['walk']['speed'], run=src['run']['speed']) if dog else src['speed']
    impact = src['attack']['impact'] if dog else src['impact']
    actors[name] = dict(walkStride=round(speed['walk'], 3), runStride=round(speed['run'], 3), attackImpact=round(impact, 4))
    rec = report[name] = dict(tris=[len(l['I']) for l in s.lod], props={p['node']: len(p['I']) for p in s.props}, bones=r.N, clips={}, **actors[name])
    L = s.lod[1]
    P0 = L['P']
    a, b = L['I'].ravel(), np.roll(L['I'], -1, 1).ravel()
    e0 = np.linalg.norm(P0[a] - P0[b], axis=1)
    feet = [f'{x}{y}ToeBase' for x in ('Left', 'Right') for y in ('Front', 'Hind')] if dog else ['LeftFoot', 'RightFoot']
    for c in clips:
        _, q, t, fps = s.clip(c)
        wq, wp = r.fk(q, t)
        out = dict(seconds=round((len(q) - 1) / fps, 3), fps=fps, keys=len(q))
        lows, stretch = [], 0
        V = []
        for f in range(len(q)):
            v = r.skin(q[f], t[f], L['P'], L['J'], L['W'])
            V.append(v if c in ('walk', 'run', 'strafe_left', 'strafe_right') else None)
            lows.append(v[:, 1].min())
            if f % 3 == 0:
                stretch = max(stretch, float((np.linalg.norm(v[a] - v[b], axis=1) - e0).max()))
        out.update(lowest=round(float(min(lows)), 3), worst_stretch=round(stretch, 3))
        if min(lows) < -.08 or min(lows) > .05:
            problems.append(f'{name}/{c}: lowest {min(lows):.3f}')
        if c in LOOPS:
            seam = float(np.linalg.norm(wp[0] - wp[-1], axis=1).max())
            out['seam'] = round(seam, 4)
            if seam > .01:
                problems.append(f'{name}/{c}: seam {seam:.3f}')
        if V[0] is not None:
            d = np.array([1., 0, 0]) if c == 'strafe_left' else np.array([-1., 0, 0]) if c == 'strafe_right' else np.array([0, 0, 1.])
            v_ = speed['walk'] if c.startswith('strafe') else speed[c]
            errs = []
            for foot in feet:
                i = K[foot]
                own = np.isin(L['J'][:, 0], [i] + r.kids[i])
                low = np.array([v[own, 1].min() for v in V])
                back = -np.diff(wp[:, i] @ d) * fps
                on = (low[:-1] < .012) & (low[1:] < .012) & (back > .5 * v_)
                if on.any():
                    errs.append(float(np.median(np.abs(back[on] - v_) / v_)))
            out['planted_speed_error'] = round(max(errs), 3) if errs else None
        rec['clips'][c] = out
    _, q, t, _ = s.clip('idle')
    v = r.skin(q[0], t[0], s.lod[0]['P'], s.lod[0]['J'], s.lod[0]['W'])
    rec['idle_size'] = np.ptp(v, 0).round(3).tolist()
    tall, length = np.ptp(v[:, 1]), np.ptp(v[:, 2])
    if dog and not (.68 < tall < .95 and 1.1 < length < 1.75):
        problems.append(f'{name}: size {tall:.2f} x {length:.2f}')
    if not dog:
        if not 1.4 < tall < 1.9:
            problems.append(f'{name}: height {tall:.2f}')
        wq, wp = r.fk(q[0], t[0])
        w = K['Weapon']
        rec['weapon_to_right_hand'] = round(float(np.linalg.norm(wp[w] - wp[K['RightHand']])), 3)
        reach = qrot(wq[w] * np.array([-1, -1, -1, 1]), wp[K['LeftHand']] - wp[w])[2]
        rec['left_hand_along_weapon'] = round(float(reach), 3)
        if rec['weapon_to_right_hand'] > .14 or not 0 < reach < .45:
            problems.append(f'{name}: grip {rec["weapon_to_right_hand"]} / {reach:.2f}')
    if name == 'ScavengerGun':
        _, q, t, _ = s.clip('aim')
        wq, wp = r.fk(q[0], t[0])
        rec['aim_forward'] = qrot(wq[K['Weapon']], np.array([0, 0, 1.])).round(4).tolist()
        rec['muzzle_at_aim'] = (wp[K['Weapon']] + qrot(wq[K['Weapon']], np.array([0, .062, .758]))).round(3).tolist()
    # glTF: cross(N, T) * w points up the image, i.e. toward -V
    d = s.lod[0]
    p, u = d['P'][d['I']], d['UV'][d['I']]
    e1, e2, d1, d2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    ok = np.abs(det) > 1e-10
    dPdv = (e2 * d1[:, :1] - e1 * d2[:, :1])[ok] / det[ok][:, None]
    k = d['I'][ok, 0]
    agree = float((((np.cross(d['N'][k], d['T'][k, :3]) * d['T'][k, 3:]) * -dPdv).sum(1) > 0).mean())
    rec['tangent_handedness_agreement'] = round(agree, 4)
    if agree < .97:
        problems.append(f'{name}: tangent handedness {agree:.3f}')
(root / 'actors.json' if root == OUT else H / 'build/actors_installed.json').write_text(json.dumps(actors, indent=1) + '\n')
(H / 'check.json').write_text(json.dumps(dict(root=str(root), problems=problems, actors=report), indent=1) + '\n')
print('CHECK', 'OK' if not problems else problems)
for n, rec in report.items():
    print(n, {k: v for k, v in rec.items() if k != 'clips'})
    for c, o in rec['clips'].items():
        print('  ', c, o)
