"""Overdraw per effect, from the preview simulation: particle quad pixels at 1920x1080, in screens.

The worst close view is each effect at 3 m, so it also shows what the screen-size caps let through.
"""
import sys
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
import preview as P

lines = ['effect         particles  screens_at_12m  screens_at_3m']
for name, e in P.SPEC['effects'].items():
    if not e['layers']:
        lines.append('%-14s volume     one full-screen pass at most: 4 depth, 2 noise, 1 colour fetch' % name)
        continue
    count, cover = 0, [0.0, 0.0]
    at = 5.0 if e.get('loop') else .3
    for s in e['layers']:
        st = P.simulate(e, s, at, np.random.default_rng(3))
        if st is None:
            continue
        count += len(st['p'])
        lo, hi = s.get('screen', [0, .6])
        for j, distance in enumerate((12.0, 3.0)):
            z = distance + st['p'][:, 2]
            ok = z > .5
            k = P.FOCAL / np.maximum(z, .5)
            h = np.clip(st['size'] * k, lo * P.H, hi * P.H)
            w = h
            if 'stretch' in s:
                w = (st['size'] * s['stretch'][1] + np.linalg.norm(st['v'], axis=1) * s['stretch'][0]) * k
            cover[j] += float((np.minimum(w, P.W) * np.minimum(h, P.H) * ok).sum()) / (P.W * P.H)
    lines.append('%-14s %9d %15.2f %14.2f' % (name, count, cover[0], cover[1]))
(D / 'review/overdraw.txt').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))
