"""Fast flat-shaded frame strips (PIL painter's algorithm) for judging motion before any Cycles render."""
import numpy as np
from PIL import Image, ImageDraw

VIEWS = {'left': ((0, 0, -1), (0, 1, 0), (1, 0, 0)), 'front': ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
         'right': ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), 'top': ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
         'q': ((.707, 0, -.707), (-.19, .96, -.19), (.68, .27, .68))}


def frame(P, I, view='left', box=(-1, 1, -.05, 1.2), px=220, tint=(170, 165, 158), extra=None, marks=None):
    x, y, z = (np.asarray(v, float) for v in VIEWS[view])
    x0, x1, y0, y1 = box
    w, h = int((x1 - x0) * px), int((y1 - y0) * px)
    im = Image.new('RGB', (w, h), (228, 226, 222))
    d = ImageDraw.Draw(im)
    gy = (y1 - 0) * px
    if view != 'top':
        d.line((0, gy, w, gy), fill=(150, 90, 70))
    sets = [(P, I, np.asarray(tint, float))] + [(a, b, np.asarray(c, float)) for a, b, c in (extra or [])]
    polys, cols, depth = [], [], []
    for V, F, c in sets:
        a, b, cc = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        n = np.cross(b - a, cc - a); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        keep = n @ z > 0
        F, n, a, b, cc = F[keep], n[keep], a[keep], b[keep], cc[keep]
        sh = .25 + .75 * np.clip(n @ (z * .75 + y * .5 - x * .3), 0, 1)
        S = np.stack([(a @ x - x0) * px, (y1 - a @ y) * px, (b @ x - x0) * px, (y1 - b @ y) * px,
                      (cc @ x - x0) * px, (y1 - cc @ y) * px], 1)
        polys.append(S); cols.append(np.outer(sh, c) if c.ndim == 1 else sh[:, None] * c[keep]); depth.append((a + b + cc) @ z)
    S, C, D = np.concatenate(polys), np.concatenate(cols).clip(0, 255).astype(int), np.concatenate(depth)
    for k in np.argsort(D):
        d.polygon(S[k].tolist(), fill=tuple(C[k]))
    for p, col in marks or ():
        u, v = (p @ x - x0) * px, (y1 - p @ y) * px
        d.ellipse((u - 3, v - 3, u + 3, v + 3), fill=col)
    return im


def strip(rows, path):
    """rows: [(label, [images])]"""
    w = max(sum(i.width + 2 for i in r) for _, r in rows)
    h = sum(r[0].height + 16 for _, r in rows)
    out = Image.new('RGB', (w, h), 'white')
    d = ImageDraw.Draw(out)
    y = 0
    for label, r in rows:
        d.text((3, y + 2), label, fill=(0, 0, 0))
        x = 0
        for i in r:
            out.paste(i, (x, y + 15)); x += i.width + 2
        y += r[0].height + 16
    out.save(path)
