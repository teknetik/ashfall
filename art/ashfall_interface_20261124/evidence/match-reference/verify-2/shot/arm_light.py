"""Arm brightness and colour against the ground behind it.

Usage: arm_light.py COVER_ARM.png NOARM.png FRAME.png wrist_x [scale]
COVER_ARM: flat magenta arm (gives the mask). NOARM: the same view with the arm lowered (the ground behind).
FRAME: the shown frame with the arm (its pixels under the mask are the arm as seen).
Prints mean RGB and luminance (Rec. 709 on 0-255 sRGB values) of the forearm (mask left of wrist_x - 60 px, only
rows inside the frame's middle band, away from the HUD) and the hand (mask right of wrist_x + 30 px), the ground
behind each, and the ratio. Only pixels where FRAME and COVER agree on the arm silhouette are used (eroded mask).
"""
import sys

import numpy as np
from PIL import Image

cov = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float)
noarm = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(float)
frame = np.asarray(Image.open(sys.argv[3]).convert("RGB")).astype(float)
wx = float(sys.argv[4])
s = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
H, W, _ = cov.shape
m = (cov[..., 0] > 200) & (cov[..., 2] > 200) & (cov[..., 1] < 60)
# erode by 4 px so a little sway or the edge does not mix in the background
e = m.copy()
for dy in (-4, 0, 4):
    for dx in (-4, 0, 4):
        e &= np.roll(np.roll(m, dy, 0), dx, 1)
yy, xx = np.mgrid[0:H, 0:W]
fore = e & (xx < wx - 60 * s) & (xx > 300 * s) & (yy < 960 * s)
hand = e & (xx > wx + 30 * s) & (yy < 960 * s)


def lum(c):
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def ground_near(region):
    # ground: noarm frame pixels in a band just above the arm's region (outside the mask), same columns
    ys, xs = np.nonzero(region)
    x0, x1 = xs.min(), xs.max()
    y0 = ys.min()
    band = (~m) & (xx >= x0) & (xx <= x1) & (yy < y0) & (yy > y0 - 60 * s)
    return noarm[band]


for name, reg in (("forearm", fore), ("hand", hand)):
    a = frame[reg]
    behind = noarm[reg]
    near = ground_near(reg)
    la, lb, ln = lum(a).mean(), lum(behind).mean(), lum(near).mean()
    print(f"{name}: n={reg.sum()} arm RGB {a.mean(0).round(0)} lum {la:.1f} | ground behind (noarm) RGB {behind.mean(0).round(0)} lum {lb:.1f} ratio {la / lb:.3f} | ground just above lum {ln:.1f} ratio {la / ln:.3f}")
    # top 10 % brightest arm pixels (the lit side) and bottom 10 %
    L = lum(a)
    hi, lo = np.percentile(L, 90), np.percentile(L, 10)
    print(f"    arm lum p10 {lo:.1f} p50 {np.percentile(L, 50):.1f} p90 {hi:.1f}; RGB of top 10 % {a[L >= hi].mean(0).round(0)}")
