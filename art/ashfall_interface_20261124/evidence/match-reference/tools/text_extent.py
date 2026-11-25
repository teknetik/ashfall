"""Measure lettering on a rectified workspace picture: for each named box (in workspace units), the extent of the
bright (or coloured) pixels inside it, as x0, x1, top, bottom in units and the ink height (cap height for capitals,
x-height plus ascenders for mixed case).

  python3 text_extent.py RECTIFIED.png SCALE BOXES.json OUT.json

RECTIFIED.png is a rectify.py output made with rulers off (pixels = units x SCALE). BOXES.json maps a name to
[x0, y0, x1, y1, mode]; mode 'bright' takes luminance >= 150, 'amber' takes red > blue + 60 and red > 150,
'cyan' takes blue > red + 40 and green > 140.
"""
import json
import sys

import numpy as np
from PIL import Image

img = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.int16)
scale = float(sys.argv[2])
boxes = json.load(open(sys.argv[3]))
out = {}
for name, spec in boxes.items():
    x0, y0, x1, y1 = [int(round(v * scale)) for v in spec[:4]]
    mode = spec[4] if len(spec) > 4 else 'bright'
    c = img[y0:y1, x0:x1]
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    if mode == 'amber':
        m = (r > b + 60) & (r > 150)
    elif mode == 'cyan':
        m = (b > r + 40) & (g > 140)
    else:
        m = (0.2126 * r + 0.7152 * g + 0.0722 * b) >= 150
    rows = np.where(m.sum(axis=1) >= max(1, int(scale)))[0]
    cols = np.where(m.sum(axis=0) >= 1)[0]
    if len(rows) == 0:
        out[name] = None
        continue
    top = (y0 + rows[0]) / scale
    bot = (y0 + rows[-1] + 1) / scale
    left = (x0 + cols[0]) / scale
    right = (x0 + cols[-1] + 1) / scale
    out[name] = {'x0': round(left, 1), 'x1': round(right, 1), 'top': round(top, 1), 'bottom': round(bot, 1),
                 'width': round(right - left, 1), 'ink': round(bot - top, 1)}
    print('%-28s x %6.1f..%6.1f  y %6.1f..%6.1f  w %6.1f  ink %5.1f' % (name, left, right, top, bot,
                                                                        right - left, bot - top))
json.dump(out, open(sys.argv[4], 'w'), indent=1)
