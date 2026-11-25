"""Tone and sharpness statistics, to compare key-art candidates with the concepts.

Usage: uv run --with pillow --with numpy python tone_stats.py IMAGE [IMAGE ...]
Prints luminance percentiles (0-255, Rec. 709 on sRGB values), the share of near-black pixels (< 12) and an
edge-energy figure: the mean absolute Laplacian of luminance after scaling the image to 1670 px wide, so images of
different sizes compare. For the concepts only the world (the middle band without HUD) is measured when --world is
given before them.
"""
import sys
import numpy as np
from PIL import Image

WORLD = (0.22, 0.12, 0.50, 0.62)  # concept crop that is mostly world (x0, y0, x1, y1)


def stats(path, world=False):
    im = Image.open(path).convert('RGB')
    if im.width != 1670:
        im = im.resize((1670, round(im.height * 1670 / im.width)), Image.LANCZOS)
    if world:
        w, h = im.size
        im = im.crop((round(WORLD[0] * w), round(WORLD[1] * h), round(WORLD[2] * w), round(WORLD[3] * h)))
    a = np.asarray(im).astype(np.float32)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    p = np.percentile(lum, [2, 10, 50, 90, 98, 99.5])
    lap = np.abs(4 * lum[1:-1, 1:-1] - lum[:-2, 1:-1] - lum[2:, 1:-1] - lum[1:-1, :-2] - lum[1:-1, 2:])
    sat = (a.max(-1) - a.min(-1)) / np.maximum(a.max(-1), 1)
    return dict(p2=p[0], p10=p[1], p50=p[2], p90=p[3], p98=p[4], p995=p[5], black=float((lum < 12).mean()),
                edge=float(lap.mean()), sat=float(sat.mean()))


world = False
for arg in sys.argv[1:]:
    if arg == '--world':
        world = True
        continue
    s = stats(arg, world)
    print('%-34s p2 %5.1f p10 %5.1f p50 %5.1f p90 %5.1f p98 %5.1f p99.5 %5.1f  black %4.1f%%  edge %5.2f  sat %.3f' % (
        arg.split('/')[-1][:34], s['p2'], s['p10'], s['p50'], s['p90'], s['p98'], s['p995'], 100 * s['black'], s['edge'], s['sat']))
