"""Forearm and hand, second method (the colour classifier of skin.py cannot separate lit skin from sand in the
paint-overs: R/G 1.38 against 1.23 to 1.30).

Paint-overs: outline points placed by eye on 3x to 4x crops with a 10 px grid (c3-forearm-fine.png, c3-sleeve.png,
c3-hand-fine.png, c3-hand-low.png), densified every 4 px and each sample snapped to the strongest luminance edge
(Gaussian sigma 1, Sobel) within +-SNAP px along the local normal. The same points are used for concept 4 and snapped
on its own pixels (the arm, hand and device are the same painting there: mean difference 4.7 grey levels).
Our frame: the exact arm mask from ccheck1's cover frames (skin.py); the eye-and-snap method is also run on our
frame's forearm top edge and compared with the mask, as its calibration.

Forearm: lines fitted to the snapped top and bottom edges of the bare forearm; centre line = bisector; widths are
perpendicular to the centre line, between the two lines, at the strap (where the centre line meets WRIST_LINE) and at
the end of the bare part nearest the elbow. Hand: the closed outline rasterised; wrist point = middle of the hand's
cross-section along the device's hand-side edge; length = largest distance from it to the outline; finger direction =
from the wrist point to the mean of outline pixels beyond 85 % of that length.
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from common import load, OUT, W, H, fit_line, intersect, angle_deg, poly_area

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = 5
FORE_TOP = {'c3': [(590, 800), (640, 793), (700, 784), (760, 775), (820, 765), (862, 758)]}
FORE_BOT = {'c3': [(665, 984), (700, 972), (750, 956), (800, 942), (840, 930), (872, 918)]}
SLEEVE_TOP = {'c3': [(20, 992), (100, 968), (160, 935), (200, 905), (240, 882), (280, 860), (330, 830), (380, 812),
                     (420, 800), (460, 795), (520, 795), (560, 800)]}
HAND = {'c3': [(1064, 712), (1100, 697), (1140, 681), (1180, 664), (1215, 655), (1245, 650), (1270, 655), (1300, 667),
               (1340, 682), (1375, 694), (1395, 706), (1410, 730), (1420, 765), (1428, 795), (1431, 820), (1420, 834),
               (1400, 838), (1398, 852), (1385, 863), (1360, 870), (1320, 875), (1280, 876), (1240, 882), (1200, 888),
               (1160, 888), (1120, 878), (1083, 869), (1097, 800)]}
HAND_FIXED = {'c3': {0, 26, 27}}  # vertices on the device's edge: not snapped
for d in (FORE_TOP, FORE_BOT, SLEEVE_TOP, HAND, HAND_FIXED):
    d['c4'] = d['c3']
WRIST_LINE = {'c3': (862, 745, 878, 905), 'c4': (862, 745, 878, 905), 'g': (688, 725, 700, 1010)}
HAND_EDGE = {'c3': [(1064, 712), (1097, 800), (1083, 869)], 'g': [(1140, 740), (1146, 870), (1152, 1000)]}
HAND_EDGE['c4'] = HAND_EDGE['c3']
G_TOP_EYE = [(100, 860), (200, 845), (300, 820), (400, 800), (500, 785), (600, 770), (680, 762)]


def grad(a):
    L = ndi.gaussian_filter(a.astype(np.float32).mean(2), 1.0)
    return np.hypot(ndi.sobel(L, 1), ndi.sobel(L, 0)) / 8.0


def densify(pts, step=4.0, closed=False):
    P = [np.array(p, float) for p in pts]
    if closed:
        P = P + [P[0]]
    out, normals, idx = [], [], []
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        n = np.array([-d[1], d[0]])
        for t in np.arange(0, L, step):
            out.append(a + d * t)
            normals.append(n)
            idx.append(i)
    return np.array(out), np.array(normals), np.array(idx)


def snap(G, pts, normals, skip=None):
    offs = np.arange(-SNAP, SNAP + 0.01, 0.5)
    res = pts.copy()
    for k, (p, n) in enumerate(zip(pts, normals)):
        if skip is not None and skip[k]:
            continue
        xy = p[None, :] + offs[:, None] * n[None, :]
        prof = ndi.map_coordinates(G, [xy[:, 1], xy[:, 0]], order=1, mode='nearest')
        res[k] = p + offs[int(np.argmax(prof))] * n
    return res


def raster(poly):
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in poly], fill=1)
    return np.asarray(im).astype(bool)


def line_dir_right(d):
    return d if d[0] > 0 else -d


def forearm_from_lines(tl, bl, wrist_line, far_x):
    dt, db = line_dir_right(tl[1]), line_dir_right(bl[1])
    dc = (dt + db) / np.linalg.norm(dt + db)
    nrm = np.array([-dc[1], dc[0]])
    x0, y0, x1, y1 = wrist_line
    wl = (np.array([x0, y0], float), np.array([x1 - x0, y1 - y0], float))
    a, b = intersect((tl[0], tl[1]), wl), intersect((bl[0], bl[1]), wl)
    cw = (a + b) / 2
    pa, pb = intersect((cw, nrm), (tl[0], tl[1])), intersect((cw, nrm), (bl[0], bl[1]))
    out = {'topAngleDeg': round(angle_deg(dt), 2), 'bottomAngleDeg': round(angle_deg(db), 2),
           'centreAngleDeg': round(angle_deg(dc), 2), 'centreAtStrapPx': cw.round(1).tolist(),
           'widthAtStrapPx': round(float(np.linalg.norm(pa - pb)), 1),
           'edgesAtStrapPx': [pa.round(1).tolist(), pb.round(1).tolist()]}
    # at the elbow-side end of the bare part (x = far_x on the centre line)
    t = (far_x - cw[0]) / dc[0]
    cf = cw + t * dc
    qa, qb = intersect((cf, nrm), (tl[0], tl[1])), intersect((cf, nrm), (bl[0], bl[1]))
    out['widthAtBareEndPx'] = round(float(np.linalg.norm(qa - qb)), 1)
    out['centreAtBareEndPx'] = cf.round(1).tolist()
    out['taperDeg'] = round(angle_deg(dt) - angle_deg(db), 2)
    return out, dc, cw


def hand_metrics(hand, edge_pts):
    # cross-section along the device's hand-side edge, 3 to 10 px into the hand
    E = np.array(edge_pts, float)
    secs = []
    for i in range(len(E) - 1):
        a, b = E[i], E[i + 1]
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        n = np.array([d[1], -d[0]])
        if n[0] < 0:
            n = -n
        for t in np.arange(-60, L + 60, 1.0):
            for off in range(3, 11):
                p = a + d * t + off * n
                x, y = int(round(p[0])), int(round(p[1]))
                if 0 <= x < W and 0 <= y < H and hand[y, x]:
                    secs.append(a + d * t)
                    break
    secs = np.array(secs)
    order = np.argsort(secs[:, 1])
    top, bot = secs[order[0]], secs[order[-1]]
    wp = (top + bot) / 2
    ys, xs = np.nonzero(hand)
    P = np.stack([xs, ys], 1).astype(float)
    dist = np.linalg.norm(P - wp, axis=1)
    Lh = dist.max()
    tip = P[np.argmax(dist)]
    far = P[dist > 0.85 * Lh]
    fd = far.mean(0) - wp
    c = P.mean(0)
    u, s, vt = np.linalg.svd(P - c, full_matrices=False)
    ax = line_dir_right(vt[0])
    return {'wristPx': wp.round(1).tolist(), 'wristFrac': [round(wp[0] / W, 4), round(wp[1] / H, 4)],
            'wristSectionPx': [top.round(1).tolist(), bot.round(1).tolist()],
            'wristSectionLengthPx': round(float(np.linalg.norm(bot - top)), 1),
            'handLengthPx': round(float(Lh), 1), 'farthestTipPx': tip.round(1).tolist(),
            'fingerDirectionDeg': round(angle_deg(fd), 2), 'pcaAxisDeg': round(angle_deg(ax), 2),
            'pcaRatio': round(float(s[0] / s[1]), 3),
            'boxPx': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
            'boxWidthPx': int(xs.max() - xs.min() + 1), 'boxHeightPx': int(ys.max() - ys.min() + 1),
            'areaPx': int(hand.sum()), 'centroidPx': c.round(1).tolist()}


def main():
    res = {}
    truth = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
    for key in ('c3', 'c4', 'g'):
        a = load(key)
        G = grad(a)
        r = {}
        im = Image.fromarray(a.copy())
        d = ImageDraw.Draw(im, 'RGBA')
        if key in ('c3', 'c4'):
            lines = {}
            for name, pts in (('top', FORE_TOP[key]), ('bottom', FORE_BOT[key]), ('sleeveTop', SLEEVE_TOP[key])):
                P, N, _ = densify(pts)
                S = snap(G, P, N)
                lines[name] = fit_line(S)
                r[name + 'SnapShiftPx'] = round(float(np.mean(np.linalg.norm(S - P, axis=1))), 2)
                r[name + 'LineRmsPx'] = round(lines[name][2], 2)
                d.line([tuple(p) for p in S], fill=(255, 255, 0, 255), width=2)
                if name == 'sleeveTop':
                    r['sleeveTopAtLeftBorderY'] = round(float(S[0][1]), 1)
                    r['sleeveTopSnappedPx'] = S[::10].round(1).tolist()
            fa, dc, cw = forearm_from_lines(lines['top'], lines['bottom'], WRIST_LINE[key], 640)
            r['forearm'] = fa
            # hand
            P, N, idx = densify(HAND[key], step=3.0, closed=True)
            skip = np.array([i in HAND_FIXED[key] or (i + 1) % len(HAND[key]) in HAND_FIXED[key] and False
                             for i in idx])
            skip = np.array([i in HAND_FIXED[key] for i in idx])
            S = snap(G, P, N, skip)
            hand = raster(S)
            r['hand'] = hand_metrics(hand, HAND_EDGE[key])
            r['handSnapShiftPx'] = round(float(np.mean(np.linalg.norm(S - P, axis=1))), 2)
            d.line([tuple(p) for p in S] + [tuple(S[0])], fill=(255, 0, 255, 255), width=2)
            for ln in (lines['top'], lines['bottom']):
                p, dd = ln[0], ln[1]
                d.line([tuple(p - dd * 500), tuple(p + dd * 500)], fill=(0, 255, 255, 160), width=1)
            # entry into the frame: the arm (sleeve) at the left border and the bottom border
            r['entry'] = {'leftBorderFromY': r['sleeveTopAtLeftBorderY'], 'leftBorderToY': 1080,
                          'bottomBorder': 'from x 0 to beyond the hotbar (hidden from about x 590)'}
        else:
            z = np.load(os.path.join(OUT, 'skin-g.npz'))
            # the frame's own arm mask (gmask.py), less the floor that the walker's moving shadow adds to it: the arm
            # is darker than the sand next to it (luminance 130 to 145 at its lit top edge against 170 to 185)
            lum = ndi.gaussian_filter(a.astype(np.float32).mean(2), 1.0)
            from skin import clean
            A = clean(z['frameArm'] & (lum < 158), 3000, 20000)
            lab, n = ndi.label(A)
            sizes = ndi.sum(A, lab, range(1, n + 1))
            A = lab == (int(np.argmax(sizes)) + 1)
            yy, xx = np.mgrid[0:H, 0:W]
            x0, y0, x1, y1 = WRIST_LINE[key]
            sidev = (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0)
            fore = A & (sidev > 0)
            tops, bots = [], []
            for x in range(300, 681):
                ys_ = np.nonzero(fore[560:, x])[0]
                if len(ys_):
                    tops.append((x, ys_.min() + 560))
                    if ys_.max() + 560 < H - 6:
                        bots.append((x, ys_.max() + 560))
            tl = fit_line(tops)
            r['forearmTop'] = {'angleDeg': round(angle_deg(line_dir_right(tl[1])), 2), 'rmsPx': round(tl[2], 2),
                               'pointPx': tl[0].round(1).tolist()}
            r['forearmBottomVisibleColumns'] = len(bots)
            # forearm top over the far part, and curvature
            tops2 = []
            for x in range(6, 300):
                ys_ = np.nonzero(A[560:, x])[0]
                if len(ys_):
                    tops2.append((x, ys_.min() + 560))
            tl2 = fit_line(tops2)
            r['forearmTopFar'] = {'angleDeg': round(angle_deg(line_dir_right(tl2[1])), 2), 'rmsPx': round(tl2[2], 2)}
            # silhouette at the strap: top edge to the frame's bottom (a lower bound of the width)
            wl = (np.array([x0, y0], float), np.array([x1 - x0, y1 - y0], float))
            pt = intersect((tl[0], tl[1]), wl)
            dc = line_dir_right(tl[1])
            nrm = np.array([-dc[1], dc[0]])
            if nrm[1] < 0:
                nrm = -nrm
            tb = (H - 1 - pt[1]) / nrm[1]
            r['forearmAtStrap'] = {'topEdgePx': pt.round(1).tolist(),
                                   'widthLowerBoundPx': round(float(tb), 1),
                                   'note': 'the lower edge is below the frame at the strap; width is at least this'}
            L_ = np.nonzero(A[:, :6].any(1))[0]
            B_ = np.nonzero(A[H - 6:, :].any(0))[0]
            r['entry'] = {'leftBorderY': [int(L_.min()), int(L_.max())] if len(L_) else None,
                          'bottomBorderX': [int(B_.min()), int(B_.max())] if len(B_) else None}
            # calibration of the eye-and-snap method on our frame's forearm top edge
            P, N, _ = densify(G_TOP_EYE)
            S = snap(G, P, N)
            errs, errs_eye = [], []
            for p_eye, p in zip(P, S):
                x = int(round(p[0]))
                ys_ = np.nonzero(A[560:, x])[0]
                if len(ys_):
                    errs.append(p[1] - (ys_.min() + 560))
                    errs_eye.append(p_eye[1] - (ys_.min() + 560))
            errs, errs_eye = np.array(errs), np.array(errs_eye)
            r['snapCalibration'] = {'samples': int(len(errs)), 'eyeMeanAbsPx': round(float(np.abs(errs_eye).mean()), 2),
                                    'snappedMeanAbsPx': round(float(np.abs(errs).mean()), 2),
                                    'snappedMaxAbsPx': round(float(np.abs(errs).max()), 2),
                                    'snappedBiasPx': round(float(errs.mean()), 2)}
            st = fit_line(S)
            r['snapCalibration']['lineAngleDeg'] = round(angle_deg(line_dir_right(st[1])), 2)
            r['snapCalibration']['maskLineAngleDegSameRange'] = round(angle_deg(line_dir_right(fit_line(
                [(x, np.nonzero(A[560:, x])[0].min() + 560) for x in range(100, 681)])[1])), 2)
            hand = A & (sidev > 0) == False
            hx0, hy0, hx1, hy1 = 1140, 740, 1152, 1000
            sideh = (hx1 - hx0) * (yy - hy0) - (hy1 - hy0) * (xx - hx0)
            hand = A & (sideh < 0)
            lab, n = ndi.label(hand)
            sizes = ndi.sum(hand, lab, range(1, n + 1))
            hand = lab == (int(np.argmax(sizes)) + 1)
            r['hand'] = hand_metrics(hand, HAND_EDGE[key])
            tw = np.array([truth['arm']['wristViewport'][0] * W, (1 - truth['arm']['wristViewport'][1]) * H])
            tk = np.array([truth['arm']['knucklesViewport'][0] * W, (1 - truth['arm']['knucklesViewport'][1]) * H])
            r['truth'] = {'wristJointPx': tw.round(1).tolist(), 'knucklesPx': tk.round(1).tolist(),
                          'wristPointMinusJointPx': (np.array(r['hand']['wristPx']) - tw).round(1).tolist()}
            e = hand & ~ndi.binary_erosion(hand, np.ones((3, 3)))
            ee = fore & ~ndi.binary_erosion(fore, np.ones((3, 3)))
            arr = np.asarray(im).copy()
            arr[e] = [255, 0, 255]
            arr[ee] = [255, 255, 0]
            im = Image.fromarray(arr)
            d = ImageDraw.Draw(im, 'RGBA')
            d.line([tuple(p) for p in S], fill=(0, 255, 0, 255), width=2)
            p, dd = tl[0], tl[1]
            d.line([tuple(p - dd * 500), tuple(p + dd * 500)], fill=(0, 255, 255, 160), width=1)
            d.rectangle([tw[0] - 6, tw[1] - 6, tw[0] + 6, tw[1] + 6], outline=(0, 255, 0), width=2)
        h = r['hand']
        wp, tip = np.array(h['wristPx']), np.array(h['farthestTipPx'])
        d.ellipse([wp[0] - 6, wp[1] - 6, wp[0] + 6, wp[1] + 6], outline=(255, 0, 0), width=3)
        d.line([tuple(wp), tuple(tip)], fill=(255, 0, 0, 255), width=2)
        im.crop((0, 560, 1700, 1080)).save(os.path.join(OUT, f'arm2-{key}.png'))
        res[key] = r
        print(key, json.dumps(r))
    json.dump(res, open(os.path.join(OUT, 'arm2.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
