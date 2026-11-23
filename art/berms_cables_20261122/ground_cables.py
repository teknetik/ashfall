#!/usr/bin/env python3
"""The floating DP_Cables at four Berms sites, laid on the ground (22 Nov 2026, Carl: "Yes ground all four").

Each strand keeps its plan shape. Where one stood up in the air, its length lies in a slack loop at that spot.

  heavy.sh uv run --offline --with numpy --with pillow python ground_cables.py
      -> Art/OuterBermsDepot/Structures/DP_CablesGrounded_<id>.glb, cables.json, work/plan.png
"""
import sys, json, math, heapq
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parent; R = H.parents[1]
sys.path.insert(0, str(R / 'art/wash_crane_20261122'))
import collapse as C
from survey_cables import SITES
RADIUS = .05
SOURCE = C.DEPOT / 'Structures/DP_Cables.glb'

def centreline(part):
    """Walk the tube from one end: the middle of each 0.3 m of surface distance is a point on its centreline."""
    v = part['a']['POSITION']; _, first, w = np.unique(np.round(v / .002).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    w = w.ravel(); p = v[first]; edges = [[] for _ in p]
    for a, b, c in w[part['f']]:
        for i, j in ((a, b), (b, c), (c, a)):
            d = float(np.linalg.norm(p[i] - p[j])); edges[i].append((j, d)); edges[j].append((i, d))
    def dist(s):
        out = np.full(len(p), np.inf); out[s] = 0; q = [(0.0, s)]
        while q:
            d, i = heapq.heappop(q)
            if d > out[i]: continue
            for j, e in edges[i]:
                if d + e < out[j]: out[j] = d + e; heapq.heappush(q, (d + e, j))
        out[~np.isfinite(out)] = 0; return out
    d = dist(int(dist(0).argmax())); bins = np.minimum((d / .3).astype(int), int(d.max() / .3))
    return np.array([p[bins == i].mean(0) for i in range(bins.max() + 1) if (bins == i).any()])

def strands():
    out = []
    for prim in C.load(SOURCE)['LOD0']:
        for part in C.parts(prim):
            line = centreline(part); flat = [line[0][[0, 2]]]; rise = 0.0; where = None
            for a, b in zip(line[:-1], line[1:]):
                step = b - a
                if abs(step[1]) > np.hypot(step[0], step[2]) * 1.5:          # a riser: in plan it is one point
                    rise += abs(step[1]); where = b[[0, 2]] if where is None or b[1] < 1 else where
                elif np.linalg.norm(b[[0, 2]] - flat[-1]) > .22: flat.append(b[[0, 2]])
            if np.linalg.norm(line[-1][[0, 2]] - flat[-1]) > .05: flat.append(line[-1][[0, 2]])
            if len(flat) > 1: out.append(flat)
            if rise > 1.5:   # what hung is slack on the ground now
                t = np.linspace(0, 1, 15); a = t * math.tau * 1.4
                out.append([where + np.array([math.cos(x) * (.25 + .4 * u), math.sin(x) * (.33 + .5 * u)]) for x, u in zip(a, t)])
    return out

def main():
    lines = strands(); sites = []; sheet = Image.new('RGB', (1000, 1000), (205, 164, 112)); d = ImageDraw.Draw(sheet); worst = 0.0
    out = Path(__import__('os').environ.get('CABLES_OUT', C.DEPOT / 'Structures'))
    for n, (name, (at, (qy, qw))) in enumerate(SITES.items()):
        at = np.array(at); M = C.yaw(math.degrees(2 * math.atan2(qy, qw))); sid = name.lower().replace(' ', '_'); levels = {}
        ways = [[(np.array([p[0], 0, p[1]]) @ M.T)[[0, 2]] + at[[0, 2]] for p in line] for line in lines]
        for lod, sides in (('LOD0', 8), ('LOD1', 4)):
            items = [C.lay(w, RADIUS, sides) for w in ways]
            for p in items:
                v = p['a']['POSITION']; g = v[:, 1] - C.ground(v[:, 0], v[:, 2]); worst = max(worst, float(g.max()))
                p['a'] = dict(p['a'], POSITION=v - at); p['mat'] = 'WG_Rubber'
            levels[lod] = C.merge(items)
        path = out / f'DP_CablesGrounded_{sid}.glb'; C.save(path, levels)
        sites.append(dict(id=sid, name=name, at=at.tolist(), model=f'Assets/AthenHill/Art/OuterBermsDepot/Structures/{path.name}',
                          triangles={k: int(sum(len(p['f']) for p in v)) for k, v in levels.items()}))
        ox, oy = 250 + 500 * (n % 2), 250 + 500 * (n // 2); d.text((ox - 240, oy - 240), name, fill=(0, 0, 0))
        for w in ways: d.line([(ox + (p[0] - at[0]) * 22, oy - (p[1] - at[2]) * 22) for p in w], fill=(25, 25, 25), width=3)
    sheet.save(H / 'work/plan.png')
    (H / 'cables.json').write_text(json.dumps(dict(radius=RADIUS, highestAboveGround=round(worst, 3), sites=sites), indent=1))
    print('strands per site', len(lines), 'highest point above ground', round(worst, 3), 'm', [s['triangles'] for s in sites])
    return 1 if worst > .2 else 0

if __name__ == '__main__': sys.exit(main())
