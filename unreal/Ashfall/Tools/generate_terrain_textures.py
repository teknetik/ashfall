"""Generate shared-atlas PBR textures for Ashfall Ward-edge & Outer Berms terrain dressing.

Outputs under unreal/Ashfall/SourceArt/Environment/TerrainDress/Textures/:
  - T_TD_SandstoneRock_{BaseColor,Normal,ORM}.png (2048x2048)
  - T_TD_CompactedEarth_{BaseColor,Normal,ORM}.png (2048x2048)
  - T_TD_GardenSoil_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_TD_WeatheredCurb_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_TD_GradedPath_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_TD_DesertFoliage_{BaseColor,Normal,ORM}.png (2048x2048, BaseColor is RGBA 4-quadrant botanical atlas)

Conventions:
  - Normal maps are OpenGL +Y tangent space (nx=-dx, ny=+dy, nz=1), matching Blender
    and Unreal's `flip_green_channel=True` importer setting.
  - ORM maps are packed as R=Ambient Occlusion, G=Roughness, B=Metallic.
"""

from __future__ import annotations

import argparse
import math
import struct
import zlib
from pathlib import Path

import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[3]
TEX_DIR = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "TerrainDress" / "Textures"


def _write_png(path: Path, arr: np.ndarray, color_type: int) -> None:
    """Write an 8-bit RGB (color_type=2) or RGBA (color_type=6) PNG using numpy + zlib."""
    arr_u8 = np.ascontiguousarray(np.clip(arr, 0, 255).astype(np.uint8))
    h, w = arr_u8.shape[0], arr_u8.shape[1]
    # Prepend filter byte 0 (None) to each scanline
    rows = np.concatenate([np.zeros((h, 1), dtype=np.uint8), arr_u8.reshape(h, -1)], axis=1)
    compressed = zlib.compress(rows.tobytes(), level=4)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    path.write_bytes(png)


def save_rgb(path: Path, arr: np.ndarray) -> None:
    _write_png(path, arr[:, :, :3], color_type=2)


def save_rgba(path: Path, arr: np.ndarray) -> None:
    _write_png(path, arr[:, :, :4], color_type=6)


def tileable_noise(h: int, w: int, grid: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    coarse = rng.random((grid, grid), dtype=np.float32)
    y = np.linspace(0.0, float(grid), h, endpoint=False, dtype=np.float32)
    x = np.linspace(0.0, float(grid), w, endpoint=False, dtype=np.float32)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = (y - yi)[:, None]
    xf = (x - xi)[None, :]
    yf = yf * yf * (3.0 - 2.0 * yf)
    xf = xf * xf * (3.0 - 2.0 * xf)
    y0 = yi % grid
    y1 = (yi + 1) % grid
    x0 = xi % grid
    x1 = (xi + 1) % grid
    v00 = coarse[y0[:, None], x0[None, :]]
    v10 = coarse[y0[:, None], x1[None, :]]
    v01 = coarse[y1[:, None], x0[None, :]]
    v11 = coarse[y1[:, None], x1[None, :]]
    return (v00 * (1.0 - xf) + v10 * xf) * (1.0 - yf) + (v01 * (1.0 - xf) + v11 * xf) * yf


def fbm(sz: int, seed: int, octaves=(8, 16, 32, 64, 128)) -> np.ndarray:
    acc = np.zeros((sz, sz), dtype=np.float32)
    amp = 0.5
    for idx, g in enumerate(octaves):
        acc += amp * tileable_noise(sz, sz, min(g, sz), seed + idx * 41)
        amp *= 0.5
    lo, hi = float(acc.min()), float(acc.max())
    return (acc - lo) / max(1e-5, hi - lo)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def height_to_normal_gl(height: np.ndarray, strength: float = 2.5) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx = -dx
    ny = dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx * inv_len * 0.5 + 0.5, ny * inv_len * 0.5 + 0.5, nz * inv_len * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0.0, 255.0).astype(np.uint8)


def pack_orm(ao: np.ndarray, rough: np.ndarray, metal: np.ndarray) -> np.ndarray:
    orm = np.stack([np.clip(ao, 0.0, 1.0), np.clip(rough, 0.0, 1.0), np.clip(metal, 0.0, 1.0)], axis=-1)
    return np.clip(orm * 255.0, 0.0, 255.0).astype(np.uint8)


def make_sandstone_rock(sz: int = 2048) -> None:
    """Stratified ochre sandstone with bedding cracks, desert varnish streaks & pitted grain."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    warp = fbm(sz, 2101, octaves=(4, 8, 16, 32))
    macro = fbm(sz, 2102, octaves=(8, 16, 32, 64, 128))
    grit = tileable_noise(sz, sz, 512, 2103)

    strata_coord = v * 12.0 + (warp - 0.5) * 1.4 + np.sin(u * 2.0 * math.pi * 2.0) * 0.25
    band_frac = strata_coord % 1.0
    bed_crack = 1.0 - smoothstep(0.0, 0.08, np.minimum(band_frac, 1.0 - band_frac))
    fine_strata = np.sin(strata_coord * math.pi * 6.0) * 0.5 + 0.5

    streak = fbm(sz, 2104, octaves=(16, 32, 64))
    varnish = smoothstep(0.60, 0.88, streak * 0.7 + np.sin(u * math.pi * 16.0 + warp * 4.0) * 0.15 + 0.15)
    pitting = smoothstep(0.66, 0.90, fbm(sz, 2105, octaves=(32, 64, 128, 256)))

    base_warm = np.array([154.0, 118.0, 82.0], dtype=np.float32)
    strata_light = np.array([186.0, 151.0, 108.0], dtype=np.float32)
    strata_dark = np.array([116.0, 85.0, 59.0], dtype=np.float32)
    varnish_col = np.array([72.0, 56.0, 44.0], dtype=np.float32)

    col = base_warm[None, None, :] * (0.84 + 0.30 * macro[:, :, None])
    col = col * (1.0 - 0.26 * fine_strata[:, :, None]) + strata_light[None, None, :] * (0.26 * fine_strata[:, :, None])
    col = col * (1.0 - 0.35 * bed_crack[:, :, None]) + strata_dark[None, None, :] * (0.35 * bed_crack[:, :, None])
    col *= (1.0 - 0.32 * varnish[:, :, None])
    col = col * (1.0 - 0.20 * varnish[:, :, None]) + varnish_col[None, None, :] * (0.20 * varnish[:, :, None])
    col *= (0.93 + 0.14 * grit[:, :, None] - 0.18 * pitting[:, :, None])

    height = 0.48 * macro + 0.22 * fine_strata + 0.12 * grit - 0.34 * bed_crack - 0.22 * pitting
    ao = np.clip(0.96 - 0.45 * bed_crack - 0.25 * pitting - 0.10 * varnish, 0.30, 1.0)
    rough = np.clip(0.84 + 0.08 * macro - 0.06 * varnish + 0.06 * bed_crack, 0.72, 0.96)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_TD_SandstoneRock_BaseColor.png", col)
    save_rgb(TEX_DIR / "T_TD_SandstoneRock_Normal.png", height_to_normal_gl(height, strength=3.2))
    save_rgb(TEX_DIR / "T_TD_SandstoneRock_ORM.png", pack_orm(ao, rough, metal))


def make_compacted_earth(sz: int = 2048) -> None:
    """Dusty Ward/Berms compacted dirt with embedded gravel pebbles & wind-scour streaks."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    macro = fbm(sz, 2201, octaves=(4, 8, 16, 32, 64))
    mid = fbm(sz, 2202, octaves=(16, 32, 64, 128))
    fine = tileable_noise(sz, sz, 512, 2203)
    pebble_field = fbm(sz, 2204, octaves=(64, 128, 256))
    pebbles = smoothstep(0.64, 0.80, pebble_field)
    wind_ripple = 0.5 + 0.5 * np.sin((u * 18.0 + macro * 2.5 + np.sin(v * math.pi * 6.0) * 0.4) * math.pi * 2.0)

    dirt_a = np.array([146.0, 114.0, 81.0], dtype=np.float32)
    dirt_b = np.array([118.0, 91.0, 64.0], dtype=np.float32)
    pebble_col = np.array([164.0, 140.0, 110.0], dtype=np.float32)

    col = dirt_a[None, None, :] * (1.0 - macro[:, :, None]) + dirt_b[None, None, :] * macro[:, :, None]
    col *= (0.90 + 0.16 * wind_ripple[:, :, None]) * (0.92 + 0.16 * fine[:, :, None])
    col = col * (1.0 - 0.55 * pebbles[:, :, None]) + pebble_col[None, None, :] * (0.55 * pebbles[:, :, None])

    height = 0.42 * macro + 0.22 * mid + 0.14 * wind_ripple + 0.12 * fine + 0.30 * pebbles
    ao = np.clip(0.95 - 0.18 * (1.0 - macro) - 0.14 * pebbles * (1.0 - mid), 0.55, 1.0)
    rough = np.clip(0.88 + 0.08 * fine - 0.06 * pebbles, 0.78, 0.97)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_TD_CompactedEarth_BaseColor.png", col)
    save_rgb(TEX_DIR / "T_TD_CompactedEarth_Normal.png", height_to_normal_gl(height, strength=2.6))
    save_rgb(TEX_DIR / "T_TD_CompactedEarth_ORM.png", pack_orm(ao, rough, metal))


def make_garden_soil(sz: int = 1024) -> None:
    """Rich damp Growers garden loam/compost with clods, organic mulch & moisture patches."""
    macro = fbm(sz, 2301, octaves=(4, 8, 16, 32))
    clods = fbm(sz, 2302, octaves=(32, 64, 128, 256))
    fine = tileable_noise(sz, sz, 256, 2303)
    damp = smoothstep(0.40, 0.74, fbm(sz, 2304, octaves=(4, 8, 16)))

    dry_loam = np.array([96.0, 74.0, 53.0], dtype=np.float32)
    damp_loam = np.array([58.0, 44.0, 31.0], dtype=np.float32)
    mulch_col = np.array([122.0, 96.0, 62.0], dtype=np.float32)
    mulch_mask = smoothstep(0.76, 0.92, clods) * (1.0 - 0.5 * damp)

    col = dry_loam[None, None, :] * (1.0 - damp[:, :, None]) + damp_loam[None, None, :] * damp[:, :, None]
    col *= (0.85 + 0.30 * clods[:, :, None]) * (0.94 + 0.12 * fine[:, :, None])
    col = col * (1.0 - 0.6 * mulch_mask[:, :, None]) + mulch_col[None, None, :] * (0.6 * mulch_mask[:, :, None])

    height = 0.35 * macro + 0.45 * clods + 0.20 * fine
    ao = np.clip(0.94 - 0.30 * (1.0 - clods), 0.48, 1.0)
    rough = np.clip(0.86 - 0.24 * damp + 0.08 * clods, 0.56, 0.94)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_TD_GardenSoil_BaseColor.png", col)
    save_rgb(TEX_DIR / "T_TD_GardenSoil_Normal.png", height_to_normal_gl(height, strength=3.0))
    save_rgb(TEX_DIR / "T_TD_GardenSoil_ORM.png", pack_orm(ao, rough, metal))


def make_weathered_curb(sz: int = 1024) -> None:
    """Chipped dressed stone / precast curb & flagstone grain with mortar/dust crevices."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    macro = fbm(sz, 2401, octaves=(4, 8, 16, 32))
    fine = tileable_noise(sz, sz, 256, 2402)
    chipping = smoothstep(0.66, 0.90, fbm(sz, 2403, octaves=(16, 32, 64, 128)))

    su = (u * 2.0) % 1.0
    sv = (v * 4.0) % 1.0
    seam = 1.0 - smoothstep(0.01, 0.03, np.minimum(np.minimum(su, 1.0 - su), np.minimum(sv, 1.0 - sv)))
    dust = smoothstep(0.52, 0.85, macro) * 0.35

    stone = np.array([138.0, 127.0, 112.0], dtype=np.float32)
    dust_col = np.array([156.0, 126.0, 90.0], dtype=np.float32)

    col = stone[None, None, :] * (0.86 + 0.24 * macro[:, :, None]) * (0.93 + 0.14 * fine[:, :, None])
    col *= (1.0 - 0.24 * chipping[:, :, None]) * (1.0 - 0.38 * seam[:, :, None])
    col = col * (1.0 - dust[:, :, None]) + dust_col[None, None, :] * dust[:, :, None]

    height = 0.45 * macro + 0.25 * fine - 0.35 * chipping - 0.45 * seam
    ao = np.clip(0.95 - 0.40 * seam - 0.25 * chipping, 0.40, 1.0)
    rough = np.clip(0.76 + 0.14 * macro + 0.10 * dust, 0.68, 0.94)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_TD_WeatheredCurb_BaseColor.png", col)
    save_rgb(TEX_DIR / "T_TD_WeatheredCurb_Normal.png", height_to_normal_gl(height, strength=2.8))
    save_rgb(TEX_DIR / "T_TD_WeatheredCurb_ORM.png", pack_orm(ao, rough, metal))


def make_graded_path(sz: int = 1024) -> None:
    """Packed dirt-and-gravel path/track with twin compacted wheel bands & loose pebble shoulders."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz

    rut_l = np.exp(-((u - 0.30) / 0.10) ** 2)
    rut_r = np.exp(-((u - 0.70) / 0.10) ** 2)
    ruts = np.clip(rut_l + rut_r, 0.0, 1.0)
    center_crown = np.exp(-((u - 0.50) / 0.14) ** 2)
    shoulder = smoothstep(0.72, 0.98, np.abs(u - 0.5) * 2.0)

    macro = fbm(sz, 2501, octaves=(4, 8, 16, 32))
    gravel = smoothstep(0.58, 0.80, fbm(sz, 2502, octaves=(32, 64, 128)))
    fine = tileable_noise(sz, sz, 256, 2503)

    track_col = np.array([154.0, 127.0, 96.0], dtype=np.float32)
    loose_col = np.array([134.0, 104.0, 74.0], dtype=np.float32)
    pebble_col = np.array([166.0, 144.0, 114.0], dtype=np.float32)

    compact_mask = np.clip(ruts * 0.85 + center_crown * 0.35, 0.0, 1.0)
    col = loose_col[None, None, :] * (1.0 - compact_mask[:, :, None]) + track_col[None, None, :] * compact_mask[:, :, None]
    col *= (0.90 + 0.18 * macro[:, :, None]) * (0.94 + 0.12 * fine[:, :, None])
    peb_w = gravel * (0.25 + 0.75 * shoulder) * (1.0 - 0.65 * ruts)
    col = col * (1.0 - 0.55 * peb_w[:, :, None]) + pebble_col[None, None, :] * (0.55 * peb_w[:, :, None])

    height = 0.35 * macro + 0.25 * fine - 0.28 * ruts + 0.18 * center_crown + 0.25 * peb_w
    ao = np.clip(0.95 - 0.15 * ruts - 0.12 * peb_w, 0.60, 1.0)
    rough = np.clip(0.90 - 0.12 * ruts + 0.06 * peb_w, 0.74, 0.96)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_TD_GradedPath_BaseColor.png", col)
    save_rgb(TEX_DIR / "T_TD_GradedPath_Normal.png", height_to_normal_gl(height, strength=2.4))
    save_rgb(TEX_DIR / "T_TD_GradedPath_ORM.png", pack_orm(ao, rough, metal))


def _stamp_blade(
    rgba_buf: np.ndarray,
    h_buf: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    w0: float,
    w1: float,
    c_root: tuple[float, float, float],
    c_tip: tuple[float, float, float],
    curve: float = 0.0,
    steps: int = 80,
) -> None:
    """Stamp a curved, tapered botanical blade into a quadrant buffer using vectorized local slices."""
    H, W = h_buf.shape
    ts = np.linspace(0.0, 1.0, steps, dtype=np.float32)
    cxs = x0 + (x1 - x0) * ts + np.sin(ts * math.pi) * curve
    cys = y0 + (y1 - y0) * ts
    ws = w0 * (1.0 - ts) + w1 * ts

    min_x = max(0, int(math.floor(float(np.min(cxs - ws)) - 2)))
    max_x = min(W - 1, int(math.ceil(float(np.max(cxs + ws)) + 2)))
    min_y = max(0, int(math.floor(float(np.min(cys - ws)) - 2)))
    max_y = min(H - 1, int(math.ceil(float(np.max(cys + ws)) + 2)))
    if max_x <= min_x or max_y <= min_y:
        return

    yy, xx = np.mgrid[min_y : max_y + 1, min_x : max_x + 1].astype(np.float32)
    # Distance to closest sample along blade spine (fast vectorized min over steps)
    dx = xx[:, :, None] - cxs[None, None, :]
    dy = yy[:, :, None] - cys[None, None, :]
    d2 = dx * dx + dy * dy
    idx = np.argmin(d2, axis=2)
    best_d = np.sqrt(np.take_along_axis(d2, idx[:, :, None], axis=2)[:, :, 0])
    w_here = ws[idx]
    t_here = ts[idx]

    inside = best_d <= w_here
    if not np.any(inside):
        return

    ridge = np.clip(1.0 - (best_d / np.maximum(w_here, 1.0)) ** 2, 0.0, 1.0)
    alpha = np.where(best_d <= w_here - 1.2, 255.0, np.clip((w_here + 0.5 - best_d) / 1.7, 0.0, 1.0) * 255.0)
    rgb = np.empty((yy.shape[0], yy.shape[1], 3), dtype=np.float32)
    for k in range(3):
        rgb[:, :, k] = (c_root[k] * (1.0 - t_here) + c_tip[k] * t_here) * (0.86 + 0.22 * ridge)

    sub_rgba = rgba_buf[min_y : max_y + 1, min_x : max_x + 1]
    sub_h = h_buf[min_y : max_y + 1, min_x : max_x + 1]
    write_mask = alpha > sub_rgba[:, :, 3]
    for k in range(3):
        sub_rgba[:, :, k] = np.where(write_mask, np.clip(rgb[:, :, k], 0, 255).astype(np.uint8), sub_rgba[:, :, k])
    sub_rgba[:, :, 3] = np.maximum(sub_rgba[:, :, 3], np.clip(alpha, 0, 255).astype(np.uint8))
    sub_h[:, :] = np.maximum(sub_h, ridge * np.where(inside, 1.0, 0.0))


def make_desert_foliage_atlas(sz: int = 2048) -> None:
    """2048x2048 4-quadrant botanical RGBA atlas (BaseColor + Normal + ORM)."""
    half = sz // 2
    rgba = np.zeros((sz, sz, 4), dtype=np.uint8)
    height_arr = np.zeros((sz, sz), dtype=np.float32)
    rng = np.random.default_rng(2601)

    # Quadrant 1 (Top-Left: 0..half, 0..half): Dry Desert Bunchgrass blades
    q1 = rgba[0:half, 0:half]
    h1 = height_arr[0:half, 0:half]
    for i in range(44):
        bx = float(half * (0.14 + 0.72 * (i / 43.0)) + rng.uniform(-10, 10))
        by = float(half - 12)
        tx = bx + float(rng.uniform(-160, 160))
        ty = float(half * rng.uniform(0.08, 0.34))
        curve = float(rng.uniform(-45, 45))
        s = float(rng.uniform(0.85, 1.15))
        _stamp_blade(q1, h1, bx, by, tx, ty, 13.0, 1.8, (92 * s, 84 * s, 50 * s), (178 * s, 154 * s, 96 * s), curve=curve)

    # Quadrant 2 (Top-Right: half..sz, 0..half): Desert Sage / Rooibos woody twigs & leaves
    q2 = rgba[0:half, half:sz]
    h2 = height_arr[0:half, half:sz]
    sx0, sy0 = half * 0.5, float(half - 14)
    for b in range(11):
        ang = -math.pi * 0.5 + (b - 5) * 0.21 + float(rng.uniform(-0.07, 0.07))
        blen = half * float(rng.uniform(0.58, 0.86))
        ex = sx0 + math.cos(ang) * blen
        ey = sy0 + math.sin(ang) * blen
        _stamp_blade(q2, h2, sx0, sy0, ex, ey, 7.0, 2.5, (86, 68, 48), (112, 92, 66), curve=float(rng.uniform(-18, 18)))
        for t_step in range(3, 13):
            t = t_step / 13.0
            lx = sx0 + (ex - sx0) * t
            ly = sy0 + (ey - sy0) * t
            for side in (-1, 1):
                lang = ang + side * float(rng.uniform(0.45, 0.95))
                llen = float(rng.uniform(44, 88))
                s = float(rng.uniform(0.86, 1.16))
                _stamp_blade(
                    q2, h2, lx, ly, lx + math.cos(lang) * llen, ly + math.sin(lang) * llen,
                    15.0, 3.0, (76 * s, 94 * s, 62 * s), (128 * s, 142 * s, 96 * s),
                    curve=side * 8.0, steps=28,
                )

    # Quadrant 3 (Bottom-Left: 0..half, half..sz): Agave / Desert Succulent broad blades
    q3 = rgba[half:sz, 0:half]
    h3 = height_arr[half:sz, 0:half]
    for i in range(9):
        bx = float(half * (0.20 + 0.60 * (i / 8.0)))
        by = float(half - 14)
        tx = bx + float((i - 4) * 52)
        ty = float(half * (0.10 + 0.04 * abs(i - 4)))
        s = float(rng.uniform(0.90, 1.12))
        _stamp_blade(
            q3, h3, bx, by, tx, ty, 52.0, 4.0,
            (66 * s, 94 * s, 72 * s), (116 * s, 144 * s, 112 * s),
            curve=(i - 4) * 14.0, steps=70,
        )

    # Quadrant 4 (Bottom-Right: half..sz, half..sz): Lush Oasis Garden Herbs / Ferns
    q4 = rgba[half:sz, half:sz]
    h4 = height_arr[half:sz, half:sz]
    for f in range(15):
        fx0 = float(half * (0.16 + 0.68 * (f / 14.0)))
        fy0 = float(half - 14)
        ang = -math.pi * 0.5 + (f - 7.0) * 0.14
        flen = half * float(rng.uniform(0.62, 0.88))
        fx1 = fx0 + math.cos(ang) * flen
        fy1 = fy0 + math.sin(ang) * flen
        _stamp_blade(q4, h4, fx0, fy0, fx1, fy1, 5.0, 1.8, (64, 92, 46), (82, 118, 56), steps=40)
        for p in range(2, 13):
            t = p / 13.0
            px = fx0 + (fx1 - fx0) * t
            py = fy0 + (fy1 - fy0) * t
            for side in (-1, 1):
                lang = ang + side * 0.85
                llen = 68.0 * (1.0 - 0.5 * t)
                s = float(rng.uniform(0.88, 1.16))
                _stamp_blade(
                    q4, h4, px, py, px + math.cos(lang) * llen, py + math.sin(lang) * llen,
                    16.0, 2.5, (54 * s, 96 * s, 42 * s), (94 * s, 142 * s, 64 * s), steps=24,
                )

    # Color bleed into transparent pixels to prevent dark fringes during mip sampling
    alpha_mask = rgba[:, :, 3] > 0
    rgb = rgba[:, :, :3].copy()
    for _ in range(5):
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sa = np.roll(np.roll(alpha_mask, dy, axis=0), dx, axis=1)
            srgb = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
            fill = (~alpha_mask) & sa
            rgb[fill] = srgb[fill]
            alpha_mask = alpha_mask | fill
    rgba[:, :, :3] = rgb

    noise = tileable_noise(sz, sz, 256, 2609)
    height_arr = np.clip(height_arr * 0.75 + noise * 0.25, 0.0, 1.0)
    ao = np.clip(0.70 + 0.30 * height_arr, 0.45, 1.0)
    rough = np.clip(0.58 + 0.24 * noise, 0.48, 0.88)
    metal = np.zeros_like(rough)

    save_rgba(TEX_DIR / "T_TD_DesertFoliage_BaseColor.png", rgba)
    save_rgb(TEX_DIR / "T_TD_DesertFoliage_Normal.png", height_to_normal_gl(height_arr, strength=2.2))
    save_rgb(TEX_DIR / "T_TD_DesertFoliage_ORM.png", pack_orm(ao, rough, metal))


def main() -> None:
    global TEX_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(TEX_DIR))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    TEX_DIR = out_dir

    make_sandstone_rock(2048)
    make_compacted_earth(2048)
    make_garden_soil(1024)
    make_weathered_curb(1024)
    make_graded_path(1024)
    make_desert_foliage_atlas(2048)

    files = sorted(out_dir.glob("T_TD_*.png"))
    print(f"Generated {len(files)} terrain dressing textures in {out_dir}")
    for f in files:
        print(f"  {f.name} ({f.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
