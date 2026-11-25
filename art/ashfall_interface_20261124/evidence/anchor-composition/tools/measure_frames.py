"""Measures the arm, hand and beam in the af6 game frames (24 Nov 2026) from the check's own beam-off cover frames.

arm mask  = pixels of cover-<tag>-arm that differ (> 40 grey levels) from both cover-<tag>-noarm1 and -noarm while those
            two agree (the check's own rule); beam off in all three.
beam mask = pixels of <tag>-02-tab-first (beam on) that are brighter than cover-<tag>-arm (beam off, same pose, same
            selection) by > 30 levels in the green+blue sum, limited to the lower-middle region where the beam is.
Writes measure_frames.json and mask previews next to this script.
Run: uv run --offline --with pillow --with numpy python measure_frames.py
"""
import json
import os
import numpy as np
from PIL import Image

RUN = '/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/check6/run'
EVID = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/anchor-foundation'
OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
QUAD = [[957, 78], [1835, 62], [1770, 728], [936, 667]]  # TL TR BR BL, check-report.json (both hours)
CUT = (.352, .112)


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.int16)


def grey(a):
    return a.mean(axis=2)


def content_outline(quad, cut):
    tl, tr, br, bl = [np.array(p, float) for p in quad]
    return [tl, tr, br, bl + (br - bl) * cut[0], bl + (tl - bl) * cut[1]]


def inside_poly(poly, xs, ys):
    """Even-odd point in polygon for arrays of points."""
    n = len(poly)
    res = np.zeros(xs.shape, bool)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cond = ((y1 > ys) != (y2 > ys)) & (xs < (x2 - x1) * (ys - y1) / ((y2 - y1) + 1e-12) + x1)
        res ^= cond
    return res


def box(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def norm(b):
    return [round(b[0] / W, 4), round(b[1] / H, 4), round(b[2] / W, 4), round(b[3] / H, 4)] if b else None


result = {}
yy, xx = np.mgrid[0:H, 0:W]
poly = content_outline(QUAD, CUT)
in_content = inside_poly(poly, xx.astype(float), yy.astype(float))
in_quad = inside_poly([np.array(p, float) for p in QUAD], xx.astype(float), yy.astype(float))
for tag in ('1300', '2030'):
    arm = load(f'{RUN}/cover-{tag}-arm.png')
    n0 = load(f'{RUN}/cover-{tag}-noarm.png')
    n1 = load(f'{RUN}/cover-{tag}-noarm1.png')
    d = lambda a, b: np.abs(grey(a) - grey(b)) > 40
    armmask = d(arm, n0) & d(arm, n1) & ~d(n0, n1)
    # the arm sits in the lower half; drop stray walker pixels above y 0.6
    armmask[: int(.6 * H)] = False
    r = {}
    r['armShare'] = round(armmask.mean(), 4)
    r['armBox'] = norm(box(armmask))
    # entry of the forearm at the frame edges
    bottom = np.nonzero(armmask[H - 3])[0]
    left = np.nonzero(armmask[:, 2])[0]
    r['bottomEntryX'] = [round(bottom.min() / W, 4), round(bottom.max() / W, 4)] if len(bottom) else None
    r['leftEntryY'] = [round(left.min() / H, 4), round(left.max() / H, 4)] if len(left) else None
    # the hand: arm pixels right of the wrist (snapshot wrist at viewport x 0.598)
    hand = armmask.copy()
    hand[:, : int(.615 * W)] = False
    r['handBox'] = norm(box(hand))
    # top silhouette of the arm by column (every 0.05)
    prof = {}
    for fx in np.arange(.40, .80, .025):
        col = np.nonzero(armmask[:, int(fx * W)])[0]
        prof[f'{fx:.3f}'] = round(col.min() / H, 4) if len(col) else None
    r['armTopByX'] = prof
    # beam
    tab = load(f'{EVID}/{tag}-02-tab-first.png')
    gb = lambda a: a[..., 1] + a[..., 2]
    beam = (gb(tab) - gb(arm)) > 30
    region = np.zeros_like(beam)
    region[int(.45 * H): int(.95 * H), int(.44 * W): int(.70 * W)] = True
    beam &= region
    r['beamBox'] = norm(box(beam))
    r['beamPixels'] = int(beam.sum())
    r['beamPixelsOverContent'] = int((beam & in_content).sum())
    r['beamPixelsInQuad'] = int((beam & in_quad).sum())
    r['beamPixelsOutsideQuad'] = int((beam & ~in_quad).sum())
    bys, bxs = np.nonzero(beam & ~in_quad)
    if len(bys):
        lowest = bys.argmax()
        r['beamLowestVisible'] = [round(bxs[lowest] / W, 4), round(bys[lowest] / H, 4)]
    bys, bxs = np.nonzero(beam & in_content)
    if len(bys):
        r['beamOverContentBox'] = norm([int(bxs.min()), int(bys.min()), int(bxs.max()), int(bys.max())])
    result[tag] = r
    # previews
    vis = np.asarray(Image.open(f'{EVID}/{tag}-02-tab-first.png').convert('RGB')).copy()
    vis[armmask] = (vis[armmask] * .4 + np.array([255, 0, 0]) * .6).astype(np.uint8)
    vis[beam & in_content] = [255, 0, 255]
    vis[beam & ~in_content] = (vis[beam & ~in_content] * .3 + np.array([0, 255, 0]) * .7).astype(np.uint8)
    Image.fromarray(vis).save(f'{OUT}/masks-{tag}.png')

print(json.dumps(result, indent=1))
json.dump(result, open(f'{OUT}/measure_frames.json', 'w'), indent=1)
