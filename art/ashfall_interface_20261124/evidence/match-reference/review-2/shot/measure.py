"""Numbers for the shot review: arm and scene colour by day and at night, forearm thickness, hand silhouette rows,
fan profile. Uses the arm masks of the builder's cover frames (arm held vs arm lowered, beam off, surface frozen).

Run: uv run --offline --with numpy --with pillow python measure.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RUN = Path('/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/shot-check3/run')
ART = Path('/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124')
FR = ART / 'evidence/match-reference/shot/frames'


def a(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)


def mask(tag):
    A = a(RUN / ('cover-%s-arm.png' % tag))
    B = a(RUN / ('cover-%s-noarm.png' % tag))
    B1 = a(RUN / ('cover-%s-noarm1.png' % tag))
    d1 = np.abs(A - B).max(2) > 24
    d2 = np.abs(A - B1).max(2) > 24
    st = np.abs(B - B1).max(2) <= 24
    return A, B, d1 & d2 & st


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def describe(tag):
    A, B, m = mask(tag)
    H, W = m.shape
    print('==', tag, 'arm pixels', int(m.sum()))
    # forearm region (left of the device, below the device): x 300-880
    reg = np.zeros_like(m)
    reg[int(.62 * H):, int(.16 * W):int(.45 * W)] = True
    fm = m & reg
    if fm.sum():
        c = A[fm].mean(0)
        print('  forearm mean RGB %.0f %.0f %.0f  lum %.0f  p10/p90 lum %.0f/%.0f' % (*c, lum(A[fm]).mean(),
              np.percentile(lum(A[fm]), 10), np.percentile(lum(A[fm]), 90)))
    # hand: right of x 0.59 W, below 0.62 H
    hr = np.zeros_like(m)
    hr[int(.64 * H):, int(.59 * W):int(.78 * W)] = True
    hm = m & hr
    if hm.sum():
        c = A[hm].mean(0)
        print('  hand mean RGB %.0f %.0f %.0f  lum %.0f' % (*c, lum(A[hm]).mean()))
    # the scene behind: same rows in the arm-less frame, ground only (below 0.62 H, outside the mask)
    gr = np.zeros_like(m)
    gr[int(.62 * H):int(.88 * H), int(.05 * W):int(.75 * W)] = True
    g = gr & ~m
    c = B[g].mean(0)
    print('  ground behind mean RGB %.0f %.0f %.0f  lum %.0f' % (*c, lum(B[g]).mean()))
    # forearm thickness: vertical extent of the mask column-wise between the elbow and the strap
    for xf in (.20, .30, .40, .44):
        x = int(xf * W)
        col = np.where(m[:, x])[0]
        if len(col):
            print('  column x=%d: arm rows %d-%d (%d px)%s' % (x, col.min(), col.max(), col.max() - col.min(),
                                                             ' runs off the bottom' if col.max() >= H - 2 else ''))
    # hand silhouette: per column the top and bottom of the mask right of x 0.585 W
    print('  hand profile (x: top-bottom):')
    for x in range(int(.585 * W), int(.77 * W), int(.0125 * W)):
        col = np.where(m[int(.6 * H):, x])[0]
        if len(col):
            print('    x=%d: %d-%d' % (x, col.min() + int(.6 * H), col.max() + int(.6 * H)))
    return m


def fan(tag, name):
    """G+B rise of the beam against its off frames along the fan's axis, and the clipped share near the device."""
    on = a(RUN / ('beam-%s-normal-on.png' % tag))
    off = a(RUN / ('beam-%s-normal-off1.png' % tag))
    H, W = on.shape[:2]
    s = H / 1080
    print('== fan', name)
    # rows from the light edge (y 708) up to the cut (y ~640), at x ~1000 (s scaled)
    for y in (700, 690, 680, 670, 660, 650, 640, 630):
        yy = int(y * s)
        xs = slice(int(960 * s), int(1050 * s))
        rise = (on[yy, xs, 1] + on[yy, xs, 2] - off[yy, xs, 1] - off[yy, xs, 2]) / 2
        clipped = ((on[yy, xs, 1] >= 254) & (on[yy, xs, 2] >= 254)).mean()
        print('  y=%d: mean rise %.0f, max %.0f, on RGB %s, off RGB %s, clipped G&B %.0f%%' % (
            y, rise.mean(), rise.max(), on[yy, xs].mean(0).round().astype(int).tolist(),
            off[yy, xs].mean(0).round().astype(int).tolist(), 100 * clipped))


def main():
    for t in ('1300', '2030', '1300-armoured', '2030-armoured', '1300-720-bare'):
        try:
            describe(t)
        except FileNotFoundError as e:
            print(t, 'missing', e)
    for t, n in (('1300', 'day'), ('2030', 'night'), ('1300-720-bare', '720 day')):
        fan(t, n)
    # c3 hand and forearm colour for reference (no mask: boxes)
    c3 = np.asarray(Image.open(ART / 'concepts/concept-3-corrected-reference.png').convert('RGB').resize((1920, 1080))).astype(np.float32)
    print('c3 forearm box (560-780, 800-900) RGB', c3[800:900, 560:780].reshape(-1, 3).mean(0).round(), 'lum', lum(c3[800:900, 560:780]).mean().round())
    print('c3 hand back box (1150-1300, 700-780) RGB', c3[700:780, 1150:1300].reshape(-1, 3).mean(0).round())
    print('c3 ground box (100-500, 700-800) RGB', c3[700:800, 100:500].reshape(-1, 3).mean(0).round())


if __name__ == '__main__':
    main()
