"""Lateral profile of the added beam light (on - off, mean of G and B) along rows above the light edge.

usage: fanprofile.py RUN_DIR HOUR
"""
import sys

import numpy as np
from PIL import Image

run, hour = sys.argv[1], sys.argv[2]
on = np.asarray(Image.open('%s/beam-%s-normal-on.png' % (run, hour)).convert('RGB')).astype(np.int32)
off = np.asarray(Image.open('%s/beam-%s-normal-off1.png' % (run, hour)).convert('RGB')).astype(np.int32)
add = ((on[..., 1] - off[..., 1]) + (on[..., 2] - off[..., 2])) / 2.0
for y in (700, 685, 670, 655, 640, 630):
    row = add[y - 2:y + 3, :].mean(axis=0)
    xs = list(range(890, 1130, 10))
    vals = ['%d:%d' % (x, int(round(row[x - 3:x + 4].mean()))) for x in xs]
    # cone design edges at this row (left side (967,711)-(924,618); right side (1042,704)-(1123,652))
    tl = (y - 711) / (618 - 711.0)
    left = 967 + (924 - 967) * tl
    tr = (y - 704) / (652 - 704.0)
    right = 1042 + (1123 - 1042) * tr if tr <= 1 else None
    print('y %d  cone x %.0f-%s' % (y, left, '%.0f' % right if right else '-'))
    print('   ' + ' '.join(vals))
