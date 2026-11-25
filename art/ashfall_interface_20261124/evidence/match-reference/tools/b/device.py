"""The device (the Anchor housing, without the strap): segment, then fit its outline.

Mask: low-chroma dark metal (max(R,G,B) < 120 and (max - min) / max < 0.38) or cyan light (B - R > 60), inside an ROI
polygon read by eye that keeps the housing and leaves out the strap and the forearm (ROI below: the only hand-set
part; the strap is as dark as the housing, so their boundary comes from the ROI, the top and right sides from the
mask). Largest component, closed 9 x 9, holes filled. Outline: convex hull; summary: the minimum-area rectangle of
the hull (rotating calipers): centre, the two side lengths, the direction of the longer side.
Our frame: the snapshot's device face centre projected, for reference.
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
from common import load, OUT, W, H, project, angle_deg

HERE = os.path.dirname(os.path.abspath(__file__))
ROI = {
    'c3': [(918, 676), (1072, 668), (1104, 740), (1102, 872), (948, 884), (912, 782)],
    'c4': [(918, 672), (1072, 666), (1104, 740), (1102, 872), (948, 884), (912, 782)],
    'g': [(922, 704), (1118, 704), (1146, 760), (1146, 900), (1110, 972), (958, 978), (918, 860)],
}
SEED = {'c3': (1000, 760), 'c4': (1000, 760), 'g': (1040, 820)}


def inside(poly, xs, ys):
    res = np.zeros(xs.shape, bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cond = ((y1 > ys) != (y2 > ys)) & (xs < (x2 - x1) * (ys - y1) / ((y2 - y1) + 1e-12) + x1)
        res ^= cond
    return res


def min_area_rect(pts):
    hull = pts[ConvexHull(pts).vertices]
    best = None
    for i in range(len(hull)):
        e = hull[(i + 1) % len(hull)] - hull[i]
        u = e / np.linalg.norm(e)
        v = np.array([-u[1], u[0]])
        a, b = hull @ u, hull @ v
        area = (a.max() - a.min()) * (b.max() - b.min())
        if best is None or area < best[0]:
            c = u * (a.max() + a.min()) / 2 + v * (b.max() + b.min()) / 2
            best = (area, c, u, v, a.max() - a.min(), b.max() - b.min())
    area, c, u, v, la, lb = best
    if lb > la:
        u, v, la, lb = v, u, lb, la
    if u[1] > 0:
        u = -u  # long axis pointing up the screen
    corners = [c + s * u * la / 2 + t * v * lb / 2 for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    return hull, c, u, la, lb, np.array(corners)


def main():
    res = {}
    yy, xx = np.mgrid[0:H, 0:W]
    for key in ('c3', 'c4', 'g'):
        a = load(key).astype(np.float32)
        mx, mn = a.max(2), a.min(2)
        sat = (mx - mn) / (mx + 1)
        m = ((mx < 120) & (sat < 0.38)) | (a[..., 2] - a[..., 0] > 60)
        roi = inside(ROI[key], xx.astype(float), yy.astype(float))
        m &= roi
        m = ndi.binary_closing(m, np.ones((5, 5))) & roi
        lab, n = ndi.label(m)
        sizes = ndi.sum(m, lab, range(1, n + 1))
        comp = lab == (int(np.argmax(sizes)) + 1)
        comp = ndi.binary_fill_holes(comp)
        ys, xs = np.nonzero(comp)
        pts = np.stack([xs, ys], 1).astype(float)
        hull, c, u, la, lb, rc = min_area_rect(pts)
        r = {'centrePx': c.round(1).tolist(), 'centreFrac': [round(c[0] / W, 4), round(c[1] / H, 4)],
             'longSidePx': round(float(la), 1), 'shortSidePx': round(float(lb), 1),
             'longAxisDeg': round(angle_deg(u), 2),
             'bboxPx': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
             'bboxWidthPx': int(xs.max() - xs.min() + 1), 'bboxHeightPx': int(ys.max() - ys.min() + 1),
             'areaPx': int(comp.sum()), 'hullPx': hull.round(0).astype(int).tolist(),
             'rectCornersPx': rc.round(1).tolist()}
        # the mark on the face (the inverted V): bright cyan component nearest the housing's centre, away from the
        # light bars (middle 25 % to 75 % of the housing's height)
        cyan = (a[..., 2] - a[..., 0] > 80) & (a[..., 1] > 120) & comp
        y0, y1 = ys.min(), ys.max()
        band = (yy > y0 + 0.25 * (y1 - y0)) & (yy < y0 + 0.75 * (y1 - y0))
        cl, cn = ndi.label(cyan & band)
        if cn:
            cents = ndi.center_of_mass(cyan & band, cl, range(1, cn + 1))
            szs = ndi.sum(cyan & band, cl, range(1, cn + 1))
            cand = [(np.hypot(cx - c[0], cy - c[1]), i) for i, (cy, cx) in enumerate(cents) if szs[i] > 80]
            if cand:
                _, i = min(cand)
                vy, vx = np.nonzero(cl == i + 1)
                r['markCentrePx'] = [round(float(vx.mean()), 1), round(float(vy.mean()), 1)]
                r['markBoxPx'] = [int(vx.min()), int(vy.min()), int(vx.max()), int(vy.max())]
        if key == 'g':
            t = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
            r['truthFaceCentrePx'] = project(np.array(t['arm']['face'])).round(1).tolist()
            r['truthDeviceOriginPx'] = project(np.array(t['arm']['device'])).round(1).tolist()
        res[key] = r
        print(key, json.dumps({k: v for k, v in r.items() if k != 'hullPx'}))
        vis = load(key).copy()
        vis[comp] = (vis[comp] * 0.55 + np.array([255, 0, 255]) * 0.45).astype(np.uint8)
        im = Image.fromarray(vis)
        d = ImageDraw.Draw(im, 'RGBA')
        d.line([tuple(p) for p in ROI[key]] + [tuple(ROI[key][0])], fill=(255, 255, 0, 160), width=1)
        d.line([tuple(p) for p in hull] + [tuple(hull[0])], fill=(0, 255, 0, 230), width=2)
        d.line([tuple(p) for p in rc] + [tuple(rc[0])], fill=(255, 0, 0, 230), width=2)
        d.line([tuple(c), tuple(c + u * la / 2)], fill=(0, 160, 255, 255), width=2)
        x0, y0 = int(c[0]) - 180, int(c[1]) - 170
        im.crop((x0, y0, x0 + 360, y0 + 340)).resize((720, 680), Image.LANCZOS).save(os.path.join(OUT, f'device-{key}.png'))
    json.dump(res, open(os.path.join(OUT, 'device.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
