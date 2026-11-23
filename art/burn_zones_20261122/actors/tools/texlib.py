"""Grading helpers for the baked atlases (2k arrays, sRGB 0..1, position in glTF metres)."""
import numpy as np
from PIL import Image


def noise(P, freq, seed=0):
    """Smooth value noise in 3D, 0..1."""
    p = P * freq
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    f = f * f * (3 - 2 * f)
    out = np.zeros(P.shape[:-1], np.float32)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                n = ((i[..., 0] + dx) * 73856093) ^ ((i[..., 1] + dy) * 19349663) ^ ((i[..., 2] + dz) * 83492791) ^ (seed * 2654435761)
                n = (n ^ (n >> 13)) * 1274126177
                h = ((n ^ (n >> 16)) & 0xffff).astype(np.float32) / 65535
                out += h * (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
    return out


def fbm(P, freq, octaves=3, seed=0):
    t, a, s = 0, 1., 0
    for o in range(octaves):
        t = t + noise(P, freq * 2.03 ** o, seed + o) * a
        s += a; a *= .5
    return t / s


def step(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    return a + (np.asarray(b, np.float32) - a) * t[..., None]


def rgb(hexa):
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def load(d):
    f = lambda n: np.asarray(Image.open(d / n).convert('RGB'), np.float32) / 255
    P = np.load(d / 'position.npy')
    P = np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)
    mr = f('mr.png')
    return f('base.png'), f('normal.png'), mr[..., 1].copy(), mr[..., 2].copy(), P


def u8(a):
    return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


def save(out, stem, base, normal, rough, metal, emission=None):
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(u8(base), 'RGB').save(out / f'{stem}_BaseMap.png')
    Image.fromarray(u8(normal), 'RGB').save(out / f'{stem}_Normal.png')
    ones = np.ones_like(rough)
    Image.fromarray(u8(np.stack([metal, ones, ones, (1 - rough) * .9], -1)), 'RGBA').save(out / f'{stem}_Mask.png')
    if emission is not None:
        Image.fromarray(u8(emission), 'RGB').resize((1024, 1024), Image.LANCZOS).save(out / f'{stem}_Emission.png')
