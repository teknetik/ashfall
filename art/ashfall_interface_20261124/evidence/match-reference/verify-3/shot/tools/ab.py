"""Arm A/B masks: forearm heights and the hand (mask right of x 1100, below y 640) bbox and area share.

usage: ab.py MASK_PNG...
"""
import sys

import numpy as np
from PIL import Image

for p in sys.argv[1:]:
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.int32)
    m = (a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] > 200)
    cols = []
    for x in (600, 700, 768, 860):
        ys = np.nonzero(m[:, x])[0]
        cols.append('%d:%d-%d(%d)' % (x, ys.min(), ys.max(), len(ys)) if len(ys) else '%d:-' % x)
    hm = m.copy()
    hm[:, :1110] = False
    hm[:640, :] = False
    ys, xs = np.nonzero(hm)
    print(p.rsplit('/', 1)[-1], ' '.join(cols), 'hand bbox', [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
          'area %.4f' % (len(xs) / float(m.size)))
