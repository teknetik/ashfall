"""Forearm luminance against the ground just above it, like for like in our frame and in concept 3.

usage: armlum.py OURS_FRAME OURS_MASK C3
Ours: the forearm is the eroded flat mask between x 620 and 840; concept 3: a polygon inside its bare forearm
(read off a gridded crop) over the same x range. Ground: the band 40-80 px above each forearm's top edge.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def load(p):
    im = Image.open(p).convert('RGB')
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.LANCZOS)
    return np.asarray(im).astype(np.float64)


ours = load(sys.argv[1])
a = np.asarray(Image.open(sys.argv[2]).convert('RGB')).astype(np.int32)
m = (a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] > 200)
me = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7))) > 0
sel = me.copy()
sel[:, :620] = False
sel[:, 840:] = False
g = np.zeros_like(sel)
for x in range(620, 840):
    ys = np.nonzero(m[:, x])[0]
    if len(ys):
        g[max(0, ys.min() - 80):ys.min() - 40, x] = True
L = lum(ours)
print('ours  forearm lum %.1f  ground-above %.1f  ratio %.3f  arm RGB %s  p10/p90 %.0f/%.0f' % (
    L[sel].mean(), L[g].mean(), L[sel].mean() / L[g].mean(), np.round(ours[sel].mean(axis=0), 1),
    np.percentile(L[sel], 10), np.percentile(L[sel], 90)))

c3 = load(sys.argv[3])
poly = [(620, 800), (840, 770), (840, 905), (620, 945)]
pm = Image.new('L', (1920, 1080), 0)
ImageDraw.Draw(pm).polygon(poly, fill=255)
pm = np.asarray(pm) > 0
gm = Image.new('L', (1920, 1080), 0)
ImageDraw.Draw(gm).polygon([(620, 720), (840, 690), (840, 730), (620, 760)], fill=255)
gm = np.asarray(gm) > 0
L3 = lum(c3)
print('c3    forearm lum %.1f  ground-above %.1f  ratio %.3f  arm RGB %s  p10/p90 %.0f/%.0f' % (
    L3[pm].mean(), L3[gm].mean(), L3[pm].mean() / L3[gm].mean(), np.round(c3[pm].mean(axis=0), 1),
    np.percentile(L3[pm], 10), np.percentile(L3[pm], 90)))
