"""Evaluates fixed arm choices against the design surface (fast; no search) and writes the chosen one as final.json
plus overlay pictures. Usage: candidates.py [pick-index]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D  # noqa: E402

CANDS = [
    # forearm yaw into depth, forearm pitch up, dorsalUp, handBend
    (16, 0, 0, 0),
    (16, 0, 10, 15),
    (20, 0, 10, 20),
    (20, 0, 15, 20),
    (24, 0, 15, 20),
    (24, -2, 15, 25),
    (20, 2, 15, 25),
    (18, 0, 20, 20),
]
rows = []
fit = D.fit_quad(D.TARGET)
for i, (fy, fp, du, hb) in enumerate(CANDS):
    D.FORE_YAWS, D.FORE_PITCHES, D.DORSAL_UPS, D.HAND_BENDS = (fy,), (fp,), (du,), (hb,)
    res, rr = D.solve(fit, verbose=False)
    s, c, t = res['screen'], res['checks'], res['tuning']
    rows.append((i, fy, fp, du, hb, t['deviceFaceOffEyeDeg'], s['forearmAngleDeg'], s['deviceFace'], s['wrist'], s['elbow'],
                 s['fistTop'], c['fistTopBelowLight'], c['bottomEdgeAboveFistTop'], c['fistClearance_px1080'],
                 c['bezelClearance_px1080'], c['beamBaseOccludedSamples']))
    print('%d yaw %2d pitch %3d up %2d bend %2d | face %.0f deg, forearm %.1f deg, device %s wrist %s elbow %s | '
          'fist top %.3f (%.3f below light, %.3f below edge), fist %.0f px, bezel %.0f px, beam occl %s' % rows[-1])
pick = int(sys.argv[1]) if len(sys.argv) > 1 else None
if pick is not None:
    fy, fp, du, hb = CANDS[pick]
    D.FORE_YAWS, D.FORE_PITCHES, D.DORSAL_UPS, D.HAND_BENDS = (fy,), (fp,), (du,), (hb,)
    res, rr = D.solve(fit, verbose=False)
    json.dump(res, open(os.path.join(D.OUT, 'final.json'), 'w'), indent=1)
    D.pictures(rr, 'final')
    print('wrote final.json for candidate', pick)
