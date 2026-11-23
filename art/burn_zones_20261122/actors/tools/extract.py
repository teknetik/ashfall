"""Pulls the maps out of the Meshy results into build/src (they ship as separate PNGs, never inside the GLBs)."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
from glb import Glb
M = H.parents[3] / 'meshy/burn-zones-actors-20261122'
out = H.parent / 'build/src'
out.mkdir(parents=True, exist_ok=True)
for name, f in (('skink', 'skink/a1/model.glb'), ('gun', 'gun/a1/rigged.glb'), ('blade', 'blade/a1/rigged.glb')):
    g = Glb(M / f)
    for k, b in g.maps().items():
        (out / f'{name}_{k}.{"png" if b[:4] == bytes([137,80,78,71]) else "jpg"}').write_bytes(b)
    p = g.j['meshes'][0]['primitives'][0]
    print(name, g.j['materials'][0], g.j['accessors'][p['attributes']['POSITION']].get('min'), g.j['accessors'][p['attributes']['POSITION']].get('max'), list(p['attributes']), len(g.j.get('animations', [])))
    if g.j.get('skins'):
        print([g.j['nodes'][i]['name'] for i in g.j['skins'][0]['joints']])
