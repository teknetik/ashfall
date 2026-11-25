"""Isolated black specks in a capture: pixels that are exactly (0, 0, 0) while the median of their 5x5 neighbourhood is
lit (luminance > 30). Unity writes a NaN or infinite colour as black when no post-processing touches the frame; a grade
with bloom or TAA spreads such pixels into blotches. One picture at a time.

  uv run --offline --with pillow --with numpy python tools/specks.py FRAME.png [...]
"""
import json
import sys

import numpy as np
from PIL import Image

out = {}
for path in sys.argv[1:]:
    with Image.open(path) as im:
        a = np.asarray(im.convert('RGB'), dtype=np.int16)
    black = (a.max(2) == 0)
    lum = (a[..., 0] * 54 + a[..., 1] * 183 + a[..., 2] * 19) >> 8
    H, W = lum.shape
    pad = np.pad(lum, 2, mode='edge')
    stack = np.stack([pad[dy:dy + H, dx:dx + W] for dy in range(5) for dx in range(5)])
    med = np.median(stack, 0)
    specks = black & (med > 30)
    ys, xs = np.nonzero(specks)
    out[path.split('/')[-1]] = dict(specks=int(specks.sum()), black=int(black.sum()),
                                    examples=[[int(x), int(y)] for x, y in list(zip(xs, ys))[:6]])
    del a, lum, pad, stack, med
print(json.dumps(out, indent=1))
