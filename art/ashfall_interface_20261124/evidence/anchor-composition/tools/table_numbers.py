"""Numbers for SHOT.md's comparison table that need a little arithmetic: af6 and concept gaps, af6 3D relations.
Run: uv run --offline --with numpy --with scipy --with pillow python table_numbers.py"""
import json
import math
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import construct as K  # noqa: E402

PX = lambda q: np.array([q[0] * 1920, q[1] * 1080])
out = {}
# af6 surface in lens space (tuning; the open pose adds a 2 degree turn toward the eye, ignored here: corners within 0.01)
t = K.AF6_TUNING
R = K.euler(*t['euler'])
w, h = t['size']
C = np.array(t['centre']) - R[:, 0] * w / 2 - R[:, 1] * h / 2
corners = dict(TL=C + R[:, 1] * h, TR=C + R[:, 0] * w + R[:, 1] * h, BR=C + R[:, 0] * w, BL=C)
emitter = np.array([0.0652, -0.1293, 0.3694])
out['af6EmitterToVirtualCorner3d_m'] = round(float(np.linalg.norm(emitter - C)), 4)
a_pt = C + R[:, 1] * h * t['cut'][1]
b_pt = C + R[:, 0] * w * t['cut'][0]
out['af6EmitterToCutEdge3d_m'] = round(float(K.seg_dist(emitter, a_pt, b_pt)), 4)
out['af6EmitterBehindPlane_m'] = round(float(np.dot(emitter - C, R[:, 2])), 4)
out['af6CornerDistance_m'] = {k: round(float(np.linalg.norm(v)), 3) for k, v in corners.items()}
out['af6CornerDepth_m'] = {k: round(float(v[2]), 3) for k, v in corners.items()}
# on screen, with the measured (snapshot) quad
q = K.AF6_QUAD
tl, tr, br, bl = [np.array(p) for p in q]
outline = [tl, tr, br, bl + (br - bl) * t['cut'][0], bl + (tl - bl) * t['cut'][1]]
e_scr = (0.6064, 1 - 0.1247)
out['af6EmitterToOutline_px1080'] = round(K.poly_dist_px(e_scr, outline), 1)
vis = (0.590, 0.785)  # where the rays come out above the wrist in the frame
out['af6VisibleBeamBaseToOutline_px1080'] = round(K.poly_dist_px(vis, outline), 1)
out['af6CutEdge'] = [K.fmt(outline[4], 4), K.fmt(outline[3], 4)]
out['af6LeftRightPx'] = [round(float(np.hypot(*(PX(tl) - PX(bl)))), 1), round(float(np.hypot(*(PX(tr) - PX(br)))), 1)]
out['af6Share'] = round(K.shoelace(q), 4)
out['af6TopEdgeDeg'] = round(math.degrees(math.atan2(-(tr[1] - tl[1]) * 1080, (tr[0] - tl[0]) * 1920)), 2)
out['af6BottomEdgeDeg'] = round(math.degrees(math.atan2(-(br[1] - bl[1]) * 1080, (br[0] - bl[0]) * 1920)), 2)
# concept
cq = [np.array(p) for p in K.CONCEPT['quad']]
ccut = [np.array(p) for p in K.CONCEPT['cutEdge']]
c_outline = [cq[0], cq[1], cq[2], ccut[1], ccut[0]]
out['conceptEmitterToOutline_px1080'] = round(K.poly_dist_px(K.CONCEPT['emitter'], c_outline), 1)
out['conceptDeviceTopToOutline_px1080'] = round(K.poly_dist_px((0.549, 0.652), c_outline), 1)
out['conceptShare'] = round(K.shoelace(K.CONCEPT['quad']), 4)
out['conceptLeftRightPx'] = [round(float(np.hypot(*(PX(cq[0]) - PX(cq[3])))), 1), round(float(np.hypot(*(PX(cq[1]) - PX(cq[2])))), 1)]
out['conceptTopEdgeDeg'] = round(math.degrees(math.atan2(-(cq[1][1] - cq[0][1]) * 1080, (cq[1][0] - cq[0][0]) * 1920)), 2)
out['conceptBottomEdgeDeg'] = round(math.degrees(math.atan2(-(cq[2][1] - cq[3][1]) * 1080, (cq[2][0] - cq[3][0]) * 1920)), 2)
# concept 3.3 A corner distances (scaled pose) for reference
Rc = K.euler(-3.9, 8.6, -3.7)
cc = np.array([.196, .056, .586]) - Rc[:, 0] * .207 - Rc[:, 1] * .157
out['concept33ACornerDistance_m'] = {k: round(float(np.linalg.norm(v)), 3) for k, v in
                                     dict(TL=cc + Rc[:, 1] * .314, TR=cc + Rc[:, 0] * .414 + Rc[:, 1] * .314,
                                          BR=cc + Rc[:, 0] * .414, BL=cc).items()}
# design
_here = os.path.dirname(os.path.abspath(__file__))
_final = os.path.join(_here, 'final.json')  # written by `candidates.py 7`; else the kept copy in ../data
d = json.load(open(_final if os.path.exists(_final) else os.path.join(_here, '..', 'data', 'final.json')))
dq = [np.array(p) for p in d['screen']['quad']]
out['designTopEdgeDeg'] = round(math.degrees(math.atan2(-(dq[1][1] - dq[0][1]) * 1080, (dq[1][0] - dq[0][0]) * 1920)), 2)
out['designBottomEdgeDeg'] = round(math.degrees(math.atan2(-(dq[2][1] - dq[3][1]) * 1080, (dq[2][0] - dq[3][0]) * 1920)), 2)
out['designLeftRightPx'] = [d['screen']['leftEdgePx'], d['screen']['rightEdgePx']]
# 720p: the same normalised layout (HUD scales with the screen; projection is resolution independent)
out['design720'] = dict(gapLightToCutEdge_px720=round(d['checks']['gapLightToCutEdge_px1080'] * 720 / 1080, 1),
                        fistClearance_px720=round(d['checks']['fistClearance_px1080'] * 720 / 1080, 1),
                        topBelowCompass_px720=round(d['checks']['topBelowCompass'] * 720, 1))
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'table_numbers.json'), 'w'), indent=1)
