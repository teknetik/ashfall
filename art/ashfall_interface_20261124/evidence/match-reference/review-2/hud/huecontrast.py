"""Contrast of coloured lettering: glyph pixels picked by hue distance to a target colour, background = the rest.

usage: python huecontrast.py IMG X Y W H HEX [label]
"""
import sys
import numpy as np
from PIL import Image

def rel(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]

def hexc(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float64)
x, y, w, h = map(int, sys.argv[2:6])
t = sys.argv[6].lstrip("#")
target = np.array([int(t[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)
label = sys.argv[7] if len(sys.argv) > 7 else ""
box = im[y:y + h, x:x + w].reshape(-1, 3)
d = np.linalg.norm(box - target, axis=1)
glyph = box[d < np.percentile(d, 8)]
rest = box[d > np.percentile(d, 50)]
core = glyph.mean(0)
L = 0.2126 * rest[:, 0] + 0.7152 * rest[:, 1] + 0.0722 * rest[:, 2]
med = rest[np.argsort(L)[len(L) // 2]]
p95 = rest[np.argsort(L)[int(len(L) * 0.95)]]
def cr(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)
print(f"{label:24s} glyph {hexc(core)} bg med {hexc(med)} {cr(rel(core), rel(med)):.2f}:1  bg p95 {hexc(p95)} {cr(rel(core), rel(p95)):.2f}:1")
