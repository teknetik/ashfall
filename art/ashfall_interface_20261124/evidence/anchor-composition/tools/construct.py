"""Anchor composition (24 Nov 2026): a lens-space construction for concept 1 that also meets the owner's rules
(projection starts at the device, workspace nearer, lit from behind, arm never covers it).

Camera: Unity camera local space (x right, y up, z forward), vertical field of view 50 degrees, 16:9.
Screen: normalised x from the left, y from the TOP (0..1), as in maps/concept-1-spec.md.

1. An arm model that copies LatticeWristVisuals.ArmChain.Pose (analytic two-bone IK with a world pole, forearm rolled so
   its back faces the eye) with the hero rig's lengths, calibrated on the af6 snapshot (check-report.json "arm") and
   the measured af6 frame (device face, fist top, top silhouette). Two proposed controls are modelled: dorsalUp (roll the
   back of the wrist from facing the eye toward lens up) and handBend (turn the hand about the back-of-wrist axis so the
   knuckles go down on screen).
2. The beam origin ("light edge") on the device's upper rim, the device's own Emitter node for comparison.
3. The workspace placed FROM the light edge: its virtual bottom-left corner C = L - R * e, where e is the light edge's
   position in the surface's own frame (origin at the virtual bottom-left corner, x along the bottom edge, y up the left
   edge, z toward the BACK of the surface, away from the eye). e.z > 0 puts the light behind the surface.
4. The cone from the light edge onto the back of the surface; its visible window; checks; JSON and overlay pictures.

Run: uv run --offline --with numpy --with scipy --with pillow python construct.py
"""
import json
import math
import os
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
W_ = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124'
T = math.tan(math.radians(25.0))
A = 16 / 9
LU, LF = 0.228090, 0.275696          # hero rig upper arm and forearm (af6 snapshot)
DEV_ALONG, DEV_DORSAL = 0.2185, 0.0399  # device origin from the elbow along the forearm, and off its axis (af6 fit)
DEV_SCALE = 0.9585                      # LeftForeArm world scale on the 1.80 m body
EMIT_DEV = np.array([0.0, 0.0093, 0.0267])  # Emitter node in the device frame (x across, y dorsal, z toward the hand)


def scr(p):
    p = np.asarray(p, float)
    return np.array([0.5 + 0.5 * (p[0] / p[2]) / (T * A), 0.5 - 0.5 * (p[1] / p[2]) / T])


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def rot_axis(v, axis, deg):
    axis = unit(axis)
    th = math.radians(deg)
    return v * math.cos(th) + np.cross(axis, v) * math.sin(th) + axis * np.dot(axis, v) * (1 - math.cos(th))


def euler(pitch, yaw, roll):
    """Unity Quaternion.Euler(x=pitch, y=yaw, z=roll) as a matrix: R = Ry Rx Rz."""
    x, y, z = map(math.radians, (pitch, yaw, roll))
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


# ------------------------------------------------------------------ arm
def arm(S, Wt, pole, dorsal_up=0.0, hand_bend=0.0, hand_up=0.053, hand_len=0.105):
    S, Wt, pole = map(lambda v: np.asarray(v, float), (S, Wt, pole))
    d = Wt - S
    L = np.clip(np.linalg.norm(d), abs(LU - LF) + .01, LU + LF - .01)
    dirn = unit(d)
    ed = unit(pole - np.dot(pole, dirn) * dirn)
    along = (LU ** 2 + L ** 2 - LF ** 2) / (2 * L)
    elbow = S + dirn * along + ed * math.sqrt(max(0, LU ** 2 - along ** 2))
    wrist = S + dirn * L
    a = unit(wrist - elbow)
    eye = -wrist
    d0 = unit(eye - np.dot(eye, a) * a)                 # back of the wrist toward the eye (the code's roll)
    up = np.array([0, 1.0, 0])
    upp = unit(up - np.dot(up, a) * a)
    # dorsalUp: roll about the forearm toward lens up (the sign that raises d's y)
    dd = rot_axis(d0, a, dorsal_up)
    if np.dot(rot_axis(d0, a, 5), upp) < np.dot(d0, upp):
        dd = rot_axis(d0, a, -dorsal_up)
    c = unit(np.cross(a, dd))                           # across the device; pick the one that points up on screen
    if c[1] < 0:
        c = -c
    dev = elbow + a * DEV_ALONG + dd * DEV_DORSAL
    face = dev + dd * 0.012
    emitter = dev + (dd * EMIT_DEV[1] + a * EMIT_DEV[2]) * DEV_SCALE
    # device bezel (about 54 x 66 mm round the face centre; af6 frame: 0.533..0.615 x 0.81..0.94)
    bez = [face + a * sa * .025 + c * sc * .029 for sa in (-1, 1) for sc in (-1, 1)]
    rim = dev + dd * 0.012 + c * 0.029                  # middle of the upper rim (top light bar)
    # hand: from the wrist along a turned about the back-of-wrist axis (knuckles down on screen for +bend)
    h = rot_axis(a, dd, hand_bend)
    if scr(wrist + rot_axis(a, dd, 5) * .1)[1] < scr(wrist + a * .1)[1]:  # make +bend move the knuckles DOWN
        h = rot_axis(a, dd, -hand_bend)
    hc = unit(np.cross(h, dd))
    if hc[1] < 0:
        hc = -hc
    # tapered: narrow at the wrist, full width at the knuckles (hand_up is the knuckle end's upper extent)
    hand = [wrist + h * s + hc * u * (0.70 + 0.30 * min(1, s / .08)) + dd * v
            for s in (0, .04, .08, hand_len) for u in (-.05, hand_up) for v in (-.035, .025)]
    knuckles = wrist + h * 0.085
    # forearm silhouette: a tapered cylinder (radius 0.05 at the elbow, 0.038 at the wrist; calibrated on af6's top
    # silhouette at the device, 0.785)
    sil = []
    for f in np.linspace(0, 1, 21):
        p = elbow + a * LF * f
        r = 0.05 - 0.012 * f
        for ang in np.linspace(0, 2 * math.pi, 24, endpoint=False):
            sil.append(p + (c * math.cos(ang) + dd * math.sin(ang)) * r)
    return dict(elbow=elbow, wrist=wrist, a=a, d=dd, c=c, dev=dev, face=face, emitter=emitter, rim=rim, bezel=bez,
                hand=hand, knuckles=knuckles, h=h, sil=np.array(sil))


def arm_screen(m):
    hs = np.array([scr(p) for p in m['hand']])
    bz = np.array([scr(p) for p in m['bezel']])
    ss = np.array([scr(p) for p in m['sil']])
    on = (ss[:, 0] > 0) & (ss[:, 0] < 1) & (ss[:, 1] < 1.2)
    # forearm screen angle (elbow -> wrist), positive = rising to the right
    e, w = scr(m['elbow']), scr(m['wrist'])
    ang = math.degrees(math.atan2(-(w[1] - e[1]) * 1080, (w[0] - e[0]) * 1920))
    # where the forearm crosses the left edge (x = 0) or the bottom edge
    return dict(face=scr(m['face']), emitter=scr(m['emitter']), rim=scr(m['rim']), wrist=scr(m['wrist']),
                elbow=scr(m['elbow']), knuckles=scr(m['knuckles']),
                fistTop=float(hs[:, 1].min()), fistTopX=float(hs[hs[:, 1].argmin(), 0]),
                fistBox=[float(hs[:, 0].min()), float(hs[:, 1].min()), float(hs[:, 0].max()), float(hs[:, 1].max())],
                bezelBox=[float(bz[:, 0].min()), float(bz[:, 1].min()), float(bz[:, 0].max()), float(bz[:, 1].max())],
                armTopNearDevice=float(ss[(np.abs(ss[:, 0] - scr(m['face'])[0]) < .03), 1].min()),
                forearmAngle=ang, sil=ss)


# ------------------------------------------------------------------ surface from the light edge
def surface(L, R, size, e_local):
    """Corners (TL, TR, BR, BL) of a w x h rectangle with rotation R (columns: local x, y, z; z = back) whose virtual
    bottom-left corner is C = L - R e_local."""
    w, h = size
    C = L - R @ np.asarray(e_local, float)
    ex, ey = R[:, 0], R[:, 1]
    BL = C
    BR = C + ex * w
    TL = C + ey * h
    TR = C + ex * w + ey * h
    return dict(C=C, TL=TL, TR=TR, BR=BR, BL=BL, centre=C + ex * w / 2 + ey * h / 2)


def shoelace(q):
    q = np.asarray(q)
    return 0.5 * abs(sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4)))


def to_local(P, srf, R):
    return R.T @ (np.asarray(P) - srf['C'])


def ray_plane_uv(Pscreen_point, srf, R, size):
    """Where the eye ray through a 3D point meets the surface plane, in surface metres from C (x, y)."""
    n = R[:, 2]
    dirn = unit(Pscreen_point)
    t = np.dot(srf['C'], n) / np.dot(dirn, n)
    q = dirn * t
    loc = R.T @ (q - srf['C'])
    return loc[:2], t


def seg_dist(p, a, b):
    p, a, b = map(np.asarray, (p, a, b))
    ab = b - a
    t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1)
    return np.linalg.norm(p - (a + ab * t))


def poly_dist_px(p, poly):
    """Distance in 1080p pixels from a normalised screen point to a polygon outline (negative inside)."""
    P = np.array([p[0] * 1920, p[1] * 1080])
    Q = [np.array([q[0] * 1920, q[1] * 1080]) for q in poly]
    d = min(seg_dist(P, Q[i], Q[(i + 1) % len(Q)]) for i in range(len(Q)))
    # inside test
    inside = False
    for i in range(len(Q)):
        x1, y1 = Q[i]
        x2, y2 = Q[(i + 1) % len(Q)]
        if (y1 > P[1]) != (y2 > P[1]) and P[0] < (x2 - x1) * (P[1] - y1) / (y2 - y1) + x1:
            inside = not inside
    return -d if inside else d


def outline_points(srf, R, size, cut, corner=0.012):
    """Surface outline in 3D: TL, TR (chamfers ignored), BR, cut lower end, cut upper end."""
    w, h = size
    C = srf['C']
    ex, ey = R[:, 0], R[:, 1]
    return [srf['TL'], srf['TR'], srf['BR'], C + ex * w * cut[0], C + ey * h * cut[1]]


# ------------------------------------------------------------------ concept and af6 reference numbers
CONCEPT = dict(
    quad=[(0.5156, 0.1126), (0.9575, 0.0983), (0.9121, 0.6993), (0.4659, 0.6642)],
    cutEdge=[(0.474, 0.580), (0.616, 0.653)],
    deviceCentre=(0.549, 0.731), deviceBox=[0.510, 0.652, 0.587, 0.810],
    emitterSlot=[0.516, 0.652, 0.562, 0.678], emitter=(0.539, 0.665),
    wrist=(0.589, 0.744), fistBox=[0.588, 0.688, 0.757, 0.931],
    beamBright=[0.475, 0.582, 0.634, 0.678], armShare=0.19,
)
AF6_TUNING = dict(S=(-.212, -.283, .084), W=(.070, -.150, .42), pole=(-.706, .616, .349),
                  centre=(.196, .076, .586), euler=(-3.9, 8.6, -3.7), size=(.414, .314), cut=(.352, .112))
AF6_QUAD = [(957 / 1920, 78 / 1080), (1835 / 1920, 62 / 1080), (1770 / 1920, 728 / 1080), (936 / 1920, 667 / 1080)]

# ------------------------------------------------------------------ the proposal
P = dict(
    S=(-.200, -.270, .060),            # left shoulder (LeftArm bone), lens space
    W=(.030, -.085, .370),             # wrist target
    pole=(-.55, -.35, .76),            # elbow pole: out to the left, down and forward (elbow near the left edge, low)
    dorsalUp=20.0,                     # back of the wrist turned 20 degrees from the eye toward up
    handBend=14.0,                     # knuckles 14 degrees down on screen
    euler=(-3.9, 8.6, -3.7),           # surface rotation under the lens: concept-1-spec 3.3 A, unchanged
    width=.300,                        # metres; height from the concept's aspect 1.318
    e=(.042, -.012, .022),             # light edge in surface frame: 4.2 cm along the bottom from the virtual
                                       # corner, 1.2 cm below the bottom edge's line, 2.2 cm BEHIND the plane
    cut=(.36, .17),                    # bottom-left cut, fractions of width and height
)


def evaluate(p, light='rim'):
    m = arm(p['S'], p['W'], p['pole'], p['dorsalUp'], p['handBend'])
    s = arm_screen(m)
    R = euler(*p['euler'])
    # Unity Quad's front faces local -z, so local +z (R[:,2]) points to the back
    size = (p['width'], p['width'] / 1.318)
    L = m['rim'] if light == 'rim' else m['emitter']
    srf = surface(L, R, size, p['e'])
    quad3 = [srf['TL'], srf['TR'], srf['BR'], srf['BL']]
    quad = [scr(q) for q in quad3]
    outl3 = outline_points(srf, R, size, p['cut'])
    outl = [scr(q) for q in outl3]
    share = shoelace(quad)
    e_loc = to_local(L, srf, R)
    qe, tq = ray_plane_uv(L, srf, R, size)
    Ls = scr(L)
    # visible window: from the light edge up to the cut edge along the eye-ray through the light's plane point
    cut_a = scr(outl3[4])
    cut_b = scr(outl3[3])
    # beam length on screen from the light to the cut edge (perpendicular distance), 1080p px
    def line_dist_px(p_, a_, b_):
        P_ = np.array([p_[0] * 1920, p_[1] * 1080]); A_ = np.array([a_[0] * 1920, a_[1] * 1080]); B_ = np.array([b_[0] * 1920, b_[1] * 1080])
        return seg_dist(P_, A_, B_)
    gap_cut_px = line_dist_px(Ls, cut_a, cut_b)
    gap_outline_px = poly_dist_px(Ls, outl)
    # corner distances from the eye and depths
    dist = {k: float(np.linalg.norm(srf[k])) for k in ('TL', 'TR', 'BR', 'BL')}
    depth = {k: float(srf[k][2]) for k in ('TL', 'TR', 'BR', 'BL')}
    # fist and bezel clearance from the outline (px, positive = outside)
    fist_pts = [scr(q) for q in m['hand']]
    fist_clear = min(poly_dist_px(f, outl) for f in fist_pts)
    bez_pts = [scr(q) for q in m['bezel']] + [scr(m['face'])]
    bez_clear = min(poly_dist_px(f, outl) for f in bez_pts)
    arm_clear = min(poly_dist_px(f, outl) for f in s['sil'] if 0 <= f[0] <= 1 and 0 <= f[1] <= 1)
    # bottom edge height on screen above the fist's top point
    bl, br = quad[3], quad[2]
    fx = s['fistTopX']
    bottom_at_fist = bl[1] + (br[1] - bl[1]) * (fx - bl[0]) / (br[0] - bl[0])
    # cone: every point between the light edge and the footprint lies behind the plane (local z > 0)
    n_back = R[:, 2]
    ez = float(np.dot(L - srf['C'], n_back))
    # pixels per metre on the surface at its left and right edges (horizontal), for text size
    def ppm(at3, along):
        a0 = scr(at3); a1 = scr(at3 + along * 0.01)
        return float(np.hypot((a1[0] - a0[0]) * 1920, (a1[1] - a0[1]) * 1080) / 0.01)
    ppm_left = ppm((srf['TL'] + srf['BL']) / 2, R[:, 0])
    ppm_right = ppm((srf['TR'] + srf['BR']) / 2, R[:, 0])
    width_px = math.hypot((quad[1][0] - quad[0][0]) * 1920, (quad[1][1] - quad[0][1]) * 1080)
    return dict(arm=m, s=s, R=R, size=size, srf=srf, quad=quad, outline=outl, share=share, light=L, lightScreen=Ls,
                eLocal=e_loc, planeHit=qe, gapCutPx=gap_cut_px, gapOutlinePx=gap_outline_px, dist=dist, depth=depth,
                fistClearPx=fist_clear, bezelClearPx=bez_clear, armClearPx=arm_clear, bottomAtFist=bottom_at_fist,
                lightBehind=ez, ppmLeft=ppm_left, ppmRight=ppm_right, widthPx=width_px, cutA=cut_a, cutB=cut_b)


def fmt(v, n=3):
    return [round(float(x), n) for x in v]


def report(name, r, p):
    s = r['s']
    srf = r['srf']
    R = r['R']
    out = dict(
        name=name,
        tuning=dict(shoulder=fmt(p['S']), wristTarget=fmt(p['W']), elbowPole=fmt(p['pole']), dorsalUp=p['dorsalUp'],
                    handBend=p['handBend'], surfaceEuler=list(p['euler']), surfaceSize=fmt(r['size']),
                    lightInSurface=fmt(p['e']), beamCut=list(p['cut'])),
        lens=dict(elbow=fmt(r['arm']['elbow']), wrist=fmt(r['arm']['wrist']), deviceOrigin=fmt(r['arm']['dev']),
                  deviceFace=fmt(r['arm']['face']), lightEdge=fmt(r['light']), emitterNode=fmt(r['arm']['emitter']),
                  knuckles=fmt(r['arm']['knuckles']), forearmAxis=fmt(r['arm']['a']), backOfWrist=fmt(r['arm']['d']),
                  surfaceCentre=fmt(srf['centre']), cornerTL=fmt(srf['TL']), cornerTR=fmt(srf['TR']),
                  cornerBR=fmt(srf['BR']), cornerBL=fmt(srf['BL']), frontNormal=fmt(-R[:, 2])),
        screen=dict(quad=[fmt(q, 4) for q in r['quad']], outline=[fmt(q, 4) for q in r['outline']],
                    share=round(r['share'], 4), lightEdge=fmt(r['lightScreen'], 4), emitterNode=fmt(s['emitter'], 4),
                    deviceFace=fmt(s['face'], 4), bezelBox=fmt(s['bezelBox'], 4), wrist=fmt(s['wrist'], 4),
                    elbow=fmt(s['elbow'], 4), knuckles=fmt(s['knuckles'], 4), fistBox=fmt(s['fistBox'], 4),
                    fistTop=round(s['fistTop'], 4), armTopNearDevice=round(s['armTopNearDevice'], 4),
                    forearmAngleDeg=round(s['forearmAngle'], 1), cutEdge=[fmt(r['cutA'], 4), fmt(r['cutB'], 4)]),
        checks=dict(lightBehindPlane_m=round(r['lightBehind'], 4), lightPlaneHit_m=fmt(r['planeHit'], 4),
                    gapLightToCutEdge_px1080=round(r['gapCutPx'], 1), gapLightToOutline_px1080=round(r['gapOutlinePx'], 1),
                    lightTo3dCorner_m=round(float(np.linalg.norm(r['light'] - srf['C'])), 4),
                    cornerDistanceFromEye_m={k: round(v, 3) for k, v in r['dist'].items()},
                    cornerDepth_m={k: round(v, 3) for k, v in r['depth'].items()},
                    fistClearance_px1080=round(r['fistClearPx'], 1), bezelClearance_px1080=round(r['bezelClearPx'], 1),
                    armSilhouetteClearance_px1080=round(r['armClearPx'], 1),
                    bottomEdgeAboveFistTop=round(s['fistTop'] - r['bottomAtFist'], 4),
                    topBelowCompass=round(min(r['quad'][0][1], r['quad'][1][1]) - 0.049, 4),
                    rightMargin=round(1 - max(q[0] for q in r['quad']), 4),
                    pxPerMetreLeft=round(r['ppmLeft'], 1), pxPerMetreRight=round(r['ppmRight'], 1),
                    topEdgeWidthPx1080=round(r['widthPx'], 1)),
    )
    return out


def calibrate():
    t = AF6_TUNING
    m = arm(t['S'], t['W'], t['pole'], 0, 0)
    s = arm_screen(m)
    R = euler(*t['euler'])
    w, h = t['size']
    C = np.array(t['centre']) - R[:, 0] * w / 2 - R[:, 1] * h / 2
    quad = [scr(C + R[:, 1] * h), scr(C + R[:, 0] * w + R[:, 1] * h), scr(C + R[:, 0] * w), scr(C)]
    return dict(
        elbowModel=fmt(m['elbow'], 4), elbowSnapshot=[-0.1605, -0.1601, 0.2691],
        deviceModel=fmt(m['dev'], 4), deviceSnapshot=[0.0405, -0.1329, 0.3589],
        emitterModel=fmt(m['emitter'], 4), emitterSnapshot=[0.0652, -0.1293, 0.3694],
        emitterScreenModel=fmt(s['emitter'], 4), emitterScreenSnapshot=[0.6064, 1 - 0.1247],
        faceScreenModel=fmt(s['face'], 4), faceScreenMeasured=[0.576, 0.880],
        fistTopModel=round(s['fistTop'], 4), fistTopMeasured=0.696,
        armTopNearDeviceModel=round(s['armTopNearDevice'], 4), armTopNearDeviceMeasured=0.785,
        knucklesScreenModel=fmt(s['knuckles'], 4), handRightMeasured=0.744,
        forearmAngleDeg=round(s['forearmAngle'], 1),
        quadModel=[fmt(q, 4) for q in quad], quadSnapshot=[fmt(q, 4) for q in AF6_QUAD],
        lightBehindPlane_m=round(float(np.dot(m['emitter'] - C, R[:, 2])), 4),
    )


def concept_scaled_check():
    """Concept 3.3 A scaled about the eye keeps its screen quad: a check of the projection code."""
    R = euler(-3.9, 8.6, -3.7)
    c = np.array([.196, .056, .586])
    w, h = .414, .314
    C = c - R[:, 0] * w / 2 - R[:, 1] * h / 2
    q1 = [scr(C + R[:, 1] * h), scr(C + R[:, 0] * w + R[:, 1] * h), scr(C + R[:, 0] * w), scr(C)]
    k = .62
    C2 = C * k
    q2 = [scr(C2 + R[:, 1] * h * k), scr(C2 + R[:, 0] * w * k + R[:, 1] * h * k), scr(C2 + R[:, 0] * w * k), scr(C2)]
    return dict(conceptPoseQuad=[fmt(q, 4) for q in q1], scaled062Quad=[fmt(q, 4) for q in q2],
                conceptPaintedQuad=CONCEPT['quad'], shareConceptPose=round(shoelace(q1), 4))


# ------------------------------------------------------------------ pictures
def draw(r, base_path, out_path, title, extra_quads=()):
    from PIL import Image, ImageDraw
    im = Image.open(base_path).convert('RGB').resize((1920, 1080))
    d = ImageDraw.Draw(im, 'RGBA')
    px = lambda q: (q[0] * 1920, q[1] * 1080)
    for q, col in extra_quads:
        d.polygon([px(v) for v in q], outline=col)
    # arm silhouette points
    for p in r['s']['sil']:
        if 0 <= p[0] <= 1 and 0 <= p[1] <= 1:
            x, y = px(p)
            d.point((x, y), fill=(255, 140, 0, 255))
    fb = r['s']['fistBox']
    d.rectangle([px((fb[0], fb[1])), px((fb[2], fb[3]))], outline=(255, 140, 0, 255), width=2)
    bb = r['s']['bezelBox']
    d.rectangle([px((bb[0], bb[1])), px((bb[2], bb[3]))], outline=(255, 255, 0, 255), width=2)
    # surface outline (with cut) and quad
    d.polygon([px(q) for q in r['quad']], outline=(0, 255, 255, 160))
    d.line([px(q) for q in r['outline']] + [px(r['outline'][0])], fill=(0, 255, 255, 255), width=3)
    # beam window: light edge to the cut ends
    L = r['lightScreen']
    d.polygon([px(L), px(r['cutA']), px(r['cutB'])], fill=(80, 240, 255, 70), outline=(80, 240, 255, 255))
    x, y = px(L)
    d.ellipse([x - 7, y - 7, x + 7, y + 7], outline=(255, 255, 255, 255), width=2)
    e = r['s']['emitter']
    x, y = px(e)
    d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(255, 0, 255, 255), width=2)
    # compass and hotbar boxes (game HUD)
    d.rectangle([px((0.394, 0.018)), px((0.606, 0.049))], outline=(255, 0, 0, 200), width=2)
    d.rectangle([px((0.384, 0.933)), px((0.616, 0.980))], outline=(255, 0, 0, 200), width=2)
    d.text((20, 1050), title, fill=(255, 255, 255, 255))
    im.save(out_path)


if __name__ == '__main__':
    results = dict(calibration=calibrate(), conceptCheck=concept_scaled_check())
    r = evaluate(P, 'rim')
    results['proposal'] = report('proposal (light edge on the upper rim)', r, P)
    r_node = evaluate(P, 'node')
    results['proposalWithEmitterNode'] = report('same pose, beam from the device Emitter node', r_node, P)
    # af6 as built, for the comparison table
    t = AF6_TUNING
    m = arm(t['S'], t['W'], t['pole'])
    s = arm_screen(m)
    results['af6Model'] = dict(face=fmt(s['face'], 4), emitter=fmt(s['emitter'], 4), rim=fmt(s['rim'], 4),
                               fistTop=round(s['fistTop'], 4), forearmAngleDeg=round(s['forearmAngle'], 1),
                               elbow=fmt(s['elbow'], 4))
    json.dump(results, open(os.path.join(OUT, 'construct.json'), 'w'), indent=1, default=lambda o: None)
    print(json.dumps({k: v for k, v in results.items()}, indent=1, default=lambda o: None))
    try:
        draw(r, W_ + '/concepts/concept-1-first-person-anchor.png', os.path.join(OUT, 'proposal-over-concept.png'),
             'proposal over concept 1 (cyan: surface outline; filled: beam window; yellow: device bezel; orange: arm model)',
             extra_quads=[(CONCEPT['quad'], (255, 0, 255, 200))])
        draw(r, W_ + '/evidence/anchor-foundation/1300-02-tab-first.png', os.path.join(OUT, 'proposal-over-af6.png'),
             'proposal over af6 13:00 (magenta: af6 quad)', extra_quads=[(AF6_QUAD, (255, 0, 255, 200))])
    except Exception as ex:  # noqa: BLE001
        print('draw failed', ex)
