"""Anchor composition design (24 Nov 2026), built in this order:

  A. the workspace's screen quad (a design target close to concept 1, a little larger, top clear of the compass),
     fitted as a flat rectangle for a 50 degree, 16:9 camera (rotation kept near concept-1-spec 3.3 A);
  B. the light edge (beam origin) placed in 3D just BEHIND the workspace's plane, under its bottom-left cut;
     the workspace is that fitted rectangle scaled about the eye until its plane passes BEHIND metres in front of
     the light edge at the chosen light depth (scaling about the eye keeps the screen quad exactly);
  C. the arm solved backwards from the light edge (wrist target, shoulder and elbow pole for the existing IK, plus the
     two proposed controls dorsalUp and handBend), searched for the concept's arm read;
  D. checks, the numbers for SHOT.md (design.json) and overlay pictures over concept 1 and over af6.

Arm model and projection from construct.py (calibrated there on the af6 snapshot and frame: elbow, device, emitter
exact; device face within 0.014; fist top 0.697 vs 0.696; forearm top at the device 0.784 vs 0.785).
Run: uv run --offline --with numpy --with scipy --with pillow python design.py
"""
import json
import math
import os
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construct as K  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
scr, unit, euler, rot_axis = K.scr, K.unit, K.euler, K.rot_axis
PX = lambda q: np.array([q[0] * 1920, q[1] * 1080])

# ---------------------------------------------------------------- A. target quad (normalised, y from the top)
# Concept 1 painted: TL (0.5156, 0.1126) TR (0.9575, 0.0983) BR (0.9121, 0.6993) BL (0.4659, 0.6642), share 0.256.
TARGET = np.array(json.loads(os.environ['TARGET_'])) if os.environ.get('TARGET_') else \
    np.array([(0.485, 0.090), (0.955, 0.083), (0.918, 0.672), (0.450, 0.649)])
CONCEPT_EULER = (-3.9, 8.6, -3.7)
ASPECT = float(os.environ.get("ASPECT", "1.318"))   # > 0: hold width / height (concept 3.3 A: 1.318)


def quad_of(C, R, w, h):
    ex, ey = R[:, 0], R[:, 1]
    return [C + ey * h, C + ex * w + ey * h, C + ex * w, C]


def fit_quad(target):
    """Flat rectangle through the target quad: unknowns pitch, yaw, roll, w, h and the BL corner's direction (at
    distance 1). Soft prior: yaw and pitch near concept 3.3 A (3 px per degree)."""
    def unpack(x):
        p, y, r, w, h, bx, by = x
        if ASPECT > 0:
            h = w / ASPECT
        return euler(p, y, r), unit([bx, by, 1.0]), w, h

    def res(x):
        R, C, w, h = unpack(x)
        q = [scr(v) for v in quad_of(C, R, w, h)]
        e = []
        for a, b in zip(q, target):
            e += [(a[0] - b[0]) * 1920, (a[1] - b[1]) * 1080]
        e += [(x[0] - CONCEPT_EULER[0]) * 3, (x[1] - CONCEPT_EULER[1]) * 3]
        return e
    sol = least_squares(res, [CONCEPT_EULER[0], CONCEPT_EULER[1], CONCEPT_EULER[2], .66, .5, -.05, .45])
    R, C, w, h = unpack(sol.x)
    q = [scr(v) for v in quad_of(C, R, w, h)]
    err = [float(np.hypot(*(PX(a) - PX(b)))) for a, b in zip(q, target)]
    return dict(euler=sol.x[:3], R=R, C=C, w=w, h=h, quad=q, errPx=err)


# ---------------------------------------------------------------- B. light edge behind the plane
CUT = tuple(json.loads(os.environ.get("CUT_", "[0.352, 0.112]")))               # beamCut: fractions of width and height
LIGHT_ON_PLANE = (float(os.environ.get("LU_", "0.165")), float(os.environ.get("LV_", "-0.045")))  # eye ray through the light edge meets the plane here (fractions of w, h from BL)
BEHIND = 0.022                    # metres the light edge lies behind the plane (along the back normal)
LIGHT_DEPTH = 0.372               # lens z of the light edge (af6's emitter: 0.369)


def place(fit, light_on_plane=LIGHT_ON_PLANE, behind=BEHIND, depth=LIGHT_DEPTH):
    R, C1, w1, h1 = fit['R'], fit['C'], fit['w'], fit['h']
    Q1 = C1 + R[:, 0] * w1 * light_on_plane[0] + R[:, 1] * h1 * light_on_plane[1]
    nb = R[:, 2]
    k = (depth - behind * Q1[2] / np.dot(nb, Q1)) / Q1[2]
    Q = Q1 * k
    L = Q * (1 + behind / np.dot(nb, Q))
    C, w, h = C1 * k, w1 * k, h1 * k
    return dict(k=k, C=C, w=w, h=h, L=L, Q=Q, eLocal=R.T @ (L - C), R=R)


# ---------------------------------------------------------------- C. the arm, backwards from the light edge
RIM_ACROSS, RIM_DORSAL = 0.029, 0.012   # light edge: middle of the device face's upper rim
FIST_BELOW_LIGHT = float(os.environ.get('FIST_BELOW_LIGHT', '0.022'))  # concept: 0.023 below the emitter slot centre
FACE_MAX = float(os.environ.get('FACE_MAX', '32'))      # degrees; af6 shows the face at 39
DORSAL_UPS = (0, 5, 10, 15, 20, 25, 30, 35)
HAND_BENDS = (0, 5, 10, 15, 20, 25, 30)
FORE_YAWS = tuple(range(6, 42, 2))
FORE_PITCHES = tuple(range(-12, 16, 2))


def arm_for(L, fore_yaw, fore_pitch, dorsal_up, S0=(-.205, -.285, .075)):
    yr, pr = math.radians(fore_yaw), math.radians(fore_pitch)
    a = np.array([math.cos(pr) * math.cos(yr), math.sin(pr), math.cos(pr) * math.sin(yr)])
    W = np.array(L, float)
    for _ in range(40):
        eye = -W
        d0 = unit(eye - np.dot(eye, a) * a)
        upp = unit(np.array([0, 1.0, 0]) - a[1] * a)
        dd = rot_axis(d0, a, dorsal_up)
        if np.dot(rot_axis(d0, a, 5), upp) < np.dot(d0, upp):
            dd = rot_axis(d0, a, -dorsal_up)
        c = unit(np.cross(a, dd))
        if c[1] < 0:
            c = -c
        W = L - a * (K.DEV_ALONG - K.LF) - dd * (K.DEV_DORSAL + RIM_DORSAL) - c * RIM_ACROSS
    elbow = W - a * K.LF
    S = elbow + unit(np.asarray(S0) - elbow) * K.LU
    dirn = unit(W - S)
    Lsw = np.linalg.norm(W - S)
    along = (K.LU ** 2 + Lsw ** 2 - K.LF ** 2) / (2 * Lsw)
    pole = unit(elbow - (S + dirn * along))
    return dict(S=S, W=W, pole=pole)


def ray_capsule_t(o_dir, p0, p1, r0, r1):
    """Smallest distance along a unit ray from the eye to a tapered capsule p0->p1 (sampled), or inf."""
    best = math.inf
    for f in np.linspace(0, 1, 41):
        c = p0 + (p1 - p0) * f
        r = r0 + (r1 - r0) * f
        t = np.dot(c, o_dir)
        d2 = np.dot(c, c) - t * t
        if d2 < r * r:
            best = min(best, t - math.sqrt(r * r - d2))
    return best


def solve(fit=None, light_on_plane=LIGHT_ON_PLANE, behind=BEHIND, depth=LIGHT_DEPTH, verbose=True):
    fit = fit or fit_quad(TARGET)
    pl = place(fit, light_on_plane, behind, depth)
    R, w, h = pl['R'], pl['w'], pl['h']
    size = (w, h)
    C = pl['C']
    quad = [scr(v) for v in quad_of(C, R, w, h)]
    a_pt = C + R[:, 1] * h * CUT[1]
    b_pt = C + R[:, 0] * w * CUT[0]
    outl3 = [C + R[:, 1] * h, C + R[:, 0] * w + R[:, 1] * h, C + R[:, 0] * w, b_pt, a_pt]
    outl = [scr(v) for v in outl3]
    Ls = scr(pl['L'])
    bottom_at = lambda x: quad[3][1] + (quad[2][1] - quad[3][1]) * (x - quad[3][0]) / (quad[2][0] - quad[3][0])
    best = None
    for fy in FORE_YAWS:
        for fp in FORE_PITCHES:
            for du in DORSAL_UPS:
                for hb in HAND_BENDS:
                    A = arm_for(pl['L'], fy, fp, du)
                    m = K.arm(A['S'], A['W'], A['pole'], du, hb)
                    if np.linalg.norm(m['rim'] - pl['L']) > 0.002:
                        continue
                    s = K.arm_screen(m)
                    need = max(Ls[1] + FIST_BELOW_LIGHT, bottom_at(s['fistTopX']) + 0.020)
                    score = max(0, abs(s['forearmAngle'] - 9) - 2) ** 2
                    score += (max(0, s['elbow'][0] - 0.10) * 100) ** 2 + (max(0, 0.85 - s['elbow'][1]) * 100) ** 2
                    score += (max(0, need - s['fistTop']) * 400) ** 2
                    score += (max(0, s['fistBox'][3] - 1.02) * 100) ** 2  # the fist stays in the frame (mostly)
                    # the mark must stay readable: the device face no more than FACE_MAX degrees off the eye
                    eye = unit(-m['face'])
                    face_angle = math.degrees(math.acos(np.clip(np.dot(m['d'], eye), -1, 1)))
                    score += (max(0, face_angle - FACE_MAX) * 0.5) ** 2
                    score += du * 0.03 + hb * 0.03 + abs(fp) * 0.01
                    if best is None or score < best[0]:
                        best = (score, dict(A, dorsalUp=du, handBend=hb, foreYaw=fy, forePitch=fp, faceAngle=face_angle))
    A = best[1]
    m = K.arm(A['S'], A['W'], A['pole'], A['dorsalUp'], A['handBend'])
    s = K.arm_screen(m)
    nb = R[:, 2]
    inward = unit(R[:, 0] * (h * CUT[1]) + R[:, 1] * (w * CUT[0]))
    reach = 0.30 * h
    foot = [a_pt, b_pt, b_pt + inward * reach, a_pt + inward * reach]
    cone_min = min(float(np.dot((m['rim'] + (f - m['rim']) * t) - C, nb)) for f in foot for t in np.linspace(0, 1, 11))
    # is the beam's base hidden by the forearm (tapered capsule elbow -> wrist, radius 0.050 -> 0.038)?
    occl = 0
    samples = 0
    for f in (a_pt, b_pt, (a_pt + b_pt) / 2):
        for t in np.linspace(0.02, 0.6, 12):
            B = m['rim'] + (f - m['rim']) * t
            dirn = unit(B)
            tc = ray_capsule_t(dirn, m['elbow'], m['wrist'], 0.050, 0.038)
            samples += 1
            if tc < np.linalg.norm(B) - 0.002:
                occl += 1
    gap_cut = K.seg_dist(PX(Ls), PX(scr(a_pt)), PX(scr(b_pt)))
    gap_outline = K.poly_dist_px(Ls, outl)
    fist_clear = min(K.poly_dist_px(scr(q), outl) for q in m['hand'])
    bez_clear = min(K.poly_dist_px(scr(q), outl) for q in m['bezel'] + [m['face']])
    sil_clear = min(K.poly_dist_px(f, outl) for f in s['sil'] if 0 <= f[0] <= 1 and 0 <= f[1] <= 1)
    ppm = lambda at3: float(np.hypot(*(PX(scr(at3 + R[:, 0] * .01)) - PX(scr(at3)))) / .01)
    vh = lambda p_, q_: float(np.hypot(*(PX(scr(p_)) - PX(scr(q_)))))
    fmt = K.fmt
    res = dict(
        targetQuad=TARGET.tolist(), fitEuler=fmt(fit['euler'], 2), fitErrPx=fmt(fit['errPx'], 1), scaleK=round(pl['k'], 4),
        tuning=dict(surfaceEuler=fmt(fit['euler'], 2), surfaceSize=fmt(size, 4), lightInSurface=fmt(pl['eLocal'], 4),
                    beamCut=list(CUT), shoulder=fmt(A['S'], 3), wristTarget=fmt(A['W'], 3), elbowPole=fmt(A['pole'], 3),
                    dorsalUp=A['dorsalUp'], handBend=A['handBend'], forearmYawIntoDepth=A['foreYaw'],
                    forearmPitchUp=A['forePitch'], beamReach_m=round(reach, 4),
                    deviceFaceOffEyeDeg=round(A['faceAngle'], 1)),
        lens=dict(lightEdge=fmt(m['rim'], 4), emitterNode=fmt(m['emitter'], 4), deviceOrigin=fmt(m['dev'], 4),
                  deviceFace=fmt(m['face'], 4), wrist=fmt(m['wrist'], 4), elbow=fmt(m['elbow'], 4),
                  knuckles=fmt(m['knuckles'], 4), forearmAxis=fmt(m['a'], 3), backOfWrist=fmt(m['d'], 3),
                  surfaceCentre=fmt(C + R[:, 0] * w / 2 + R[:, 1] * h / 2, 4),
                  corners=dict(TL=fmt(outl3[0], 4), TR=fmt(outl3[1], 4), BR=fmt(outl3[2], 4), BL=fmt(C, 4)),
                  cutEnds=dict(upper=fmt(a_pt, 4), lower=fmt(b_pt, 4)), frontNormal=fmt(-R[:, 2], 3),
                  planeHitOfLight=fmt(pl['Q'], 4), footprint=[fmt(f, 4) for f in foot]),
        screen=dict(quad=[fmt(q, 4) for q in quad], outline=[fmt(q, 4) for q in outl], share=round(K.shoelace(quad), 4),
                    lightEdge=fmt(Ls, 4), emitterNode=fmt(s['emitter'], 4), deviceFace=fmt(s['face'], 4),
                    bezelBox=fmt(s['bezelBox'], 4), wrist=fmt(s['wrist'], 4), elbow=fmt(s['elbow'], 4),
                    knuckles=fmt(s['knuckles'], 4), fistBox=fmt(s['fistBox'], 4), fistTop=round(s['fistTop'], 4),
                    forearmAngleDeg=round(s['forearmAngle'], 1), cutEdge=[fmt(scr(a_pt), 4), fmt(scr(b_pt), 4)],
                    footprint=[fmt(scr(f), 4) for f in foot],
                    leftEdgePx=round(vh(outl3[0], C), 1), rightEdgePx=round(vh(outl3[1], outl3[2]), 1)),
        checks=dict(lightBehindPlane_m=round(float(np.dot(m['rim'] - C, nb)), 4),
                    emitterNodeBehindPlane_m=round(float(np.dot(m['emitter'] - C, nb)), 4),
                    coneMinBehind_m=round(cone_min, 4), beamBaseOccludedSamples=f'{occl}/{samples}',
                    light3dToVirtualCorner_m=round(float(np.linalg.norm(m['rim'] - C)), 4),
                    light3dToCutEdge_m=round(float(K.seg_dist(m['rim'], a_pt, b_pt)), 4),
                    gapLightToCutEdge_px1080=round(gap_cut, 1), gapLightToOutline_px1080=round(gap_outline, 1),
                    cornerDistanceFromEye_m={k: round(float(np.linalg.norm(v)), 3) for k, v in zip(('TL', 'TR', 'BR', 'BL'), outl3[:3] + [C])},
                    cornerDepth_m={k: round(float(v[2]), 3) for k, v in zip(('TL', 'TR', 'BR', 'BL'), outl3[:3] + [C])},
                    fistClearance_px1080=round(fist_clear, 1), bezelClearance_px1080=round(bez_clear, 1),
                    forearmModelClearance_px1080=round(sil_clear, 1),
                    bottomEdgeAboveFistTop=round(s['fistTop'] - bottom_at(s['fistTopX']), 4),
                    fistTopBelowLight=round(s['fistTop'] - Ls[1], 4),
                    topBelowCompass=round(min(quad[0][1], quad[1][1]) - 0.049, 4),
                    rightMargin=round(1 - max(q[0] for q in quad), 4),
                    pxPerMetreLeft=round(ppm((outl3[0] + C) / 2), 1), pxPerMetreRight=round(ppm((outl3[1] + outl3[2]) / 2), 1),
                    topEdgePx1080=round(vh(outl3[0], outl3[1]), 1)),
        score=round(best[0], 3),
    )
    if verbose:
        print(json.dumps(res, indent=1))
    return res, dict(s=s, quad=quad, outline=outl, lightScreen=Ls, cutA=scr(a_pt), cutB=scr(b_pt), m=m, foot=foot)


def pictures(rr, tag='design'):
    K.draw(rr, K.W_ + '/concepts/concept-1-first-person-anchor.png', os.path.join(OUT, tag + '-over-concept.png'),
           'design over concept 1: cyan = workspace outline, filled = visible beam window, white ring = light edge, '
           'magenta ring = device Emitter node, magenta quad = concept panel, yellow = device bezel, orange = arm model',
           extra_quads=[(K.CONCEPT['quad'], (255, 0, 255, 200))])
    K.draw(rr, K.W_ + '/evidence/anchor-foundation/1300-02-tab-first.png', os.path.join(OUT, tag + '-over-af6.png'),
           'design over af6 13:00 (magenta quad = af6 surface)', extra_quads=[(K.AF6_QUAD, (255, 0, 255, 200))])


if __name__ == '__main__':
    res, rr = solve()
    json.dump(res, open(os.path.join(OUT, 'design.json'), 'w'), indent=1)
    pictures(rr)
