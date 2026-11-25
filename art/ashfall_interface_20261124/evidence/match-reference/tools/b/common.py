"""Shared helpers for the shot-measure-b scripts (24 Nov 2026).

Run every script with:  uv run --offline --with numpy --with scipy --with pillow python <script>
(the same cached environment the anchor-composition tools use; nothing is installed).

Pictures:
  c3  concepts/concept-3-corrected-reference.png   1672 x 941, resampled to 1920 x 1080 (Lanczos)
  c4  concepts/concept-4-facing-camera-reference.png  1672 x 941, resampled to 1920 x 1080 (Lanczos)
  g   concepts/concept-3-source-game-frame.png     1920 x 1080 (= native/ccheck1/run/1300-02-tab-first.png)
Pixel coordinates: x from the left, y from the top, at 1920 x 1080, pixel centres at integer + 0.5 are NOT used:
a pixel index i covers [i, i+1); fitted lines use the index as the coordinate (sub-pixel offsets of 0.5 px are far
below every uncertainty quoted).
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))  # art/ashfall_interface_20261124
CON = os.path.join(ROOT, 'concepts')
W, H = 1920, 1080
VFOV = 50.0
SRC = {
    'c3': os.path.join(CON, 'concept-3-corrected-reference.png'),
    'c4': os.path.join(CON, 'concept-4-facing-camera-reference.png'),
    'g': os.path.join(CON, 'concept-3-source-game-frame.png'),
}
NAMES = {'c3': 'concept 3 (corrected)', 'c4': 'concept 4 (facing)', 'g': 'our frame (ccheck1 13:00)'}


def load(key):
    """RGB uint8 array at 1920 x 1080 (cached in out/)."""
    p = os.path.join(OUT, f'{key}.png')
    if not os.path.exists(p):
        im = Image.open(SRC[key]).convert('RGB')
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        im.save(p)
    return np.asarray(Image.open(p).convert('RGB'))


def font(size=16):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf',
              '/usr/share/fonts/TTF/DejaVuSansMono.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def fit_line(pts, iters=6, k=2.5):
    """Total-least-squares line through pts (N x 2) with iterative outlier rejection.
    Returns (point, unit direction, rms residual px, inlier count)."""
    pts = np.asarray(pts, float)
    keep = np.ones(len(pts), bool)
    for _ in range(iters):
        p = pts[keep]
        c = p.mean(0)
        u, s, vt = np.linalg.svd(p - c, full_matrices=False)
        d = vt[0]
        nrm = np.array([-d[1], d[0]])
        r = (pts - c) @ nrm
        sig = max(1.0, np.sqrt(np.mean(r[keep] ** 2)))
        new = np.abs(r) < k * sig
        if new.sum() < 5 or (new == keep).all():
            keep = new if new.sum() >= 5 else keep
            break
        keep = new
    p = pts[keep]
    c = p.mean(0)
    u, s, vt = np.linalg.svd(p - c, full_matrices=False)
    d = vt[0]
    nrm = np.array([-d[1], d[0]])
    rms = float(np.sqrt(np.mean(((p - c) @ nrm) ** 2)))
    return c, d, rms, int(keep.sum())


def intersect(l1, l2):
    (p1, d1), (p2, d2) = (l1[0], l1[1]), (l2[0], l2[1])
    A = np.array([d1, -d2]).T
    t = np.linalg.solve(A, p2 - p1)
    return p1 + t[0] * d1


def angle_deg(d):
    """Screen angle of a direction, degrees, positive = rising to the right (y is down in pixels)."""
    return float(np.degrees(np.arctan2(-d[1], d[0])))


def fx_fy():
    fy = (H / 2) / np.tan(np.radians(VFOV / 2))
    return fy, fy  # square pixels


def pix_to_ray(px, py):
    f, _ = fx_fy()
    return np.array([(px - W / 2) / f, -(py - H / 2) / f, 1.0])


def project(P):
    f, _ = fx_fy()
    P = np.asarray(P, float)
    return np.stack([W / 2 + f * P[..., 0] / P[..., 2], H / 2 - f * P[..., 1] / P[..., 2]], -1)


def poly_area(q):
    q = np.asarray(q, float)
    x, y = q[:, 0], q[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
