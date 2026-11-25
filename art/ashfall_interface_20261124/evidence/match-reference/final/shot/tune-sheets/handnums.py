"""Hand numbers from a flat-magenta frame: handnums.py RUN NAME. Uses report.json's variant row for the wrist viewport and
the light; hand = magenta pixels right of wrist x + 0.01 W, below 0.35 H, outside the panel (y > outline is not needed:
the hand is below it). Prints T13-like top vs light, T19 numbers and the hotbar slot overlap (slot boxes from the layout)."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

run = Path(sys.argv[1])
rep = json.loads((run.parent / 'report.json').read_text())
for name in sys.argv[2:]:
    row = rep['variants'].get(name) or {}
    A = np.asarray(Image.open(run / (name + '.png')).convert('RGB')).astype(int)
    H, W = A.shape[:2]
    m = (A[..., 0] > 200) & (A[..., 1] < 70) & (A[..., 2] > 200)
    wv = row.get('wrist')
    wx, wy = wv[0] * W, (1 - wv[1]) * H
    light = row.get('light')
    ly = light[1] * H
    x0 = int(wx + .01 * W)
    hm = m.copy()
    hm[:, :x0] = False
    hm[:int(.35 * H), :] = False
    ys, xs = np.nonzero(hm)
    top, bottom = ys.min(), ys.max()
    far = max(math.hypot(x - wx, y - wy) for x, y in zip(xs[::7], ys[::7]))
    lay = json.loads((run / (name + '-layout.json')).read_text())
    hits = {}
    for e in lay['elements']:
        n = e.get('name') or ''
        if n.startswith('slot') and n[4:].isdigit() and e.get('panel') != 'anchor' and e.get('visible'):
            b = e['bounds']
            sub = hm[int(b[1]):int(b[1] + b[3]), int(b[0]):int(b[0] + b[2])]
            if sub.sum():
                hits[n] = int(sub.sum())
    print('%s: area %.4f, top %d (%.1f px above light %.0f), bottom %d = %.3f H, height %.3f H, far %.3f H, x %d-%d, hotbar %s' % (
        name, hm.sum() / (W * H), top, ly - top, ly, bottom, bottom / H, (bottom - top) / H, far / H, xs.min(), xs.max(), hits))
