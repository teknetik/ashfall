"""Sample stroke and fill colours (brightest quarter of a small box) in ours (night frame) and concept 2 at 1080p.

usage: python samples.py OURS_IMG C2A_1080_IMG
"""
import sys
import numpy as np
from PIL import Image

ours = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float64)
c2 = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(np.float64)

def core(im, x, y, w, h, q=0.75):
    b = im[y:y + h, x:x + w].reshape(-1, 3)
    L = 0.2126 * b[:, 0] + 0.7152 * b[:, 1] + 0.0722 * b[:, 2]
    sel = b[L >= np.quantile(L, q)]
    m = sel.mean(0)
    return "#%02x%02x%02x" % tuple(int(v) for v in m)

def width(im, x, y0, y1):
    col = im[y0:y1, x]
    L = 0.2126 * col[:, 0] + 0.7152 * col[:, 1] + 0.0722 * col[:, 2]
    thr = L.min() + 0.5 * (L.max() - L.min())
    return int((L >= thr).sum())

rows = [
    ("compass baseline", core(ours, 700, 36, 200, 16, 0.95), core(c2, 720, 40, 200, 12, 0.95)),
    ("compass label (W)", core(ours, 975, 8, 25, 22, 0.93), core(c2, 834, 16, 26, 16, 0.93)),
    ("vitals meter fill", core(ours, 362, 458, 110, 6, 0.6), core(c2, 416, 403, 40, 8, 0.6)),
    ("status box outline", core(ours, 1600, 12, 200, 3, 0.8), core(c2, 1680, 11, 120, 4, 0.8)),
    ("mission bracket [", core(ours, 62, 160, 8, 22, 0.8), core(c2, 63, 161, 8, 22, 0.8)),
]
print(f"{'element':22s} {'ours 20:30':10s} {'concept 2':10s}")
for r in rows:
    print(f"{r[0]:22s} {r[1]:10s} {r[2]:10s}")
print("baseline thickness (px over 50%): ours", width(ours, 800, 30, 50), " concept", width(c2, 800, 38, 56))
