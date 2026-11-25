"""Median colour (sRGB as stored) of boxes given in panel fractions on rectified images.

  python3 sample.py IMG u0,v0,u1,v1[:label] ...
"""
import sys

from PIL import Image


def median(vals):
    s = sorted(vals)
    return s[len(s) // 2]


im = Image.open(sys.argv[1]).convert('RGB')
for spec in sys.argv[2:]:
    box, _, label = spec.partition(':')
    u0, v0, u1, v1 = map(float, box.split(','))
    c = im.crop((int(u0 * im.width), int(v0 * im.height), int(u1 * im.width), int(v1 * im.height)))
    px = list(c.getdata())
    r = median([p[0] for p in px]); g = median([p[1] for p in px]); b = median([p[2] for p in px])
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    print('%-28s #%02x%02x%02x  luma %.0f' % (label or box, r, g, b, lum))
