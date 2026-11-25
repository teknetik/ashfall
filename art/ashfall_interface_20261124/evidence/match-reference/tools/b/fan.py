"""The fan of light between the device and the workspace's lower edge.

Feature: chromaticity b = B / (R + 8), Gaussian-smoothed (sigma 1.5 px). Sand, wall and skin have b 0.6 to 0.8; the
cyan light raises it (rays 0.85 to 0.9 in our frame, 0.94 to 1.04 in the paint-overs).
1. Where the light leaves the device (emitter): the brightest near-white cyan blob on the device's top rim
   (min(G, B) > 200 and B - R > 40) near SEED; its centre and its left and right ends.
2. Where the fan meets the workspace (landing): along the lower edge line (our frame: the beam cut, where the light
   meets the surface there), the maximum of b from 4 to 12 px below the line, per pixel along the line; the landing is
   the run above LAND_THR that contains the point above the emitter. Its two ends are the landing points.
3. The fan's edges: (a) by construction, the lines from the emitter's ends to the landing's ends; (b) fitted: the
   fan mask (b above THR between the lower edge and the device rim, the part connected to the emitter, closed 7 x 7),
   per row its leftmost and rightmost pixel, rows from 20 % to 80 % of the fan's height, line fit with rejection.
Our frame: also the beam-on minus beam-off mask from ccheck1 (beam-1300-normal-on minus -off1, same pose), and the
snapshot's light edge and cut ends, as references.
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from common import load, OUT, W, H, fit_line, intersect, angle_deg

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = '/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/ccheck1/run'
THR = {'c3': 0.90, 'c4': 0.90, 'g': 0.78}
LAND_THR = {'c3': 0.90, 'c4': 0.90, 'g': 0.78}
DEV_TOP = {'c3': (930, 688, 1060, 684), 'c4': (930, 688, 1060, 684), 'g': (960, 736, 1110, 734)}
XWIN = {'c3': (860, 1200), 'c4': (860, 1200), 'g': (880, 1220)}
SEED = {'c3': (985, 675), 'c4': (985, 672), 'g': (1030, 712)}


def line_y(seg, x):
    x0, y0, x1, y1 = seg
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def lower_edge(key):
    m = json.load(open(os.path.join(OUT, f'ws-{key}.json')))
    c = m['cornersPx']
    if key == 'g':
        # where the light meets the surface in our frame is the beam cut: its ends measured on the picture (the left
        # and bottom fitted lines meet it) are within 1.5 px of the snapshot's; the snapshot values are used.
        t = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
        a, b = t['cutEnds']
        return (a[0] * W, (1 - a[1]) * H, b[0] * W, (1 - b[1]) * H)
    return (c['BL'][0], c['BL'][1], c['BR'][0], c['BR'][1])


def chroma(a):
    a = a.astype(np.float32)
    return ndi.gaussian_filter(a[..., 2] / (a[..., 0] + 8), 1.5)


def emitter(key, a):
    a = a.astype(np.float32)
    sx, sy = SEED[key]
    win = np.zeros((H, W), bool)
    win[sy - 40:sy + 45, sx - 90:sx + 90] = True
    m = (np.minimum(a[..., 1], a[..., 2]) > 200) & (a[..., 2] - a[..., 0] > 40) & win
    yy, xx = np.mgrid[0:H, 0:W]
    m &= yy > line_y(DEV_TOP[key], xx) - 14
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    ys, xs = np.nonzero(lab == k)
    # ends: the extreme 2 % of the blob along its own long axis
    c = np.array([xs.mean(), ys.mean()])
    u, s, vt = np.linalg.svd(np.stack([xs, ys], 1) - c, full_matrices=False)
    d = vt[0] if vt[0][0] > 0 else -vt[0]
    t = (np.stack([xs, ys], 1) - c) @ d
    lo, hi = np.percentile(t, 1), np.percentile(t, 99)
    return {'centrePx': c.round(1).tolist(), 'leftEndPx': (c + lo * d).round(1).tolist(),
            'rightEndPx': (c + hi * d).round(1).tolist(), 'widthPx': round(float(hi - lo), 1),
            'axisDeg': round(angle_deg(d), 2), 'boxPx': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
            'pixels': int(len(xs))}


def landing(key, b, edge, em):
    e0, e1 = np.array(edge[:2]), np.array(edge[2:])
    L = np.linalg.norm(e1 - e0)
    d = (e1 - e0) / L
    n = np.array([-d[1], d[0]])
    if n[1] < 0:
        n = -n  # downward
    ts = np.arange(-60, L + 60, 1.0)
    prof = []
    for t in ts:
        base = e0 + d * t
        offs = np.arange(4, 12.1, 1.0)
        xy = base[None, :] + offs[:, None] * n[None, :]
        v = ndi.map_coordinates(b, [xy[:, 1], xy[:, 0]], order=1, mode='nearest')
        prof.append(v.max())
    prof = np.array(prof)
    on = prof > LAND_THR[key]
    # the run containing the point of the edge nearest the emitter's vertical
    tc = np.dot(np.array([em['centrePx'][0], em['centrePx'][1]]) - e0, d)
    i0 = int(np.argmin(np.abs(ts - tc)))
    if not on[i0]:
        idx = np.nonzero(on)[0]
        i0 = idx[np.argmin(np.abs(idx - i0))]
    i, j = i0, i0
    gap = 0
    while i > 0 and (on[i - 1] or gap < 3):
        gap = 0 if on[i - 1] else gap + 1
        i -= 1
    gap = 0
    while j < len(on) - 1 and (on[j + 1] or gap < 3):
        gap = 0 if on[j + 1] else gap + 1
        j += 1
    while not on[i]:
        i += 1
    while not on[j]:
        j -= 1
    pl, pr = e0 + d * ts[i], e0 + d * ts[j]
    return pl, pr, (ts[i] / L, ts[j] / L), ts, prof


def fan_mask(key, b, edge):
    yy, xx = np.mgrid[0:H, 0:W]
    x0, x1 = XWIN[key]
    win = (xx >= x0) & (xx <= x1) & (yy > line_y(edge, xx) + 3) & (yy < line_y(DEV_TOP[key], xx))
    m = (b > THR[key]) & win
    m = ndi.binary_closing(m, np.ones((7, 7))) & win
    m = ndi.binary_opening(m, np.ones((3, 3)))
    lab, n = ndi.label(m)
    sx, sy = SEED[key]
    k = lab[sy, sx]
    if k == 0:
        ys, xs = np.nonzero(lab)
        i = np.argmin((xs - sx) ** 2 + (ys - sy) ** 2)
        k = lab[ys[i], xs[i]]
    return lab == k


def side_fits(comp):
    ys = np.nonzero(comp.any(1))[0]
    ytop, ybot = ys.min(), ys.max()
    L, R = [], []
    for y in range(ytop, ybot + 1):
        xs = np.nonzero(comp[y])[0]
        if len(xs) < 3:
            continue
        frac = (ybot - y) / max(1, ybot - ytop)
        if 0.2 <= frac <= 0.8:
            L.append((xs.min(), y))
            R.append((xs.max(), y))
    return fit_line(L), fit_line(R), int(ytop), int(ybot)


def up(d):
    return d if d[1] < 0 else -d


def main():
    res = {}
    for key in ('c3', 'c4', 'g'):
        a = load(key)
        b = chroma(a)
        edge = lower_edge(key)
        em = emitter(key, a)
        pl, pr, along, ts, prof = landing(key, b, edge, em)
        comp = fan_mask(key, b, edge)
        lf, rf, ytop, ybot = side_fits(comp)
        el_, er_ = np.array(em['leftEndPx']), np.array(em['rightEndPx'])
        cons_l, cons_r = pl - el_, pr - er_
        e0, e1 = np.array(edge[:2]), np.array(edge[2:])
        eline = (e0, (e1 - e0) / np.linalg.norm(e1 - e0))
        r = {
            'emitter': em,
            'landingLeftPx': pl.round(1).tolist(), 'landingRightPx': pr.round(1).tolist(),
            'landingWidthPx': round(float(np.linalg.norm(pr - pl)), 1),
            'landingAlongLowerEdge': [round(float(v), 3) for v in along],
            'lowerEdgeUsedPx': [round(float(v), 1) for v in edge],
            'constructedEdges': {'leftAngleDeg': round(angle_deg(up(cons_l)), 2),
                                 'rightAngleDeg': round(angle_deg(up(cons_r)), 2),
                                 'spreadDeg': round(angle_deg(up(cons_l)) - angle_deg(up(cons_r)), 2)},
            'fittedEdges': {'leftAngleDeg': round(angle_deg(up(lf[1])), 2), 'leftRmsPx': round(lf[2], 2),
                            'rightAngleDeg': round(angle_deg(up(rf[1])), 2), 'rightRmsPx': round(rf[2], 2),
                            'leftMeetsEdgePx': intersect((lf[0], lf[1]), eline).round(1).tolist(),
                            'rightMeetsEdgePx': intersect((rf[0], rf[1]), eline).round(1).tolist(),
                            'apexPx': intersect((lf[0], lf[1]), (rf[0], rf[1])).round(1).tolist(),
                            'maskRowsPx': [ytop, ybot], 'maskPixels': int(comp.sum())},
            'gapEmitterToLowerEdgePx': round(float(abs(eline[1][0] * (em['centrePx'][1] - e0[1]) -
                                                       eline[1][1] * (em['centrePx'][0] - e0[0]))), 1),
        }
        if key == 'g':
            t = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
            le = [[p[0] * W, (1 - p[1]) * H] for p in t['lightEdge']]
            r['truth'] = {'lightPx': [round(t['light'][0] * W, 1), round((1 - t['light'][1]) * H, 1)],
                          'lightEdgeEndsPx': [[round(v, 1) for v in p] for p in le],
                          'cutEndsPx': [[round(e[0] * W, 1), round((1 - e[1]) * H, 1)] for e in t['cutEnds']]}
            on = np.asarray(Image.open(f'{RUN}/beam-1300-normal-on.png').convert('RGB')).astype(np.int16)
            off = np.asarray(Image.open(f'{RUN}/beam-1300-normal-off1.png').convert('RGB')).astype(np.int16)
            diff = ((on[..., 1] + on[..., 2]) - (off[..., 1] + off[..., 2])) > 30
            yy, xx = np.mgrid[0:H, 0:W]
            win = (yy > line_y(edge, xx) + 3) & (yy < line_y(DEV_TOP[key], xx)) & (xx > 880) & (xx < 1220)
            ref = ndi.binary_closing(diff & win, np.ones((7, 7))) & win
            r['reference_beamOnMinusOff'] = {'pixels': int(ref.sum()),
                                             'iouWithColourMask': round(float((ref & comp).sum() / max(1, (ref | comp).sum())), 3)}
        res[key] = r
        print(key, json.dumps(r))
        # overlay, enlarged
        vis = a.copy()
        vis[comp] = (vis[comp] * 0.55 + np.array([255, 0, 255]) * 0.45).astype(np.uint8)
        im = Image.fromarray(vis)
        d = ImageDraw.Draw(im, 'RGBA')
        d.line([tuple(e0), tuple(e1)], fill=(255, 140, 0, 230), width=1)
        for p, q, col in ((el_, pl, (0, 255, 255)), (er_, pr, (0, 255, 255))):
            d.line([tuple(p), tuple(q)], fill=col + (230,), width=2)
        for fitl, col in ((lf, (255, 255, 0)), (rf, (0, 255, 0))):
            p, dd = fitl[0], fitl[1]
            d.line([tuple(p - dd * 120), tuple(p + dd * 120)], fill=col + (200,), width=1)
        for p in (pl, pr, el_, er_):
            d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], outline=(255, 0, 0), width=2)
        if key == 'g':
            for p in r['truth']['lightEdgeEndsPx'] + r['truth']['cutEndsPx']:
                d.rectangle([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], outline=(0, 255, 0), width=1)
        cx, cy = SEED[key]
        im.crop((cx - 200, cy - 140, cx + 220, cy + 60)).resize((1260, 600), Image.LANCZOS).save(
            os.path.join(OUT, f'fan-{key}.png'))
    json.dump(res, open(os.path.join(OUT, 'fan.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
