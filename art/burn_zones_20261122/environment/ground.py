"""Burn masks, plus the layer crops the OSL preview of the ground shader needs.

  ~/.local/state/ward-programme/heavy.sh uv run --offline --with numpy --with pillow python ground.py

Art/BurnZones/Ground/BurnMask_<zone>.png: 1024 linear, centre +/- (radius + 9) m, row 0 = max Z.
R burnt ground (ash), G char, B embers, A bloom band (0, 0.33 glitter, 0.66 amber, 1 glass).
Also environment/ground.json with the rects for _BurnRectA/_BurnRectB.
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones/Ground'
ART.mkdir(parents=True, exist_ok=True)
L = json.loads((HERE.parent / 'layout.json').read_text())
N = 1024
W = np.array([.928, .371])   # downwind, toward ENE


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def value_noise(x, z, f, seed):
    g = np.random.default_rng(seed).random((257, 257)).astype(np.float32)
    g[-1] = g[0]; g[:, -1] = g[:, 0]
    u, v = x * f + 128.3, z * f + 128.7
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    i, j = i % 256, j % 256
    return (g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b


def fbm(x, z, f, seed, n=3):
    return sum(value_noise(x, z, f * 2.03 ** i, seed + i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))


def seg(x, z, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (z - a[1]) * dz) / max(dx * dx + dz * dz, 1e-9), 0, 1)
    return np.hypot(x - a[0] - t * dx, z - a[1] - t * dz)


rects = {}
for slot, z_ in zip('AB', L['zones']):
    R = z_['radius']
    H = R + 9
    c = (np.arange(N) + .5) / N * 2 * H - H
    X, Z = np.meshgrid(c, -c)               # row 0 = max Z
    al = X * W[0] + Z * W[1]
    cr = -X * W[1] + Z * W[0]
    d = np.hypot(X, Z)
    n0, n1 = fbm(X, Z, .13, 3), fbm(X, Z, .7, 9)
    st = fbm(al * .12, cr * .9, 1.0, 21)
    lee = ss(-.2, .9, al / np.maximum(d, 1e-3))
    edge = R - 2.2 + (n0 - .5) * 6 + lee * (2.0 + (st - .5) * 8)
    r = (1 - ss(edge - 6.0, edge + 3.5, d)) * (.97 + .03 * n1)
    tails = ss(.54, .70, st) * lee * (1 - ss(R + 1, R + 7.6, d)) * ss(R - 10, R - 2, d) * .75
    r = np.maximum(r, tails)
    g = ss(.55, .75, fbm(X, Z, .3, 31)) * (1 - ss(R - 8, R, d)) * .3
    b, a = np.zeros_like(r), np.zeros_like(r)
    blob = lambda x, z, rad, soft=.55, wob=.5: 1 - ss(rad * (1 - soft), rad, np.hypot(X - x, Z - z) + (n1 - .5) * rad * wob)
    for k, s in z_['structures'].items():
        x, z = s['at']; w, h = s['size']
        e = np.hypot(np.maximum(np.abs(X - x) - w / 2, 0), np.maximum(np.abs(Z - z) - h / 2, 0))
        near = 1 - ss(-.6, 3.0, e + (n1 - .5) * 2.5 + (n0 - .5) * 3.5)
        if k != 'warning_post':
            strength = dict(fuel_line=1.0, flare_stack=1.0, pump_house=.85, processing_hall=.75, tank_row=1.0, vat_hall=.6, cooling_tower=.7,
                            gantry=.3, catwalk=.4).get(k, .4)
            halo = 1 - ss(-.4, 4.6, e + (n1 - .5) * 1.6 + (n0 - .5) * 2.5)      # soot off every burnt foot
            g = np.maximum(g, halo * strength * (.55 + .45 * fbm(X, Z, .5, 55)))
            r = np.maximum(r, near * .9)
            if k in ('flare_stack', 'tank_row'):
                g = np.maximum(g, 1 - ss(1.2, 6.5, np.hypot(X - x, Z - z) + (n1 - .5) * 2.5))
    for h in z_['hazards']:
        x, z = h['at']; k = h['kind']
        if k == 'heat':
            m = blob(x, z, h['radius'], .75)
            g = np.maximum(g, m)
            r = np.maximum(r, m)
            b = np.maximum(b, blob(x, z, h['inner'] + .6, .9) * ss(.5, .62, n1) * .55)
        elif k == 'fire':
            g = np.maximum(g, blob(x, z, h['radius'] + 3.4, .75))
            b = np.maximum(b, blob(x, z, h['radius'] + .35, .5))
        elif k == 'jet':
            w, l = h['size']
            e = np.hypot(np.maximum(np.abs(X - x) - w / 2, 0), np.maximum(np.abs(Z - z) - l / 2, 0))
            g = np.maximum(g, 1 - ss(0, .9, e + (n1 - .5) * .9))
            b = np.maximum(b, blob(x, z, .5) * .5)
        elif k == 'gas':
            g = np.maximum(g, blob(x, z, h['radius'] * .65, .6) * .7)
        elif k in ('span', 'overhead'):
            g = np.maximum(g, blob(x, z, 1.6) * .4)
        elif k == 'nanite':
            rs = sorted((q for q, _ in h['rings']), reverse=True)
            vals = [.33, .66, 1.0] if len(rs) == 3 else [.33, 1.0]
            dd = np.hypot(X - x, Z - z) + (fbm(X, Z, .5, 41) - .5) * np.minimum(1.3, np.hypot(X - x, Z - z) * .2)
            for k_, (q, v) in enumerate(zip(rs, vals)):
                if k_ == 0:     # the glitter thickens inward: the ramp averages 0.33 over the band
                    t = np.clip((q - dd) / (q - rs[1]), 0, 1)
                    band = (.21 + .24 * t) * (1 - ss(q - min(1.6, q * .22), q + .5, dd))
                else:
                    w = min(.9, q * .3)
                    band = v * (1 - ss(q - w, q + w, dd + (n1 - .5) * 1.2 * min(1, q * .25)))
                a = np.maximum(a, band)
            r = np.maximum(r, ss(0, .3, a))
            g = g * (1 - ss(.1, .3, a) * .8)
    # the trodden ways keep their ash, so a way through still reads
    way = np.full_like(r, 99)
    for rt in z_['routes'].values():
        for p, q in zip(rt['points'][:-1], rt['points'][1:]):
            way = np.minimum(way, seg(X, Z, p, q))
    path = (1 - ss(.3, 1.2, way + (n1 - .5) * .4))
    g = g * (1 - path * .4)
    fade = 1 - ss(H - 1.2, H - .2, np.maximum(np.abs(X), np.abs(Z)))
    px = np.dstack([r, g, b, a]) * fade[..., None]
    Image.fromarray((np.clip(px, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(ART / f"BurnMask_{z_['id']}.png")
    cx, cz = z_['centre']
    rects[z_['id']] = dict(slot=slot, property=f'_BurnRect{slot}', rect=[cx - H, cz - H, 1 / (2 * H), 1 / (2 * H)],
                           mask=f"Ground/BurnMask_{z_['id']}.png", srgb=False, wrap='Clamp', strength=1.0)
    print(z_['id'], rects[z_['id']], [float(q.mean().round(3)) for q in (r, g, b, a)])
(HERE / 'ground.json').write_text(json.dumps(rects, indent=1))

work = HERE / 'work'
work.mkdir(exist_ok=True)
G = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/BermsRoad/Ground'
for kind in ('AH', 'NRA'):
    im = Image.open(G / f'BermsRoadLayers_{kind}.png').convert('RGBA')
    for layer in (0, 1, 3):
        im.crop((0, 2048 * layer, 2048, 2048 * (layer + 1))).save(work / f'layer{layer}_{kind}.png', compress_level=1)
