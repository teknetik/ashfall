"""Print RGB and the teal score at given points:  sample.py KEY x,y [x,y ...]  (5 x 5 median)."""
import sys
import numpy as np
from common import load

a = load(sys.argv[1]).astype(np.float32)
for s in sys.argv[2:]:
    x, y = map(int, s.split(','))
    p = np.median(a[y - 2:y + 3, x - 2:x + 3].reshape(-1, 3), 0)
    print(s, p.astype(int).tolist(), 'S', round(float((p[1] + p[2]) / 2 - p[0]), 1))
