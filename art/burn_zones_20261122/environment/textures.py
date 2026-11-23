"""Burn zones: shared material set (22 Nov 2026), derived from the repository's CC0 Poly Haven scans.

  ~/.local/state/ward-programme/heavy.sh uv run --offline --with numpy --with pillow python textures.py [name ...]

Writes Art/BurnZones/Textures/BZ_<name>_{BaseMap,Normal,Mask,Emission}, materials.json and work/swatches.jpg.
Every family shares the same corrosion fields at the same 2 m scale, so a face that switches from paint to scale to
heat tint (geometry picks the state per face by exposure) keeps its pits and streaks across the switch.
Mask = URP (R metallic, G AO, A smoothness). Normals are OpenGL (+Y).
"""
import json, sys, zlib
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones'
OUT = ART / 'Textures'
WG = ROOT / 'art/west_gate_20260926/polyhaven/textures'
DP = ROOT / 'art/outer_berms_depot_20260927/polyhaven/textures'
FONT = ROOT / 'art/west_gate_20260926/fonts'
N = 2048
OUT.mkdir(parents=True, exist_ok=True)


def C(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def seed(*k):
    return zlib.crc32(repr(k).encode())


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim == 2:
        t = t[..., None]
    return (a * (1 - t) + b * t).astype(np.float32)


@lru_cache(maxsize=8)
def fn(key, feature, rough=1.7, sx=1.0, sy=1.0):
    """Tileable spectral noise in 0..1: `feature` is the largest wavelength as a share of the tile."""
    w = np.random.default_rng(seed(key)).standard_normal((N, N)).astype(np.float32)
    fy = np.fft.fftfreq(N)[:, None] * N * sy
    fx = np.fft.rfftfreq(N)[None, :] * N * sx
    k = np.sqrt(fx * fx + fy * fy).astype(np.float32)
    k0 = 1 / feature
    amp = np.where(k > 0, (k * k + k0 * k0) ** (-rough / 2), 0) * np.exp(-(k / (N * .42)) ** 4)
    n = np.fft.irfft2(np.fft.rfft2(w) * amp, s=(N, N)).astype(np.float32)
    return np.clip(.5 + (n - n.mean()) / (n.std() * 5), 0, 1)


def worley(key, cells, warp=.0):
    """F1, edge distance, cell random: tileable, in cell units."""
    cy, cx = (cells, cells) if np.isscalar(cells) else cells
    rng = np.random.default_rng(seed(key))
    J = rng.random((cy, cx, 3)).astype(np.float32)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    x = x / N * cx; y = y / N * cy
    if warp:
        x = (x + (fn(key + 'x', .2, 2.2) - .5) * warp) % cx
        y = (y + (fn(key + 'y', .2, 2.2) - .5) * warp) % cy
    ix = np.floor(x).astype(np.int32); iy = np.floor(y).astype(np.int32)
    f1 = np.full((N, N), 9., np.float32); f2 = f1.copy(); cid = np.zeros_like(f1)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            j = J[(iy + oy) % cy, (ix + ox) % cx]
            d = np.hypot(ix + ox + j[..., 0] - x, iy + oy + j[..., 1] - y)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            cid = np.where(near, j[..., 2], cid)
            f1 = np.where(near, d, f1)
    return f1, f2 - f1, cid


@lru_cache(maxsize=10)
def scan(pool, name, kind='diff'):
    f = next((pool / name).glob(f'*_{kind}_2k*'))
    im = Image.open(f).convert('RGB').resize((N, N))
    return np.asarray(im, np.float32) / 255


def lum(pool, name, hp=None):
    L = scan(pool, name) @ np.array([.21, .72, .07], np.float32)
    if hp:  # drop the scan's own broad gradients
        im = Image.fromarray((L * 255).astype(np.uint8)).resize((hp, hp), Image.BOX).resize((N, N), Image.BICUBIC)
        L = L - np.asarray(im, np.float32) / 255 + float(L.mean())
    return np.clip(.5 + (L - L.mean()) / (L.std() * 5 + 1e-5), 0, 1)


def disp(pool, name):
    h = scan(pool, name, 'disp')[..., 0]
    return np.clip(.5 + (h - h.mean()) / (h.std() * 5 + 1e-5), 0, 1)


def grad(h, strength):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * .5  # +V is up the image
    return -gx * strength, -gy * strength


def scan_n(pool, name, k=1.):
    n = scan(pool, name, 'nor_gl') * 2 - 1
    return n[..., 0] * k, n[..., 1] * k


def save(name, base, slopes, metal, smooth, ao, emit=None, alpha=None, size=N):
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    full = lambda a: np.broadcast_to(np.asarray(a, np.float32), base.shape[:2])
    b = Image.fromarray(u8(base), 'RGB')
    if size != N:
        b = b.resize((size, size), Image.LANCZOS)
    if alpha is None:
        b.save(OUT / f'BZ_{name}_BaseMap.jpg', quality=89)
    else:
        b.putalpha(Image.fromarray(u8(alpha), 'L')); b.save(OUT / f'BZ_{name}_BaseMap.png')
    nx, ny = sum(s[0] for s in slopes), sum(s[1] for s in slopes)
    if alpha is None:      # a rough normal must not also be smooth, or it sparkles black and white at grazing light
        var = np.asarray(Image.fromarray(u8(np.minimum(nx * nx + ny * ny, 1))).resize((512, 512), Image.BOX).resize((N, N)), np.float32) / 255
        smooth = np.asarray(smooth, np.float32) / (1 + 3.0 * var)
    L = np.sqrt(nx * nx + ny * ny + 1)
    Image.fromarray(u8(np.dstack([nx / L, ny / L, 1 / L]) * .5 + .5), 'RGB').resize((size, size), Image.LANCZOS).save(
        OUT / f'BZ_{name}_Normal.jpg', quality=90)
    ch = [Image.fromarray(u8(full(a)), 'L').resize((1024, 1024), Image.BOX) for a in (metal, ao, 0., smooth)]
    Image.merge('RGBA', ch).save(OUT / f'BZ_{name}_Mask.png')
    if emit is not None:
        Image.fromarray(u8(emit), 'RGB').resize((1024, 1024), Image.LANCZOS).save(OUT / f'BZ_{name}_Emission.jpg', quality=90)
    print(name, 'mean sRGB #%02X%02X%02X' % tuple(u8(base.reshape(-1, 3).mean(0))), flush=True)


# ---------------------------------------------------------------- steel family
def corrosion():
    """(broad, rust patch field, pit field, vertical streak field, fine)"""
    broad = fn('steel-broad', .45, 1.9)
    patch = .45 * fn('steel-patch', .16, 1.75) + .3 * lum(DP, 'rusty_metal_04', 48) + .25 * broad
    pits = fn('steel-pit', .015, 1.3)
    streak = fn('steel-streak', .2, 1.7, 1.0, 14.0)
    fine = lum(DP, 'rust_coarse_01', 96)
    return broad, patch, pits, streak, fine


def scale_colour(broad, fine, pits):
    c = mix(C('3E3D3A'), C('7C7871'), ss(.25, .8, .55 * broad + .45 * fine))
    c = mix(c, C('5E5C58'), ss(.66, .8, pits) * .5)
    return mix(c, C('1F1E1D'), ss(.36, .22, pits) * .7)


def rust_colour(broad, fine, streak):
    c = mix(C('4A2E21'), C('7A4529'), ss(.3, .75, fine))
    c = mix(c, C('7C4B2E'), ss(.6, .8, .5 * streak + .5 * fine) * .7)
    return mix(c, C('3B2A22'), ss(.6, .85, broad) * .45)


def Steel():
    b, p, pit, s, f = corrosion()
    r = ss(.585, .635, p + (pit - .5) * .12) * .85
    trail = ss(.64, .8, s) * ss(.45, .62, p) * .3
    dust = ss(.62, .8, fn('dust', .08, 1.6)) * (1 - r) * .45
    c = mix(scale_colour(b, f, pit), rust_colour(b, f, s), np.maximum(r, trail))
    c = mix(c, C('6B6A68'), dust)
    h = r * .5 + pit * .35 + ss(.56, .6, fn('flake', .05, 1.8)) * .3
    save('Steel', c, [grad(h, 2.2), scan_n(DP, 'rust_coarse_01', .14)], .12 * (1 - r) * (1 - dust), .17 * (1 - r) * (1 - dust) * (.6 + .6 * b) + .07, 1 - ss(.4, .2, pit) * .35)


def SteelRust():
    b, p, pit, s, f = corrosion()
    r = ss(.455, .51, p + (pit - .5) * .12)
    c = mix(scale_colour(b, f, pit), rust_colour(b, f, s), r)
    flake = ss(.5, .53, fn('flake2', .07, 1.7)) * r
    c = mix(c, C('33211A'), flake * .55)
    c = mix(c, C('6B6A68'), ss(.68, .8, fn('dust', .08, 1.6)) * .3)
    save('SteelRust', c, [grad(r * .4 + pit * .4 + flake * .5, 2.6), scan_n(DP, 'rust_coarse_01', .18)], .1 * (1 - r), .17 - .09 * r, 1 - flake * .25 - ss(.4, .2, pit) * .25)


def SteelPaint():
    b, p, pit, s, f = corrosion()
    q = p + (pit - .5) * .07 + (s - .5) * .18
    paint = ss(.525, .515, q)
    rim = ss(.47, .515, q) * paint
    pc = mix(C('5C6862'), C('7C8073'), ss(.3, .75, b))
    pc = mix(pc, C('7B7A70'), ss(.64, .8, fn('fade', .3, 1.8)) * .6)  # chalked
    pc = mix(pc, C('3A3A37'), ss(.55, .78, s) * .5)                    # soot runs
    pc = mix(pc, C('7B4A2B'), rim * .75)
    bl = ss(.66, .72, fn('blister', .02, 1.5)) * paint
    pc = mix(pc, C('4D3A2E'), bl * .6)
    under = mix(scale_colour(b, f, pit), rust_colour(b, f, s), ss(.53, .6, q) * .9)
    c = mix(under, pc, paint)
    save('SteelPaint', c, [grad(paint * .8 + bl * .7 + pit * .15, 3)], .1 * (1 - paint), paint * .2 + .1 - rim * .08, 1 - (1 - paint) * .12)


def SteelHeat():
    b, p, pit, s, f = corrosion()
    t = .4 * fn('heat', .22, 1.9) + .2 * b + .25 * p + .15 * f
    c = scale_colour(b, f, pit)
    for a, w, col in ((.43, .05, '34373B'), (.485, .05, '3E444E'), (.525, .04, '54494E'), (.555, .04, '6C5C48'), (.59, .045, '7A6E5C'), (.64, .05, '72706B')):
        c = mix(c, C(col) * (.8 + .4 * f[..., None]), ss(a - w, a + w, t))
    bare = ss(.56, .64, t)
    r = ss(.63, .67, fn('heat-rust', .07, 1.6)) * .8
    c = mix(c, rust_colour(b, f, s), r)
    save('SteelHeat', c, [grad(pit * .3 + f * .15 + r * .3, 2)], (.12 + .33 * bare) * (1 - r), (.16 + .14 * bare) * (1 - r) + .07, 1 - ss(.4, .2, pit) * .3)


def Sheet():
    b, p, pit, s, f = corrosion()
    rm = scan(WG, 'rusty_metal_02')
    r = ss(.08, .35, rm.max(2) - rm.min(2)) * .85
    r = np.maximum(r, ss(.58, .66, s) * .7) * ss(.38, .6, fn('sheet-rust', .3, 1.8)) * .85
    zinc = mix(C('55554F'), C('77766F'), ss(.3, .75, .6 * b + .4 * f))
    soot = ss(.4, .8, fn('sheet-soot', .35, 1.9) + (f - .5) * .3) * .85
    c = mix(mix(zinc, rust_colour(b, f, s), r), C('22201F'), soot * .8)
    save('Sheet', c, [grad(r * .5 + pit * .25, 2.2)], .25 * (1 - r) * (1 - soot), .22 * (1 - r) * (1 - soot * .6) + .07, 1 - r * .1)


def HotMetal():
    b, p, pit, s, f = corrosion()
    t = .55 * fn('hot', .25, 2.2) + .25 * p + .2 * pit - .035
    c = mix(scale_colour(b, f, pit), C('5A2A1C'), ss(.4, .6, t) * .7)
    e = mix(np.zeros(3, np.float32), C('2E0602'), ss(.36, .48, t))
    e = mix(e, C('8A1A07'), ss(.44, .58, t))
    e = mix(e, C('E0481A'), ss(.56, .68, t) * ss(.35, .6, f))
    e = mix(e, C('FFB060'), ss(.68, .74, t))
    e = mix(e, np.zeros(3, np.float32), ss(.58, .78, pit) * .45)
    save('HotMetal', c, [grad(pit * .4 + f * .2, 2.5)], .1, .16, .9, emit=e)


# ---------------------------------------------------------------- mineral family
def cracks(key, cells, width, keep=.5, warp=.5):
    _, e, _ = worley(key, cells, warp)
    return ss(width, width * .3, e) * ss(keep - .05, keep + .05, fn(key + 'k', .2, 2.0))


def Concrete():
    broad = fn('conc-broad', .4, 1.9)
    d = lum(WG, 'concrete_floor_damaged_01', 64)
    c = mix(C('69645E'), C('8C857C'), .6 * broad + .4 * d)
    s = fn('conc-streak', .25, 1.8, 1.0, 9.0)
    c = mix(c, C('3B3835'), ss(.56, .8, s) * .6)
    c = mix(c, C('8F8069'), ss(.66, .82, fn('conc-sand', .12, 1.7)) * .4)
    spall = ss(.74, .755, fn('conc-spall', .14, 2.0)) * .7
    deb = lum(DP, 'concrete_debris')
    c = mix(c, mix(C('4C4843'), C('8A8174'), ss(.35, .7, deb)), spall)
    k = cracks('conc-crack', 5, .022, .52)
    c = mix(c, C('262422'), k * .85)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    lift = np.minimum(y * 4 % 1, 1 - y * 4 % 1) < .004  # lift joints each metre (4 m tile)
    d2 = np.hypot((x * 5 % 1) - .5, ((y * 4 % 1) - .5) * 5 / 4)
    hole = ss(.035, .026, d2)
    c = mix(c, C('2A211C'), hole * .9); c = mix(c, C('4E4A45'), lift * .6)
    h = d * .15 + fn('conc-pit', .012, 1.2) * .12 - spall * (1 - deb * .5) - k * .7 - hole - lift * .4
    save('Concrete', c, [grad(h, 6), scan_n(WG, 'concrete_floor_damaged_01', .4)], 0, .16 - spall * .08, 1 - spall * .25 - k * .5 - hole * .5)


def Masonry():
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    wx = x + (fn('mas-wx', .02, 1.6) - .5) * .003; wy = y + (fn('mas-wy', .02, 1.6) - .5) * .003
    cy = wy * 16; row = np.floor(cy).astype(int) % 16
    cx = wx * 8 + (row % 2) * .5; col = np.floor(cx).astype(int) % 8
    fy, fx = cy % 1, cx % 1
    edge = np.minimum(np.minimum(fy, 1 - fy) * .25, np.minimum(fx, 1 - fx) * .5)  # metres to the joint
    edge = edge - ss(.6, .75, fn('mas-chip', .015, 1.5)) * .025
    mortar = ss(.011, .006, edge)
    rnd = np.random.default_rng(5).random((16, 8, 2)).astype(np.float32)[row, col]
    broad = fn('mas-broad', .5, 1.9); d = lum(WG, 'concrete_floor_damaged_01', 64)
    c = mix(C('645F58'), C('8A8276'), .35 * rnd[..., 0] + .3 * broad + .35 * d)
    c = mix(c, C('5C4B42'), (rnd[..., 1] > .86) * .4)       # fired red
    c = mix(c, C('4A4641'), mortar * .85)
    plaster = ss(.63, .637, fn('mas-plaster', .3, 2.0) + (d - .5) * .06)
    c = mix(c, mix(C('807970'), C('938C81'), d), plaster)
    soot = ss(.36, .82, fn('mas-soot', .4, 1.9, 1.0, 2.0))
    c = mix(c, C('2B2826'), soot * .55)
    h = (1 - mortar) * .8 + d * .2 + fn('mas-pit', .012, 1.2) * .2
    h = h * (1 - plaster) + plaster * (1.1 + d * .1)
    save('Masonry', c, [grad(h, 6)], 0, .1, 1 - mortar * (1 - plaster) * .35)


def Rubble():
    d = lum(DP, 'concrete_debris'); f1, e, cid = worley('rubble', 22, .5)
    b = fn('rub', .2, 1.8)
    c = mix(C('3F3B37'), C('7B7369'), ss(.3, .75, d))
    c = mix(c, C('5F5A54'), b * .4)
    c = mix(c, mix(C('54483E'), C('928778'), cid), ss(.40, .22, f1 + (fn('rub2', .05, 1.5) - .5) * .5) * (cid > .7) * .55)
    h = d * .35 + (1 - np.minimum(f1, .7)) * .6 + fn('rub2', .05, 1.5) * .6
    save('Rubble', c, [grad(h, 4.5), scan_n(DP, 'concrete_debris', .5)], 0, .1, .7 + .3 * ss(.1, .5, d))


def Char():
    _, e, cid = worley('char', 18, 1.2); _, e2, _ = worley('char2', 60, .8)
    k = ss(.10, .02, e); k2 = ss(.09, .03, e2) * .5
    f = fn('char-f', .02, 1.3); b = fn('char-b', .3, 1.9)
    c = mix(C('141312'), C('2B2826'), ss(.3, .8, .5 * cid + .5 * f))
    c = mix(c, C('55524E'), np.maximum(k * ss(.4, .6, b), ss(.68, .82, b + (f - .5) * .2) * .6))
    c = mix(c, C('0B0A0A'), k2)
    h = (ss(.0, .22, e) * (.6 + .5 * cid)) - k2 * .4 + f * .2
    save('Char', c, [grad(h, 4.5)], 0, ss(.1, .4, e) * .06 + .05, 1 - k * .5)


def Ember():
    _, e, cid = worley('ember', 13, 1.0); _, e2, _ = worley('char2', 60, .8)
    f = fn('char-f', .02, 1.3)
    c = mix(C('121110'), C('2A2624'), ss(.3, .8, .5 * cid + .5 * f))
    ash = ss(.62, .75, fn('ember-ash', .1, 1.7))
    c = mix(c, C('7C7974'), ash * .8)
    live = ss(.43, .58, fn('ember-live', .18, 1.9)) * (1 - ash)
    glow = ss(.15, .0, e) * live
    core = ss(.07, .0, e) * live * ss(.5, .62, fn('ember-core', .08, 1.8))
    em = mix(np.zeros(3, np.float32), C('A82406'), glow)
    em = mix(em, C('FF6A1E'), glow * glow); em = mix(em, C('FFC27A'), core)
    em = mix(em, C('5A1204'), ss(.1, .0, e2) * live * .5 * (1 - glow))
    save('Ember', c, [grad(ss(0, .22, e) * .9 + f * .2 + ash * .3, 8)], 0, .06, 1 - ss(.15, 0, e) * .3, emit=em)


def Slag():
    wx = fn('slag-wx', .3, 2.3); b = fn('slag-b', .35, 2.0); f = fn('slag-f', .03, 1.5)
    y = np.mgrid[0:N, 0:N][0].astype(np.float32) / N
    rope = np.sin((y * 14 + wx * 9 + b * 3) * 2 * np.pi) * .5 + .5
    f1, _, cid = worley('slag-bub', 34, .6)
    bub = ss(.26, .1, f1 + (f - .5) * .3) * (cid > .84) * ss(.45, .6, b)
    c = mix(C('33312F'), C('5B5752'), .45 * rope * ss(.3, .7, b) + .3 * f + .25 * b)
    c = mix(c, C('6E3B22'), ss(.66, .76, fn('slag-rust', .1, 1.7)) * .7)
    c = mix(c, C('77736D'), ss(.8, 1, rope) * ss(.55, .75, b) * .4)
    c = mix(c, C('191817'), bub)
    h = rope * ss(.3, .7, b) * .8 + f * .3 + fn('slag-lump', .1, 2.2) * 2 - bub * .7
    save('Slag', c, [grad(h, 3.2)], .15 * (1 - bub), (.18 + .16 * rope) * (1 - bub * .7), 1 - bub * .5)


def Ash():
    g = lum(WG, 'dense_sand', 96); b = fn('ash-b', .35, 1.9); f = fn('ash-f', .01, 1.2)
    c = mix(C('4E4D4A'), C('75736E'), .5 * b + .3 * g + .2 * f)
    f1, _, cid = worley('ash-fleck', 56, .5)
    c = mix(c, C('3A3837'), ss(.22, .1, f1 + (f - .5) * .35) * (cid > .8) * ss(.4, .6, b))
    c = mix(c, C('A19F9A'), ss(.18, .08, f1 + (f - .5) * .3) * (cid < .14))
    h = fn('ash-soft', .12, 2.4) * 1.5 + f * .25 + ss(.25, .12, f1) * .2
    save('Ash', c, [grad(h, 6)], 0, .04, .95)


def Sand():
    g = lum(WG, 'dense_sand'); b = fn('sand-b', .5, 2.0); f = fn('ash-f', .01, 1.2)
    c = mix(C('86694A'), C('A98A63'), .45 * b + .35 * g + .2 * f)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    rip = np.sin((x * 9 + y * 2 + fn('sand-w', .3, 2.3) * 3) * 2 * np.pi)
    c = mix(c, C('BC9E74'), ss(.5, 1, rip) * .15)
    c = mix(c, C('4D443B'), ss(.74, .82, fn('sand-fleck', .015, 1.3)) * .6)
    save('Sand', c, [grad(rip * .5 + f * .25, 6), scan_n(WG, 'dense_sand', .5)], 0, .06, .95)


def Drift():
    """Banks feathered by colour. v = skirt-to-crest is mapped by the mesh: the lower half of the tile runs from a sand
    crest (v 0) through ash streaks to the yard's own grey (v .5), the upper half from pale ash (v .5) to the same grey."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    v = 1 - y
    t = np.where(v < .5, v * 2, (v - .5) * 2)
    wob = fn('drift-w', .22, 1.9) - .5; wisp = fn('drift-s', .2, 1.7, 5.0, 1.0) - .5
    g = lum(WG, 'dense_sand'); f = fn('ash-f', .01, 1.2)
    sand = mix(C('7E6549'), C('9D805D'), .6 * g + .4 * f)
    ash = mix(C('6A6966'), C('8E8C87'), .6 * g + .4 * f)
    skirt = mix(C('54524E'), C('66645F'), .5 * g + .5 * f)
    q = t + (wob * .5 + wisp * .5) * ss(0, .25, t) * ss(1, .8, t)
    low = mix(sand, skirt, ss(.28, .85, q))
    low = mix(low, ash, ss(.54, .68, wisp + .5 + (t - .5) * .2) * .8 * ss(1, .75, t))      # ash lying on it
    high = mix(ash, skirt, ss(.25, .9, q))
    c = mix(low, high, (v >= .5).astype(np.float32))
    c = mix(c, C('3A3734'), ss(.72, .82, fn('drift-fleck', .012, 1.3)) * .4)
    save('Drift', c, [scan_n(WG, 'dense_sand', .35), grad(f, 1.0)], 0, .04, .96)


# ---------------------------------------------------------------- bloom, sundries
def BloomCrust():
    _, e, cid = worley('crust', 9, 1.4); _, e2, c2 = worley('crust2', 28, 1.0)
    f = fn('char-f', .02, 1.3); b = fn('crust-b', .3, 2.0)
    brk = ss(.45, .6, fn('crust-brk', .07, 1.7))
    vein = ss(.10, .03, e) * ss(.46, .56, b) * (.25 + .75 * brk)
    v2 = ss(.07, .02, e2) * ss(.56, .66, b) * brk
    c = mix(C('1B1512'), C('42312A'), .4 * cid + .3 * c2 + .3 * f)
    c = mix(c, C('5A4636'), ss(.62, .78, fn('crust-knob', .05, 2.0)) * .6)
    c = mix(c, C('94602A'), np.maximum(vein, v2 * .6))
    c = mix(c, C('C48A3C'), ss(.05, .01, e) * vein * brk)
    c = mix(c, C('4FB7AE'), ss(.72, .8, fn('crust-t', .03, 1.4)) * .35)
    em = np.zeros(3, np.float32) + C('B8792E') * (vein * ss(.5, .7, b))[..., None]
    h = ss(0, .3, e) * 1.2 + ss(0, .2, e2) * .5 + f * .25
    save('BloomCrust', c, [grad(h, 9)], 0, .22 + .45 * vein, 1 - ss(.1, 0, e2) * .35, emit=em)


def BloomGlass():
    _, e, cid = worley('glass', (9, 14), .7); _, e2, c2 = worley('glass2', 37, .1)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    c = mix(C('101B1C'), C('263A39'), .6 * cid + .4 * c2)
    brk = ss(.47, .62, fn('glass-brk', .12, 1.8)); seam = ss(.05, .01, e) * brk; seam2 = ss(.05, .015, e2) * (c2 > .85) * brk
    c = mix(c, C('2E6F6A'), seam * .8); c = mix(c, C('4FB7AE'), seam2 * .7)
    live = ss(.5, .62, fn('glass-live', .2, 1.9))
    em = np.zeros(3, np.float32) + C('4FB7AE') * np.maximum(seam * live, seam2 * live * .5)[..., None]
    em = em + C('1E4A46') * (.12 + .1 * cid)[..., None]       # a faint glow in the body of the glass
    facet = [(np.cos(cid * 40) * .22 + np.cos(c2 * 50) * .1, np.sin(cid * 40) * .22 + np.sin(c2 * 50) * .1)]
    save('BloomGlass', c, facet + [grad(ss(0, .04, e), 5)], .05, .9 - .25 * seam - .2 * (c2 > .9), 1 - seam * .2, emit=em)


def Crystal():
    _, e, cid = worley('crystal', (3, 17), .5); _, e2, c2 = worley('crystal2', (5, 41), .3)
    g = np.mgrid[0:N, 0:N][0].astype(np.float32) / N
    f = fn('cop-f', .02, 1.4)
    c = mix(C('0B2322'), C('3C827C'), ss(.1, 1, .5 * cid + .35 * c2 + .15 * f))
    edge = ss(.05, .008, e)
    edge = edge * ss(.5, .62, fn('crystal-brk', .1, 1.8))
    c = mix(c, C('7FC4BC'), edge * .8)
    em = np.zeros(3, np.float32) + C('4FB7AE') * np.maximum(edge * .6, ss(.8, 1., cid) * .12)[..., None]
    facet = [(np.cos(cid * 40) * .15, np.sin(cid * 40) * .15)]
    save('Crystal', c, facet + [grad(e, 1.5)], .05, .86, 1., emit=em)


def Worn():
    """Bare steel where hands, tools and boots wore the scale off: handles, bolt heads, pry marks, cut ends."""
    b = fn('worn-b', .3, 1.9); f = fn('worn-f', .02, 1.4)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    scratch = np.zeros((N, N), np.float32)
    rng_ = np.random.default_rng(11)
    for _ in range(260):
        x0, y0, a, L_ = rng_.random(), rng_.random(), rng_.uniform(-.5, .5), rng_.uniform(.02, .12)
        t = np.linspace(0, 1, 90)
        px = ((x0 + np.cos(a) * L_ * t) % 1 * (N - 1)).astype(int); py = ((y0 + np.sin(a) * L_ * t) % 1 * (N - 1)).astype(int)
        scratch[py, px] = rng_.uniform(.4, 1)
    scratch = np.asarray(Image.fromarray((scratch * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255
    c = mix(C('6E6B66'), C('9A968E'), .6 * b + .4 * f)
    c = mix(c, C('B5B1A8'), np.clip(scratch * 1.6, 0, 1) * .7)
    rust = ss(.66, .76, fn('worn-r', .03, 1.6))
    c = mix(c, C('5A3424'), rust * .7)
    c = mix(c, C('3A3836'), ss(.6, .8, fn('worn-s', .2, 1.8)) * .45)
    save('Worn', c, [grad(f * .3 + scratch * .15 + rust * .3, 1.5)], .75 * (1 - rust), .38 * (1 - rust) + .05 + scratch * .08, 1 - rust * .2)


def Copper():
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    strand = np.abs(np.sin((y * 30 + x * 16) * np.pi))
    b = fn('cop-b', .2, 1.8); f = fn('cop-f', .02, 1.4)
    c = mix(C('4A2A1C'), C('9A5B35'), .6 * strand + .4 * f)
    c = mix(c, C('527066'), ss(.66, .76, fn('cop-v', .06, 1.6)) * .6)
    jacket = ss(.515, .53, b + (f - .5) * .05)
    c = mix(c, mix(C('151414'), C('3A3836'), f), jacket)
    save('Copper', c, [grad(strand * (1 - jacket) + jacket * (1 + f * .5), 3.5)], .6 * (1 - jacket), .3 * (1 - jacket) + .06, 1 - (1 - strand) * .3)


def Cloth():
    g = lum(WG, 'hessian_230'); b = fn('cloth-b', .4, 1.9)
    c = mix(C('40382F'), C('6E604F'), .45 * g + .55 * b)
    c = mix(c, C('24211F'), ss(.5, .8, fn('cloth-s', .15, 1.8)) * .5)
    save('Cloth', c, [scan_n(WG, 'hessian_230', .9), grad(fn('cloth-fold', .2, 2.5) * 4, 5)], 0, .06, .9)


# ---------------------------------------------------------------- decal / sign atlas
# name: (x0, y0, x1, y1) in pixels, image space (row 0 = top). build.py reads these from decals.json.
CELLS = dict(soot=(0, 0, 512, 768), streak=(512, 0, 1024, 768), scorch=(1024, 0, 1536, 512), seam=(1536, 0, 2048, 512),
             sulphur=(1024, 512, 1536, 1024), fan=(1536, 512, 2048, 1024), crack=(0, 768, 512, 1024), blast=(512, 768, 1024, 1024),
             board_c=(0, 1024, 1024, 1600), board_b=(1024, 1024, 2048, 1600), bars=(0, 1600, 1024, 1760), bands=(1024, 1600, 1280, 2048),
             line4=(1280, 1600, 2048, 1760), pump=(1280, 1760, 1664, 1904), hall=(1664, 1760, 2048, 1904), tally=(0, 1760, 512, 2048),
             works=(512, 1760, 1024, 2048), arrow=(1280, 1904, 2048, 2048))


def font(name, size):
    return ImageFont.truetype(str(next(FONT.glob(f'{name}*.ttf'))), size)


def painted(size, draw, key, wear=.30, rough=3):
    """Hand-painted coverage: drawn mask, wobbly, brushed, chipped."""
    im = Image.new('L', size); draw(ImageDraw.Draw(im), *size)
    W, H = size
    wobble = np.asarray(Image.fromarray((fn(key + 'w', .15, 2.2) * 255).astype(np.uint8)).resize(size), np.float32) / 255 - .5
    a = np.asarray(im, np.float32) / 255
    y, x = np.mgrid[0:H, 0:W]
    a = a[np.clip((y + wobble * rough * 3).astype(int), 0, H - 1), np.clip((x + wobble * rough * 2).astype(int), 0, W - 1)]
    chip = fn('chip', .05, 1.5)[:H, :W]
    return a * ss(wear - .02, wear + .02, chip)


def Decals():
    rgb = np.zeros((N, N, 3), np.float32) + C('2A2725'); al = np.zeros((N, N), np.float32)
    smo = np.full((N, N), .08, np.float32)

    def put(cell, col, a, s=.08):
        x0, y0, x1, y1 = CELLS[cell]
        rgb[y0:y1, x0:x1] = col; al[y0:y1, x0:x1] = a; smo[y0:y1, x0:x1] = s

    def local(cell):
        x0, y0, x1, y1 = CELLS[cell]
        y, x = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float32)
        return x1 - x0, y1 - y0, (x + .5) / (x1 - x0), (y + .5) / (y1 - y0)

    def nz(key, W, H, f=.1, r=1.6, sx=1., sy=1.):
        return fn(key, f, r, sx, sy)[:H, :W]

    W, H, u, v = local('soot')  # plume: dense at the bottom (an opening), feathering upward
    w = .12 + .36 * ss(1, .2, v)
    d = ss(1., .5, np.abs(u - .5) / w) * ss(0, .5, v) * ss(1, .97, v)
    put('soot', mix(C('100F0F'), C('262422'), nz('so', W, H)), ss(.46, .54, d * .75 + (nz('so2', W, H, .06, 1.4, 1, 2.5) - .5) * .9))
    W, H, u, v = local('streak')
    s = nz('st', W, H, .1, 1.6, 1., 30.)
    d = s + (.5 - v) * .28 - .06 - .5 * ss(.35, .5, np.abs(u - .5)) - .3 * ss(.05, .0, v)
    put('streak', mix(C('32251F'), C('5A3A29'), nz('st2', W, H)), ss(.53, .56, d + (nz('st3', W, H, .03, 1.3) - .5) * .25) * ss(1, .95, v))
    for cell, col0, col1 in (('scorch', '0F0E0E', '2A2725'), ('sulphur', '453F31', '7C6C44'), ('blast', '3A3029', '55463A')):
        W, H, u, v = local(cell)
        r = np.hypot(u - .5, v - .5) * 2
        d = (1 - r) + (nz(cell + '1', W, H, .12, 1.6) - .5) * 1.0 + (nz(cell + '3', W, H, .02, 1.2) - .5) * .45 * (cell == 'sulphur')
        put(cell, mix(C(col0), C(col1), nz(cell + '2', W, H, .05, 1.4)), ss(.33, .37, d) * ss(1., .92, r), .05)
    W, H, u, v = local('fan')  # soot fan from bottom centre
    dx, dy = u - .5, 1 - v
    ang = np.arctan2(dx, dy + 1e-3); r = np.hypot(dx, dy)
    streaks = nz('fan', W, H, .05, 1.4)[np.clip((ang * 120 + 256).astype(int), 0, H - 1), np.clip((r * 90).astype(int), 0, W - 1)]
    d = ss(.75, .4, np.abs(ang)) * ss(1., .4, r) + (streaks - .5) * .9
    put('fan', mix(C('0F0E0E'), C('2B2826'), streaks), ss(.45, .5, d) * ss(.5, .46, np.abs(dx)) * ss(.0, .03, v))
    # seam: four strips (128 px each) of flaked scale and rust that hide a change of wear along a member;
    # across a strip (v) the cover is thickest in the middle, along it (u) the strip tiles
    W, H, u, v = local('seam')
    band = (v * 4) % 1
    f1 = nz('seam1', W, H, .04, 1.5, 1., 4.); f2 = nz('seam2', W, H, .012, 1.3)
    cover = (1 - np.abs(band - .5) * 2) * .9 + (f1 - .5) * 1.1 + (f2 - .5) * .45
    put('seam', mix(mix(C('2B2927'), C('47423D'), f2), mix(C('4C2C1E'), C('6A3D27'), f1), ss(.55, .7, f1) * .8), ss(.40, .46, cover), .1)
    x0, y0, x1, y1 = CELLS['crack']
    _, e, _ = worley('dcrack', 6, 1.2)
    W, H, u, v = local('crack')
    put('crack', C('0C0B0B'), ss(.07, .045, e[:H, :W] + np.maximum(np.abs(v - .5) * 2 - .6, 0) * .2 + (np.abs(u - .5) > .46) * .5))

    OCH, BONE, INK, RED, TEAL, AMB = C('C9A13A'), C('B5AC9A'), C('121110'), C('8E3320'), C('4FB7AE'), C('B8792E')

    def board(cell, plate, layers, full=True):
        W, H, u, v = local(cell)
        g = nz(cell + 'g', W, H, .15, 1.7)
        c = mix(plate * .65, plate * 1.15, g)
        c = mix(c, C('5A3522'), ss(.62, .7, nz(cell + 'r', W, H, .08, 1.5)) * .8)
        a = np.ones((H, W), np.float32) if full else np.zeros((H, W), np.float32)
        if full:
            e = np.minimum(np.minimum(u, 1 - u) * W, np.minimum(v, 1 - v) * H)
            a = ss(1, 5, e + (nz(cell + 'e', W, H, .03, 1.3) - .6) * 14)
        for i, (col, fnc) in enumerate(layers):
            p = painted((W, H), fnc, cell + str(i))
            c = mix(c, col * (.8 + .3 * g[..., None]), p * .95)
            if not full:
                a = np.maximum(a, p)
        if full:
            c = mix(c, C('1A1918'), ss(.35, .9, v * .4 + nz(cell + 's', W, H, .3, 2.0) * .6) * .45)
        put(cell, c, a, .14)

    def flame(d, x, y, s):
        d.polygon([(x, y - s), (x + .25 * s, y - .35 * s), (x + .42 * s, y - .5 * s), (x + .5 * s, y + .2 * s), (x + .25 * s, y + .55 * s),
                   (x - .3 * s, y + .55 * s), (x - .5 * s, y + .1 * s), (x - .25 * s, y - .55 * s), (x - .15 * s, y - .15 * s)], fill=255)

    txt = lambda d, p, t, sz, f='stardosstencil': d.text(p, t, fill=255, font=font(f, sz), anchor='mm')
    board('board_c', C('3B3836'), [
        (OCH, lambda d, W, H: (d.rectangle((0, 18, W, 96), fill=255), d.rectangle((0, H - 70, W, H - 22), fill=255))),
        (INK, lambda d, W, H: [d.polygon([(x, 18), (x + 45, 18), (x - 15, 96), (x - 60, 96)], fill=255) for x in range(20, W + 80, 110)]),
        (BONE, lambda d, W, H: (txt(d, (W / 2, 168), 'CINDERLINE', 112), txt(d, (W / 2, 250), 'WATCH THE PIPE', 58, 'allertastencil'))),
        (OCH, lambda d, W, H: (flame(d, 200, 385, 95), [d.line([(440 + o, 320), (470 + o, 350), (430 + o, 385), (470 + o, 420), (440 + o, 455)], fill=255, width=13) for o in (0, 55, 110)],
                               d.line([(730, 335), (940, 335)], fill=255, width=22), d.polygon([(760, 355), (900, 372), (842, 455), (812, 400)], fill=255))),
        (RED, lambda d, W, H: d.line([(150, 448), (250, 320)], fill=255, width=9))])
    board('board_b', C('3B3836'), [
        (TEAL * .85, lambda d, W, H: d.rectangle((40, 150, 984, 268), fill=255)),
        (AMB, lambda d, W, H: d.rectangle((40, 282, 984, 400), fill=255)),
        (INK, lambda d, W, H: d.rectangle((40, 414, 984, 540), fill=255)),
        (BONE, lambda d, W, H: (txt(d, (W / 2, 80), 'BLOOMWORKS', 110), txt(d, (330, 478), 'GLASS: SECONDS', 60, 'allertastencil'),
                                [d.ellipse((800 + i * 37 % 150, 432 + i * 53 % 90, 816 + i * 37 % 150, 448 + i * 53 % 90), fill=255) for i in range(3)])),
        (INK, lambda d, W, H: (txt(d, (330, 210), 'GLITTER: EDGE', 60, 'allertastencil'), txt(d, (330, 342), 'AMBER: MINUTES', 60, 'allertastencil'),
                               [d.ellipse((760 + i * 71 % 200, 168 + i * 43 % 80, 772 + i * 71 % 200, 180 + i * 43 % 80), fill=255) for i in range(14)],
                               d.line([(760, 300), (820, 350), (790, 385)], fill=255, width=10), d.line([(820, 350), (900, 330), (950, 375)], fill=255, width=10)))])
    board('bars', INK, [(OCH, lambda d, W, H: [d.polygon([(x, 0), (x + 80, 0), (x - 40, H), (x - 120, H)], fill=255) for x in range(0, W + 200, 160)])])
    board('bands', C('3B3836'), [(TEAL * .85, lambda d, W, H: d.rectangle((0, 20, W, 135), fill=255)), (AMB, lambda d, W, H: d.rectangle((0, 160, W, 280), fill=255)),
                                 (INK, lambda d, W, H: d.rectangle((0, 305, W, 430), fill=255))])
    board('line4', OCH, [(BONE, lambda d, W, H: txt(d, (W / 2, H / 2), 'FUEL LINE 4', 118))], False)
    board('pump', OCH, [(BONE, lambda d, W, H: txt(d, (W / 2, H / 2), 'PUMPS 2', 96))], False)
    board('hall', OCH, [(BONE, lambda d, W, H: txt(d, (W / 2, H / 2), 'BAY 3', 110))], False)
    board('works', OCH, [(BONE, lambda d, W, H: (txt(d, (W / 2, 95), 'NANOFAB', 98), txt(d, (W / 2, 200), 'FEEDSTOCK', 70)))], False)
    board('tally', OCH, [(C('9A3B22'), lambda d, W, H: (txt(d, (W / 2, 70), 'OURS', 110, 'allertastencil'),
                         [d.line([(90 + i * 38, 160), (80 + i * 38, 250)], fill=255, width=10) for i in range(4)], d.line([(60, 235), (230, 180)], fill=255, width=10)))], False)
    board('arrow', OCH, [(OCH, lambda d, W, H: d.polygon([(40, 52), (480, 52), (480, 14), (700, 72), (480, 130), (480, 92), (40, 92)], fill=255))], False)
    # a dithered rim instead of a hard cut: binary blue-ish noise against the soft coverage, so TAA and the mips
    # average it back to a soft edge, and a coverage boost so thin marks survive the lower mips
    rng_ = np.random.default_rng(7)
    dn = rng_.random((N, N)).astype(np.float32)
    dn = (dn + np.roll(dn, 1, 0) + np.roll(dn, 1, 1) + np.roll(dn, -1, 0) + np.roll(dn, -1, 1)) / 5
    dn = np.clip((dn - .5) * 2.2 + .5, 0, 1)
    soft = np.asarray(Image.fromarray((np.clip(al, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
    solid = al > .97
    al = np.where(solid, 1.0, (np.minimum(soft * 1.25, 1) > (.18 + .64 * dn)).astype(np.float32))
    save('Decals', rgb, [grad(soft, 1.5)], 0, smo, 1., alpha=al)
    (HERE / 'decals.json').write_text(json.dumps({k: [a / N, 1 - d / N, c / N, 1 - b / N] for k, (a, b, c, d) in CELLS.items()}, indent=1))


MAKE = [Steel, SteelRust, SteelPaint, SteelHeat, Sheet, HotMetal, Concrete, Masonry, Rubble, Char, Ember, Slag, Ash, Sand, Drift,
        BloomCrust, BloomGlass, Crystal, Worn, Copper, Cloth, Decals]

if __name__ == '__main__':
    want = set(sys.argv[1:])
    for f in MAKE:
        if not want or f.__name__ in want:
            f(); fn.cache_clear(); scan.cache_clear()
    T = lambda n, e='': 'Textures/BZ_%s_%s' % (n, e)

    def mat(tex, **kw):
        m = dict(base=T(tex, 'BaseMap.png' if tex == 'Decals' else 'BaseMap.jpg'), normal=T(tex, 'Normal.jpg'),
                 mask=T(tex, 'Mask.png'), smoothness=1.0, metallic=1.0)
        if (OUT / f'BZ_{tex}_Emission.jpg').exists() and 'emissionColor' in kw:
            m['emission'] = T(tex, 'Emission.jpg')
        m.update(kw)
        return m

    M = {f'BZ_{f.__name__}': mat(f.__name__) for f in MAKE}
    M['BZ_HotMetal'] = mat('HotMetal', emissionColor=[2.0, 2.0, 2.0])
    M['BZ_Ember'] = mat('Ember', emissionColor=[1.8, 1.8, 1.8])
    M['BZ_BloomCrust'] = mat('BloomCrust', emissionColor=[.4, .4, .4])
    M['BZ_BloomGlass'] = mat('BloomGlass', emissionColor=[1.2, 1.2, 1.2])
    M['BZ_Crystal'] = mat('Crystal', emissionColor=[1.5, 1.5, 1.5])
    M['BZ_Decals'].update(clip=.5)
    M['BZ_Cloth'].update(doubleSided=True)
    (ART / 'materials.json').write_text(json.dumps(M, indent=1) + '\n')
    files = sorted(p for p in OUT.glob('BZ_*_BaseMap.*') if p.suffix != '.meta')
    S = 300
    sheet = Image.new('RGB', (S * 7, (S + 16) * ((len(files) + 6) // 7)), 'white'); d = ImageDraw.Draw(sheet)
    for i, p in enumerate(files):
        im = Image.open(p).convert('RGBA'); bg = Image.new('RGBA', im.size, (176, 168, 150, 255)); bg.alpha_composite(im)
        x, y = i % 7 * S, i // 7 * (S + 16)
        sheet.paste(bg.convert('RGB').resize((S - 4, S - 4)), (x, y + 16)); d.text((x + 3, y + 2), p.stem, fill='black')
    (HERE / 'work').mkdir(exist_ok=True); sheet.save(HERE / 'work/swatches.jpg')
