"""The device: outline of the housing (without the strap) and of its face (the screen inside the bezel), by an
eye-placed polygon whose every side is then snapped to the strongest luminance edge within +-SNAP px.

Per side: normals every 2 px (the middle 70 % of the side), the position of the largest gradient magnitude
(Gaussian sigma 1 px, Sobel) along each normal, a line fitted through them with 2.5-sigma rejection; the new vertices
are the intersections of neighbouring lines. A side whose mean peak gradient is under WEAK keeps its eye-placed line
(reported as 'kept'). Summary: polygon centroid, bounding box, minimum-area rectangle (centre, sides, long-axis
direction: the longer side's direction, pointing up the screen). The face's own axes: the direction from the middle of
its bottom side to the middle of its top side ('up' on the device), and from its left side's middle to its right
side's middle ('across').
Our frame: the snapshot's face centre (lens position projected) for reference.
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from common import load, OUT, W, H, project, fit_line, intersect, angle_deg, poly_area
from device import min_area_rect

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = 6
WEAK = 14.0
HOUSING = {
    'c3': [(940, 690), (1022, 678), (1064, 712), (1097, 800), (1083, 870), (1000, 890), (950, 866), (930, 800),
           (925, 712)],
    'g': [(950, 708), (1090, 712), (1108, 738), (1145, 895), (1112, 975), (965, 980), (925, 880), (920, 762),
          (936, 722)],
}
HOUSING['c4'] = HOUSING['c3']
FACE = {
    'c3': [(955, 712), (1047, 700), (1081, 795), (995, 822)],
    'g': [(984, 756), (1081, 756), (1110, 870), (1004, 880)],
}
FACE['c4'] = FACE['c3']


def grad(a):
    L = ndi.gaussian_filter(a.astype(np.float32).mean(2), 1.0)
    gx, gy = ndi.sobel(L, 1), ndi.sobel(L, 0)
    return np.hypot(gx, gy) / 8.0


def snap(G, poly):
    poly = [np.array(p, float) for p in poly]
    n = len(poly)
    lines, info = [], []
    for i in range(n):
        p0, p1 = poly[i], poly[(i + 1) % n]
        L = np.linalg.norm(p1 - p0)
        d = (p1 - p0) / L
        nn = np.array([-d[1], d[0]])
        pts, peaks = [], []
        offs = np.arange(-SNAP, SNAP + 0.01, 0.5)
        for t in np.arange(0.15 * L, 0.85 * L, 2.0):
            base = p0 + d * t
            xy = base[None, :] + offs[:, None] * nn[None, :]
            prof = ndi.map_coordinates(G, [xy[:, 1], xy[:, 0]], order=1, mode='nearest')
            k = int(np.argmax(prof))
            pts.append(base + offs[k] * nn)
            peaks.append(prof[k])
        strength = float(np.mean(peaks)) if peaks else 0.0
        if strength < WEAK or len(pts) < 5:
            lines.append((p0, d))
            info.append({'side': i, 'kept': True, 'meanPeak': round(strength, 1)})
            continue
        c, dd, rms, ninl = fit_line(pts)
        if np.dot(dd, d) < 0:
            dd = -dd
        lines.append((c, dd))
        info.append({'side': i, 'kept': False, 'meanPeak': round(strength, 1), 'rmsPx': round(rms, 2),
                     'shiftPx': round(float(np.dot(c - p0, nn)), 1)})
    verts = [intersect(lines[i - 1], lines[i]) for i in range(n)]
    return np.array(verts), info


def summarise(poly):
    hull, c, u, la, lb, rc = min_area_rect(poly)
    cen = poly.mean(0)
    return {'centroidPx': cen.round(1).tolist(), 'centroidFrac': [round(cen[0] / W, 4), round(cen[1] / H, 4)],
            'bboxPx': [round(float(poly[:, 0].min()), 1), round(float(poly[:, 1].min()), 1),
                       round(float(poly[:, 0].max()), 1), round(float(poly[:, 1].max()), 1)],
            'bboxWidthPx': round(float(np.ptp(poly[:, 0])), 1), 'bboxHeightPx': round(float(np.ptp(poly[:, 1])), 1),
            'minRect': {'centrePx': c.round(1).tolist(), 'longPx': round(float(la), 1), 'shortPx': round(float(lb), 1),
                        'longAxisDeg': round(angle_deg(u), 2)},
            'areaPx': round(float(poly_area(poly)), 0), 'polygonPx': poly.round(1).tolist()}


def main():
    res = {}
    for key in ('c3', 'c4', 'g'):
        a = load(key)
        G = grad(a)
        hv, hinfo = snap(G, HOUSING[key])
        fv, finfo = snap(G, FACE[key])
        r = {'housing': summarise(hv), 'housingSides': hinfo, 'face': summarise(fv), 'faceSides': finfo}
        TL, TR, BR, BL = fv
        upv = (TL + TR) / 2 - (BL + BR) / 2
        acr = (TR + BR) / 2 - (TL + BL) / 2
        r['face']['upAxisDeg'] = round(angle_deg(upv), 2)
        r['face']['acrossAxisDeg'] = round(angle_deg(acr), 2)
        r['face']['upLengthPx'] = round(float(np.linalg.norm(upv)), 1)
        r['face']['acrossLengthPx'] = round(float(np.linalg.norm(acr)), 1)
        r['face']['centrePx'] = (fv.mean(0)).round(1).tolist()
        if key == 'g':
            t = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
            tf = project(np.array(t['arm']['face']))
            r['truthFaceCentrePx'] = tf.round(1).tolist()
            r['faceCentreErrorPx'] = round(float(np.linalg.norm(fv.mean(0) - tf)), 1)
        res[key] = r
        print(key, json.dumps({'housing': {k: v for k, v in r['housing'].items() if k != 'polygonPx'},
                               'face': {k: v for k, v in r['face'].items() if k != 'polygonPx'},
                               'housingSides': hinfo, 'faceSides': finfo,
                               'truth': r.get('truthFaceCentrePx'), 'err': r.get('faceCentreErrorPx')}))
        im = Image.fromarray(a.copy())
        d = ImageDraw.Draw(im, 'RGBA')
        d.line([tuple(p) for p in HOUSING[key]] + [tuple(HOUSING[key][0])], fill=(255, 255, 0, 120), width=1)
        d.line([tuple(p) for p in hv] + [tuple(hv[0])], fill=(255, 0, 255, 255), width=2)
        d.line([tuple(p) for p in fv] + [tuple(fv[0])], fill=(0, 255, 0, 255), width=2)
        rc = np.array(r['housing']['minRect']['centrePx'])
        if key == 'g':
            d.ellipse([tf[0] - 5, tf[1] - 5, tf[0] + 5, tf[1] + 5], outline=(255, 0, 0), width=2)
        cx, cy = hv.mean(0)
        im.crop((int(cx) - 170, int(cy) - 170, int(cx) + 170, int(cy) + 170)).resize((680, 680), Image.LANCZOS).save(
            os.path.join(OUT, f'device2-{key}.png'))
    json.dump(res, open(os.path.join(OUT, 'device2.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
