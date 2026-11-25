"""Mean RGB of boxes in a frame (1080p coordinates; frames of other sizes are resampled).

usage: sample.py IMG x0,y0,x1,y1 [x0,y0,x1,y1 ...]
"""
import sys

import numpy as np
from PIL import Image

im = Image.open(sys.argv[1]).convert('RGB')
if im.size != (1920, 1080):
    im = im.resize((1920, 1080), Image.LANCZOS)
a = np.asarray(im).astype(np.float64)
for b in sys.argv[2:]:
    x0, y0, x1, y1 = (int(v) for v in b.split(','))
    c = a[y0:y1, x0:x1].reshape(-1, 3).mean(axis=0)
    print(b, np.round(c, 1), 'G-R %.1f' % (c[1] - c[0]))
