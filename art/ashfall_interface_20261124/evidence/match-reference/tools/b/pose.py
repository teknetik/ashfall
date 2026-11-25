"""Recover the workspace's plane from its quadrilateral: a rectangle of unknown aspect seen by our camera
(vertical field of view 50 degrees, 16:9, principal point at the centre, square pixels).

Lens space as in Unity: x right, y up, z forward (left-handed). The rectangle: centre T, rotation R, half-height 1
(scale is not observable), half-width k. Corners TL, TR, BR, BL = T + R (-+k, +-1, 0). R = Ry(ey) Rx(ex) Rz(ez), the
order and signs of Unity's Quaternion.Euler (checked against the composition pass's R columns for (-2.84, 8.35,
-2.99)), so (ex, ey, ez) can be typed into `surfaceEuler`.

Sign convention asked for by the task (all from the camera-facing, screen-parallel pose):
  yaw   > 0 : the right edge is FURTHER from the camera (in depth, lens z) than the left edge.   yaw = -ey
  pitch > 0 : the top edge is FURTHER from the camera (in depth) than the bottom edge.          pitch = +ex
  roll  > 0 : the panel turned counter-clockwise as the viewer sees it (its right end up).       roll = +ez
Also reported, independent of any Euler order:
  yawGeom   = asin((z of right-edge midpoint - z of left-edge midpoint) / width)  (same sign as yaw)
  pitchGeom = asin((z of top-edge midpoint - z of bottom-edge midpoint) / height) (same sign as pitch)
  offFacing = angle between the panel's normal and the line from its centre to the eye, split into a horizontal and a
              vertical part (0 = squarely facing the eye; the panel is right of and above the axis, so a screen-parallel
              panel is NOT facing the eye: it is off by the angle of its centre's line of sight).
Least squares on the 8 corner coordinates (7 unknowns); the residual says how far the painted quad is from any
rectangle seen by this camera. Monte Carlo: every corner coordinate jittered with N(0, SIGMA^2), 400 draws.
"""
import json
import os
import sys
import numpy as np
from scipy.optimize import least_squares
from common import OUT, W, H, VFOV, fx_fy, project, pix_to_ray

HERE = os.path.dirname(os.path.abspath(__file__))
SIGMA = float(os.environ.get('SIGMA', '1.5'))


def R_unity(ex, ey, ez):
    ax, ay, az = np.radians([ex, ey, ez])
    Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    Ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
    Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


def corners3d(p):
    ex, ey, ez, tx, ty, tz, k = p
    R = R_unity(ex, ey, ez)
    T = np.array([tx, ty, tz])
    loc = np.array([[-k, 1, 0], [k, 1, 0], [k, -1, 0], [-k, -1, 0]], float)
    return T + loc @ R.T, R


def residual(p, q):
    P, _ = corners3d(p)
    if np.any(P[:, 2] <= 1e-3):
        return np.full(8, 1e3)
    return (project(P) - q).ravel()


def solve(q):
    q = np.asarray(q, float)
    c = q.mean(0)
    ray = pix_to_ray(*c)
    f, _ = fx_fy()
    hpx = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    wpx = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
    z = 2 * f / hpx
    best = None
    for ey0 in (-15, 0, 15):
        for ex0 in (-8, 0, 8):
            p0 = [ex0, ey0, 0, ray[0] * z, ray[1] * z, z, wpx / hpx]
            r = least_squares(residual, p0, args=(q,), method='lm', xtol=1e-12, ftol=1e-12, max_nfev=5000)
            if best is None or r.cost < best.cost:
                best = r
    return best.x, np.sqrt(np.mean(best.fun ** 2)), best.fun.reshape(4, 2)


def describe(p):
    P, R = corners3d(p)
    ex, ey, ez, tx, ty, tz, k = p
    T = np.array([tx, ty, tz])
    TL, TR, BR, BL = P
    zr, zl = (TR[2] + BR[2]) / 2, (TL[2] + BL[2]) / 2
    zt, zb = (TL[2] + TR[2]) / 2, (BL[2] + BR[2]) / 2
    width, height = 2 * k, 2.0
    n = -R[:, 2]  # front normal (the quad's front faces local -z, toward the camera)
    to_eye = -T / np.linalg.norm(T)
    off = np.degrees(np.arccos(np.clip(np.dot(n, to_eye), -1, 1)))
    off_h = np.degrees(np.arctan2(n[0], -n[2]) - np.arctan2(to_eye[0], -to_eye[2]))
    off_v = np.degrees(np.arctan2(n[1], np.hypot(n[0], n[2])) - np.arctan2(to_eye[1], np.hypot(to_eye[0], to_eye[2])))
    dist = np.linalg.norm(P, axis=1)
    return {
        'unityEuler': [round(float(ex), 2), round(float(ey), 2), round(float(ez), 2)],
        'yaw': round(float(-ey), 2), 'pitch': round(float(ex), 2), 'roll': round(float(ez), 2),
        'yawGeom': round(float(np.degrees(np.arcsin((zr - zl) / width))), 2),
        'pitchGeom': round(float(np.degrees(np.arcsin((zt - zb) / height))), 2),
        'aspect': round(float(k), 4),
        'offFacingDeg': round(float(off), 2), 'offFacingHorizDeg': round(float(off_h), 2),
        'offFacingVertDeg': round(float(off_v), 2),
        'centreLineOfSightDeg': [round(float(np.degrees(np.arctan2(T[0], T[2]))), 2),
                                 round(float(np.degrees(np.arctan2(T[1], np.hypot(T[0], T[2])))), 2)],
        'cornerDistanceOverHeight': [round(float(d / height), 4) for d in dist],
        'farOverNearCorner': round(float(dist.max() / dist.min()), 4),
        'centreDistanceOverHeight': round(float(np.linalg.norm(T) / height), 4),
        'ifWidth0p2434m': {'centreDistanceM': round(float(np.linalg.norm(T) * 0.2434 / width), 4),
                           'cornerDistanceM': [round(float(d * 0.2434 / width), 4) for d in dist],
                           'centreLensM': [round(float(v * 0.2434 / width), 4) for v in T]},
    }


def monte_carlo(q, n=400, sigma=SIGMA, seed=1):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        qq = q + rng.normal(0, sigma, q.shape)
        p, rms, _ = solve(qq)
        d = describe(p)
        out.append([d['yaw'], d['pitch'], d['roll'], d['aspect'], d['offFacingDeg'], d['yawGeom'], d['pitchGeom']])
    out = np.array(out)
    keys = ['yaw', 'pitch', 'roll', 'aspect', 'offFacingDeg', 'yawGeom', 'pitchGeom']
    return {k: round(float(out[:, i].std()), 3) for i, k in enumerate(keys)}


def edge_ratio_angles(q):
    """Yaw from the two vertical edges' screen heights alone, pitch from the two horizontal edges' screen widths alone.
    An edge parallel to the image plane at depth z projects to a length proportional to 1/z, and its midpoint's
    lens x (or y) is (u - cx) z / f, so the depth step across the panel and its lateral step give the angle without
    any Euler order. Same sign convention as yaw and pitch."""
    f, _ = fx_fy()
    TL, TR, BR, BL = q
    hL, hR = np.linalg.norm(BL - TL), np.linalg.norm(BR - TR)
    uL, uR = (TL[0] + BL[0]) / 2 - W / 2, (TR[0] + BR[0]) / 2 - W / 2
    zL, zR = 1 / hL, 1 / hR
    yaw = np.degrees(np.arctan2(zR - zL, uR * zR / f - uL * zL / f))
    wT, wB = np.linalg.norm(TR - TL), np.linalg.norm(BR - BL)
    vT, vB = H / 2 - (TL[1] + TR[1]) / 2, H / 2 - (BL[1] + BR[1]) / 2
    zT, zB = 1 / wT, 1 / wB
    pitch = np.degrees(np.arctan2(zT - zB, vT * zT / f - vB * zB / f))
    return round(float(yaw), 2), round(float(pitch), 2)


def vanishing_axes(q):
    """The panel's own axes from the vanishing points of its two pairs of opposite sides (focal length known):
    x axis = (top line) x (bottom line), y axis = (left line) x (right line), in normalised camera coordinates with
    y up. A painted quad that is not a perspective rectangle shows as skew (x and y axes not at 90 degrees). Each
    axis gives its own angles: yawX from the x axis (right end further = positive), pitchY from the y axis (top
    further = positive), rollX = the x axis' elevation (right end up = positive), leanY = the y axis' turn toward
    -x (counter-clockwise = positive)."""
    f, _ = fx_fy()
    n = lambda p: np.array([(p[0] - W / 2) / f, -(p[1] - H / 2) / f, 1.0])
    TL, TR, BR, BL = [n(p) for p in q]
    dx = np.cross(np.cross(TL, TR), np.cross(BL, BR))
    dy = np.cross(np.cross(BL, TL), np.cross(BR, TR))
    dx /= np.linalg.norm(dx)
    dy /= np.linalg.norm(dy)
    if dx[0] < 0:
        dx = -dx
    if dy[1] < 0:
        dy = -dy
    skew = np.degrees(np.arccos(np.clip(np.dot(dx, dy), -1, 1))) - 90
    return {'yawX': round(float(np.degrees(np.arctan2(dx[2], dx[0]))), 2),
            'rollX': round(float(np.degrees(np.arctan2(dx[1], np.hypot(dx[0], dx[2])))), 2),
            'pitchY': round(float(np.degrees(np.arctan2(dy[2], dy[1]))), 2),
            'leanY': round(float(np.degrees(np.arctan2(-dy[0], dy[1]))), 2),
            'skewDeg': round(float(skew), 2)}


def leave_one_out(q, k):
    """Drop one corner at a time; solve the other three exactly with the aspect fixed at the full fit's."""
    out = []
    for drop in range(4):
        keep = [i for i in range(4) if i != drop]

        def resid(p):
            P, _ = corners3d(list(p) + [k])
            if np.any(P[:, 2] <= 1e-3):
                return np.full(6, 1e3)
            return (project(P)[keep] - q[keep]).ravel()
        best = None
        p_full, _, _ = solve(q)
        r = least_squares(resid, p_full[:6], method='lm', xtol=1e-12, ftol=1e-12, max_nfev=5000)
        d = describe(list(r.x) + [k])
        out.append({'dropped': ['TL', 'TR', 'BR', 'BL'][drop], 'yaw': d['yaw'], 'pitch': d['pitch'], 'roll': d['roll'],
                    'residualPx': round(float(np.sqrt(np.mean(r.fun ** 2))), 2)})
    ys = [o['yaw'] for o in out]
    ps = [o['pitch'] for o in out]
    rs = [o['roll'] for o in out]
    return {'solutions': out, 'yawRange': [min(ys), max(ys)], 'pitchRange': [min(ps), max(ps)],
            'rollRange': [min(rs), max(rs)]}


def main():
    res = {}
    truth = json.load(open(os.path.join(HERE, 'truth_ccheck1.json')))
    for key in sys.argv[1:] or ['c3', 'c4', 'g']:
        m = json.load(open(os.path.join(OUT, f'ws-{key}.json')))
        q = np.array([m['cornersPx'][c] for c in ('TL', 'TR', 'BR', 'BL')], float)
        p, rms, resid = solve(q)
        d = describe(p)
        d['fitRmsPx'] = round(float(rms), 2)
        d['cornerResidualPx'] = resid.round(2).tolist()
        d['sigma1p5'] = monte_carlo(q)
        d['edgeRatioYawPitch'] = edge_ratio_angles(q)
        d['vanishingAxes'] = vanishing_axes(q)
        d['leaveOneOut'] = leave_one_out(q, p[6])
        if key == 'g':
            # the same solve on the true corners (camera model and solver alone), and the truth itself
            qt = project(np.array(truth['cornersLens']))
            pt, rmst, _ = solve(qt)
            d['solveOnTrueCorners'] = describe(pt)
            d['solveOnTrueCorners']['fitRmsPx'] = round(float(rmst), 4)
            se = truth['surfaceEuler']
            sz = truth['surfaceSize']
            Pt = np.array(truth['cornersLens'])
            Tt = Pt.mean(0)
            R = R_unity(*se)
            k = sz[0] / sz[1]
            ptrue = [se[0], se[1], se[2], *(Tt / (sz[1] / 2)), k]
            d['truth'] = describe(ptrue)
            d['truth']['surfaceSizeM'] = sz
            d['truth']['cornerDistanceM'] = [round(float(v), 4) for v in np.linalg.norm(Pt, axis=1)]
            d['errorVsTruth'] = {kk: round(float(d[kk] - d['truth'][kk]), 2) for kk in
                                 ('yaw', 'pitch', 'roll', 'yawGeom', 'pitchGeom', 'aspect', 'offFacingDeg')}
        res[key] = d
        print(key, json.dumps(d))
    json.dump(res, open(os.path.join(OUT, 'pose.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
