"""Workspace outline: find the lit frame line along each side and fit four lines; corners are the lines' intersections
(virtual corners: every picture cuts its corners, and our frame also cuts the lower-left for the beam).

Method per side:
  - a rough line read by eye from enlarged crops (ROUGH below; only places the search window, +-WIN px);
  - perpendicular profiles every 3 px along the side, skipping END px at each end (chamfers, cut, close button);
  - on each profile the frame line's ridge: the outermost local maximum of the cyan response
    C = (G + B) / 2 - 0.5 R that reaches 60 % of the profile's maximum, refined to sub-pixel by a parabola;
  - total-least-squares line through the ridge points with 2.5-sigma rejection.
Writes out/ws-<key>.json and out/ws-<key>.png (fits drawn over the picture) and out/overlay-<key>.json (for montage.py).
"""
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from common import load, OUT, W, H, fit_line, intersect, angle_deg, poly_area, font

# rough sides: (x0, y0, x1, y1) along the side, any direction; order top, right, bottom, left
ROUGH = {
    'c3': {'top': (946, 128, 1765, 92), 'right': (1780, 112, 1734, 637), 'bottom': (915, 607, 1718, 655),
           'left': (924, 150, 891, 580)},
    'c4': {'top': (865, 107, 1742, 107), 'right': (1762, 128, 1761, 604), 'bottom': (865, 624, 1740, 626),
           'left': (844, 128, 845, 604)},
    'g': {'top': (967, 75, 1776, 70), 'right': (1823, 115, 1766, 712), 'bottom': (1183, 714, 1722, 756),
          'left': (923, 119, 900, 626)},
}
END = {'c3': 30, 'c4': 30, 'g': 20}
WIN = 10
STEP = 3
CENTRE = {'c3': (1330, 380), 'c4': (1300, 370), 'g': (1350, 400)}


def response(a):
    a = a.astype(np.float32)
    return (a[..., 1] + a[..., 2]) / 2 - 0.5 * a[..., 0]


def ridge_points(C, side, centre, end, win=WIN):
    x0, y0, x1, y1 = side
    p0, p1 = np.array([x0, y0], float), np.array([x1, y1], float)
    L = np.linalg.norm(p1 - p0)
    d = (p1 - p0) / L
    n = np.array([-d[1], d[0]])
    if np.dot(np.array(centre) - (p0 + p1) / 2, n) > 0:  # make n point outward
        n = -n
    pts = []
    offs = np.arange(-win, win + 0.01, 0.5)  # from inside (-) to outside (+)
    for t in np.arange(end, L - end, STEP):
        base = p0 + d * t
        xy = base[None, :] + offs[:, None] * n[None, :]
        prof = ndi.map_coordinates(C, [xy[:, 1], xy[:, 0]], order=1, mode='nearest')
        pmax = prof.max()
        if pmax < 60:
            continue
        thr = 0.6 * pmax
        best = None
        for i in range(len(prof) - 2, 0, -1):  # outermost first
            if prof[i] >= thr and prof[i] >= prof[i - 1] and prof[i] >= prof[i + 1]:
                best = i
                break
        if best is None:
            continue
        ym1, y0_, yp1 = prof[best - 1], prof[best], prof[best + 1]
        den = ym1 - 2 * y0_ + yp1
        frac = 0.5 * (ym1 - yp1) / den if abs(den) > 1e-6 else 0.0
        o = offs[best] + frac * 0.5
        pts.append(base + o * n)
    return np.array(pts)


def fit(key):
    a = load(key)
    C = response(a)
    lines, info = {}, {}
    for s in ('top', 'right', 'bottom', 'left'):
        pts = ridge_points(C, ROUGH[key][s], CENTRE[key], END[key])
        c, d, rms, n = fit_line(pts)
        if d[0] < 0 and s in ('top', 'bottom') or d[1] < 0 and s in ('left', 'right'):
            d = -d
        lines[s] = (c, d)
        info[s] = {'points': int(len(pts)), 'inliers': n, 'rmsPx': round(rms, 2), 'angleDeg': round(angle_deg(d), 3),
                   'pts': pts.round(1).tolist()}
    TL = intersect(lines['top'], lines['left'])
    TR = intersect(lines['top'], lines['right'])
    BR = intersect(lines['bottom'], lines['right'])
    BL = intersect(lines['bottom'], lines['left'])
    q = np.array([TL, TR, BR, BL])
    return a, q, lines, info


def metrics(q):
    TL, TR, BR, BL = q
    left_h = np.linalg.norm(BL - TL)
    right_h = np.linalg.norm(BR - TR)
    top_w = np.linalg.norm(TR - TL)
    bot_w = np.linalg.norm(BR - BL)
    return {
        'cornersPx': {k: [round(float(v[0]), 1), round(float(v[1]), 1)] for k, v in zip(('TL', 'TR', 'BR', 'BL'), q)},
        'cornersFrac': {k: [round(float(v[0]) / W, 4), round(float(v[1]) / H, 4)] for k, v in zip(('TL', 'TR', 'BR', 'BL'), q)},
        'leftEdgePx': round(float(left_h), 1), 'rightEdgePx': round(float(right_h), 1),
        'rightOverLeft': round(float(right_h / left_h), 4),
        'topEdgePx': round(float(top_w), 1), 'bottomEdgePx': round(float(bot_w), 1),
        'topOverBottom': round(float(top_w / bot_w), 4),
        'topSlopeDeg': round(angle_deg(TR - TL), 3), 'bottomSlopeDeg': round(angle_deg(BR - BL), 3),
        'leftSlopeDegFromVertical': round(float(np.degrees(np.arctan2(BL[0] - TL[0], BL[1] - TL[1]))), 3),
        'rightSlopeDegFromVertical': round(float(np.degrees(np.arctan2(BR[0] - TR[0], BR[1] - TR[1]))), 3),
        'widthPx': round(float(max(TR[0], BR[0]) - min(TL[0], BL[0])), 1),
        'heightPx': round(float(max(BL[1], BR[1]) - min(TL[1], TR[1])), 1),
        'meanWidthPx': round(float((top_w + bot_w) / 2), 1), 'meanHeightPx': round(float((left_h + right_h) / 2), 1),
        'areaShare': round(float(poly_area(q) / (W * H)), 4),
        'centroidPx': [round(float(q[:, 0].mean()), 1), round(float(q[:, 1].mean()), 1)],
    }


def draw(key, a, q, info, extra=None):
    im = Image.fromarray(a.copy())
    d = ImageDraw.Draw(im, 'RGBA')
    for s, v in info.items():
        for x, y in v['pts']:
            d.point((x, y), fill=(255, 255, 0, 255))
    poly = [tuple(p) for p in q] + [tuple(q[0])]
    d.line(poly, fill=(255, 0, 255, 230), width=2)
    for p in q:
        d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], outline=(255, 0, 0, 255), width=2)
    if extra is not None:
        poly = [tuple(p) for p in extra] + [tuple(extra[0])]
        d.line(poly, fill=(0, 255, 0, 200), width=1)
    im.save(os.path.join(OUT, f'ws-{key}.png'))
    ov = {'lines': [[float(q[i][0]), float(q[i][1]), float(q[(i + 1) % 4][0]), float(q[(i + 1) % 4][1]), '#ff00ff']
                    for i in range(4)],
          'points': [[float(x), float(y), '#ffff00'] for v in info.values() for x, y in v['pts'][::4]]}
    if extra is not None:
        ov['lines'] += [[float(extra[i][0]), float(extra[i][1]), float(extra[(i + 1) % 4][0]),
                         float(extra[(i + 1) % 4][1]), '#00ff00'] for i in range(4)]
    json.dump(ov, open(os.path.join(OUT, f'overlay-{key}.json'), 'w'))


def truth_quad():
    """Our frame's true quad from the ccheck1 snapshot (lens corners projected with vfov 50)."""
    from common import project
    t = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'truth_ccheck1.json')))
    return project(np.array(t['cornersLens']))


if __name__ == '__main__':
    keys = sys.argv[1:] or ['c3', 'c4', 'g']
    for key in keys:
        a, q, lines, info = fit(key)
        m = metrics(q)
        m['sides'] = {s: {k: v for k, v in info[s].items() if k != 'pts'} for s in info}
        extra = None
        if key == 'g':
            extra = truth_quad()
            m['truthCornersPx'] = {k: [round(float(v[0]), 1), round(float(v[1]), 1)]
                                   for k, v in zip(('TL', 'TR', 'BR', 'BL'), extra)}
            m['cornerErrorPx'] = {k: round(float(np.linalg.norm(q[i] - extra[i])), 2)
                                  for i, k in enumerate(('TL', 'TR', 'BR', 'BL'))}
            m['cornerErrorVecPx'] = {k: [round(float(q[i][0] - extra[i][0]), 2), round(float(q[i][1] - extra[i][1]), 2)]
                                     for i, k in enumerate(('TL', 'TR', 'BR', 'BL'))}
        draw(key, a, q, info, extra)
        json.dump(m, open(os.path.join(OUT, f'ws-{key}.json'), 'w'), indent=1)
        print(key, json.dumps({k: v for k, v in m.items() if k != 'sides'}))
        print('  sides', json.dumps(m['sides']))
