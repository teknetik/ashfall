"""Copy the true pose of our frame (concept-3-source-game-frame.png = native/ccheck1/run/1300-02-tab-first.png,
same md5 04fef563...) from the ccheck1 report into truth_ccheck1.json, and check the camera model: projecting the
lens corners with vfov 50 must give the snapshot's own viewport outline.
"""
import json
import os
import numpy as np
from common import project, W, H

REP = '/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/ccheck1/report.json'
r = json.load(open(REP))
c = r['composition']['1300']
arm = r['arm']['1300']
tun = r['anchorTuning']['values']
out = {
    'source': REP + ' composition/1300, arm/1300, anchorTuning',
    'cornersLens': c['cornersLens'], 'outlineViewport': c['outline'], 'cutEnds': c['cutEnds'],
    'cutEndsLens': c['cutEndsLens'], 'light': c['light'], 'lightLens': c['lightLens'],
    'lightEdge': c['lightEdge'], 'footprint': c['footprint'], 'surfaceSize': c['surfaceSize'],
    'surfaceEuler': [tun['surfaceEuler'][k] for k in 'xyz'], 'arm': arm,
}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'truth_ccheck1.json'), 'w'), indent=1)
q = project(np.array(c['cornersLens']))
vp = np.array([[o[0] * W, (1 - o[1]) * H] for o in c['outline'][:3]])
print('projected TL TR BR', q[:3].round(2).tolist())
print('snapshot outline  ', vp.round(2).tolist())
print('max diff px', float(np.abs(q[:3] - vp).max()))
print('virtual BL', q[3].round(2).tolist())
print('cut ends px', [[round(e[0] * W, 1), round((1 - e[1]) * H, 1)] for e in c['cutEnds']])
print('light px', round(c['light'][0] * W, 1), round((1 - c['light'][1]) * H, 1))
for k in ('elbowViewport', 'wristViewport', 'knucklesViewport'):
    v = arm[k]
    print(k, round(v[0] * W, 1), round((1 - v[1]) * H, 1))
