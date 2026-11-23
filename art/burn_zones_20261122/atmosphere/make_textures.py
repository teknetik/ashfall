"""Procedural textures for the burn-zone atmosphere (deterministic, no source images).

  ~/.local/state/ward-programme/heavy.sh uv run --with numpy --with scipy --with pillow python make_textures.py [names]

Writes unity/AthenHill/Assets/AthenHill/Art/BurnZones/Atmosphere/Textures. Every texture is linear data:
  Flame, Jet    R = heat, G = soot fraction, B = root (blue) mask, A = coverage
  Smoke, Gas, Flakes, Grit, Thread    RG = tangent normal, B = self-occlusion, A = density
  Streak, Spark, Glint   R = core, G = halo, B = colour variant, A = coverage
  HazeNoise     RG = tileable normal, B = tileable value noise, A = 1
Sheets start at the top-left, as Unity's particle texture sheet animation does. Every animated sheet loops, so a
particle can start on any frame without a pop.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones/Atmosphere/Textures'
N = 128   # period of every noise volume


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def volume(seed, low, high, slope):
    """Tileable 3D noise with a power-law spectrum between `low` and `high` cycles per period; unit deviation."""
    f = np.fft.fftfreq(N, 1 / N).astype(np.float32)
    k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + np.fft.rfftfreq(N, 1 / N)[None, None, :] ** 2)
    spectrum = np.fft.rfftn(np.random.default_rng(seed).standard_normal((N, N, N)).astype(np.float32))
    k = np.maximum(k, 1)
    spectrum *= k ** -slope * smooth(low * .4, low, k) * (1 - smooth(high * .7, high, k))
    v = np.fft.irfftn(spectrum, s=(N, N, N), axes=(0, 1, 2)).astype(np.float32)
    return v / v.std()


def sample(v, x, y, z):
    shape = np.broadcast(x, y, z).shape
    c = np.empty((3,) + shape, np.float32)
    c[0], c[1], c[2] = x, y, z
    return nd.map_coordinates(v, c.reshape(3, -1), order=1, mode='grid-wrap').reshape(shape)


def save(name, rgba):
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(rgba, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / f'Burn_{name}.png', optimize=True)
    print('wrote', name, rgba.shape[:2], 'alpha coverage %.3f' % rgba[..., 3].mean(), flush=True)


def sheet(cells, cols):
    s = cells[0].shape[0]
    out = np.zeros((s * (len(cells) // cols), s * cols, 4), np.float32)
    for i, c in enumerate(cells):
        r, q = divmod(i, cols)
        out[r * s:(r + 1) * s, q * s:(q + 1) * s] = c
    return out


def axes(size, height=None):
    h = height or size
    return np.meshgrid((np.arange(size, dtype=np.float32) + .5) / size * 2 - 1,
                       1 - (np.arange(h, dtype=np.float32) + .5) / h * 2)


def flame():
    coarse, tongues, fine = volume(3, 1, 9, 1.9), volume(5, 2, 26, 1.7), volume(8, 8, 50, 1.4)
    X, Y = axes(256)
    v = (Y + .92) / 1.84
    cells = []
    for i in range(64):
        t = i / 64 * N
        # whole periods of rise over the sheet keep the loop seamless; the third axis changes the shape as it rises
        sway = sample(coarse, X * 14, v * 30 - t * 2, t)
        sway2 = sample(coarse, X * 22 + 60, v * 54 - t * 3, t + 31)
        u = X + (sway * .11 + sway2 * .06) * np.clip(v, 0, 1) ** .8
        width = .54 * np.sqrt(np.clip((v + .02) / .26, 0, 1)) * np.clip(1 - v, 0, 1) ** .62 + 1e-3
        rip = sample(tongues, u * 58 + 9, v * 25 - t * 3, t)
        rip2 = sample(tongues, u * 85 + 41, v * 60 - t * 5, t + 50)
        grain = sample(fine, u * 60, v * 60 - t * 4, t)
        high = np.clip(v, 0, 1)
        f = 1 - np.abs(u) / width + rip * (.12 + .5 * high) + rip2 * (.06 + .2 * high) + grain * .035 - high * .22
        window = smooth(0, .07, v - .1 * (X / .5) ** 2 + rip2 * .012) * (1 - smooth(.86, 1, v)) * (1 - smooth(.8, .98, np.abs(X)))
        fire = smooth(-.02, .2, f) * window
        smoke = smooth(-.55, .05, f + sway2 * .12) * smooth(.3, .85, v) * window * .42
        a = fire + smoke * (1 - fire)
        heat = np.clip((f * .9 + .12) * (1.12 - high * .8) + grain * .06 + rip2 * .05, 0, 1) * smooth(-.1, .12, f)
        soot = 1 - fire / np.maximum(a, 1e-4)
        root = (1 - smooth(.06, .3, v + grain * .02)) * np.clip(1.2 - heat, 0, 1)
        cells.append(np.dstack([heat, soot, root, a]))
    save('Flame', sheet(cells, 8))


def jet():
    """A torn spindle along U for stretched billboards. It reads the same whichever end leads."""
    coarse, fine = volume(13, 2, 12, 1.8), volume(17, 6, 46, 1.5)
    X, Y = axes(256)
    cells = []
    for i in range(16):
        t = i / 16 * N
        warp = sample(coarse, X * 22 - t * 2, Y * 34, t)
        n = sample(coarse, X * 17 + 70 - t * 3, (Y + warp * .05) * 62, t + 20)
        g = sample(fine, X * 11 - t * 4, Y * 48, t)
        width = .56 * np.clip(1 - X * X, 0, 1) ** .55 + 1e-3
        f = 1 - np.abs(Y + warp * .07) / width + n * .17 + g * .05
        a = smooth(0, .5, f) * (1 - smooth(.45, .98, np.abs(X))) * (1 - smooth(.76, .98, np.abs(Y)))
        heat = np.clip(f * .85 + g * .08, 0, 1)
        cells.append(np.dstack([heat, np.zeros_like(a), 1 - heat, a]))
    save('Jet', sheet(cells, 4))


def puff(name, seed, squash, turbulence, sharp, opacity, radius=.66, detail_weight=.3, relief=4.0, lift=0.0, bottom=1.0, scale=1.0):
    """Orthographic render of an evolving density volume: density, a normal and a self-occlusion per pixel."""
    broad, detail = volume(seed, 1, 12, 2.0), volume(seed + 1, 6, 55, 1.7)
    S, DEPTH = 256, 26
    X, Y = axes(S)
    z = np.linspace(.95, -.95, DEPTH, dtype=np.float32)[:, None, None]   # slice 0 is nearest the camera
    cells = []
    for i in range(64):
        t = i / 64 * N
        y = (Y - lift) / squash
        y = np.where(y < 0, y * bottom, y)
        n = sample(broad, X[None] * 27 * scale + t, y[None] * 27 * scale - t * 2, z * 27 + t)
        n -= n.mean()   # every frame keeps the same bulk, so the sheet boils instead of pumping
        m = sample(detail, X[None] * 33 * scale - t, y[None] * 33 * scale - t * 2, z * 30 + t * 2)
        r = np.sqrt(X[None] ** 2 + y[None] ** 2 + z ** 2)
        d = np.clip((radius - r + n * turbulence + m * turbulence * detail_weight) * sharp, 0, 1)
        d *= np.clip((1 - r) / .22, 0, 1)
        through = np.exp(-np.cumsum(d, 0) * opacity)
        seen = d * np.concatenate([np.ones((1, S, S), np.float32), through[:-1]])
        total = seen.sum(0) + 1e-5
        soft = nd.gaussian_filter(d, (1.0, relief, relief))
        dz, dy, dx = np.gradient(soft, float(abs(z[1, 0, 0] - z[0, 0, 0])), 2 / S, 2 / S)
        # outward normal = minus the gradient; rows run downward and slices run away from the camera
        nx, ny, nz = [(g * seen).sum(0) / total for g in (-dx, dy, dz)]
        nz = np.maximum(nz, .05)
        length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-5
        above = np.cumsum(soft, 1) * (2 / S)
        ao = (seen * np.exp(-above * 2.3)).sum(0) / total
        a = 1 - through[-1]
        a *= (1 - smooth(.8, .985, np.abs(X))) * (1 - smooth(.8, .985, np.abs(Y)))
        w = smooth(.0, .15, a)
        cells.append(np.dstack([nx / length * w * .5 + .5, ny / length * w * .5 + .5, np.clip(.22 + .85 * ao, 0, 1), a]))
    save(name, sheet(cells, 8))


def blast():
    """Fireball billows from the smoke volume: hot in the folds and underneath, sooty on the shoulders."""
    a = np.asarray(Image.open(OUT / 'Burn_Smoke.png'), np.float32) / 255
    alpha, ao = a[..., 3], a[..., 2]
    heat = np.clip(alpha ** 1.4 * (1.25 - ao * .8) + (a[..., 1] < .5) * (.5 - a[..., 1]) * alpha * .6, 0, 1)
    soot = smooth(.55, .95, a[..., 1]) * .45 + (1 - smooth(.1, .6, alpha)) * .3
    cell = np.dstack([heat, np.clip(soot, 0, 1), np.zeros_like(heat), np.clip(alpha, 0, 1) ** .8])
    h = cell.shape[0] // 2
    save('Blast', cell.reshape(h, 2, h, 2, 4).mean((1, 3)))


def polygon(X, Y, pts):
    inside = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(pts, np.roll(pts, -1, 0)):
        hit = (ay > Y) != (by > Y)
        inside ^= hit & (X < (bx - ax) * (Y - ay) / (by - ay if by != ay else 1e-6) + ax)
    return inside


def fragments(name, seed, porous, curl, ragged):
    rng = np.random.default_rng(seed)
    noise = volume(seed, 3, 48, 1.5)
    S = 256
    X, Y = axes(S * 2)
    cells = []
    for i in range(16):
        count = int(rng.integers(5, 12))
        angle = np.sort(rng.uniform(0, 2 * np.pi, count) * .35 + np.linspace(0, 2 * np.pi, count, endpoint=False) * .85)
        radius = rng.uniform(.38, .86, count)
        stretch = rng.uniform(.34, .95)
        turn = rng.uniform(0, np.pi)
        p = np.c_[np.cos(angle) * radius, np.sin(angle) * radius * stretch]
        p = p @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
        wx, wy = sample(noise, X * 40, Y * 40, i * 7.3), sample(noise, X * 40 + 50, Y * 40 + 23, i * 7.3)
        inside = polygon(X + wx * ragged, Y + wy * ragged, p)
        holes = sample(noise, X * 30 + 11, Y * 30, i * 9.1 + 4) > porous
        mask = nd.gaussian_filter((inside & ~holes & (np.maximum(abs(X), abs(Y)) < .94)).astype(np.float32), 1.0)
        bend = np.array([np.cos(turn * 3), np.sin(turn * 3)])
        relief = nd.gaussian_filter(mask, 5) * .16 + sample(noise, X * 20, Y * 20, i * 3.3) * .008 + curl * (X * bend[0] + Y * bend[1]) ** 2
        down, right = np.gradient(relief, 2 / (S * 2))
        nx, ny = -right, down
        length = np.sqrt(nx * nx + ny * ny + 1)
        shade = np.clip((.78 + .1 * sample(noise, X * 50, Y * 50, i * 5.7)), .3, 1)
        cell = np.dstack([nx / length * mask * .5 + .5, ny / length * mask * .5 + .5, shade, mask])
        cells.append(cell.reshape(S, 2, S, 2, 4).mean((1, 3)))
    save(name, sheet(cells, 4))


def thread():
    """Falling dust: a broken granular thread along U."""
    coarse, fine = volume(29, 2, 20, 1.6), volume(31, 12, 60, 1.0)
    X, Y = axes(512, 64)
    centre = sample(coarse, X * 30, 0 * X, 4) * .1
    width = .36 + .08 * sample(coarse, X * 55, 0 * X, 40)
    body = np.exp(-((Y - centre) / np.maximum(width, .1)) ** 2 * 1.4)
    breaks = smooth(-1.9, .2, sample(fine, X * 120, Y * 9, 7) + sample(coarse, X * 44, Y * 4, 9) * .5)
    a = body * breaks * (1 - smooth(.7, .99, abs(X))) * (1 - smooth(.8, .98, abs(Y)))
    ny = np.clip(Y / .7, -1, 1) * .5
    save('Thread', np.dstack([np.full_like(a, .5), ny * .5 + .5, .75 + .2 * breaks, a]))


def streaks():
    X, Y = axes(256, 64)
    noise = volume(37, 3, 30, 1.6)
    wobble = sample(noise, X * 26, 0 * X, 3) * .05
    taper = np.clip(1 - X * X, 0, 1) ** 1.2
    core = np.exp(-((Y - wobble) / (.07 + .1 * taper)) ** 2) * taper * np.clip(.8 + .3 * sample(noise, X * 60, 0 * X, 9), .2, 1)
    halo = np.exp(-((Y - wobble) / .34) ** 2) * taper * .5 * (1 - smooth(.7, .98, abs(Y)))
    save('Streak', np.dstack([core, halo, np.zeros_like(core), np.clip(core + halo, 0, 1)]))
    core = np.exp(-(Y / .12) ** 2) * taper ** 1.5
    halo = np.exp(-(Y / .3) ** 2) * taper * .25
    save('Spark', np.dstack([core, halo, np.zeros_like(core), np.clip(core + halo, 0, 1)]))


def glints():
    rng = np.random.default_rng(41)
    X, Y = axes(128)
    r = np.hypot(X, Y)
    th = np.arctan2(Y, X)
    cells = []
    for i in range(16):
        rot = rng.uniform(0, np.pi)
        x, y = X * np.cos(rot) + Y * np.sin(rot), -X * np.sin(rot) + Y * np.cos(rot)
        sides = [3, 4, 6, 5][i % 4]
        sector = np.pi * 2 / sides
        facet = np.cos((th - rot) % sector - sector / 2) * r
        flat = rng.uniform(1.2, 2.2)
        facet = np.maximum(facet, abs(y) * flat)
        shard = 1 - smooth(rng.uniform(.16, .22), rng.uniform(.24, .3), facet)
        cross = np.exp(-(y / .025) ** 2) * np.clip(1 - abs(x) / .85, 0, 1) ** 2 + np.exp(-(x / .025) ** 2) * np.clip(1 - abs(y) / .5, 0, 1) ** 2
        core = np.clip(shard * (.65 + .35 * (x > y * .4)) + cross * (.7 if i % 3 == 0 else .15), 0, 1)
        halo = np.exp(-(r / .33) ** 2) * .4 * (1 - smooth(.6, .95, r))
        cells.append(np.dstack([core, halo, np.full_like(r, rng.uniform()), np.clip(core + halo, 0, 1)]))
    save('Glint', sheet(cells, 4))


def haze():
    a, b = volume(43, 2, 18, 1.7), volume(47, 1, 10, 1.9)
    c = np.arange(256, dtype=np.float32) / 256 * N
    X, Y = np.meshgrid(c, c)
    h = sample(a, X, Y, 5)
    nx = (np.roll(h, -1, 1) - np.roll(h, 1, 1))
    ny = (np.roll(h, 1, 0) - np.roll(h, -1, 0))
    s = 3 * max(nx.std(), ny.std())
    save('HazeNoise', np.dstack([np.clip(nx / s, -1, 1) * .5 + .5, np.clip(ny / s, -1, 1) * .5 + .5,
                                 np.clip(sample(b, X, Y, 60) / 5 + .5, 0, 1), np.ones_like(h)]))


JOBS = {'flame': flame, 'jet': jet,
        'smoke': lambda: puff('Smoke', 51, 1.0, .15, 2.4, .36, radius=.68, relief=4.5),
        'gas': lambda: puff('Gas', 61, .74, .2, 1.5, .25, radius=.84, detail_weight=.24, relief=6, lift=-.1, bottom=1.2, scale=.8),
        'blast': blast,
        'flakes': lambda: fragments('Flakes', 71, 1.2, .34, .04), 'grit': lambda: fragments('Grit', 83, 9, .12, .012),
        'thread': thread, 'streaks': streaks, 'glints': glints, 'haze': haze}

if __name__ == '__main__':
    for job in sys.argv[1:] or JOBS:
        JOBS[job]()
