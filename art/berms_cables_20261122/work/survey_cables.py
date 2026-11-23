"""Read-only: for each floating DP_Cables, its strands and whatever stands under the raised parts."""
import sys, json, math
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / 'art/wash_crane_20261122'))
import collapse as C
SITES = {'Southern cache': ([-253.62, -0.041980296, -154.32], (0.9396926, 0.34202015)),
         'Fallen Tube pylon': ([-419.07, 2.8517072, -88.54], (0.0, 1.0)),
         'Relay knoll': ([-330.68, 1.8694067, 6.12], (0.81915206, 0.57357645)),
         'Post relay': ([-431.81, 3.6693594, 18.84], (0.6755902, 0.7372773))}
def report():
    S = json.loads((R / 'art/burn_zones_20261122/survey.json').read_text())
    solids = [s for s in S['solids'] if 'DP_Cables' not in s['path'] and max(s['max'][0]-s['min'][0], s['max'][2]-s['min'][2]) < 25]
    strands = [p for prim in C.load(C.DEPOT / 'Structures/DP_Cables.glb')['LOD0'] for p in C.parts(prim)]
    for name, (at, (qy, qw)) in SITES.items():
        yaw = math.degrees(2 * math.atan2(qy, qw))
        print(f'== {name} yaw {yaw:.1f} at {at}')
        for k, p in enumerate(strands):
            v = p['a']['POSITION'] @ C.yaw(yaw).T + np.array(at)
            h = v[:, 1] - C.ground(v[:, 0], v[:, 2]); high = v[h > .35]
            under = {}
            for s in solids:
                lo, hi = np.array(s['min']) - .15, np.array(s['max']) + .15
                n = int(((high >= lo) & (high <= hi)).all(1).sum()) if len(high) else 0
                if n: under[s['path'].split('/Props/')[-1].split('/')[0] if '/Props/' in s['path'] else s['path'].split('/')[-2]] = n
            print(f'  strand {k}: above ground {h.min():5.2f}..{h.max():5.2f}, raised verts {len(high)}/{len(v)}, inside boxes of {dict(list(under.items())[:6])}')
        for m in S['markers']:
            if m['kind'] in ('Spawn', 'WorldInteractable') and math.dist((m['at'][0], m['at'][2]), (at[0], at[2])) < 11: print('   marker', m['path'].split('/')[-1])

if __name__ == '__main__': report()
