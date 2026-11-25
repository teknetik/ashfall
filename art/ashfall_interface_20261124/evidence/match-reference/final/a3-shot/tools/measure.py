"""Measurements for the Anchor shot (task a3-shot, 25 Nov 2026). One picture at a time.

  measure.py arm FLAT.png [x1,x2,...]       arm mask (flat magenta, HUD hidden): vertical extent per column, where the
                                            arm enters the frame, its share of the frame (verify-0's arm_width method)
  measure.py fan FRAME.png [lx ly]          verify-0's band test: mean RGB and G-R in 15 px bands above the light edge,
                                            x within +-45 px of the fan's middle (game default 1005, 708)
  measure.py fanc3 C3.png                   the same for concept 3 at 1920 x 1080 (bands above y 694 at x 1000)
  measure.py hand FLAT.png wristx           the hand: arm-mask pixels right of the wrist x + 0.01 W: bbox, area share,
                                            and its vertical extent per column every 40 px (thickness of the fingers)
"""
import sys

import numpy as np
from PIL import Image


def mask_of(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    return (a[..., 0] > 200) & (a[..., 2] > 200) & (a[..., 1] < 60)


def arm(path, cols):
    m = mask_of(path)
    H, W = m.shape
    s = H / 1080
    out = {}
    for x in cols:
        xx = int(x * s)
        ys = np.nonzero(m[:, xx])[0]
        out[x] = (int(ys.min()), int(ys.max()), int(ys.max() - ys.min() + 1)) if len(ys) else None
        print(f'x {x}: ' + (f'y {out[x][0]}-{out[x][1]} extent {out[x][2]}' if out[x] else 'none'))
    left = np.nonzero(m[:, 0])[0]
    bottom = np.nonzero(m[H - 1, :])[0]
    print('left edge rows:', (int(left.min()), int(left.max())) if len(left) else None)
    print('bottom edge cols:', (int(bottom.min()), int(bottom.max())) if len(bottom) else None)
    print('arm share of frame:', round(float(m.mean()), 4))
    return out


def bands(im, lx, ly, n=5):
    rows = []
    for k in range(n):
        y1 = ly - 15 * k
        a = im[y1 - 15:y1, lx - 45:lx + 45].reshape(-1, 3).mean(0)
        rows.append((k, a.round(0).astype(int).tolist(), round(float(a[1] - a[0]))))
    return rows


def fan(path, lx=1005, ly=708, c3=False):
    im = Image.open(path).convert('RGB')
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    for k, rgb, gr in bands(a, lx, ly):
        print(f'band {k}: {rgb} G-R {gr:+d}')


def hand(path, wristx):
    m = mask_of(path)
    H, W = m.shape
    x0 = int(wristx + .01 * W)
    r = m.copy()
    r[:, :x0] = False
    r[:int(.35 * H), :] = False
    ys, xs = np.nonzero(r)
    if not len(xs):
        print('no hand pixels')
        return
    print('bbox', int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()), 'area share', round(len(xs) / (W * H), 4))
    for x in range(x0, int(xs.max()) + 1, 40):
        col = np.nonzero(r[:, x])[0]
        if len(col):
            print(f'  x {x}: y {col.min()}-{col.max()} extent {col.max() - col.min() + 1}')


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'arm':
        arm(sys.argv[2], [int(v) for v in (sys.argv[3] if len(sys.argv) > 3 else '384,576,768,860').split(',')])
    elif what == 'fan':
        lx, ly = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1005, 708)
        fan(sys.argv[2], lx, ly)
    elif what == 'fanc3':
        fan(sys.argv[2], 1000, 694)
    elif what == 'hand':
        hand(sys.argv[2], float(sys.argv[3]))
