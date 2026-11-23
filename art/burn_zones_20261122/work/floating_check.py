"""Read-only: what floats in the saved bowl (from this pass's current scene survey)."""
import json, re, sys, math
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / 'art/berms_variety_20261120'))
import bv_common as b
F = b.Field()
S = json.loads((R / 'art/burn_zones_20261122/survey.json').read_text())
groups = {}
for s in S['solids']:
    if s['kind'] != 'renderer': continue
    parts = s['path'].split('/')
    cut = next((i for i, p in enumerate(parts) if re.match(r'^[A-Z][A-Z0-9]{1,3}_', p)), len(parts) - 2)
    key = '/'.join(parts[:cut + 1])
    g = groups.setdefault((key), dict(min=list(s['min']), max=list(s['max']), parts=set()))
    g['min'] = [min(a, c) for a, c in zip(g['min'], s['min'])]; g['max'] = [max(a, c) for a, c in zip(g['max'], s['max'])]
    g['parts'].add(parts[-1])
def ground(g): return float(F.ground((g['min'][0] + g['max'][0]) / 2, (g['min'][2] + g['max'][2]) / 2))
print('--- wash scrapyard, and every crane')
for k, g in groups.items():
    x, z = (g['min'][0] + g['max'][0]) / 2, (g['min'][2] + g['max'][2]) / 2
    if math.dist((x, z), (-292, -106)) < 22 or 'rane' in k:
        size = [round(a - c, 2) for a, c in zip(g['max'], g['min'])]
        print(f"gap {g['min'][1] - ground(g):6.2f}  size {size}  at ({x:.1f},{z:.1f})  {'/'.join(k.split('/')[2:])}  {sorted(g['parts'])[:4]}")
print('--- lowest point more than 0.4 m off the ground, and what is under it')
for k, g in groups.items():
    gap = g['min'][1] - ground(g)
    if gap <= .4: continue
    under = [o for o, h in groups.items() if o != k and h['min'][1] < g['min'][1] - .05 and h['max'][1] >= g['min'][1] - .25
             and h['min'][0] < g['max'][0] and h['max'][0] > g['min'][0] and h['min'][2] < g['max'][2] and h['max'][2] > g['min'][2]]
    print(f"gap {gap:5.2f}  {'/'.join(k.split('/')[2:])}  under: {[o.split('/')[-1] for o in under][:3] or 'NOTHING'}")
