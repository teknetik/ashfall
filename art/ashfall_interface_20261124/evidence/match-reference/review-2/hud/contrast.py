"""Glyph-vs-background contrast for light lettering.

For a box around one line of light lettering: the glyph core is the mean of the brightest 6 % of pixels by luma; the
background is taken from a band of rows just outside the box (above and below, same columns), and reported as its
median and its 95th percentile (the brightest sand behind). WCAG contrast ratio of core against each.

usage: python contrast.py IMG X Y W H [label] [band]
"""
import sys
import numpy as np
from PIL import Image

def rel(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]

def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float64)
x, y, w, h = map(int, sys.argv[2:6])
label = sys.argv[6] if len(sys.argv) > 6 else ""
band = int(sys.argv[7]) if len(sys.argv) > 7 else 4
box = im[y:y + h, x:x + w].reshape(-1, 3)
L = luma(box)
k = max(1, int(len(L) * 0.06))
core = box[np.argsort(L)[-k:]].mean(0)
bgpix = np.concatenate([im[max(0, y - band - 1):y - 1, x:x + w].reshape(-1, 3),
                        im[y + h + 1:y + h + 1 + band, x:x + w].reshape(-1, 3)])
# glyph-free pixels inside the box too: the darkest 40 % (background between strokes)
inner = box[np.argsort(L)[: int(len(L) * 0.4)]]
allbg = np.concatenate([bgpix, inner])
Lb = luma(allbg)
med = allbg[np.argsort(Lb)[len(Lb) // 2]]
p95 = allbg[np.argsort(Lb)[int(len(Lb) * 0.95)]]
rc = rel(core)
def cr(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)
print(f"{label:28s} core {hexc(core)}  bg med {hexc(med)} ({cr(rc, rel(med)):.2f}:1)  bg p95 {hexc(p95)} ({cr(rc, rel(p95)):.2f}:1)")
