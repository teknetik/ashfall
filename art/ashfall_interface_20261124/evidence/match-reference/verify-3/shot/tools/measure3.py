"""verify-3 shot measurements from the integrated foundation run (one picture loaded at a time where possible).

usage: measure3.py RUN_DIR
"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageFilter

RUN = sys.argv[1]


def arr(name):
    return np.asarray(Image.open('%s/%s' % (RUN, name)).convert('RGB')).astype(np.int32)


def magenta(name):
    a = arr(name)
    return (a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] > 200)


out = {}

# --- arm mask extents (flat cover frames) ---
for tag in ('1300', '1300-armoured', '2030', '1300-720-bare', '1300-720-armoured'):
    try:
        m = magenta('cover-%s-arm.png' % tag)
    except FileNotFoundError:
        continue
    h, w = m.shape
    s = h / 1080.0
    cols = {}
    for x1080 in (300, 400, 500, 576, 650, 700, 768, 860, 900, 940, 1000, 1060, 1100):
        x = int(x1080 * s)
        ys = np.nonzero(m[:, x])[0]
        if len(ys):
            cols[x1080] = [int(ys.min() / s), int(ys.max() / s), round(len(ys) / s, 1)]
    out['cols-' + tag] = cols
    ys, xs = np.nonzero(m)
    out['bbox-' + tag] = [int(xs.min() / s), int(ys.min() / s), int(xs.max() / s), int(ys.max() / s), int(len(xs) / (s * s))]

# --- fan: beam on minus beam off at 13:00 and 20:30 ---
for hour in ('1300', '2030'):
    on = arr('beam-%s-normal-on.png' % hour)
    off = arr('beam-%s-normal-off1.png' % hour)
    add = on - off
    lum_add = (add[..., 1] + add[..., 2]) / 2.0
    lx, ly = 1005, 708
    bands = []
    for b in range(7):
        y0, y1 = ly - 15 * (b + 1), ly - 15 * b
        win = lum_add[y0:y1, lx - 45:lx + 46]
        onw = on[y0:y1, lx - 45:lx + 46]
        offw = off[y0:y1, lx - 45:lx + 46]
        # lateral extent of the added light in this band (columns whose mean rise > 8)
        row = lum_add[y0:y1, 850:1200].mean(axis=0)
        lit = np.nonzero(row > 8)[0]
        ext = [int(850 + lit.min()), int(850 + lit.max())] if len(lit) else None
        bands.append({'y': [y0, y1], 'meanRise': round(float(win.mean()), 1),
                      'onRGB': [round(float(v), 1) for v in onw.reshape(-1, 3).mean(axis=0)],
                      'offRGB': [round(float(v), 1) for v in offw.reshape(-1, 3).mean(axis=0)],
                      'GminusR_on': round(float((onw[..., 1] - onw[..., 0]).mean()), 1),
                      'litExtentX': ext})
    out['fan-' + hour] = bands

# --- arm colour against the ground (eroded mask) by day and night ---
m = magenta('cover-1300-arm.png')
mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9))
me = np.asarray(mi) > 0
for hour, frame, ground in (('1300', '1300-02-tab-first.png', 'cover-1300-noarm.png'),
                            ('2030', '2030-02-tab-first.png', 'cover-2030-noarm.png')):
    f = arr(frame)
    g = arr(ground)
    res = {}
    for part, (xa, xb) in (('forearm', (450, 930)), ('hand', (1120, 1440))):
        sel = me.copy()
        sel[:, :xa] = False
        sel[:, xb:] = False
        sel[:640, :] = False
        fr = f[sel].mean(axis=0)
        gr = g[sel].mean(axis=0)
        lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        res[part] = {'rgb': [round(float(v), 1) for v in fr], 'groundRGB': [round(float(v), 1) for v in gr],
                     'lum': round(float(lum(fr)), 1), 'groundLum': round(float(lum(gr)), 1),
                     'ratio': round(float(lum(fr) / max(lum(gr), 1)), 3),
                     'lumStd': round(float((0.2126 * f[sel][:, 0] + 0.7152 * f[sel][:, 1] + 0.0722 * f[sel][:, 2]).std()), 1)}
    out['colour-' + hour] = res

json.dump(out, sys.stdout, indent=1)
print()
