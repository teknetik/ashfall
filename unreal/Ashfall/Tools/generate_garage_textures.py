"""Generate PBR textures for the East Gate Engineering & Logistics Garage and Modular Mule parts.

Outputs under unreal/Ashfall/SourceArt/Environment/EastGateGarage/Textures/:
  - T_Garage_Concrete_{BaseColor,Normal,ORM}.png (2048x2048)
  - T_Garage_CorrugatedSteel_{BaseColor,Normal,ORM}.png (2048x2048)
  - T_Garage_FrameSteel_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_Garage_Hazard_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_Garage_WorkLamp_{BaseColor,Normal,ORM,Emissive}.png (1024x1024)
  - T_Garage_Diagnostic_{BaseColor,Normal,ORM,Emissive}.png (1024x1024)
  - T_Garage_Sign_{BaseColor,Normal,ORM,Emissive}.png (2048x2048)
  - T_MuleMod_Armor_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_MuleMod_Rubber_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_MuleMod_Alloy_{BaseColor,Normal,ORM}.png (1024x1024)
  - T_MuleMod_Cell_{BaseColor,Normal,ORM,Emissive}.png (1024x1024)

Conventions:
  - Normal maps are OpenGL +Y tangent space (nx=-dx, ny=+dy, nz=1), matching Blender
    and Unreal's `flip_green_channel=True` importer setting.
  - ORM maps are packed as R=Ambient Occlusion, G=Roughness, B=Metallic.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


REPO_ROOT = Path(__file__).resolve().parents[3]
TEX_DIR = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "EastGateGarage" / "Textures"


def save_rgb(path: Path, arr: np.ndarray) -> None:
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    img.save(path, format="PNG", compress_level=4)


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
        acc += amp * tileable_noise(sz, sz, min(g, sz), seed + idx * 37)
        amp *= 0.5
    lo, hi = float(acc.min()), float(acc.max())
    return (acc - lo) / max(1e-5, hi - lo)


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


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_fonts(sz_lg: int, sz_md: int):
    font_bold = "/usr/share/fonts/Adwaita/AdwaitaMono-Bold.ttf"
    font_reg = "/usr/share/fonts/Adwaita/AdwaitaMono-Regular.ttf"
    try:
        return ImageFont.truetype(font_bold, sz_lg), ImageFont.truetype(font_reg, sz_md)
    except OSError:
        d = ImageFont.load_default()
        return d, d


def make_concrete(sz: int = 2048) -> None:
    """Oil-stained industrial concrete floor slabs with expansion seams, desert dust & worn yellow bay border."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    # 2x2 poured concrete expansion joints
    pu = (u * 2.0) % 1.0
    pv = (v * 2.0) % 1.0
    edge_d = np.minimum(np.minimum(pu, 1.0 - pu), np.minimum(pv, 1.0 - pv))
    joint = smoothstep(0.004, 0.014, edge_d)

    macro = fbm(sz, 1101)
    fine = tileable_noise(sz, sz, 512, 1102)
    pitting = smoothstep(0.68, 0.90, fbm(sz, 1103, octaves=(16, 32, 64, 128)))
    oil_blob = smoothstep(0.58, 0.80, fbm(sz, 1104, octaves=(4, 8, 16, 32))) * smoothstep(0.45, 0.72, 1.0 - np.abs(u - 0.5) * 2.2)
    dust = smoothstep(0.48, 0.82, fbm(sz, 1105, octaves=(8, 16, 32))) * (1.0 - 0.5 * oil_blob)

    # Subtle yellow safety border stripe near v=0.08..0.13 (chipped by noise)
    stripe_band = smoothstep(0.06, 0.068, v) * (1.0 - smoothstep(0.112, 0.120, v))
    paint_chip = smoothstep(0.32, 0.62, macro * 0.7 + fine * 0.3)
    stripe_mask = stripe_band * paint_chip

    height = (0.55 + 0.18 * macro + 0.10 * fine - 0.16 * pitting) * (0.35 + 0.65 * joint)

    # Dusty warm-grey concrete (#58534B .. #3E3A34), dark oil slicks, faded yellow paint
    tone = 0.28 + 0.11 * macro + 0.04 * fine - 0.06 * pitting
    r = tone * 1.02 + dust * 0.075
    g = tone * 0.97 + dust * 0.058
    b = tone * 0.90 + dust * 0.036

    # Oil darkens & warms slightly
    r = r * (1.0 - 0.58 * oil_blob)
    g = g * (1.0 - 0.60 * oil_blob)
    b = b * (1.0 - 0.62 * oil_blob)

    # Expansion joint shadow
    r *= (0.45 + 0.55 * joint)
    g *= (0.45 + 0.55 * joint)
    b *= (0.45 + 0.55 * joint)

    # Safety paint
    r = r * (1.0 - stripe_mask) + 0.72 * stripe_mask
    g = g * (1.0 - stripe_mask) + 0.50 * stripe_mask
    b = b * (1.0 - stripe_mask) + 0.12 * stripe_mask

    base = np.stack([r, g, b], axis=-1) * 255.0
    ao = (0.55 + 0.45 * joint - 0.14 * pitting) * (1.0 - 0.15 * oil_blob)
    rough = np.clip(0.84 + 0.10 * (1.0 - macro) - 0.48 * oil_blob - 0.14 * stripe_mask, 0.22, 0.96)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_Garage_Concrete_BaseColor.png", base)
    save_rgb(TEX_DIR / "T_Garage_Concrete_Normal.png", height_to_normal_gl(height, strength=3.0))
    save_rgb(TEX_DIR / "T_Garage_Concrete_ORM.png", pack_orm(ao, rough, metal))


def make_corrugated_steel(sz: int = 2048) -> None:
    """Weathered corrugated steel siding with Tir corporate serial stencils, rust streaks & Karaveen stripe."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    # Sinusoidal vertical corrugations (28 ribs across tile)
    rib = 0.5 + 0.5 * np.sin(u * 28.0 * 2.0 * math.pi)
    # Horizontal sheet overlap seam every 0.5 in V
    pv = (v * 2.0) % 1.0
    seam = smoothstep(0.01, 0.03, np.minimum(pv, 1.0 - pv))

    macro = fbm(sz, 1201)
    rust_n = fbm(sz, 1202, octaves=(8, 16, 32, 64))
    streak = fbm(sz, 1203, octaves=(16, 32, 64))
    rust = smoothstep(0.56, 0.78, rust_n * 0.7 + (1.0 - pv) * 0.35 + streak * 0.2)
    dust = smoothstep(0.50, 0.85, macro) * 0.35

    height = (0.30 + 0.52 * rib + 0.08 * macro) * (0.55 + 0.45 * seam)

    # Industrial slate-galvanized steel + ochre/teal Karaveen stripe + rust
    tone = 0.24 + 0.09 * macro + 0.05 * rib
    r = tone * 0.92
    g = tone * 0.98
    b = tone * 1.04

    # Painted Karaveen ochre band along lower third
    band = smoothstep(0.68, 0.695, v) * (1.0 - smoothstep(0.77, 0.785, v)) * (1.0 - rust * 0.6)
    r = r * (1.0 - band) + 0.44 * band
    g = g * (1.0 - band) + 0.23 * band
    b = b * (1.0 - band) + 0.07 * band

    # Rust patches
    r = r * (1.0 - rust) + 0.28 * rust
    g = g * (1.0 - rust) + 0.13 * rust
    b = b * (1.0 - rust) + 0.06 * rust

    # Desert dust
    r += dust * 0.11
    g += dust * 0.085
    b += dust * 0.055

    base_img = Image.fromarray(np.clip(np.stack([r, g, b], axis=-1) * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(base_img)
    font_lg, font_md = load_fonts(56, 34)
    # Faded corporate & Ward stencils
    draw.text((int(sz * 0.08), int(sz * 0.16)), "TIR-LOG // DEPOT-EG", fill=(165, 160, 145), font=font_lg)
    draw.text((int(sz * 0.08), int(sz * 0.21)), "BAY-01..03  KARAVEEN MOTOR POOL", fill=(155, 130, 85), font=font_md)
    draw.text((int(sz * 0.56), int(sz * 0.62)), "WARD ENG // NO OPEN FLAME NEAR CELLS", fill=(195, 145, 55), font=font_md)

    ao = (0.55 + 0.35 * rib) * (0.45 + 0.55 * seam)
    rough = np.clip(0.46 + 0.18 * (1.0 - macro) + 0.36 * rust + 0.22 * dust, 0.30, 0.96)
    metal = np.clip(0.84 - 0.68 * rust - 0.35 * band - 0.30 * dust, 0.05, 0.92)

    save_rgb(TEX_DIR / "T_Garage_CorrugatedSteel_BaseColor.png", np.asarray(base_img, dtype=np.float32))
    save_rgb(TEX_DIR / "T_Garage_CorrugatedSteel_Normal.png", height_to_normal_gl(height, strength=4.2))
    save_rgb(TEX_DIR / "T_Garage_CorrugatedSteel_ORM.png", pack_orm(ao, rough, metal))


def make_frame_steel(sz: int = 1024) -> None:
    """Dark structural gunmetal I-beam steel with bolted splice plates and worn edges."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u, v = xx / sz, yy / sz
    brush = tileable_noise(sz, sz, 256, 1301) * 0.4 + tileable_noise(sz, sz, 64, 1302) * 0.4
    macro = fbm(sz, 1303)
    pu, pv = (u * 2.0) % 1.0, (v * 2.0) % 1.0
    edge_d = np.minimum(np.minimum(pu, 1.0 - pu), np.minimum(pv, 1.0 - pv))
    seam = smoothstep(0.006, 0.018, edge_d)

    rivet = np.zeros((sz, sz), dtype=np.float32)
    for rx, ry in ((0.06, 0.06), (0.94, 0.06), (0.06, 0.94), (0.94, 0.94)):
        d = np.sqrt((pu - rx) ** 2 + (pv - ry) ** 2)
        rivet = np.maximum(rivet, 1.0 - smoothstep(0.014, 0.025, d))

    dust = (1.0 - smoothstep(0.015, 0.075, edge_d)) * smoothstep(0.45, 0.85, macro)
    height = (0.50 + 0.14 * brush + 0.10 * macro) * (0.4 + 0.6 * seam) + 0.18 * rivet

    val = 0.14 + 0.06 * macro + 0.03 * brush + 0.04 * rivet
    r = val * 0.92 * (0.65 + 0.35 * seam) + dust * 0.06
    g = val * 0.97 * (0.65 + 0.35 * seam) + dust * 0.05
    b = val * 1.08 * (0.65 + 0.35 * seam) + dust * 0.035

    ao = 0.55 + 0.45 * seam
    rough = np.clip(0.40 + 0.14 * (1.0 - brush) + 0.28 * dust, 0.25, 0.92)
    metal = np.clip(0.88 - 0.35 * dust, 0.35, 0.94)

    save_rgb(TEX_DIR / "T_Garage_FrameSteel_BaseColor.png", np.stack([r, g, b], axis=-1) * 255.0)
    save_rgb(TEX_DIR / "T_Garage_FrameSteel_Normal.png", height_to_normal_gl(height, strength=2.8))
    save_rgb(TEX_DIR / "T_Garage_FrameSteel_ORM.png", pack_orm(ao, rough, metal))


def make_hazard(sz: int = 1024) -> None:
    """Chipped yellow/black 45-degree industrial hazard chevron stripes."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u, v = xx / sz, yy / sz
    diag = ((u + v) * 6.0) % 1.0
    stripe = smoothstep(0.46, 0.48, diag) * (1.0 - smoothstep(0.96, 0.98, diag))

    macro = fbm(sz, 1401)
    chip = smoothstep(0.64, 0.78, macro)
    paint = 1.0 - chip

    r = (0.78 * stripe + 0.08 * (1.0 - stripe)) * paint + 0.24 * chip
    g = (0.54 * stripe + 0.08 * (1.0 - stripe)) * paint + 0.23 * chip
    b = (0.09 * stripe + 0.09 * (1.0 - stripe)) * paint + 0.22 * chip

    height = 0.55 + 0.06 * stripe - 0.14 * chip + 0.08 * macro
    ao = 0.75 + 0.25 * paint
    rough = np.clip(0.48 + 0.24 * chip + 0.12 * (1.0 - macro), 0.35, 0.90)
    metal = np.clip(0.08 + 0.78 * chip, 0.05, 0.88)

    save_rgb(TEX_DIR / "T_Garage_Hazard_BaseColor.png", np.stack([r, g, b], axis=-1) * 255.0)
    save_rgb(TEX_DIR / "T_Garage_Hazard_Normal.png", height_to_normal_gl(height, strength=2.2))
    save_rgb(TEX_DIR / "T_Garage_Hazard_ORM.png", pack_orm(ao, rough, metal))


def make_work_lamp(sz: int = 1024) -> None:
    """Warm 3200K sodium industrial bay work-lamp diffuser & cage."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u, v = xx / sz, yy / sz
    grid_u = np.abs(((u * 8.0) % 1.0) - 0.5)
    grid_v = np.abs(((v * 4.0) % 1.0) - 0.5)
    cage = 1.0 - smoothstep(0.05, 0.09, np.minimum(grid_u, grid_v))
    glow = (1.0 - cage) * (0.85 + 0.15 * np.sin(u * 24.0 * math.pi))

    r = 0.12 * cage + 1.00 * glow
    g = 0.12 * cage + 0.78 * glow
    b = 0.13 * cage + 0.42 * glow
    emit = np.stack([1.00 * glow, 0.74 * glow, 0.34 * glow], axis=-1) * 255.0
    height = 0.35 + 0.55 * cage

    save_rgb(TEX_DIR / "T_Garage_WorkLamp_BaseColor.png", np.stack([r, g, b], axis=-1) * 255.0)
    save_rgb(TEX_DIR / "T_Garage_WorkLamp_Normal.png", height_to_normal_gl(height, strength=2.5))
    save_rgb(TEX_DIR / "T_Garage_WorkLamp_ORM.png", pack_orm(0.65 + 0.35 * (1.0 - cage), 0.18 + 0.35 * cage, 0.85 * cage))
    save_rgb(TEX_DIR / "T_Garage_WorkLamp_Emissive.png", emit)


def make_diagnostic(sz: int = 1024) -> None:
    """Cyan/amber Lattice Mule Bay 1 Diagnostic & Assembly Console HUD."""
    base_img = Image.new("RGB", (sz, sz), (10, 16, 22))
    emit_img = Image.new("RGB", (sz, sz), (0, 0, 0))
    db = ImageDraw.Draw(base_img)
    de = ImageDraw.Draw(emit_img)

    cyan = (44, 226, 255)
    cyan_dim = (18, 96, 124)
    amber = (245, 168, 52)
    red = (232, 72, 52)
    font_lg, font_md = load_fonts(34, 22)

    for p in range(64, sz, 64):
        de.line([(p, 32), (p, sz - 32)], fill=(6, 30, 40), width=1)
        de.line([(32, p), (sz - 32, p)], fill=(6, 30, 40), width=1)

    pad = 36
    for d in (db, de):
        d.rectangle([pad, pad, sz - pad, sz - pad], outline=cyan_dim, width=4)
        d.rectangle([pad + 16, pad + 16, sz - pad - 16, pad + 88], outline=cyan, width=3)
        d.text((pad + 34, pad + 34), "BAY 01 // MULE MODULAR DIAGNOSTICS", fill=cyan, font=font_lg)
        # Chassis schematic box
        d.rectangle([80, 180, 560, 740], outline=cyan_dim, width=3)
        d.rectangle([160, 240, 480, 660], outline=cyan, width=4)
        d.text((195, 200), "YM-STARTER CHASSIS", fill=amber, font=font_md)
        # 4 wheel indicators (FL/RR fault amber, FR/RL nominal)
        for wx, wy, col, lbl in [(115, 290, red, "FL"), (495, 290, cyan, "FR"), (115, 570, cyan, "RL"), (495, 570, red, "RR")]:
            d.rectangle([wx, wy, wx + 35, wy + 70], fill=col)
            d.text((wx + 4, wy + 76), lbl, fill=col, font=font_md)
        # Telemetry column
        d.rectangle([600, 180, sz - 64, 740], outline=cyan_dim, width=3)
        rows = [("DRIVE CTRL", "FAULT / BURNED", red), ("NANO CELL", "EMPTY TRAY", amber), ("CARGO BED", "RAILS OPEN", amber),
                ("ARMOR", "NONE", cyan_dim), ("WEAPON MNT", "NONE", cyan_dim), ("PIP LATCH", "UNFITTED", cyan_dim)]
        for i, (k, v, c) in enumerate(rows):
            yy = 210 + i * 78
            d.text((624, yy), k, fill=cyan, font=font_md)
            d.text((624, yy + 28), v, fill=c, font=font_md)
        d.rectangle([pad + 16, sz - pad - 92, sz - pad - 16, sz - pad - 20], outline=cyan, width=3)
        d.text((pad + 42, sz - pad - 72), "[E] OPEN BAY ASSEMBLY  //  LATTICE SYNC READY", fill=cyan, font=font_lg)

    flat_n = np.full((sz, sz, 3), 128.0, dtype=np.float32)
    flat_n[:, :, 2] = 255.0
    save_rgb(TEX_DIR / "T_Garage_Diagnostic_BaseColor.png", np.asarray(base_img, dtype=np.float32))
    save_rgb(TEX_DIR / "T_Garage_Diagnostic_Normal.png", flat_n)
    save_rgb(TEX_DIR / "T_Garage_Diagnostic_ORM.png", pack_orm(np.ones((sz, sz)), np.full((sz, sz), 0.11), np.zeros((sz, sz))))
    save_rgb(TEX_DIR / "T_Garage_Diagnostic_Emissive.png", np.asarray(emit_img, dtype=np.float32))


def make_sign(sz: int = 2048) -> None:
    """East Gate Overhead Gantry Sign: WARD ENGINEERING & LOGISTICS // KARAVEEN MOTOR POOL."""
    base_img = Image.new("RGB", (sz, sz), (28, 32, 36))
    emit_img = Image.new("RGB", (sz, sz), (0, 0, 0))
    db = ImageDraw.Draw(base_img)
    de = ImageDraw.Draw(emit_img)

    ochre = (214, 128, 42)
    ivory = (218, 206, 178)
    cyan = (62, 222, 245)
    font_xl, font_md = load_fonts(116, 62)

    for d in (db, de):
        # Border stripes
        d.rectangle([32, 32, sz - 32, sz - 32], outline=ochre, width=18)
        d.rectangle([80, 120, sz - 80, 220], fill=(38, 44, 50))
        d.text((110, 320), "WARD ENGINEERING", fill=ivory, font=font_xl)
        d.text((110, 500), "& LOGISTICS", fill=ochre, font=font_xl)
        d.line([(110, 700), (sz - 110, 700)], fill=cyan, width=10)
        d.text((110, 770), "KARAVEEN MOTOR POOL  //  BAYS 01-03", fill=cyan, font=font_md)
        d.text((110, 890), "EAST GATE SALVAGE & MULE OUTFITTING", fill=ivory, font=font_md)

    # Add subtle surface grime to base color
    macro = fbm(sz, 1501)
    base_arr = np.asarray(base_img, dtype=np.float32) * (0.76 + 0.24 * macro[:, :, None])
    emit_arr = np.asarray(emit_img, dtype=np.float32) * 0.42  # subtle backlit lettering at night

    flat_n = np.full((sz, sz, 3), 128.0, dtype=np.float32)
    flat_n[:, :, 2] = 255.0
    save_rgb(TEX_DIR / "T_Garage_Sign_BaseColor.png", base_arr)
    save_rgb(TEX_DIR / "T_Garage_Sign_Normal.png", flat_n)
    save_rgb(TEX_DIR / "T_Garage_Sign_ORM.png", pack_orm(0.75 + 0.25 * macro, 0.42 + 0.28 * (1.0 - macro), np.full((sz, sz), 0.35)))
    save_rgb(TEX_DIR / "T_Garage_Sign_Emissive.png", emit_arr)


def make_mule_armor(sz: int = 1024) -> None:
    """Karaveen ochre/ivory painted salvage steel plate with weld beads & chipped edge wear."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u, v = xx / sz, yy / sz
    macro = fbm(sz, 1601)
    fine = tileable_noise(sz, sz, 256, 1602)
    pu, pv = (u * 2.0) % 1.0, (v * 2.0) % 1.0
    edge_d = np.minimum(np.minimum(pu, 1.0 - pu), np.minimum(pv, 1.0 - pv))
    seam = smoothstep(0.008, 0.022, edge_d)
    chip = smoothstep(0.62, 0.80, macro * 0.7 + (1.0 - edge_d) * 0.35)

    # Karaveen warm ochre paint over dark steel
    r = (0.44 + 0.08 * macro) * (1.0 - chip) + 0.22 * chip
    g = (0.24 + 0.05 * macro) * (1.0 - chip) + 0.22 * chip
    b = (0.08 + 0.03 * macro) * (1.0 - chip) + 0.24 * chip
    r *= (0.72 + 0.28 * seam)
    g *= (0.72 + 0.28 * seam)
    b *= (0.72 + 0.28 * seam)

    height = (0.50 + 0.12 * macro + 0.06 * fine - 0.14 * chip) * (0.45 + 0.55 * seam)
    ao = 0.58 + 0.42 * seam
    rough = np.clip(0.50 + 0.15 * (1.0 - macro) - 0.20 * chip, 0.25, 0.86)
    metal = np.clip(0.15 + 0.72 * chip, 0.10, 0.90)

    save_rgb(TEX_DIR / "T_MuleMod_Armor_BaseColor.png", np.stack([r, g, b], axis=-1) * 255.0)
    save_rgb(TEX_DIR / "T_MuleMod_Armor_Normal.png", height_to_normal_gl(height, strength=2.6))
    save_rgb(TEX_DIR / "T_MuleMod_Armor_ORM.png", pack_orm(ao, rough, metal))


def make_mule_rubber(sz: int = 1024) -> None:
    """Heavy desert lugged tyre rubber with dust settled in tread grooves."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u, v = xx / sz, yy / sz
    macro = fbm(sz, 1701)
    fine = tileable_noise(sz, sz, 256, 1702)
    lug = smoothstep(0.25, 0.38, np.abs(((u * 12.0 + np.sin(v * 6.0 * math.pi) * 0.2) % 1.0) - 0.5))
    dust = (1.0 - lug) * smoothstep(0.35, 0.75, macro) * 0.55

    r = 0.045 + 0.02 * macro + dust * 0.22
    g = 0.046 + 0.02 * macro + dust * 0.17
    b = 0.044 + 0.02 * macro + dust * 0.11

    height = 0.35 + 0.50 * lug + 0.08 * fine
    ao = 0.42 + 0.58 * lug
    rough = np.clip(0.76 + 0.14 * dust + 0.08 * (1.0 - macro), 0.60, 0.96)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_MuleMod_Rubber_BaseColor.png", np.stack([r, g, b], axis=-1) * 255.0)
    save_rgb(TEX_DIR / "T_MuleMod_Rubber_Normal.png", height_to_normal_gl(height, strength=3.4))
    save_rgb(TEX_DIR / "T_MuleMod_Rubber_ORM.png", pack_orm(ao, rough, metal))


def make_mule_alloy(sz: int = 1024) -> None:
    """Brushed anodized aluminum / titanium for Mule engine controllers, racks & Pip bracket."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u, v = xx / sz, yy / sz
    lathe = 0.5 + 0.5 * np.sin(v * 180.0 * math.pi)
    macro = fbm(sz, 1801)
    fine = tileable_noise(sz, sz, 256, 1802)

    tone = 0.46 + 0.14 * macro + 0.05 * lathe + 0.04 * fine
    base = np.stack([tone * 0.94, tone * 0.96, tone * 1.00], axis=-1) * 255.0
    height = 0.52 + 0.15 * lathe + 0.10 * macro + 0.08 * fine
    rough = np.clip(0.28 + 0.14 * (1.0 - macro), 0.20, 0.55)
    metal = np.full_like(rough, 0.90)

    save_rgb(TEX_DIR / "T_MuleMod_Alloy_BaseColor.png", base)
    save_rgb(TEX_DIR / "T_MuleMod_Alloy_Normal.png", height_to_normal_gl(height, strength=2.0))
    save_rgb(TEX_DIR / "T_MuleMod_Alloy_ORM.png", pack_orm(np.full_like(rough, 0.85), rough, metal))


def make_mule_cell(sz: int = 1024) -> None:
    """Nano-cell cassette casing with recessed cyan power bar indicators."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u, v = xx / sz, yy / sz
    macro = fbm(sz, 1901)

    bar_v = 1.0 - smoothstep(0.14, 0.22, np.abs(v - 0.5))
    seg = smoothstep(0.06, 0.14, np.minimum((u * 8.0) % 1.0, 1.0 - ((u * 8.0) % 1.0)))
    glow = bar_v * seg

    r = (0.10 + 0.04 * macro) * (1.0 - glow) + 0.14 * glow
    g = (0.14 + 0.05 * macro) * (1.0 - glow) + 0.86 * glow
    b = (0.17 + 0.06 * macro) * (1.0 - glow) + 0.98 * glow
    emit = np.stack([0.12 * glow, 0.82 * glow, 1.00 * glow], axis=-1) * 255.0

    height = 0.55 - 0.25 * bar_v + 0.08 * macro
    rough = np.clip(0.38 - 0.22 * glow + 0.12 * (1.0 - macro), 0.12, 0.65)
    metal = np.clip(0.75 * (1.0 - glow), 0.05, 0.85)

    save_rgb(TEX_DIR / "T_MuleMod_Cell_BaseColor.png", np.stack([r, g, b], axis=-1) * 255.0)
    save_rgb(TEX_DIR / "T_MuleMod_Cell_Normal.png", height_to_normal_gl(height, strength=2.2))
    save_rgb(TEX_DIR / "T_MuleMod_Cell_ORM.png", pack_orm(0.65 + 0.35 * (1.0 - bar_v), rough, metal))
    save_rgb(TEX_DIR / "T_MuleMod_Cell_Emissive.png", emit)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="all")
    args = ap.parse_args()
    builders = {
        "concrete": lambda: make_concrete(2048),
        "corrugated": lambda: make_corrugated_steel(2048),
        "frame": lambda: make_frame_steel(1024),
        "hazard": lambda: make_hazard(1024),
        "lamp": lambda: make_work_lamp(1024),
        "diagnostic": lambda: make_diagnostic(1024),
        "sign": lambda: make_sign(2048),
        "armor": lambda: make_mule_armor(1024),
        "rubber": lambda: make_mule_rubber(1024),
        "alloy": lambda: make_mule_alloy(1024),
        "cell": lambda: make_mule_cell(1024),
    }
    wanted = list(builders) if args.only == "all" else [s.strip() for s in args.only.split(",") if s.strip()]
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    for k in wanted:
        builders[k]()
    for p in sorted(TEX_DIR.glob("*.png")):
        im = Image.open(p)
        print(f"wrote {p.relative_to(REPO_ROOT)} ({im.size[0]}x{im.size[1]} {im.mode})")


if __name__ == "__main__":
    main()
