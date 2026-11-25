"""Top and bottom of the flat arm mask at given columns (1080p coordinates).

usage: cols.py MASK_PNG x0 x1 step
"""
import sys

import numpy as np
from PIL import Image

a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.int32)
m = (a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] > 200)
s = m.shape[0] / 1080.0
for x in range(int(sys.argv[2]), int(sys.argv[3]) + 1, int(sys.argv[4])):
    ys = np.nonzero(m[:, int(x * s)])[0]
    if len(ys):
        # runs of the mask in this column
        runs, start = [], ys[0]
        for p, q in zip(ys, ys[1:]):
            if q != p + 1:
                runs.append((start, p))
                start = q
        runs.append((start, ys[-1]))
        print(x, ' '.join('%d-%d' % (r0 / s, r1 / s) for r0, r1 in runs))
    else:
        print(x, '-')
