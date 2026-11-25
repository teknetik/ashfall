"""Luminance profiles and samples for the HUD review.

usage:
  python lum.py prof IMG Y0 Y1 [step]     mean relative luminance (0-255 sRGB-ish luma) in columns, rows Y0..Y1
  python lum.py box IMG X Y W H           mean / p95 / max luma and mean colour in the box
  python lum.py text IMG X Y W H          text contrast: brightest 5 % (glyph core) vs darkest-free background estimate
"""
import sys
import numpy as np
from PIL import Image

def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.float64)

def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]

def rel(c):
    c = c / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]

def wcag(l1, l2):
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)

a = sys.argv[1]
im = load(sys.argv[2])
if a == "prof":
    y0, y1 = int(sys.argv[3]), int(sys.argv[4])
    step = int(sys.argv[5]) if len(sys.argv) > 5 else 40
    L = luma(im[y0:y1])
    for x in range(0, im.shape[1], step):
        print(f"x {x:4d}-{x+step:4d}: {L[:, x:x+step].mean():6.1f}")
elif a == "box":
    x, y, w, h = map(int, sys.argv[3:7])
    sub = im[y:y + h, x:x + w]
    L = luma(sub)
    m = sub.reshape(-1, 3).mean(0)
    print(f"mean luma {L.mean():.1f}  p05 {np.percentile(L,5):.1f}  p95 {np.percentile(L,95):.1f}  max {L.max():.1f}  "
          f"mean #{int(m[0]):02x}{int(m[1]):02x}{int(m[2]):02x}")
elif a == "text":
    x, y, w, h = map(int, sys.argv[3:7])
    sub = im[y:y + h, x:x + w].reshape(-1, 3)
    L = luma(sub)
    order = np.argsort(L)
    n = len(L)
    core = sub[order[int(n * 0.95):]].mean(0)
    # background: the brightest non-glyph pixels are what matters over sand; take the 60-80th percentile band of
    # pixels whose luma is below the glyph threshold, and also report the brightest background estimate.
    thr = np.percentile(L, 85)
    bg = sub[L < thr]
    Lbg = luma(bg)
    bg_med = bg[np.argsort(Lbg)[len(Lbg) // 2]]
    bg_hi = bg[np.argsort(Lbg)[int(len(Lbg) * 0.95)]]
    rc = rel(core[None, :])[0]
    print(f"core #{int(core[0]):02x}{int(core[1]):02x}{int(core[2]):02x} "
          f"bg median #{int(bg_med[0]):02x}{int(bg_med[1]):02x}{int(bg_med[2]):02x} "
          f"bg p95 #{int(bg_hi[0]):02x}{int(bg_hi[1]):02x}{int(bg_hi[2]):02x}  "
          f"contrast vs median {wcag(rc, rel(bg_med[None, :])[0]):.2f}  vs p95 {wcag(rc, rel(bg_hi[None, :])[0]):.2f}")
