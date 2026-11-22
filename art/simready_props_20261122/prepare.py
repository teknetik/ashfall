"""Door keep-clear rectangles (from the street-dressing layout rules) and the CC-BY credits. No Unity."""
import json, pathlib
from picks import PICKS
H = pathlib.Path(__file__).resolve().parent; R = H.parents[1]
src = (R / 'art/street_dressing_20260930/layout.py')
head = src.read_text().split('# ------------------------------------------------------------------ placements')[0]
ns = {'__file__': str(src), '__name__': 'layout_rules'}
exec(compile(head, str(src), 'exec'), ns)
(H / 'clear.json').write_text(json.dumps([dict(name=n, x0=a, x1=b, z0=c, z1=d) for n, a, b, c, d in ns['CLEAR']], indent=1))
mark = 'SimReady Central props (22 November 2026, art/simready_props_20261122)'
f = R / 'unity/AthenHill/Assets/AthenHill/Art/THIRD_PARTY_LICENSES.txt'
t = f.read_text()
if mark not in t:
    L = ['', mark, 'CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Changed for this game: weathered, recoloured, labels',
         'painted out, decimated, re-unwrapped and re-baked.']
    for k in PICKS:
        p = json.loads((R / f'art/simready_assets_20261122/assets/{k}/meta.json').read_text())['provenance']
        L.append(f"- {p.get('title') or k} (model, {p.get('source_url') or p.get('url')}): {p.get('author')}")
    f.write_text(t.rstrip('\n') + '\n' + '\n'.join(L) + '\n')
print(len(ns['CLEAR']), 'keep-clear rects; credits ok')
