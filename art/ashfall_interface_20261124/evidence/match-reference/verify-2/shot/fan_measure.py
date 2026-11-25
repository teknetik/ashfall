"""Measure the fan: frame with the beam on against the same frame with it off.

Usage: fan_measure.py ON.png OFF.png lightx lighty OUT.png [scale]
Prints, per 15 px band above the light edge (rows y-15k .. y-15(k+1), x within +-90 of the light), the mean RGB of the
frame with the beam, without it, the added RGB, the share of pixels that clip (all channels >= 250) and the added
chroma (how cyan the addition is: G+B minus 2R, halved). Writes a 3x crop: on | off | added x3.
"""
import sys

import numpy as np
from PIL import Image

on = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float)
off = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(float)
lx, ly = int(sys.argv[3]), int(sys.argv[4])
out = sys.argv[5]
s = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
band = int(round(15 * s))
half = int(round(90 * s))
for k in range(7):
    y1 = ly - k * band
    y0 = y1 - band
    a = on[y0:y1, lx - half:lx + half].reshape(-1, 3)
    b = off[y0:y1, lx - half:lx + half].reshape(-1, 3)
    d = a - b
    lit = (d.sum(1) > 15)
    clip = (a >= 250).all(1).mean()
    ad = d[lit].mean(0) if lit.any() else np.zeros(3)
    print(f"band {k} y {y0}-{y1}: on {a.mean(0).round(0)} off {b.mean(0).round(0)} added(lit) {ad.round(0)} lit {lit.mean():.2f} clip {clip:.3f} cyanness {((ad[1] + ad[2]) / 2 - ad[0]):.0f}")

x0, x1 = lx - int(160 * s), lx + int(200 * s)
y0, y1 = ly - int(140 * s), ly + int(40 * s)
A = on[y0:y1, x0:x1]
B = off[y0:y1, x0:x1]
D = np.clip((A - B) * 3, 0, 255)
row = np.concatenate([A, np.full((A.shape[0], 4, 3), 30), B, np.full((A.shape[0], 4, 3), 30), D], 1).astype(np.uint8)
im = Image.fromarray(row)
im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
im.save(out)
print(out, im.size)
