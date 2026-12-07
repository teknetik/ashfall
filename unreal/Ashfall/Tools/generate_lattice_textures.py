"""Generate 2048x2048 PBR textures for the rebuilt Ward Lattice Gate.

Outputs under unreal/Ashfall/SourceArt/Environment/LatticeGate/Textures/:
  - T_Lattice_Stone_{BaseColor,Normal,ORM}.png
  - T_Lattice_Steel_{BaseColor,Normal,ORM}.png
  - T_Lattice_Alloy_{BaseColor,Normal,ORM}.png
  - T_Lattice_Conduit_{BaseColor,Normal,ORM,Emissive}.png
  - T_Lattice_Console_{BaseColor,Normal,ORM,Emissive}.png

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
TEX_DIR = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "LatticeGate" / "Textures"
SIZE = 2048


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


def fbm(sz: int, seed: int, octaves=(8, 16, 32, 64, 128, 256)) -> np.ndarray:
    acc = np.zeros((sz, sz), dtype=np.float32)
    amp = 0.5
    for idx, g in enumerate(octaves):
        acc += amp * tileable_noise(sz, sz, g, seed + idx * 31)
        amp *= 0.5
    lo, hi = float(acc.min()), float(acc.max())
    return (acc - lo) / max(1e-5, hi - lo)


def height_to_normal_gl(height: np.ndarray, strength: float = 2.5) -> np.ndarray:
    """Convert scalar height [0..1] to OpenGL +Y tangent-space normal RGB uint8."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx = -dx
    ny = dy  # OpenGL +Y (+V points upward, i.e., decreasing image row y)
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


def make_stone(sz: int) -> None:
    """Warm Ward dressed sandstone/limestone ashlar blocks with subtle sedimentary strata & mortar seams."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    # Ashlar course grid (4 rows x 4 staggered blocks)
    rows = 4.0
    cols = 4.0
    row_idx = np.floor(v * rows)
    row_f = (v * rows) - row_idx
    stagger = (row_idx % 2.0) * 0.5
    col_u = (u * cols + stagger) % cols
    col_idx = np.floor(col_u)
    col_f = col_u - col_idx

    # Per-block variation hash
    block_hash = np.sin(row_idx * 12.9898 + col_idx * 78.233) * 43758.5453
    block_var = block_hash - np.floor(block_hash)

    # Mortar joint mask (0 inside joint, 1 on block face)
    dist_y = np.minimum(row_f, 1.0 - row_f)
    dist_x = np.minimum(col_f, 1.0 - col_f)
    joint = smoothstep(0.012, 0.036, np.minimum(dist_x, dist_y))

    macro = fbm(sz, 101)
    strata_warp = fbm(sz, 102, octaves=(4, 8, 16))
    strata = 0.5 + 0.5 * np.sin((v * 26.0 + strata_warp * 1.4 + block_var * 3.1) * math.pi)
    fine = tileable_noise(sz, sz, 512, 103)
    pitting = smoothstep(0.66, 0.90, fbm(sz, 104, octaves=(16, 32, 64, 128)))

    height = (0.55 + 0.25 * macro + 0.10 * strata + 0.08 * fine - 0.14 * pitting) * (0.25 + 0.75 * joint)

    # Warm sandy Ward stone (#B89B74 .. #8A704E), darkened dust in mortar joints
    tone = 0.62 + 0.22 * macro + 0.10 * (block_var - 0.5) + 0.06 * strata - 0.08 * pitting
    r = tone * 0.76
    g = tone * 0.63
    b = tone * 0.46
    joint_tint = 0.46
    r = r * (joint_tint + (1.0 - joint_tint) * joint)
    g = g * (joint_tint + (1.0 - joint_tint) * joint)
    b = b * (joint_tint + (1.0 - joint_tint) * joint)

    base = np.stack([r, g, b], axis=-1) * 255.0
    ao = 0.48 + 0.52 * joint - 0.14 * pitting
    rough = 0.80 + 0.12 * (1.0 - macro) + 0.06 * (1.0 - joint)
    metal = np.zeros_like(rough)

    save_rgb(TEX_DIR / "T_Lattice_Stone_BaseColor.png", base)
    save_rgb(TEX_DIR / "T_Lattice_Stone_Normal.png", height_to_normal_gl(height, strength=3.4))
    save_rgb(TEX_DIR / "T_Lattice_Stone_ORM.png", pack_orm(ao, rough, metal))


def make_steel(sz: int) -> None:
    """Dark charcoal-gunmetal structural steel matching Ward NODE 06/07 housings."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    # Directional brushed anisotropy + subtle panel seams + corner rivets
    brush = tileable_noise(sz, sz, 512, 201) * 0.35 + tileable_noise(sz, sz, 128, 202) * 0.35
    # Stretch horizontally for brushed grain
    brush_h = 0.5 * brush + 0.5 * np.roll(brush, 3, axis=1)
    macro = fbm(sz, 203)

    # 2x2 subtle structural panel grid
    pu = (u * 2.0) % 1.0
    pv = (v * 2.0) % 1.0
    edge_d = np.minimum(np.minimum(pu, 1.0 - pu), np.minimum(pv, 1.0 - pv))
    seam = smoothstep(0.005, 0.015, edge_d)

    # Corner bolt dimples inside each panel
    r_pts = ((0.06, 0.06), (0.94, 0.06), (0.06, 0.94), (0.94, 0.94), (0.50, 0.06), (0.50, 0.94))
    rivet = np.zeros((sz, sz), dtype=np.float32)
    for rx, ry in r_pts:
        d = np.sqrt((pu - rx) ** 2 + (pv - ry) ** 2)
        rivet = np.maximum(rivet, 1.0 - smoothstep(0.012, 0.022, d))

    # Subtle worn edge highlight + realistic desert dust (kept dark/mid-value so steel stays rich gunmetal)
    dust = (1.0 - smoothstep(0.014, 0.065, edge_d)) * smoothstep(0.45, 0.80, macro)

    height = (0.50 + 0.14 * brush_h + 0.10 * macro) * (0.35 + 0.65 * seam) + 0.18 * rivet

    # Charcoal blue-slate steel (#20252C .. #343C46) + subtle dusty recesses
    v_col = 0.14 + 0.055 * macro + 0.025 * brush_h + 0.035 * rivet
    r = v_col * 0.92 * (0.62 + 0.38 * seam) + dust * 0.055
    g = v_col * 0.98 * (0.62 + 0.38 * seam) + dust * 0.048
    b = v_col * 1.10 * (0.62 + 0.38 * seam) + dust * 0.036
    base = np.stack([r, g, b], axis=-1) * 255.0

    ao = 0.55 + 0.45 * seam - 0.12 * (1.0 - macro)
    rough = 0.36 + 0.14 * (1.0 - brush_h) + 0.24 * dust + 0.12 * (1.0 - seam)
    metal = np.clip(0.90 - 0.35 * dust - 0.20 * (1.0 - seam), 0.35, 0.94)

    save_rgb(TEX_DIR / "T_Lattice_Steel_BaseColor.png", base)
    save_rgb(TEX_DIR / "T_Lattice_Steel_Normal.png", height_to_normal_gl(height, strength=2.8))
    save_rgb(TEX_DIR / "T_Lattice_Steel_ORM.png", pack_orm(ao, rough, metal))


def make_alloy(sz: int) -> None:
    """Warm brushed champagne-titanium / aged bronze alloy for clamps, collars, and cooling vanes."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    lathe = 0.5 + 0.5 * np.sin(v * 240.0 * math.pi)
    fine = tileable_noise(sz, sz, 512, 301)
    macro = fbm(sz, 302)
    groove = smoothstep(0.015, 0.035, np.minimum((v * 6.0) % 1.0, 1.0 - ((v * 6.0) % 1.0)))

    height = (0.55 + 0.16 * lathe + 0.12 * fine + 0.10 * macro) * (0.4 + 0.6 * groove)
    tone = 0.54 + 0.14 * macro + 0.05 * lathe + 0.04 * fine
    tint = 0.65 + 0.35 * groove
    r = tone * 1.02 * tint
    g = tone * 0.93 * tint
    b = tone * 0.78 * tint
    base = np.stack([r, g, b], axis=-1) * 255.0

    ao = 0.52 + 0.48 * groove
    rough = 0.27 + 0.12 * (1.0 - macro) + 0.18 * (1.0 - groove)
    metal = np.clip(0.93 - 0.15 * (1.0 - groove), 0.75, 0.96)

    save_rgb(TEX_DIR / "T_Lattice_Alloy_BaseColor.png", base)
    save_rgb(TEX_DIR / "T_Lattice_Alloy_Normal.png", height_to_normal_gl(height, strength=2.2))
    save_rgb(TEX_DIR / "T_Lattice_Alloy_ORM.png", pack_orm(ao, rough, metal))


def make_conduit(sz: int) -> None:
    """Electric cyan segmented optical conduit emitter bar + dark anodized louver rails."""
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    u = xx / sz
    v = yy / sz

    # Continuous glowing core band in middle of V, flanked by dark emitter fins, segmented along U
    center_band = 1.0 - smoothstep(0.18, 0.34, np.abs(v - 0.5))
    core_bright = 1.0 - smoothstep(0.05, 0.16, np.abs(v - 0.5))
    seg_u = (u * 16.0) % 1.0
    rib = smoothstep(0.05, 0.14, np.minimum(seg_u, 1.0 - seg_u))
    pulse = center_band * (0.35 + 0.65 * rib) + 0.25 * core_bright

    fine = tileable_noise(sz, sz, 256, 401)
    height = 0.35 + 0.45 * center_band * rib + 0.08 * fine

    # Base color: dark anodized frame + crisp cyan emitter face
    r = 0.05 + 0.14 * pulse
    g = 0.07 + 0.72 * pulse
    b = 0.10 + 0.90 * pulse
    base = np.stack([r, g, b], axis=-1) * 255.0

    # Emissive: vibrant electric cyan (#2CE5FF) with hot pale-cyan core
    er = np.clip(0.12 * pulse + 0.35 * core_bright * rib, 0.0, 1.0)
    eg = np.clip(0.84 * pulse + 0.18 * core_bright * rib, 0.0, 1.0)
    eb = np.clip(1.00 * pulse, 0.0, 1.0)
    emissive = np.stack([er, eg, eb], axis=-1) * 255.0

    ao = 0.60 + 0.40 * rib
    rough = 0.36 - 0.22 * center_band
    metal = 0.85 * (1.0 - center_band)

    save_rgb(TEX_DIR / "T_Lattice_Conduit_BaseColor.png", base)
    save_rgb(TEX_DIR / "T_Lattice_Conduit_Normal.png", height_to_normal_gl(height, strength=2.4))
    save_rgb(TEX_DIR / "T_Lattice_Conduit_ORM.png", pack_orm(ao, rough, metal))
    save_rgb(TEX_DIR / "T_Lattice_Conduit_Emissive.png", emissive)


def make_console(sz: int) -> None:
    """Tempered dark display glass with crisp glowing cyan Lattice Jack alignment HUD."""
    # Draw crisp 2K HUD graphic using PIL
    base_img = Image.new("RGB", (sz, sz), (12, 18, 24))
    emit_img = Image.new("RGB", (sz, sz), (0, 0, 0))
    db = ImageDraw.Draw(base_img)
    de = ImageDraw.Draw(emit_img)

    cyan = (46, 228, 255)
    cyan_dim = (18, 110, 138)
    cyan_hot = (165, 248, 255)
    amber = (245, 175, 65)

    def draw_both(fn, *args, color_e=cyan, color_b=None, **kwargs):
        de_fn = getattr(de, fn)
        db_fn = getattr(db, fn)
        de_fn(*args, fill=color_e if "fill" in kwargs else None, outline=color_e if "outline" in kwargs else None, **{k: v for k, v in kwargs.items() if k not in ("fill", "outline")})

    # Subtle background grid
    step = 128
    for p in range(step, sz, step):
        de.line([(p, 64), (p, sz - 64)], fill=(6, 36, 46), width=2)
        de.line([(64, p), (sz - 64, p)], fill=(6, 36, 46), width=2)

    # Outer bezel HUD frame
    pad = 72
    de.rectangle([pad, pad, sz - pad, sz - pad], outline=cyan_dim, width=6)
    db.rectangle([pad, pad, sz - pad, sz - pad], outline=cyan_dim, width=6)
    c_len = 96
    for cx, cy, sx, sy in [(pad, pad, 1, 1), (sz - pad, pad, -1, 1), (pad, sz - pad, 1, -1), (sz - pad, sz - pad, -1, -1)]:
        for d in (de, db):
            d.line([(cx, cy), (cx + sx * c_len, cy)], fill=cyan, width=12)
            d.line([(cx, cy), (cx, cy + sy * c_len)], fill=cyan, width=12)

    # Top header bar & status indicator
    de.rectangle([pad + 24, pad + 24, sz - pad - 24, pad + 148], outline=cyan_dim, width=4)
    de.rectangle([pad + 44, pad + 52, pad + 88, pad + 118], fill=cyan_hot)
    db.rectangle([pad + 44, pad + 52, pad + 88, pad + 118], fill=cyan_hot)

    font_bold = "/usr/share/fonts/Adwaita/AdwaitaMono-Bold.ttf"
    font_reg = "/usr/share/fonts/Adwaita/AdwaitaMono-Regular.ttf"
    try:
        font_lg = ImageFont.truetype(font_bold, 54)
        font_md = ImageFont.truetype(font_reg, 36)
    except OSError:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()

    for d in (de, db):
        d.text((pad + 116, pad + 54), "WARD LATTICE // JACK 00", fill=cyan_hot, font=font_lg)
        d.text((sz - pad - 420, pad + 64), "LINK: NOMINAL", fill=cyan, font=font_md)

    # Center concentric Lattice ring alignment schematic
    cx, cy = sz // 2 - 140, sz // 2 + 40
    for rad, w, col in [(500, 8, cyan_dim), (440, 16, cyan), (350, 6, cyan_dim), (240, 10, cyan), (110, 6, cyan_hot)]:
        for d in (de, db):
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=w)

    # Crosshair axes inside ring
    for d in (de, db):
        d.line([(cx - 540, cy), (cx - 140, cy)], fill=cyan_dim, width=4)
        d.line([(cx + 140, cy), (cx + 540, cy)], fill=cyan_dim, width=4)
        d.line([(cx, cy - 540), (cx, cy - 140)], fill=cyan_dim, width=4)
        d.line([(cx, cy + 140), (cx, cy + 540)], fill=cyan_dim, width=4)

    # 8 radial stabilizer node lock indicators around the schematic ring
    for k in range(8):
        ang = k * (math.pi / 4.0) - math.pi / 2.0
        nx = cx + int(round(math.cos(ang) * 440))
        ny = cy + int(round(math.sin(ang) * 440))
        box = [nx - 26, ny - 26, nx + 26, ny + 26]
        col = amber if k == 4 else cyan_hot
        for d in (de, db):
            d.rectangle(box, fill=col, outline=(8, 12, 16), width=4)

    # Right side telemetry bars (harmonic sync / Berms relay link)
    rx0 = sz - pad - 440
    ry0 = pad + 240
    for d in (de, db):
        d.rectangle([rx0, ry0, sz - pad - 40, ry0 + 620], outline=cyan_dim, width=4)
        d.text((rx0 + 28, ry0 + 24), "BERMS RELAY SYNC", fill=cyan, font=font_md)
    levels = [0.92, 0.86, 0.95, 0.74, 0.89, 0.62, 0.97, 0.83]
    for i, lv in enumerate(levels):
        by = ry0 + 96 + i * 62
        bw = int(310 * lv)
        for d in (de, db):
            d.rectangle([rx0 + 28, by, rx0 + 28 + 310, by + 34], outline=cyan_dim, width=2)
            d.rectangle([rx0 + 32, by + 4, rx0 + 28 + bw, by + 30], fill=cyan if lv > 0.7 else amber)

    # Bottom command prompt bar
    for d in (de, db):
        d.rectangle([pad + 24, sz - pad - 150, sz - pad - 24, sz - pad - 32], outline=cyan, width=4)
        d.text((pad + 56, sz - pad - 114), "[E] JACK IN  //  FAST TRAVEL GRID READY", fill=cyan_hot, font=font_lg)

    # Subtle scanlines & glass micro-roughness
    yy, _ = np.mgrid[0:sz, 0:sz].astype(np.float32)
    scan = 0.88 + 0.12 * (0.5 + 0.5 * np.sin(yy * 0.5 * math.pi))
    emit_arr = np.asarray(emit_img, dtype=np.float32) * scan[:, :, None]
    base_arr = np.asarray(base_img, dtype=np.float32)

    ao = np.ones((sz, sz), dtype=np.float32)
    rough = np.full((sz, sz), 0.09, dtype=np.float32) + 0.03 * tileable_noise(sz, sz, 128, 501)
    metal = np.zeros((sz, sz), dtype=np.float32)
    flat_n = np.zeros((sz, sz, 3), dtype=np.float32)
    flat_n[:, :, 0] = 128.0
    flat_n[:, :, 1] = 128.0
    flat_n[:, :, 2] = 255.0

    save_rgb(TEX_DIR / "T_Lattice_Console_BaseColor.png", base_arr)
    save_rgb(TEX_DIR / "T_Lattice_Console_Normal.png", flat_n)
    save_rgb(TEX_DIR / "T_Lattice_Console_ORM.png", pack_orm(ao, rough, metal))
    save_rgb(TEX_DIR / "T_Lattice_Console_Emissive.png", emit_arr)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="all", help="all or comma list of: stone,steel,alloy,conduit,console")
    args = ap.parse_args()
    builders = {
        "stone": make_stone,
        "steel": make_steel,
        "alloy": make_alloy,
        "conduit": make_conduit,
        "console": make_console,
    }
    wanted = list(builders) if args.only == "all" else [s.strip() for s in args.only.split(",") if s.strip()]
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    for k in wanted:
        builders[k](SIZE)
    for p in sorted(TEX_DIR.glob("*.png")):
        im = Image.open(p)
        print(f"wrote {p.relative_to(REPO_ROOT)} ({im.size[0]}x{im.size[1]} {im.mode})")


if __name__ == "__main__":
    main()
