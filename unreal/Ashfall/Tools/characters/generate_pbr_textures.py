"""Generate clean, realistic, tintable PBR diffuse/normal/roughness textures for modular garments.

Outputs 1024x1024 (and 512x512 where appropriate) seamless woven/ribbed/quilted/leather/armor
albedo & detail textures under unreal/Ashfall/SourceArt/Characters/Textures/Materials/.
Neutral-toned base fabrics are authored around mid-high luminance (~0.70-0.82) so
M_AshfallClothing PrimaryTint/SecondaryTint/WearAmount/DustAmount colorize cleanly across
all 54 Ward residents without muddy darks or blown highlights.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[4]
MAT_DIR = REPO_ROOT / "unreal/Ashfall/SourceArt/Characters/Textures/Materials"


def write_png(path: Path, arr: np.ndarray):
    """Write uint8 (H, W) grayscale or (H, W, 3) RGB PNG."""
    if arr.ndim == 2:
        h, w = arr.shape
        color_type = 0
        raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))
    else:
        h, w, c = arr.shape
        assert c == 3
        color_type = 2
        raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def tileable_noise(h: int, w: int, grid: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    coarse = rng.random((grid, grid), dtype=np.float32)
    y = np.linspace(0, grid, h, endpoint=False)
    x = np.linspace(0, grid, w, endpoint=False)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = (y - yi)[:, None]
    xf = (x - xi)[None, :]
    # Smoothstep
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
    top = v00 * (1.0 - xf) + v10 * xf
    bot = v01 * (1.0 - xf) + v11 * xf
    return top * (1.0 - yf) + bot * yf


def fbm(h: int, w: int, seed: int) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    for idx, g in enumerate((8, 16, 32, 64, 128)):
        acc += amp * tileable_noise(h, w, g, seed + idx * 17)
        amp *= 0.5
    acc = (acc - acc.min()) / max(1e-5, acc.max() - acc.min())
    return acc


def height_to_normal(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx * inv_len * 0.5 + 0.5), (ny * inv_len * 0.5 + 0.5), (nz * inv_len * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def main():
    MAT_DIR.mkdir(parents=True, exist_ok=True)
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)

    # 1. Hero tactical undersuit: dark charcoal micro-hex / ribbed weave
    rib_x = np.sin(xx * (2.0 * np.pi / 8.0)) * 0.5 + 0.5
    rib_y = np.sin((yy + (xx % 8.0) * 0.5) * (2.0 * np.pi / 8.0)) * 0.5 + 0.5
    hex_pat = 0.55 * rib_x + 0.45 * rib_y
    n1 = fbm(sz, sz, 101)
    undersuit_h = 0.65 * hex_pat + 0.35 * n1
    base_c = 0.14 + 0.08 * undersuit_h
    undersuit_rgb = np.stack([base_c * 0.96, base_c * 0.99, base_c * 1.05], axis=-1)
    write_png(MAT_DIR / "T_Hero_Undersuit_D.png", np.clip(undersuit_rgb * 255, 0, 255).astype(np.uint8))
    write_png(MAT_DIR / "T_Hero_Undersuit_N.png", height_to_normal(undersuit_h, strength=2.4))
    write_png(MAT_DIR / "T_Hero_Undersuit_R.png", np.clip((0.72 - 0.14 * undersuit_h) * 255, 90, 225).astype(np.uint8))

    # 2. Neutral tintable woven canvas (organic cotton/linen grain, zero periodic moire)
    n2_macro = fbm(sz, sz, 202)
    n2_fine = tileable_noise(sz, sz, 256, 203)
    n2_micro = tileable_noise(sz, sz, 512, 204)
    canvas_h = 0.55 * n2_macro + 0.30 * n2_fine + 0.15 * n2_micro
    c_val = 0.72 + 0.11 * canvas_h
    canvas_rgb = np.stack([c_val * 1.01, c_val * 0.99, c_val * 0.96], axis=-1)
    write_png(MAT_DIR / "T_Cloth_Canvas_D.png", np.clip(canvas_rgb * 255, 0, 255).astype(np.uint8))
    write_png(MAT_DIR / "T_Cloth_Canvas_N.png", height_to_normal(canvas_h, strength=1.1))
    write_png(MAT_DIR / "T_Cloth_Canvas_R.png", np.clip((0.88 - 0.08 * canvas_h) * 255, 190, 245).astype(np.uint8))

    # 3. Neutral tintable heavy twill / denim work fabric (organic grain, zero diagonal moire stripes)
    n3_macro = fbm(sz, sz, 303)
    n3_fine = tileable_noise(sz, sz, 256, 304)
    n3_micro = tileable_noise(sz, sz, 512, 305)
    twill_h = 0.60 * n3_macro + 0.25 * n3_fine + 0.15 * n3_micro
    t_val = 0.68 + 0.12 * twill_h
    twill_rgb = np.stack([t_val * 1.00, t_val * 0.99, t_val * 0.96], axis=-1)
    write_png(MAT_DIR / "T_Cloth_Twill_D.png", np.clip(twill_rgb * 255, 0, 255).astype(np.uint8))
    write_png(MAT_DIR / "T_Cloth_Twill_N.png", height_to_normal(twill_h, strength=1.2))
    write_png(MAT_DIR / "T_Cloth_Twill_R.png", np.clip((0.86 - 0.08 * twill_h) * 255, 185, 242).astype(np.uint8))

    # 4. Neutral tintable quilted vest fabric (soft broad diamond padding, matte finish)
    d1 = np.abs(((xx + yy) % 128.0) - 64.0) / 64.0
    d2 = np.abs(((xx - yy) % 128.0) - 64.0) / 64.0
    puff = np.power(np.clip(np.minimum(d1, d2), 0.0, 1.0), 0.45)
    n4 = fbm(sz, sz, 404)
    quilt_h = 0.55 * puff + 0.45 * n4
    q_val = 0.65 + 0.16 * quilt_h
    quilt_rgb = np.stack([q_val * 1.01, q_val * 0.99, q_val * 0.96], axis=-1)
    write_png(MAT_DIR / "T_Cloth_Quilted_D.png", np.clip(quilt_rgb * 255, 0, 255).astype(np.uint8))
    write_png(MAT_DIR / "T_Cloth_Quilted_N.png", height_to_normal(quilt_h, strength=2.2))
    write_png(MAT_DIR / "T_Cloth_Quilted_R.png", np.clip((0.86 - 0.10 * quilt_h) * 255, 185, 240).astype(np.uint8))

    # 5. Neutral tintable thermal wool/knit (soft organic knit, zero vertical zebra stripes)
    n5_macro = fbm(sz, sz, 505)
    n5_fine = tileable_noise(sz, sz, 256, 506)
    therm_h = 0.65 * n5_macro + 0.35 * n5_fine
    th_val = 0.70 + 0.12 * therm_h
    therm_rgb = np.stack([th_val * 1.00, th_val * 0.99, th_val * 0.97], axis=-1)
    write_png(MAT_DIR / "T_Cloth_Thermal_D.png", np.clip(therm_rgb * 255, 0, 255).astype(np.uint8))
    write_png(MAT_DIR / "T_Cloth_Thermal_N.png", height_to_normal(therm_h, strength=1.1))
    write_png(MAT_DIR / "T_Cloth_Thermal_R.png", np.clip((0.90 - 0.06 * therm_h) * 255, 200, 246).astype(np.uint8))

    # 6. Weathered leather (for boots, gloves, artisan apron, belts)
    n6a = fbm(sz, sz, 606)
    n6b = tileable_noise(sz, sz, 256, 607)
    leath_h = 0.65 * n6a + 0.35 * n6b
    l_val = 0.52 + 0.18 * leath_h
    leath_rgb = np.stack([l_val * 1.08, l_val * 0.92, l_val * 0.78], axis=-1)
    write_png(MAT_DIR / "T_Cloth_Leather_D.png", np.clip(leath_rgb * 255, 0, 255).astype(np.uint8))

    # 7. Hero tactical olive trousers / gloves diffuse (clean worn ripstop, no diagonal stripes)
    olive_h = 0.65 * n3_macro + 0.35 * n3_fine
    o_r = 0.24 + 0.09 * olive_h
    o_g = 0.27 + 0.10 * olive_h
    o_b = 0.19 + 0.07 * olive_h
    olive_rgb = np.stack([o_r, o_g, o_b], axis=-1)
    write_png(MAT_DIR / "T_Hero_OliveTactical_D.png", np.clip(olive_rgb * 255, 0, 255).astype(np.uint8))

    print(f"Generated garment PBR textures in {MAT_DIR}: {len(list(MAT_DIR.glob('*.png')))} files")


if __name__ == "__main__":
    main()
