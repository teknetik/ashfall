"""Forearm and hand from the masks of skin.py.

Arm silhouette A: paint-overs = skin plus sleeve (the sleeve is only used for where the arm enters the frame and its
width there); our frame = the cover-frame arm mask (exact). Two lines read by eye split it:
  WRIST_LINE: the strap's near (elbow-side) edge; the forearm is the silhouette on the elbow side of it.
  HAND_LINE:  the device's and strap's far (hand-side) edge; the hand is the silhouette beyond it.
Forearm edges: per column, the top and the bottom of the silhouette (the bottom only where it is inside the frame),
lines fitted (2.5-sigma rejection) over FORE_RANGE (bare skin near the wrist) and over SLEEVE_RANGE where given.
Centre line: the bisector of the two edge lines. Widths are perpendicular to it, between the two lines.
Wrist point: the middle of the silhouette's cross-section along HAND_LINE (our frame: compared with the rig's wrist
joint from the snapshot).
Hand: length = the largest distance from the wrist point to a hand pixel (the fingertip end); finger direction = the
direction from the wrist point to the mean of the hand pixels farther than 85 % of that length; principal axis by PCA;
spread: number of separate lobes in the distal 30 % (after a 5 x 5 opening) and the background share inside the
distal part's convex hull.
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
from common import load, OUT, W, H, fit_line, intersect, angle_deg

HERE = os.path.dirname(os.path.abspath(__file__))
WRIST_LINE = {'c3': (862, 745, 878, 905), 'c4': (862, 745, 878, 905), 'g': (688, 725, 700, 1010)}
HAND_LINE = {'c3': (1062, 700, 1100, 880), 'c4': (1062, 700, 1100, 880), 'g': (1140, 740, 1152, 1000)}
FORE_RANGE = {'c3': (600, 850), 'c4': (600, 850), 'g': (300, 680)}
SLEEVE_RANGE = {'c3': (40, 520), 'c4': (40, 520), 'g': (10, 300)}


def side(line, xs, ys):
    x0, y0, x1, y1 = line
    return (x1 - x0) * (ys - y0) - (y1 - y0) * (xs - x0)  # > 0: right of the line going down (for a near-vertical line)


def arm_mask(key):
    z = np.load(os.path.join(OUT, f'skin-{key}.npz'))
    if key == 'g':
        A = z['coverArm'].copy()
        skin = A
    else:
        skin = z['skin']
        A = skin | z['sleeve']
        A = ndi.binary_closing(A, np.ones((9, 9)))
        A = ndi.binary_fill_holes(A)
    return A, skin, z


def largest(m):
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1))
    return lab == (int(np.argmax(sizes)) + 1)


def profiles(M, x0, x1, ymin=560):
    tops, bots = [], []
    for x in range(int(x0), int(x1)):
        ys = np.nonzero(M[ymin:, x])[0]
        if len(ys) == 0:
            continue
        tops.append((x, ys.min() + ymin))
        if ys.max() + ymin < H - 3:
            bots.append((x, ys.max() + ymin))
    return np.array(tops, float), np.array(bots, float)


def perp_width(top, bot, centre_dir, at):
    n = np.array([-centre_dir[1], centre_dir[0]])
    a = intersect((at, n), (top[0], top[1]))
    b = intersect((at, n), (bot[0], bot[1]))
    return float(np.linalg.norm(a - b)), a, b


def main():
    res = {}
    yy, xx = np.mgrid[0:H, 0:W]
    truth = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
    for key in ('c3', 'c4', 'g'):
        a = load(key)
        A, skin, z = arm_mask(key)
        fore = largest(A & (side(WRIST_LINE[key], xx, yy) > 0))  # elbow side of the strap's near edge
        hand = A & (side(HAND_LINE[key], xx, yy) < 0) & (yy > 560)
        if key != 'g':
            hand &= skin
        hand = largest(hand)
        A = fore | hand
        r = {}
        # forearm edges near the wrist (bare skin)
        T, B = profiles(fore, *FORE_RANGE[key])
        tl = fit_line(T)
        r['forearmTopEdge'] = {'angleDeg': round(angle_deg(tl[1] if tl[1][0] > 0 else -tl[1]), 2), 'rmsPx': round(tl[2], 2),
                               'pointPx': tl[0].round(1).tolist(), 'columns': len(T)}
        if len(B) > 20:
            bl = fit_line(B)
            r['forearmBottomEdge'] = {'angleDeg': round(angle_deg(bl[1] if bl[1][0] > 0 else -bl[1]), 2),
                                      'rmsPx': round(bl[2], 2), 'pointPx': bl[0].round(1).tolist(), 'columns': len(B)}
        else:
            bl = None
            r['forearmBottomEdge'] = None
        # sleeve / far part edges
        T2, B2 = profiles(A & (side(WRIST_LINE[key], xx, yy) > 0), *SLEEVE_RANGE[key])
        tl2 = fit_line(T2) if len(T2) > 20 else None
        bl2 = fit_line(B2) if len(B2) > 20 else None
        r['farTopEdge'] = {'angleDeg': round(angle_deg(tl2[1] if tl2[1][0] > 0 else -tl2[1]), 2), 'rmsPx': round(tl2[2], 2),
                           'pointPx': tl2[0].round(1).tolist()} if tl2 else None
        r['farBottomEdge'] = {'angleDeg': round(angle_deg(bl2[1] if bl2[1][0] > 0 else -bl2[1]), 2),
                              'rmsPx': round(bl2[2], 2), 'pointPx': bl2[0].round(1).tolist(), 'columns': len(B2)} if bl2 else None
        # centre line and widths
        x0, y0, x1, y1 = WRIST_LINE[key]
        wl = (np.array([x0, y0], float), np.array([x1 - x0, y1 - y0], float) / np.hypot(x1 - x0, y1 - y0))
        if bl is not None:
            dt = tl[1] if tl[1][0] > 0 else -tl[1]
            db = bl[1] if bl[1][0] > 0 else -bl[1]
            dc = (dt + db) / np.linalg.norm(dt + db)
            pt_w, pb_w = intersect((tl[0], tl[1]), wl), intersect((bl[0], bl[1]), wl)
            cw = (pt_w + pb_w) / 2
            w_wrist, a1, b1 = perp_width((tl[0], tl[1]), (bl[0], bl[1]), dc, cw)
            r['centreLine'] = {'angleDeg': round(angle_deg(dc), 2), 'atStrapPx': cw.round(1).tolist()}
            r['widthAtStrapPx'] = round(w_wrist, 1)
            r['edgesAtStrapPx'] = [pt_w.round(1).tolist(), pb_w.round(1).tolist()]
        # hand line cross-section: the wrist point
        x0, y0, x1, y1 = HAND_LINE[key]
        hl_d = np.array([x1 - x0, y1 - y0], float)
        hl_d /= np.linalg.norm(hl_d)
        ts = np.arange(-80, np.hypot(x1 - x0, y1 - y0) + 120, 1.0)
        hn = np.array([hl_d[1], -hl_d[0]])  # normal toward the hand side (right of a downward line)
        if hn[0] < 0:
            hn = -hn
        inside = np.zeros(len(ts), bool)
        for off in range(2, 10):
            pts = np.array([x0, y0])[None, :] + ts[:, None] * hl_d[None, :] + off * hn[None, :]
            inside |= ndi.map_coordinates(hand.astype(np.float32), [pts[:, 1], pts[:, 0]], order=0) > 0.5
        pts = np.array([x0, y0])[None, :] + ts[:, None] * hl_d[None, :] + 2 * hn[None, :]
        idx = np.nonzero(inside)[0]
        if len(idx):
            # the run nearest the line's middle
            runs = np.split(idx, np.nonzero(np.diff(idx) > 3)[0] + 1)
            mid = len(ts) // 2
            run = min(runs, key=lambda q: min(abs(q - mid)))
            pa, pb = pts[run[0]], pts[run[-1]]
            wp = (pa + pb) / 2
            r['wristSectionPx'] = [pa.round(1).tolist(), pb.round(1).tolist()]
            r['wristSectionLengthPx'] = round(float(np.linalg.norm(pb - pa)), 1)
            r['wristPx'] = wp.round(1).tolist()
            r['wristFrac'] = [round(wp[0] / W, 4), round(wp[1] / H, 4)]
        else:
            wp = None
        # forearm width at the wrist measured on the silhouette, perpendicular to the centre line, at the strap
        # entry into the frame
        L = np.nonzero(A[:, 0:3].any(1))[0]
        Bt = np.nonzero(A[H - 3:H, :].any(0))[0]
        r['entryLeftBorderY'] = [int(L.min()), int(L.max())] if len(L) else None
        r['entryBottomBorderX'] = [int(Bt.min()), int(Bt.max())] if len(Bt) else None
        if bl2 is not None and tl2 is not None:
            dt2 = tl2[1] if tl2[1][0] > 0 else -tl2[1]
            db2 = bl2[1] if bl2[1][0] > 0 else -bl2[1]
            dc2 = (dt2 + db2) / np.linalg.norm(dt2 + db2)
            # width where the centre line meets the frame's left edge
            p_edge_t = intersect((tl2[0], tl2[1]), (np.array([0.0, 0.0]), np.array([0.0, 1.0])))
            p_edge_b = intersect((bl2[0], bl2[1]), (np.array([0.0, 0.0]), np.array([0.0, 1.0])))
            cen = (p_edge_t + p_edge_b) / 2
            w_edge, _, _ = perp_width((tl2[0], tl2[1]), (bl2[0], bl2[1]), dc2, cen)
            r['farCentreLineDeg'] = round(angle_deg(dc2), 2)
            r['widthAtLeftFrameEdgePx'] = round(w_edge, 1)
            r['edgesAtLeftFrameEdgeY'] = [round(float(p_edge_t[1]), 1), round(float(p_edge_b[1]), 1)]
        # hand
        hy, hx = np.nonzero(hand)
        P = np.stack([hx, hy], 1).astype(float)
        r['handBoxPx'] = [int(hx.min()), int(hy.min()), int(hx.max()), int(hy.max())]
        r['handPixels'] = int(len(hx))
        c = P.mean(0)
        u, s, vt = np.linalg.svd(P - c, full_matrices=False)
        ax = vt[0] if vt[0][0] > 0 else -vt[0]
        r['handPcaAxisDeg'] = round(angle_deg(ax), 2)
        r['handPcaRatio'] = round(float(s[0] / s[1]), 3)
        if wp is not None:
            dist = np.linalg.norm(P - wp, axis=1)
            Lh = dist.max()
            tip = P[np.argmax(dist)]
            far = P[dist > 0.85 * Lh]
            fd = far.mean(0) - wp
            r['handLengthPx'] = round(float(Lh), 1)
            r['farthestTipPx'] = tip.round(1).tolist()
            r['fingerDirectionDeg'] = round(angle_deg(fd), 2)
            distal = np.zeros_like(hand)
            dmask = dist > 0.7 * Lh
            distal[hy[dmask], hx[dmask]] = True
            op = ndi.binary_opening(distal, np.ones((5, 5)))
            lab, nl = ndi.label(op)
            szs = ndi.sum(op, lab, range(1, nl + 1)) if nl else []
            r['distalLobes'] = int(sum(1 for s_ in szs if s_ > 150))
            dp = np.stack(np.nonzero(distal)[::-1], 1).astype(float)
            if len(dp) > 10:
                hull = ConvexHull(dp)
                r['distalHullFill'] = round(float(len(dp) / hull.volume), 3)
        if key == 'g':
            for k in ('wristViewport', 'knucklesViewport', 'elbowViewport'):
                v = truth['arm'][k]
                r['truth_' + k.replace('Viewport', 'Px')] = [round(v[0] * W, 1), round((1 - v[1]) * H, 1)]
            if wp is not None:
                tw = np.array(r['truth_wristPx'])
                r['wristErrorPx'] = round(float(np.linalg.norm(wp - tw)), 1)
        res[key] = r
        print(key, json.dumps(r))
        # overlay
        vis = a.copy()
        vis[fore] = (vis[fore] * 0.6 + np.array([255, 60, 0]) * 0.4).astype(np.uint8)
        vis[hand] = (vis[hand] * 0.6 + np.array([255, 0, 200]) * 0.4).astype(np.uint8)
        im = Image.fromarray(vis)
        d = ImageDraw.Draw(im, 'RGBA')
        for ln in (tl, bl, tl2, bl2):
            if ln is None:
                continue
            p, dd = ln[0], ln[1]
            d.line([tuple(p - dd * 2000), tuple(p + dd * 2000)], fill=(255, 255, 0, 200), width=2)
        for ln, col in ((WRIST_LINE[key], (0, 255, 255)), (HAND_LINE[key], (0, 255, 0))):
            d.line([ln[:2], ln[2:]], fill=col + (255,), width=2)
        if wp is not None:
            d.ellipse([wp[0] - 7, wp[1] - 7, wp[0] + 7, wp[1] + 7], outline=(255, 0, 0), width=3)
            d.line([tuple(wp), tuple(tip)], fill=(255, 0, 0, 255), width=2)
        if key == 'g':
            for k in ('truth_wristPx', 'truth_knucklesPx', 'truth_elbowPx'):
                p = r[k]
                d.rectangle([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], outline=(0, 255, 0), width=3)
        im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, f'arm-{key}.png'))
    json.dump(res, open(os.path.join(OUT, 'arm.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
