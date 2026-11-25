"""Ink extent of lettering inside boxes, reported at 1080p.

  python ink.py IMAGE SCALE BOXES.json

BOXES.json: {name: [x0, y0, x1, y1, mode]} in IMAGE px (inclusive-exclusive). mode:
  light : luminance >= 140 and not sand (b >= r - 25)
  amber : r > b + 70 and r > 170 and g > 110
  cyan  : b > r + 30 and g > 120
  any   : luminance >= 140
Prints the ink box (x0, x1, top, bottom) in 1080p px (IMAGE px x SCALE), the ink height, and the mean colour of the
ink's brightest quarter (a stroke-core colour).
"""
import json
import sys

import numpy as np
from PIL import Image

img = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.int16)
scale = float(sys.argv[2])
boxes = json.load(open(sys.argv[3]))
for name, spec in boxes.items():
    x0, y0, x1, y1 = spec[:4]
    mode = spec[4] if len(spec) > 4 else 'light'
    c = img[y0:y1, x0:x1]
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if mode == 'amber':
        m = (r > b + 70) & (r > 170) & (g > 110)
    elif mode == 'cyan':
        m = (b > r + 30) & (g > 120)
    elif mode == 'any':
        m = lum >= 140
    else:
        m = (lum >= 140) & (b >= r - 25)
    rows = np.where(m.sum(axis=1) >= 1)[0]
    cols = np.where(m.sum(axis=0) >= 1)[0]
    if len(rows) == 0:
        print('%-26s none' % name)
        continue
    sel = c[m]
    l2 = lum[m]
    top = sel[l2 >= np.percentile(l2, 75)].mean(axis=0)
    hexc = '#%02x%02x%02x' % tuple(int(v) for v in top)
    print('%-26s x %7.1f..%7.1f  y %7.1f..%7.1f  ink h %5.1f  w %6.1f  core %s' % (
        name, (x0 + cols[0]) * scale, (x0 + cols[-1] + 1) * scale, (y0 + rows[0]) * scale,
        (y0 + rows[-1] + 1) * scale, (rows[-1] + 1 - rows[0]) * scale, (cols[-1] + 1 - cols[0]) * scale, hexc))
