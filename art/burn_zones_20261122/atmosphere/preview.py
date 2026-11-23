"""Composites of every effect over real native Berms frames, from the same effects.json the builder reads.

  ~/.local/state/ward-programme/heavy.sh uv run --with numpy --with scipy --with pillow python preview.py

A small stand-in for Shuriken and the shaders: same spawn shapes, forces, sheets, ramps, premultiplied blend, soft
depth against the ground plane, fog and an ACES-like curve. No bloom, TAA, Unity noise or occluders. It judges shape,
contrast and scale; the native player remains the judge of the look.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2] / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones/Atmosphere'
FRAMES = Path('/home/teknetik/code/ao2/unity/evidence/showcase_phase2/20261120/qa/final/lookbook-1')
SPEC = json.loads((ART / 'effects.json').read_text())
TEX = {}
W, H, FOCAL, HORIZON, EYE = 1920, 1080, 935.0, 497.0, 1.65
DEFAULTS = dict(
    BurnFlame=dict(_CoolColor=[.9, .07, .005], _BodyColor=[3.2, .75, .07], _CoreColor=[7, 4.2, 1.4], _RootColor=[.2, .7, 2.5],
                   _SootColor=[.0070, .0060, .0052], _Root=0, _Occlusion=.8, _Erosion=.7, _FogResist=0),
    BurnSmoke=dict(_Emission=[0, 0, 0], _Wrap=.5, _AO=.7, _Scatter=.2, _Ambient=1),
    BurnGlow=dict(_CoreColor=[6, 2.4, .5], _AltColor=[6, 2.4, .5], _HaloColor=[1.2, .25, .03], _Occlusion=.5))


def linear(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def hexa(h):
    h = h.lstrip('#') + ('FF' if len(h.lstrip('#')) == 6 else '')
    v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4, 6)], np.float32)
    v[:3] = linear(v[:3])
    return v


LIGHT = dict(
    day=dict(frame='cam_bv_bx_scrapyard-h13.00.png', gain=.62, sun=linear([1, .92, .8]) * 2.3, sky=linear([.265, .35, .51]),
             mid=linear([.26, .215, .175]), low=linear([.13, .105, .08]), fog=linear([.58, .5, .4])),
    night=dict(frame='cam_bv_bx_scrapyard-h20.50.png', gain=1.2, sun=linear([.55, .68, 1]) * .5, sky=linear([.17, .22, .32]),
               mid=linear([.14, .16, .21]), low=linear([.06, .065, .08]), fog=linear([.05, .068, .105])))
TO_LIGHT = np.array([-.5, .62, -.6]) / np.linalg.norm([-.5, .62, -.6])


def tonemap(x):
    return np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1)


def untonemap(y):
    y = np.minimum(y, .985)
    a, b, c = 2.43 * y - 2.51, .59 * y - .03, .14 * y
    return (-b - np.sqrt(np.maximum(b * b - 4 * a * c, 0))) / (2 * a)


def background(mode):
    im = np.asarray(Image.open(FRAMES / LIGHT[mode]['frame']).convert('RGB'), np.float32) / 255
    return untonemap(linear(im)) / LIGHT[mode]['gain']


def rnd(rng, pair, n):
    return rng.uniform(pair[0], pair[1], n)


def spawn(rng, s, n):
    r, kind = s.get('radius', 0), s['type']
    if kind == 'box':
        p, d = (rng.random((n, 3)) - .5) * np.array(s['box']), np.tile([0, 0, 1.], (n, 1))
    elif kind in ('cone', 'circle'):
        th = rng.random(n) * 2 * np.pi
        inner = 1 - s.get('thickness', 1)
        q = np.sqrt(rng.uniform(inner * inner, 1, n))
        flat = np.c_[np.cos(th), np.zeros(n), np.sin(th)]
        p = flat * (q * r)[:, None]
        if kind == 'circle':
            d = flat
        else:
            a = np.radians(s.get('angle', 0)) * q
            d = flat * np.sin(a)[:, None] + np.array([0, 1, 0]) * np.cos(a)[:, None]
    else:
        d = rng.standard_normal((n, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        if kind == 'hemisphere':
            d[:, 1] = abs(d[:, 1])
        p = d * (rng.random(n) ** (1 / 3) * r)[:, None]
    return p + np.array(s.get('pos', [0, 0, 0])), d


def simulate(e, s, at, rng):
    duration, loop, born = e.get('duration', 5), e.get('loop', False), []
    start = -14.0 if loop and e.get('prewarm') else 0.0
    end = at if loop else min(at, duration)
    if s.get('rate'):
        born += list(np.arange(start, end, 1 / s['rate']))
    for t, n in s.get('bursts', []):
        while True:
            if start <= t <= at:
                born += [t] * int(n)
            if not loop:
                break
            t += duration
            if t > at:
                break
    if not born:
        return None
    born = np.array(born)
    n = len(born)
    life = rnd(rng, s['life'], n)
    p, d = spawn(rng, s['shape'], n)
    v = d * rnd(rng, s['speed'], n)[:, None]
    vel = np.zeros((n, 3))
    if 'vel' in s:
        vel = np.c_[rnd(rng, s['vel'][0:2], n), rnd(rng, s['vel'][2:4], n), rnd(rng, s['vel'][4:6], n)]
    age = at - born
    keep = np.flatnonzero((age >= 0) & (age < life))[-s['max']:]
    if not len(keep):
        return None
    born, life, age, p, v, vel = born[keep], life[keep], age[keep], p[keep], v[keep], vel[keep]
    n = len(keep)
    phase, dt, t = rng.random((n, 3)) * 6.28, 1 / 30, 0.0
    strength, freq, scroll = s.get('noise', [0, 0, 0])
    total = v + vel
    while t < age.max():
        step = np.clip(age - t, 0, dt)[:, None]
        v[:, 1] -= 9.81 * s.get('gravity', 0) * step[:, 0]
        if 'damp' in s:
            speed = np.linalg.norm(v, axis=1) + 1e-6
            v *= np.where(speed > s['damp'][0], 1 - (1 - s['damp'][0] / speed) * s['damp'][1] * step[:, 0] / dt, 1)[:, None]
        total = v + vel
        if strength:
            total = total + np.sin(phase + t * (2.2 + scroll) + p[:, [1, 2, 0]] * freq * 6.28) * strength
        p = p + total * step
        t += dt
    u = age / life
    size = rnd(rng, s['size'], n)
    if 'grow' in s:
        size = size * np.interp(u, np.linspace(0, 1, len(s['grow'])), s['grow'])
    rot = np.radians(rnd(rng, s.get('rot', [0, 0]), n) + rnd(rng, s.get('spin', [0, 0]), n) * age)
    a, b = [hexa(h) for h in s.get('start', ['#FFFFFF', '#FFFFFF'])]
    c = a + (b - a) * rng.random((n, 1))
    if 'fade' in s:
        ts = [k[0] for k in s['fade']]
        keys = np.array([np.r_[hexa(k[1])[:3], k[2]] for k in s['fade']])
        c = c * np.stack([np.interp(u, ts, keys[:, i]) for i in range(4)], 1)
    frame, tiles = np.zeros(n), 1
    if 'sheet' in s:
        tiles = s['sheet']['tiles']
        frame = (rng.random(n) + (0 if s['sheet'].get('still') else s['sheet']['span'] * u)) % 1 * tiles * tiles
        if s['sheet'].get('still'):
            frame = np.floor(frame)
    flip = (rng.random(n) < .5) if s.get('flip') else np.zeros(n, bool)
    return dict(p=p, v=total, size=size, rot=rot, c=c, frame=frame, tiles=tiles, flip=flip)


def texture(name):
    if name not in TEX:
        levels = [np.asarray(Image.open(ART / 'Textures' / f'Burn_{name}.png'), np.float32) / 255]
        while min(levels[-1].shape[:2]) >= 8:
            a = levels[-1]
            levels.append((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4)
        TEX[name] = levels
    return TEX[name]


def fetch(levels, tiles, frame, u, v, pixels):
    base = levels[0].shape[1] / tiles
    lod = min(int(max(np.log2(max(base / max(pixels, 1), 1)), 0)), len(levels) - 1)
    t = levels[lod]
    h, w = t.shape[0] / tiles, t.shape[1] / tiles
    r, q = divmod(int(frame) % (tiles * tiles), tiles)
    return np.stack([nd.map_coordinates(t[..., k], [(r + v) * h - .5, (q + u) * w - .5], order=1, mode='nearest') for k in range(4)], -1)


def draw(img, mode, effect, origin, at, seed=3, axis=None):
    e, L, rng = SPEC['effects'][effect], LIGHT[mode], np.random.default_rng(seed)
    flat = []
    for s in e['layers']:
        st = simulate(e, s, at, rng)
        if st is None:
            continue
        if axis is not None:      # a jet rotated to fire across the path
            st['p'], st['v'] = st['p'][:, [1, 0, 2]] * axis, st['v'][:, [1, 0, 2]] * axis
        for i in range(len(st['p'])):
            z = st['p'][i, 2] + origin[2]
            flat.append((-(z + s.get('order', 0) * .5), s, st, i))
    for _, s, st, i in sorted(flat, key=lambda f: f[0]):
        sprite(img, L, s, st, i, origin)


def sprite(img, L, s, st, i, origin):
    x, y, z = st['p'][i] + np.array(origin)
    if z < .4:
        return
    m = SPEC['materials'][s['mat']]
    P = {**DEFAULTS[m['shader']], **m.get('colors', {}), **m.get('floats', {})}
    k = FOCAL / z
    cx, cy = W / 2 + x * k, HORIZON - (y - EYE) * k
    lo, hi = s.get('screen', [0, .6])
    size = float(np.clip(st['size'][i] * k, lo * H, hi * H))
    hw = hh = size / 2
    ang = st['rot'][i]      # positive is clockwise on screen, as in Unity
    if 'stretch' in s:
        vx, vy = st['v'][i][0], -st['v'][i][1]
        ang = np.arctan2(vy, vx)
        hw = (st['size'][i] * s['stretch'][1] + np.hypot(vx, vy) * s['stretch'][0]) * k / 2 * max(1, size / max(st['size'][i] * k, 1e-3))
    hw, hh = max(hw, .5), max(hh, .5)
    rx = abs(np.cos(ang)) * hw + abs(np.sin(ang)) * hh
    ry = abs(np.sin(ang)) * hw + abs(np.cos(ang)) * hh
    x0, x1, y0, y1 = max(int(cx - rx), 0), min(int(cx + rx) + 2, W), max(int(cy - ry), 0), min(int(cy + ry) + 2, H)
    if x1 <= x0 or y1 <= y0:
        return
    X, Y = np.meshgrid(np.arange(x0, x1) + .5 - cx, np.arange(y0, y1) + .5 - cy)
    u, v = (X * np.cos(ang) + Y * np.sin(ang)) / hw, (-X * np.sin(ang) + Y * np.cos(ang)) / hh
    inside = (abs(u) < 1) & (abs(v) < 1)
    if not inside.any():
        return
    U, V = u[inside] * .5 + .5, v[inside] * .5 + .5
    if st['flip'][i]:
        U = 1 - U
    levels, f = texture(m['texture']), st['frame'][i]
    t = fetch(levels, st['tiles'], f, U, V, 2 * hh)
    if P.get('_FlipbookBlend', 1) and st['tiles'] > 1:
        t = t + (fetch(levels, st['tiles'], f + 1, U, V, 2 * hh) - t) * (f % 1)
    vc, tint = st['c'][i], hexa(m.get('base', '#FFFFFF'))

    rows = np.mgrid[y0:y1, x0:x1][0][inside]
    ground = np.where(rows > HORIZON + .5, EYE * FOCAL / np.maximum(rows - HORIZON, .5), 1e5)
    fade = np.clip((ground - z) / P.get('_SoftDistance', .5), 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    near, far = m.get('near', [.3, 1]), m.get('far', [70, 100])
    fade *= np.clip((z - near[0]) / (near[1] - near[0]), 0, 1) * (1 - np.clip((z - far[0]) / (far[1] - far[0]), 0, 1))
    fade = fade[:, None]
    ramp = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((q - a) / (b - a), 0, 1))
    resist = 0
    if m['shader'] == 'BurnFlame':
        cut = (1 - vc[3]) * P['_Erosion']
        a = np.clip((t[:, 3:] - cut) / (1 - cut), 0, 1) * min(vc[3] * 2, 1) * fade
        heat = np.clip(t[:, :1] - cut * .5, 0, 1)
        C = [np.array(P[q]) for q in ('_CoolColor', '_BodyColor', '_CoreColor', '_RootColor')]
        g = C[0] + (C[1] - C[0]) * ramp(.04, .5, heat)
        g = g + (C[2] - g) * ramp(.55, .98, heat)
        g = (g + (C[3] - g) * t[:, 2:3] * P['_Root']) * vc[:3]
        rgb = (g * (1 - t[:, 1:2]) + np.array(P['_SootColor']) * t[:, 1:2]) * a
        alpha = a * (P['_Occlusion'] + (1 - P['_Occlusion']) * t[:, 1:2])
        resist = P['_FogResist'] * (1 - t[:, 1:2])
    elif m['shader'] == 'BurnSmoke':
        nx, ny = t[:, 0] * 2 - 1, t[:, 1] * 2 - 1
        if st['flip'][i]:
            nx = -nx
        vy, nzv = -ny, np.sqrt(np.maximum(1 - nx * nx - ny * ny, .04))
        N = np.stack([nx * np.cos(ang) - vy * np.sin(ang), -(nx * np.sin(ang) + vy * np.cos(ang)), -nzv], 1)
        N /= np.linalg.norm(N, axis=1)[:, None]
        direct = np.clip((N @ TO_LIGHT + P['_Wrap']) / (1 + P['_Wrap']), 0, 1)[:, None]
        side = np.where(N[:, 1:2] > 0, L['sky'], L['low'])
        amb = L['mid'] + (side - L['mid']) * abs(N[:, 1:2])
        occ = 1 + (t[:, 2:3] - 1) * P['_AO']
        lit_rgb = tint[:3] * vc[:3] * (L['sun'] * direct + amb * P['_Ambient']) * occ + np.array(P['_Emission'])
        alpha = t[:, 3:] * vc[3] * tint[3] * fade
        rgb = lit_rgb * alpha
    else:
        a = vc[3] * fade
        core = (np.array(P['_CoreColor']) + (np.array(P['_AltColor']) - np.array(P['_CoreColor'])) * t[:, 2:3]) * t[:, :1]
        rgb = (core + np.array(P['_HaloColor']) * t[:, 1:2]) * vc[:3] * a
        alpha = t[:, :1] * P['_Occlusion'] * a
    fog = np.clip((420 - z) / (420 - 38), 0, 1)
    rgb = rgb * resist + (rgb * fog + L['fog'] * alpha * (1 - fog)) * (1 - resist)
    box = img[y0:y1, x0:x1]
    box[inside] = rgb + box[inside] * (1 - alpha)


def haze(img, centre, radius, clock):
    n = texture('HazeNoise')[0][..., :3] * 2 - 1
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.dstack([(X - W / 2) / FOCAL, -(Y - HORIZON) / FOCAL, np.ones_like(X)])
    d /= np.linalg.norm(d, axis=2)[..., None]
    ground = np.where(d[..., 1] < -1e-4, -EYE / np.minimum(d[..., 1], -1e-4), 1e5)
    k = np.array([1, 2, 1]) / radius
    o, D = (np.array([0, EYE, 0]) - np.array(centre)) * k, d * k
    A, B, C = (D * D).sum(2), (D * o).sum(2), (o * o).sum() - 1
    q = np.sqrt(np.maximum(B * B - A * C, 0))
    enter, leave = np.maximum((-B - q) / A, 0), np.minimum((-B + q) / A, ground)
    mask = np.clip((leave - enter) * np.sqrt(A) / .9, 0, 1)
    mask = mask * mask * (3 - 2 * mask) * np.clip((ground - enter) / .7, 0, 1)
    at = enter + np.minimum((leave - enter) * .5, 3)
    px, py = d[..., 0] * at, EYE + d[..., 1] * at

    def look(u, v):
        return np.stack([nd.map_coordinates(n[..., c], [(v % 1) * 256, (u % 1) * 256], order=1, mode='grid-wrap') for c in range(3)], -1)
    rise = clock * .75
    r = look(px * .42, (py - rise) * .42) * .7 + look((px * 1.9 - rise * .23) * .42 + .37, (py * 1.9 - rise * 2.3) * .42 + .37) * .45
    tx = np.clip(X + r[..., 0] * .009 * H * mask, 0, W - 1)
    ty = np.clip(Y + r[..., 1] * .009 * H * mask, 0, H - 1)
    out = np.stack([nd.map_coordinates(img[..., c], [ty, tx], order=1) for c in range(3)], -1) * (1 + r[..., 2:] * .075 * mask[..., None])
    a = (np.clip(mask * 1.5, 0, 1) * np.clip(np.hypot(tx - X, ty - Y) * .8, 0, 1))[..., None]
    img[:] = out * a + img * (1 - a)


SHOTS = [   # effect, origin (x, y, z from the camera foot), time, crop centre, crop width, note
    ('Fire', (0, 0, 12), 3, (960, 530), 480, '12 m'),
    ('FuelJet', (-1.3, .7, 12), 1, (960, 530), 480, '12 m, across the path'),
    ('JetPilot', (0, .7, 7), 2, (960, 570), 240, '7 m'),
    ('FlareTip', (-8, 22, 60), 4, (1060, 190), 1000, '60 m, tip at 22 m'),
    ('FlareTip', (-6, 22, 150), 4, (1000, 380), 480, '150 m'),
    ('Gas', (0, 0, 12), 7, (960, 570), 720, '12 m, venting 7 s'),
    ('GasBlast', (0, 0, 14), .3, (960, 470), 900, '0.3 s'),
    ('GasBlast', (0, 0, 14), 1.3, (960, 430), 900, '1.3 s'),
    ('NaniteMotes', (0, 0, 10), 3, (960, 580), 640, '10 m'),
    ('DustFall', (0, 4.6, 10), 3.7, (960, 420), 480, '10 m, from 4.6 m'),
    ('Collapse', (0, 4.6, 12), .5, (960, 420), 640, '0.5 s'),
    ('Collapse', (0, 4.6, 12), 1.5, (960, 440), 640, '1.5 s'),
    ('AshField', (0, 0, 0), 5, (960, 540), 1920, 'whole view, player at the centre'),
    ('EmberColumn', (0, .2, 8), 3, (960, 480), 480, '8 m'),
    ('WorkSparks', (0, 1, 3), .17, (960, 620), 480, '3 m'),
    ('WorkDust', (0, 1, 3), .5, (960, 640), 480, '3 m'),
    ('HeatHaze', (0, 0, 11), 1, (960, 540), 1000, 'radius 5 at 11 m'),
]


def main():
    tiles = []
    for old in (HERE / 'review').glob('composite_*.jpg'):
        old.unlink()     # this script's own earlier output
    for shot, (name, origin, at, (cx, cy), cw, note) in enumerate(SHOTS):
        row = []
        for mode in ('day', 'night'):
            img = background(mode)
            if name == 'HeatHaze':
                haze(img, origin, 5.0, at)
            else:
                draw(img, mode, name, origin, at, axis=1 if name == 'FuelJet' else None)
            out = Image.fromarray((srgb(tonemap(img * LIGHT[mode]['gain'])) * 255).astype(np.uint8))
            ch = cw * 9 // 16
            x, y = int(np.clip(cx - cw / 2, 0, W - cw)), int(np.clip(cy - ch / 2, 0, H - ch))
            p = out.crop((x, y, x + cw, y + ch)).resize((640, 360))
            ImageDraw.Draw(p).text((8, 8), f'{name}, {note}, {mode}', fill=(0, 255, 255))
            row.append(p)
            if mode == 'day':
                out.resize((1280, 720)).save(HERE / 'review' / f'composite_{shot:02d}_{name}.jpg', quality=88)
        tiles.append(row)
        print('previewed', name, note, flush=True)
    cols = 2
    sheet = Image.new('RGB', (cols * 1290, (len(tiles) + cols - 1) // cols * 366), (16, 16, 16))
    for i, row in enumerate(tiles):
        for j, p in enumerate(row):
            sheet.paste(p, (i % cols * 1290 + j * 642, i // cols * 366))
    sheet.save(HERE / 'review/composites.jpg', quality=90)
    img = background('day')
    draw(img, 'day', 'Fire', (2.5, 0, 14), 3)
    draw(img, 'day', 'FuelJet', (-4, .7, 12), 1, axis=1)
    draw(img, 'day', 'Gas', (6, 0, 13), 7)
    draw(img, 'day', 'NaniteMotes', (-6, 0, 12), 3)
    draw(img, 'day', 'FlareTip', (-25, 22, 70), 4)
    draw(img, 'day', 'AshField', (0, 0, 0), 5)
    Image.fromarray((srgb(tonemap(img * LIGHT['day']['gain'])) * 255).astype(np.uint8)).save(HERE / 'review/composite_pocket.jpg', quality=90)


if __name__ == '__main__':
    main()
