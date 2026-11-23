"""Free-ground search for the burn-zone pockets, on the CURRENT saved scene (survey.json from the pass's `survey` step).

  uv run --offline --with numpy python site_search.py

Do not use an earlier pass's own survey here: it predates what that pass installed (22 Nov 2026: it hid the variety
pass's outcrops under the first Bloomworks site).
"""
import sys, json, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
R = H.parents[1]
sys.path.insert(0, str(R / 'art/berms_variety_20261120'))
import bv_common as b
F = b.Field()
S = json.loads((H / 'survey.json').read_text())
L = json.loads((H / 'layout.json').read_text())
marks = np.array([(m['at'][0], m['at'][2]) for m in S['markers']])
solid = [s for s in S['solids'] if s['kind'] == 'collider']
lo = np.array([(s['min'][0], s['min'][2]) for s in solid]); hi = np.array([(s['max'][0], s['max'][2]) for s in solid])
sites = b.sites()
segs = [(a, c) for r in b.routes() for a, c in zip(r[:-1], r[1:])]
gate = (-60, 0)
for z in L['zones']:
    r = z['radius']; near = z['id'] == 'cinderline'; cx, cz = z['centre']; found = []
    for x in range(-535, -108, 2):
        for zz in range(-200, 186, 2):
            g = math.dist((x, zz), gate)
            if (g > 175) if near else (g < 220): continue
            dm = float(np.hypot(marks[:, 0] - x, marks[:, 1] - zz).min())
            if dm < r + 2: continue
            ds = min(math.dist(s['centre'], (x, zz)) for s in sites)
            if ds < r + 18: continue
            gx, gz = np.meshgrid(np.linspace(x - r, x + r, 15), np.linspace(zz - r, zz + r, 15))
            keep = np.hypot(gx - x, gz - zz) <= r
            j, i = [np.rint(v).astype(int) for v in F.ij(gx[keep], gz[keep])]
            if not (F.d_in[j, i] > 4).all(): continue
            h = F.ground(gx[keep], gz[keep]); rel = float(h.max() - h.min())
            if rel > 4.5: continue
            p = np.array((x, zz))
            gap = np.hypot(*np.maximum(np.maximum(lo - p, p - hi), 0).T)
            hit = np.flatnonzero(gap < r)
            depth = float(np.maximum(r - gap[hit], 0).sum())
            dr = min(b.seg_dist(x, zz, *a, *c) for a, c in segs)
            moved = math.dist((x, zz), (cx, cz))
            score = depth * 3 + rel * 4 + (g - 85 if near else 0) * .25 + moved * .12 + max(0, r - dr) * 1.5
            found.append((round(score, 1), x, zz, dict(gate=round(g), relief=round(rel, 1), marker=round(dm), site=round(ds), trail=round(dr), moved=round(moved),
                          hits=['/'.join(solid[k]['path'].split('/')[-3:]) + f' {gap[k]:.0f}m' for k in hit][:4])))
    print('==', z['id'], 'now', z['centre'], 'radius', r, 'candidates', len(found))
    shown = []
    for f in sorted(found, key=lambda f: f[0]):
        if all(math.dist(f[1:3], q[1:3]) > 16 for q in shown):
            shown.append(f); print(*f)
        if len(shown) >= 10: break
