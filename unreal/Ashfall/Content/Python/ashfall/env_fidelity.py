"""Step `env-fidelity`: Nanite Displacement / Tessellation + Runtime Virtual Texturing (RVT) Ground Blending.

Designed for Dawn's 12 GB RTX 3060 (<= 6 GiB game VRAM budget):
  - Creates/configures `/Game/Ashfall/Materials/RVT_WardGround` (`URuntimeVirtualTexture`) with a compact
    tile budget (256 tiles x 256 px, compressed, single packed physical space, ~41-44 MiB resident).
  - Idempotently places/updates `ARuntimeVirtualTextureVolume` (`Ashfall.RVTVolume`, folder `Ashfall/Rendering`)
    on `L_Ward.umap` covering Ward + Outer Berms bounds (`[0, 1]^3` local box -> location=min, scale=size).
  - Wires `M_WardTerrain` and `M_WardBermsGround` non-destructively to write into `RuntimeVirtualTextureOutput`
    and attaches `RVT_WardGround` to matching terrain/ground primitives on `L_Ward`.
  - Wires `M_WardMasonry` and `M_WardPaving` non-destructively to sample `RVT_WardGround` via
    `RuntimeVirtualTextureSampleParameter` and world-height-blend sand/dust over the bottom `0..45 cm`
    with a clean inactive-RVT fallback.
  - Enables conservative Nanite displacement/tessellation (`2.5-3.5 cm` via `NaniteDisplacementCm`, distance
    fade enabled) on opaque surface masters `M_WardTerrain`, `M_WardBermsGround`, `M_WardPaving`,
    `M_WardMasonry` using compute-safe `SampleLevel(..., 0)` / procedural height contrast, and verifies
    zero compile errors before saving.

Supports `ASHFALL_ENV_AUDIT_ONLY=1` to inspect assets and `L_Ward.umap` without saving changes.
Invoked by `run_pass.py` via:
  run(ctx, opts, scene=None)
"""
import math
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 unit tests / syntax checks
    unreal = None
    ue = None


# -------------------------------------------------------------------------------------------------------------
# Pure configuration constants & budget envelopes (engine-free)

RVT_ASSET_FOLDER = "/Game/Ashfall/Materials"
RVT_ASSET_NAME = "RVT_WardGround"
RVT_ASSET_PATH = f"{RVT_ASSET_FOLDER}/{RVT_ASSET_NAME}"

RVT_VOLUME_TAG = "Ashfall.RVTVolume"
RVT_VOLUME_LABEL = "RVT_WardGround_Volume"
RVT_VOLUME_FOLDER = "Ashfall/Rendering"

ENV_NODE_TAG_PREFIX = "[Ashfall.EnvFidelity]"
ENV_PARAM_NAMES = frozenset((
    "RVT_WardGround",
    "RVTBlendHeightCm",
    "RVTBlendStrength",
    "RVTFallbackDustColor",
    "NaniteDisplacementCm",
))

RVT_WRITER_MASTERS = ("M_WardTerrain", "M_WardBermsGround")
RVT_SAMPLER_MASTERS = ("M_WardMasonry", "M_WardPaving")
DISPLACEMENT_MASTERS = ("M_WardTerrain", "M_WardBermsGround", "M_WardPaving", "M_WardMasonry")

RVT_VRAM_BUDGET_CAP_MIB = 64.0
DISPLACEMENT_MIN_CM = 0.0
DISPLACEMENT_MAX_CM = 3.5

# Playable Ward [-14070..6430, -8365..7100] + Outer Berms [6160..49200, -17600..15516] in Unreal cm.
DEFAULT_RVT_BOUNDS_MIN_CM = (-16000.0, -20000.0, -1200.0)
DEFAULT_RVT_BOUNDS_MAX_CM = (52000.0, 18000.0, 4500.0)
MAX_RVT_EXTENT_XY_CM = 90000.0

DEFAULT_RVT_CONFIG = {
    "tile_count_log2": 8,          # 2^8 = 256 tiles along longest axis
    "tile_size_offset": 2,         # 2^(2+6) = 256 px per tile (128..256 recommended)
    "tile_border_size": 2,         # 2*2 = 4 px border
    "material_type": "BaseColor_Normal_Specular",
    "compress_textures": True,
    "low_quality_compression": False,
    "clear_textures": True,
    "single_physical_space": True,
    "private_space": True,
    "adaptive": False,
    "continuous_update": False,
    "remove_low_mips": 0,
}

RVT_BLEND_DEFAULTS = {
    "height_cm": 45.0,
    "strength": 0.78,
    "fallback_dust_rgba": (0.59, 0.46, 0.30, 1.0),
}

DISPLACEMENT_CONFIGS = {
    "M_WardTerrain": {"displacement_cm": 3.5, "max_cm": 3.5, "start_fade_px": 8.0, "end_fade_px": 2.0},
    "M_WardBermsGround": {"displacement_cm": 3.5, "max_cm": 3.5, "start_fade_px": 8.0, "end_fade_px": 2.0},
    "M_WardPaving": {"displacement_cm": 2.8, "max_cm": 3.5, "start_fade_px": 8.0, "end_fade_px": 2.0},
    "M_WardMasonry": {"displacement_cm": 2.5, "max_cm": 3.5, "start_fade_px": 8.0, "end_fade_px": 2.0},
}

_RVT_BYTES_PER_PIXEL = {
    # Approximate BCn compressed vs uncompressed bytes/px summed across material layers.
    ("BaseColor", True): 0.5,
    ("BaseColor", False): 4.0,
    ("Mask4", True): 1.0,
    ("Mask4", False): 4.0,
    ("BaseColor_Normal_Roughness", True): 1.5,
    ("BaseColor_Normal_Roughness", False): 8.0,
    ("BaseColor_Normal_Specular", True): 2.5,
    ("BaseColor_Normal_Specular", False): 12.0,
    ("BaseColor_Normal_Roughness_Specular", True): 2.5,
    ("BaseColor_Normal_Roughness_Specular", False): 12.0,
    ("BaseColor_Normal_Specular_YCoCg", True): 3.0,
    ("BaseColor_Normal_Specular_YCoCg", False): 12.0,
}


# -------------------------------------------------------------------------------------------------------------
# Pure helpers (engine-free & unit tested)

def rvt_actual_tile_count(tile_count_log2: int, adaptive: bool = False) -> int:
    """Match URuntimeVirtualTexture::GetClampedTileCount."""
    max_log2 = 20 if adaptive else 12
    clamped = max(0, min(int(tile_count_log2), max_log2))
    return 1 << clamped


def rvt_actual_tile_size_px(tile_size_offset: int) -> int:
    """Match URuntimeVirtualTexture::GetClampedTileSize."""
    shift = max(6, min(int(tile_size_offset) + 6, 10))
    return 1 << shift


def rvt_actual_border_px(tile_border_size: int) -> int:
    """Match URuntimeVirtualTexture::GetTileBorderSize."""
    return 2 * max(0, min(int(tile_border_size), 4))


def estimate_rvt_vram_mib(
    tile_count_log2: int = 8,
    tile_size_offset: int = 2,
    tile_border_size: int = 2,
    material_type: str = "BaseColor_Normal_Specular",
    compress_textures: bool = True,
    low_quality_compression: bool = False,
    resident_tiles: int = 256,
    adaptive: bool = False,
) -> dict:
    """Estimate RVT page-table and physical tile-pool VRAM footprint in MiB."""
    tiles = rvt_actual_tile_count(tile_count_log2, adaptive=adaptive)
    tile_px = rvt_actual_tile_size_px(tile_size_offset)
    border_px = rvt_actual_border_px(tile_border_size)
    padded_px = tile_px + 2 * border_px

    bpp = _RVT_BYTES_PER_PIXEL.get((material_type, bool(compress_textures)))
    if bpp is None:
        bpp = 2.5 if compress_textures else 12.0
    if compress_textures and low_quality_compression and material_type == "BaseColor_Normal_Roughness":
        bpp *= 0.67

    # Page table: 4 bytes per entry (when non-adaptive, page_tiles == tiles; adaptive caps at 4096).
    pt_tiles = min(tiles, 1024 if adaptive and tiles <= 16384 else 4096) if adaptive else tiles
    page_table_bytes = pt_tiles * pt_tiles * 4
    effective_resident = max(1, min(int(resident_tiles), tiles * tiles))
    physical_bytes = effective_resident * (padded_px * padded_px) * bpp

    page_table_mib = page_table_bytes / (1024.0 * 1024.0)
    physical_pool_mib = physical_bytes / (1024.0 * 1024.0)
    total_mib = page_table_mib + physical_pool_mib

    return {
        "tile_count": tiles,
        "tile_size_px": tile_px,
        "border_px": border_px,
        "virtual_resolution_px": tiles * tile_px,
        "resident_tiles": effective_resident,
        "bytes_per_pixel": round(bpp, 3),
        "page_table_mib": round(page_table_mib, 3),
        "physical_pool_mib": round(physical_pool_mib, 3),
        "total_mib": round(total_mib, 3),
        "budget_cap_mib": RVT_VRAM_BUDGET_CAP_MIB,
        "within_budget": total_mib <= RVT_VRAM_BUDGET_CAP_MIB,
    }


def clamp_displacement_cm(value_cm: float, min_cm: float = DISPLACEMENT_MIN_CM, max_cm: float = DISPLACEMENT_MAX_CM) -> float:
    """Clamp Nanite displacement amplitude safely into [min_cm, max_cm] cm."""
    try:
        val = float(value_cm)
    except (TypeError, ValueError):
        return float(min_cm)
    if not math.isfinite(val):
        return float(min_cm)
    lo = float(min_cm)
    hi = max(lo, float(max_cm))
    return max(lo, min(val, hi))


def validate_displacement_config(master_name: str, cfg: dict = None) -> dict:
    """Return a sanitized Nanite displacement config with safe RTX 3060 caps."""
    base = dict(DISPLACEMENT_CONFIGS.get(master_name, {"displacement_cm": 2.5, "max_cm": 3.5, "start_fade_px": 8.0, "end_fade_px": 2.0}))
    if cfg:
        base.update(cfg)
    max_cm = clamp_displacement_cm(base.get("max_cm", DISPLACEMENT_MAX_CM), 0.5, DISPLACEMENT_MAX_CM)
    disp_cm = clamp_displacement_cm(base.get("displacement_cm", 2.5), DISPLACEMENT_MIN_CM, max_cm)
    end_px = max(0.5, float(base.get("end_fade_px", 2.0)))
    start_px = max(end_px + 1.0, float(base.get("start_fade_px", 8.0)))
    return {
        "displacement_cm": round(disp_cm, 3),
        "max_cm": round(max_cm, 3),
        "center": 0.5,
        "start_fade_px": round(start_px, 2),
        "end_fade_px": round(end_px, 2),
    }


def is_displacement_eligible(blend_mode_name: str, material_name: str) -> bool:
    """Only opaque/masked target masters may enable Nanite tessellation (never translucent/decal)."""
    if material_name not in DISPLACEMENT_MASTERS:
        return False
    bm = str(blend_mode_name or "").upper()
    if "TRANSLUCENT" in bm or "ADDITIVE" in bm or "MODULATE" in bm or "ALPHA" in bm:
        return False
    return ("OPAQUE" in bm) or ("MASKED" in bm) or (bm == "")


def clamp_rvt_blend_params(height_cm: float, strength: float) -> tuple:
    """Clamp RVT ground blend parameters into safe visual ranges."""
    h = float(height_cm) if math.isfinite(float(height_cm)) else RVT_BLEND_DEFAULTS["height_cm"]
    s = float(strength) if math.isfinite(float(strength)) else RVT_BLEND_DEFAULTS["strength"]
    return (max(5.0, min(h, 150.0)), max(0.0, min(s, 1.0)))


def is_rvt_writer_master(master_name: str) -> bool:
    return master_name in RVT_WRITER_MASTERS


def is_rvt_sampler_master(master_name: str) -> bool:
    return master_name in RVT_SAMPLER_MASTERS


def compute_rvt_volume_bounds(
    primitive_bounds=(),
    fallback_min_cm=DEFAULT_RVT_BOUNDS_MIN_CM,
    fallback_max_cm=DEFAULT_RVT_BOUNDS_MAX_CM,
    max_extent_xy_cm: float = MAX_RVT_EXTENT_XY_CM,
    padding_xy_cm: float = 500.0,
    padding_z_cm: float = 250.0,
    virtual_resolution_px: int = 65536,
) -> dict:
    """Compute RVT volume transform & bounds covering Ward + Outer Berms.

    `ARuntimeVirtualTextureVolume` uses a `[0, 1]^3` local box (`BoxExtent = 0.5`, `RelativeLocation = 0.5`),
    so `actor_location = min_cm` and `actor_scale = size_cm`.
    Oversized distant-basin meshes (`full_extent_xy > max_extent_xy_cm`) are ignored when expanding bounds
    so playable Ward + Outer Berms texel density remains crisp.
    """
    bmin = [float(fallback_min_cm[0]), float(fallback_min_cm[1]), float(fallback_min_cm[2])]
    bmax = [float(fallback_max_cm[0]), float(fallback_max_cm[1]), float(fallback_max_cm[2])]
    expanded_from_primitives = 0
    ignored_oversized = 0

    for item in (primitive_bounds or ()):
        origin, extent = item[0], item[1]
        ox, oy, oz = float(origin[0]), float(origin[1]), float(origin[2])
        ex, ey, ez = abs(float(extent[0])), abs(float(extent[1])), abs(float(extent[2]))
        if ex <= 0.0 and ey <= 0.0:
            continue
        if (ex * 2.0) > max_extent_xy_cm or (ey * 2.0) > max_extent_xy_cm:
            ignored_oversized += 1
            continue
        # Only fold in primitives whose bounds overlap or border the playable Ward+Berms corridor
        cand_min = (ox - ex - padding_xy_cm, oy - ey - padding_xy_cm, oz - ez - padding_z_cm)
        cand_max = (ox + ex + padding_xy_cm, oy + ey + padding_xy_cm, oz + ez + padding_z_cm)
        if (cand_max[0] - cand_min[0]) > max_extent_xy_cm or (cand_max[1] - cand_min[1]) > max_extent_xy_cm:
            ignored_oversized += 1
            continue
        for i in range(3):
            bmin[i] = min(bmin[i], cand_min[i])
            bmax[i] = max(bmax[i], cand_max[i])
        expanded_from_primitives += 1

    # Hard-cap total volume span so texel resolution stays sharp
    for i in (0, 1):
        span = bmax[i] - bmin[i]
        if span > max_extent_xy_cm:
            mid = 0.5 * (bmin[i] + bmax[i])
            bmin[i] = mid - 0.5 * max_extent_xy_cm
            bmax[i] = mid + 0.5 * max_extent_xy_cm

    size = [max(100.0, bmax[i] - bmin[i]) for i in range(3)]
    center = [0.5 * (bmin[i] + bmax[i]) for i in range(3)]
    max_axis_cm = max(size[0], size[1])
    texel_cm = max_axis_cm / max(1, int(virtual_resolution_px))

    return {
        "min_cm": [round(v, 2) for v in bmin],
        "max_cm": [round(v, 2) for v in bmax],
        "center_cm": [round(v, 2) for v in center],
        "size_cm": [round(v, 2) for v in size],
        "location_cm": [round(v, 2) for v in bmin],
        "scale_cm": [round(v, 2) for v in size],
        "texel_size_cm": round(texel_cm, 3),
        "expanded_from_primitives": expanded_from_primitives,
        "ignored_oversized": ignored_oversized,
    }


def point_inside_rvt_bounds(point_cm, bounds_dict: dict) -> bool:
    """Return True if an Unreal-cm 3D point lies within `bounds_dict['min_cm']..['max_cm']`."""
    bmin = bounds_dict["min_cm"]
    bmax = bounds_dict["max_cm"]
    return all(bmin[i] <= float(point_cm[i]) <= bmax[i] for i in range(3))


def build_env_fidelity_report(
    audit_only: bool,
    rvt_info: dict,
    volume_info: dict,
    materials_info: dict,
    primitives_info: dict,
    errors: list,
) -> dict:
    """Build structured JSON report payload for `env-fidelity-report.json`."""
    return {
        "audit_only": bool(audit_only),
        "rvt": rvt_info,
        "volume": volume_info,
        "materials": materials_info,
        "primitives": primitives_info,
        "errors": list(errors or []),
        "ok": len(errors or []) == 0,
    }


# -------------------------------------------------------------------------------------------------------------
# HLSL snippets (self-contained, compute-shader safe for MP_DISPLACEMENT)

ENV_FIDELITY_PREAMBLE = r"""
#ifndef ASHFALL_ENV_FIDELITY_COMMON
#define ASHFALL_ENV_FIDELITY_COMMON 1
float AshEnvHash(float2 p)
{
    float3 p3 = frac(float3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return frac((p3.x + p3.y) * p3.z);
}
float AshEnvNoise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(
        lerp(AshEnvHash(i), AshEnvHash(i + float2(1, 0)), f.x),
        lerp(AshEnvHash(i + float2(0, 1)), AshEnvHash(i + float2(1, 1)), f.x),
        f.y);
}
float3 AshEnvU(float3 ue) { return float3(-ue.x, ue.z, ue.y) * 0.01; }
float AshEnvPackDisp(float height01, float dispCm, float maxCm)
{
    float s = saturate(dispCm / max(maxCm, 0.01));
    return saturate(0.5 + (saturate(height01) - 0.5) * s);
}
#endif
"""

RVT_BLEND_HLSL = r"""
float3 wp = WSDemote(P);
float n0 = AshEnvNoise(wp.xy * 0.0085 + float2(3.7, 11.3));
float n1 = AshEnvNoise(wp.xy * 0.0420 + float2(19.1, 5.4));
float drift = n0 * 0.65 + n1 * 0.35;

float hMax = max(BlendHeightCm, 1.0);
float zPerturbed = wp.z + (drift - 0.5) * 18.0;
float hMask = 1.0 - smoothstep(0.0, hMax, max(zPerturbed, 0.0));

float upMask = saturate(Nws.z * 1.4);
float wallMask = saturate(1.0 - abs(Nws.z) * 0.30);
float pavingPocket = smoothstep(0.38, 0.78, drift) * upMask * 0.48;
float masonryCreep = hMask * wallMask * saturate(0.65 + 0.55 * drift);
float blendAlpha = saturate(lerp(masonryCreep, hMask * pavingPocket, step(0.5, IsPaving)) * saturate(BlendStrength));

float rvtEnergy = dot(max(RvtBase, 0.0), float3(1.0, 1.0, 1.0));
float rvtValid = saturate(rvtEnergy * 18.0);
float3 groundBase = lerp(FallbackDust.rgb * (0.86 + 0.24 * n1), RvtBase, rvtValid);
float groundRough = lerp(0.88, saturate(RvtRough), rvtValid);
float3 safeRvtN = dot(RvtNormal, RvtNormal) > 1e-4 ? normalize(RvtNormal) : OrigNormal;
float3 groundNormal = lerp(OrigNormal, safeRvtN, rvtValid);

NormalOut = normalize(lerp(OrigNormal, groundNormal, blendAlpha));
RoughOut = clamp(lerp(OrigRough, groundRough, blendAlpha), 0.06, 0.98);
return lerp(OrigBase, groundBase, blendAlpha);
"""

DISP_TERRAIN_HLSL = r"""
float3 pu = AshEnvU(WSDemote(P));
float2 uv = pu.xz * max(TerA.x, 0.01);
float3 rock = Rock.SampleLevel(RockSampler, float2(uv.x, 1.0 - uv.y), 0).rgb;
float luma = dot(rock, float3(0.2126, 0.7152, 0.0722));
float strata = AshEnvNoise(float2(pu.y * 1.6, pu.x * 0.08 + pu.z * 0.08));
float height01 = saturate((luma - 0.16) / 0.56) * 0.75 + strata * 0.25;
return AshEnvPackDisp(height01, DispCm, MaxCm);
"""

DISP_BERMS_HLSL = r"""
float3 pu = AshEnvU(WSDemote(P));
float2 uv = pu.xz * 0.35;
float ah = AH0.SampleLevel(AH0Sampler, float2(uv.x, 1.0 - uv.y), 0).a;
float grit = AshEnvNoise(pu.xz * 2.8) * 0.65 + AshEnvNoise(pu.xz * 9.5 + 4.1) * 0.35;
float height01 = saturate(ah * 0.68 + grit * 0.32);
return AshEnvPackDisp(height01, DispCm, MaxCm);
"""

DISP_PAVING_HLSL = r"""
float3 pu = AshEnvU(WSDemote(P));
float axis = step(0.5, PavB.x);
float2 xz = lerp(pu.xz, float2(pu.z, -pu.x), axis);
float2 w = xz / max(PavA.x, 0.1);
float courseF = w.y * max(PavA.y, 1.0);
float course = floor(courseF);
float shift = AshEnvHash(float2(course * 0.7131, 3.17 + PavB.y)) * PavA.z;
float2 uv = float2(w.x + shift, (fmod(fmod(course, PavA.y) + PavA.y, PavA.y) + frac(courseF)) / max(PavA.y, 1.0));
float2 uvf = float2(uv.x, 1.0 - uv.y);
float maskB = MaskMap.SampleLevel(MaskMapSampler, uvf, 0).b;
float3 col = BaseMap.SampleLevel(BaseMapSampler, uvf, 0).rgb;
float luma = dot(col, float3(0.2126, 0.7152, 0.0722));
float flagHeight = smoothstep(0.25, 0.75, maskB);
float height01 = saturate(flagHeight * 0.78 + luma * 0.22);
return AshEnvPackDisp(height01, DispCm, MaxCm);
"""

DISP_MASONRY_HLSL = r"""
float3 pu = AshEnvU(WSDemote(P));
float luma = dot(saturate(BaseRgb), float3(0.2126, 0.7152, 0.0722));
float stoneCourse = AshEnvNoise(float2(pu.x * 2.4 + pu.z * 2.4, pu.y * 5.2));
float micro = AshEnvNoise(pu.xz * 12.0 + pu.y * 7.0);
float height01 = saturate(luma * 0.62 + stoneCourse * 0.26 + micro * 0.12);
return AshEnvPackDisp(height01, DispCm, MaxCm);
"""

DISP_PROCEDURAL_HLSL = r"""
float3 pu = AshEnvU(WSDemote(P));
float h = AshEnvNoise(pu.xz * 2.5 + pu.y * 1.5) * 0.65 + AshEnvNoise(pu.xz * 9.0 + 3.1) * 0.35;
return AshEnvPackDisp(h, DispCm, MaxCm);
"""


# -------------------------------------------------------------------------------------------------------------
# Unreal Editor helpers (only executed inside UE 5.9 Python)

def _try_set_any(obj, prop_names, value, ctx=None, warn_if_missing=True):
    for name in prop_names:
        try:
            obj.set_editor_property(name, value)
            return name
        except Exception:
            continue
    if warn_if_missing and ctx is not None:
        ctx.warn("env_fidelity: could not set %s.%s" % (type(obj).__name__, "|".join(prop_names)))
    return None


def _safe_get_any(obj, prop_names, default=None):
    for name in prop_names:
        try:
            return obj.get_editor_property(name)
        except Exception:
            pass
        try:
            if hasattr(obj, name):
                val = getattr(obj, name)
                if not callable(val):
                    return val
        except Exception:
            pass
    return default


def _rvt_runtime_metrics(rvt, cfg: dict) -> dict:
    """Safely read URuntimeVirtualTexture properties in UE 5.9 Python (without get_tile_size/get_tile_count)."""
    raw_tc = _safe_get_any(rvt, ("tile_count",), cfg["tile_count_log2"])
    raw_ts = _safe_get_any(rvt, ("tile_size",), cfg["tile_size_offset"])
    adaptive = bool(_safe_get_any(rvt, ("adaptive", "b_adaptive"), cfg["adaptive"]))
    # BlueprintGetter `tile_count` may return either log2 (<=20) or expanded power-of-2; handle both cleanly.
    try:
        tc_int = int(raw_tc)
        actual_tiles = tc_int if tc_int > 20 and (tc_int & (tc_int - 1)) == 0 else rvt_actual_tile_count(tc_int, adaptive=adaptive)
    except Exception:
        actual_tiles = rvt_actual_tile_count(cfg["tile_count_log2"], adaptive=adaptive)
    try:
        ts_int = int(raw_ts)
        actual_tile_px = ts_int if ts_int >= 64 else rvt_actual_tile_size_px(ts_int)
    except Exception:
        actual_tile_px = rvt_actual_tile_size_px(cfg["tile_size_offset"])
    try:
        total_size_px = int(rvt.get_size())
    except Exception:
        total_size_px = actual_tiles * actual_tile_px
    try:
        page_table_sz = int(rvt.get_page_table_size())
    except Exception:
        page_table_sz = actual_tiles
    return {
        "tile_count": actual_tiles,
        "tile_size_px": actual_tile_px,
        "virtual_resolution_px": total_size_px,
        "page_table_size": page_table_sz,
        "material_type": str(_safe_get_any(rvt, ("material_type",), cfg["material_type"])),
    }


def _save_env_asset(asset):
    pkg = paths.object_path_to_package(str(asset.get_path_name()))
    if not (pkg.startswith("/Game/Ashfall/Materials/") or pkg == paths.MAP_WARD):
        raise paths.WriteRefused("env_fidelity refuses to save outside /Game/Ashfall/Materials/ or L_Ward: %s" % pkg)
    return unreal.EditorAssetLibrary.save_loaded_asset(asset, False)


def _expr_desc(expr) -> str:
    try:
        return str(expr.get_editor_property("desc") or "")
    except Exception:
        return ""


def _tag_expr(expr, role: str):
    ue.try_set(expr, "desc", "%s %s" % (ENV_NODE_TAG_PREFIX, role))
    return expr


def _is_env_expr(expr) -> bool:
    if _expr_desc(expr).startswith(ENV_NODE_TAG_PREFIX):
        return True
    if isinstance(expr, unreal.MaterialExpressionRuntimeVirtualTextureOutput):
        return True
    if isinstance(expr, unreal.MaterialExpressionRuntimeVirtualTextureSampleParameter):
        try:
            if str(expr.get_editor_property("parameter_name")) == "RVT_WardGround":
                return True
        except Exception:
            pass
    try:
        if str(expr.get_editor_property("parameter_name")) in ENV_PARAM_NAMES:
            return True
    except Exception:
        pass
    return False


def _create_tagged_expr(lib, mat, cls_name: str, x: int, y: int, role: str, **props):
    cls = getattr(unreal, cls_name)
    expr = lib.create_material_expression(mat, cls, int(x), int(y))
    if expr is None:
        raise RuntimeError("create_material_expression(%s) failed on %s" % (cls_name, mat.get_name()))
    _tag_expr(expr, role)
    for k, v in props.items():
        expr.set_editor_property(k, v)
    return expr


def _connect_any(lib, src, outs, dst, ins):
    for o in outs:
        for i in ins:
            if lib.connect_material_expressions(src, o, dst, i):
                return True
    avail_in = list(lib.get_material_expression_input_names(dst) or [])
    raise RuntimeError(
        "connect failed %s%s -> %s%s (available inputs=%s)"
        % (src.get_name(), list(outs), dst.get_name(), list(ins), avail_in)
    )


def _connect_prop(lib, src, out_name: str, prop_name: str):
    prop = ue.enum_value("MaterialProperty", prop_name)
    if not lib.connect_material_property(src, out_name or "", prop):
        raise RuntimeError("connect_material_property failed %s(%s) -> %s" % (src.get_name(), out_name, prop_name))


def _prop_input(lib, mat, prop_name: str):
    prop = ue.enum_value("MaterialProperty", prop_name)
    node = lib.get_material_property_input_node(mat, prop)
    out_name = str(lib.get_material_property_input_node_output_name(mat, prop) or "") if node is not None else ""
    return node, out_name


def _make_custom(lib, mat, code: str, inputs: list, output_type: str, outputs: tuple, x: int, y: int, role: str):
    e = _create_tagged_expr(lib, mat, "MaterialExpressionCustom", x, y, role)
    e.set_editor_property("description", "%s %s" % (ENV_NODE_TAG_PREFIX, role))
    e.set_editor_property("code", code)
    e.set_editor_property("preamble", ENV_FIDELITY_PREAMBLE)
    e.set_editor_property("output_type", ue.enum_value("CustomMaterialOutputType", output_type))

    ins = []
    for name, _node, _pin in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", unreal.Name(name))
        ins.append(ci)
    e.set_editor_property("inputs", ins)

    outs = []
    for name, t in outputs:
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", unreal.Name(name))
        co.set_editor_property("output_type", ue.enum_value("CustomMaterialOutputType", t))
        outs.append(co)
    if outs:
        e.set_editor_property("additional_outputs", outs)

    for name, node, pin in inputs:
        _connect_any(lib, node, (pin,), e, (name,))
    return e


def _find_existing_params(lib, mat) -> dict:
    """Index existing non-env-fidelity material parameter nodes by parameter_name."""
    found = {}
    for expr in (lib.get_material_expressions(mat) or []):
        if _is_env_expr(expr):
            continue
        try:
            pname = str(expr.get_editor_property("parameter_name") or "")
        except Exception:
            pname = ""
        if pname and pname not in found:
            found[pname] = expr
    return found


def _cleanup_prior_env_nodes(lib, mat, ctx):
    """Idempotently restore original MP_* links and delete prior [Ashfall.EnvFidelity] expressions."""
    exprs = list(lib.get_material_expressions(mat) or [])
    env_exprs = [e for e in exprs if _is_env_expr(e)]
    if not env_exprs:
        return 0

    # Restore original MP_BASE_COLOR / MP_NORMAL / MP_ROUGHNESS from RVT Ground Blend node if active.
    for prop_name in ("MP_BASE_COLOR", "MP_NORMAL", "MP_ROUGHNESS"):
        node, _ = _prop_input(lib, mat, prop_name)
        if node is not None and _is_env_expr(node) and "RVT Ground Blend" in _expr_desc(node):
            in_names = [str(n) for n in (lib.get_material_expression_input_names(node) or [])]
            in_nodes = list(lib.get_inputs_for_material_expression(mat, node) or [])
            in_outs = [str(o or "") for o in (lib.get_input_node_output_names_for_material_expression(node) or [])]
            links = {
                n: (src, out_n)
                for n, src, out_n in zip(in_names, in_nodes, in_outs)
                if src is not None
            }
            for in_key, target_prop in (
                ("OrigBase", "MP_BASE_COLOR"),
                ("OrigNormal", "MP_NORMAL"),
                ("OrigRough", "MP_ROUGHNESS"),
            ):
                if in_key in links:
                    src_node, src_out = links[in_key]
                    if not _is_env_expr(src_node):
                        _connect_prop(lib, src_node, src_out, target_prop)
                    else:
                        lib.disconnect_material_property(mat, ue.enum_value("MaterialProperty", target_prop))
            break

    disp_node, _ = _prop_input(lib, mat, "MP_DISPLACEMENT")
    if disp_node is not None and _is_env_expr(disp_node):
        lib.disconnect_material_property(mat, ue.enum_value("MaterialProperty", "MP_DISPLACEMENT"))

    for expr in env_exprs:
        lib.delete_material_expression(mat, expr)

    ctx.info("env_fidelity: cleaned %d prior env nodes on %s" % (len(env_exprs), mat.get_name()))
    return len(env_exprs)


def _resolve_root_material_name(mat_interface):
    cur = mat_interface
    for _ in range(16):
        if cur is None:
            return None
        if isinstance(cur, unreal.Material):
            return str(cur.get_name())
        try:
            cur = cur.get_editor_property("parent")
        except Exception:
            return None
    return None


def _ensure_rvt_asset(ctx, audit_only: bool):
    cfg = DEFAULT_RVT_CONFIG
    vram_est = estimate_rvt_vram_mib(
        tile_count_log2=cfg["tile_count_log2"],
        tile_size_offset=cfg["tile_size_offset"],
        tile_border_size=cfg["tile_border_size"],
        material_type=cfg["material_type"],
        compress_textures=cfg["compress_textures"],
        low_quality_compression=cfg["low_quality_compression"],
        adaptive=cfg["adaptive"],
    )
    if not vram_est["within_budget"]:
        raise RuntimeError("RVT VRAM estimate %.2f MiB exceeds cap %.2f MiB" % (
            vram_est["total_mib"], vram_est["budget_cap_mib"]
        ))

    rvt = ue.load(RVT_ASSET_PATH)
    existed = rvt is not None
    if audit_only:
        info = {
            "path": RVT_ASSET_PATH,
            "exists": existed,
            "vram_estimate": vram_est,
        }
        if rvt is not None:
            metrics = _rvt_runtime_metrics(rvt, cfg)
            info["current_tile_count"] = metrics["tile_count"]
            info["current_tile_size"] = metrics["tile_size_px"]
            info["current_virtual_resolution_px"] = metrics["virtual_resolution_px"]
            info["current_material_type"] = metrics["material_type"]
        return rvt, info

    if rvt is None:
        unreal.EditorAssetLibrary.make_directory(RVT_ASSET_FOLDER)
        rvt = ue.asset_tools().create_asset(
            RVT_ASSET_NAME,
            RVT_ASSET_FOLDER,
            unreal.RuntimeVirtualTexture,
            unreal.RuntimeVirtualTextureFactory(),
        )
    if rvt is None:
        raise RuntimeError("failed to create or load %s" % RVT_ASSET_PATH)

    _try_set_any(rvt, ("tile_count",), int(cfg["tile_count_log2"]), ctx)
    _try_set_any(rvt, ("tile_size",), int(cfg["tile_size_offset"]), ctx)
    _try_set_any(rvt, ("tile_border_size",), int(cfg["tile_border_size"]), ctx)
    _try_set_any(
        rvt,
        ("material_type",),
        ue.enum_value(
            "RuntimeVirtualTextureMaterialType",
            "BASE_COLOR_NORMAL_SPECULAR",
            "BASECOLOR_NORMAL_SPECULAR",
            "BASE_COLOR_NORMAL_ROUGHNESS",
            "BASECOLOR_NORMAL_ROUGHNESS",
        ),
        ctx,
    )
    _try_set_any(rvt, ("compress_textures", "b_compress_textures"), bool(cfg["compress_textures"]), ctx)
    _try_set_any(rvt, ("use_low_quality_compression", "b_use_low_quality_compression"), bool(cfg["low_quality_compression"]), ctx, warn_if_missing=False)
    _try_set_any(rvt, ("clear_textures", "b_clear_textures"), bool(cfg["clear_textures"]), ctx, warn_if_missing=False)
    _try_set_any(rvt, ("single_physical_space", "b_single_physical_space"), bool(cfg["single_physical_space"]), ctx, warn_if_missing=False)
    _try_set_any(rvt, ("private_space", "b_private_space"), bool(cfg["private_space"]), ctx, warn_if_missing=False)
    _try_set_any(rvt, ("adaptive", "b_adaptive"), bool(cfg["adaptive"]), ctx, warn_if_missing=False)
    _try_set_any(rvt, ("continuous_update", "b_continuous_update"), bool(cfg["continuous_update"]), ctx, warn_if_missing=False)
    _try_set_any(rvt, ("remove_low_mips",), int(cfg["remove_low_mips"]), ctx, warn_if_missing=False)

    _save_env_asset(rvt)
    metrics = _rvt_runtime_metrics(rvt, cfg)
    ctx.info(
        "env_fidelity: RVT ready %s (%dx%d px tiles=%d, est=%.2f MiB)"
        % (RVT_ASSET_PATH, metrics["tile_size_px"], metrics["tile_size_px"], metrics["tile_count"], vram_est["total_mib"])
    )
    return rvt, {
        "path": RVT_ASSET_PATH,
        "exists": True,
        "created": not existed,
        "tile_count": metrics["tile_count"],
        "tile_size_px": metrics["tile_size_px"],
        "virtual_resolution_px": metrics["virtual_resolution_px"],
        "material_type": metrics["material_type"],
        "vram_estimate": vram_est,
    }


def _scan_level_ground_primitives(rvt, audit_only: bool, ctx):
    """Find terrain/ground primitive components, collect bounds, and optionally attach RVT_WardGround."""
    writer_primitives = []
    primitive_bounds = []
    already_attached = 0
    newly_attached = 0
    dirty = False

    always_pass = None
    if not audit_only:
        always_pass = ue.enum_value("RuntimeVirtualTextureMainPassType", "ALWAYS")

    for actor in ue.all_actors():
        comps = list(actor.get_components_by_class(unreal.MeshComponent) or [])
        if not comps:
            continue
        matched_actor = False
        for comp in comps:
            try:
                if bool(comp.get_editor_property("hidden_in_game")):
                    continue
            except Exception:
                pass
            mats = list(comp.get_materials() or [])
            root_names = {_resolve_root_material_name(m) for m in mats}
            if not (root_names & set(RVT_WRITER_MASTERS)):
                continue
            matched_actor = True
            writer_primitives.append((actor, comp, sorted(n for n in root_names if n in RVT_WRITER_MASTERS)))

            cur_rvts = list(comp.get_editor_property("runtime_virtual_textures") or [])
            has_rvt = rvt is not None and any(r == rvt for r in cur_rvts)
            if has_rvt:
                already_attached += 1
            elif not audit_only and rvt is not None:
                cur_rvts.append(rvt)
                comp.set_editor_property("runtime_virtual_textures", cur_rvts)
                if always_pass is not None:
                    ue.try_set(comp, "virtual_texture_render_pass_type", always_pass, ctx)
                actor.modify()
                newly_attached += 1
                dirty = True

        if matched_actor:
            try:
                orig, ext = actor.get_actor_bounds(False)
                primitive_bounds.append(((orig.x, orig.y, orig.z), (ext.x, ext.y, ext.z)))
            except Exception:
                pass

    return {
        "writer_primitive_count": len(writer_primitives),
        "already_attached": already_attached,
        "newly_attached": newly_attached,
        "primitive_bounds": primitive_bounds,
        "dirty": dirty,
    }


def _ensure_rvt_volume(ctx, rvt, bounds_dict: dict, audit_only: bool):
    existing = []
    for a in ue.all_actors():
        if isinstance(a, unreal.RuntimeVirtualTextureVolume):
            if a.actor_has_tag(RVT_VOLUME_TAG) or str(a.get_actor_label()) == RVT_VOLUME_LABEL:
                existing.append(a)

    if audit_only:
        return {
            "exists": len(existing) > 0,
            "count": len(existing),
            "target_bounds": bounds_dict,
        }, False

    if existing:
        vol = existing[0]
        changed = False
        if len(existing) > 1:
            ue.actors().destroy_actors(existing[1:])
            ctx.info("env_fidelity: removed %d duplicate RVT volumes" % (len(existing) - 1))
            changed = True
    else:
        vol = ue.actors().spawn_actor_from_class(
            unreal.RuntimeVirtualTextureVolume,
            unreal.Vector(*bounds_dict["location_cm"]),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        if vol is None:
            raise RuntimeError("failed to spawn ARuntimeVirtualTextureVolume")
        changed = True

    cur_loc = vol.get_actor_location()
    cur_scale = vol.get_actor_scale3d()
    want_loc = bounds_dict["location_cm"]
    want_scale = bounds_dict["scale_cm"]
    if (
        abs(float(cur_loc.x) - want_loc[0]) > 0.5
        or abs(float(cur_loc.y) - want_loc[1]) > 0.5
        or abs(float(cur_loc.z) - want_loc[2]) > 0.5
        or abs(float(cur_scale.x) - want_scale[0]) > 0.5
        or abs(float(cur_scale.y) - want_scale[1]) > 0.5
        or abs(float(cur_scale.z) - want_scale[2]) > 0.5
    ):
        changed = True

    vol.set_actor_label(RVT_VOLUME_LABEL)
    vol.set_editor_property("tags", [unreal.Name(RVT_VOLUME_TAG)])
    vol.set_folder_path(unreal.Name(RVT_VOLUME_FOLDER))
    vol.set_actor_location(unreal.Vector(*want_loc), False, False)
    vol.set_actor_rotation(unreal.Rotator(0.0, 0.0, 0.0), False)
    vol.set_actor_scale3d(unreal.Vector(*want_scale))

    vtc = vol.get_editor_property("virtual_texture_component")
    if vtc is None:
        vtc = vol.get_component_by_class(unreal.RuntimeVirtualTextureComponent)
    if vtc is None:
        raise RuntimeError("RuntimeVirtualTextureVolume missing VirtualTextureComponent")
    if vtc.get_editor_property("virtual_texture") != rvt:
        vtc.set_editor_property("virtual_texture", rvt)
        changed = True
    _try_set_any(vtc, ("enable_for_nanite_only", "b_enable_for_nanite_only"), False, ctx, warn_if_missing=False)
    _try_set_any(vtc, ("hide_primitives", "b_hide_primitives"), False, ctx, warn_if_missing=False)
    if changed:
        vol.modify()

    ctx.info(
        "env_fidelity: RVT volume ready loc=%s scale=%s texel=%.2f cm (changed=%s)"
        % (bounds_dict["location_cm"], bounds_dict["scale_cm"], bounds_dict["texel_size_cm"], changed)
    )
    return {
        "exists": True,
        "created": len(existing) == 0,
        "changed": changed,
        "label": RVT_VOLUME_LABEL,
        "tag": RVT_VOLUME_TAG,
        "folder": RVT_VOLUME_FOLDER,
        "bounds": bounds_dict,
    }, changed


def _wire_rvt_writer(lib, mat, orig_base, orig_normal, orig_rough, ctx):
    rvt_out = _create_tagged_expr(lib, mat, "MaterialExpressionRuntimeVirtualTextureOutput", 480, 420, "RVT Output")
    _connect_any(lib, orig_base[0], (orig_base[1],), rvt_out, ("BaseColor", "Base Color"))
    if orig_normal[0] is not None:
        _connect_any(lib, orig_normal[0], (orig_normal[1],), rvt_out, ("Normal",))
    if orig_rough[0] is not None:
        _connect_any(lib, orig_rough[0], (orig_rough[1],), rvt_out, ("Roughness",))

    spec_c = _create_tagged_expr(lib, mat, "MaterialExpressionConstant", 240, 520, "RVT Specular", r=0.5)
    opac_c = _create_tagged_expr(lib, mat, "MaterialExpressionConstant", 240, 580, "RVT Opacity", r=1.0)
    wp = _create_tagged_expr(lib, mat, "MaterialExpressionWorldPosition", 100, 650, "RVT WorldPos")
    wp_z = _create_tagged_expr(
        lib, mat, "MaterialExpressionComponentMask", 280, 650, "RVT WorldHeightZ",
        r=False, g=False, b=True, a=False,
    )
    _connect_any(lib, wp, ("",), wp_z, ("", "Input"))
    _connect_any(lib, spec_c, ("",), rvt_out, ("Specular",))
    _connect_any(lib, opac_c, ("",), rvt_out, ("Opacity",))
    _connect_any(lib, wp_z, ("",), rvt_out, ("WorldHeight", "World Height"))
    ctx.info("env_fidelity: wired RuntimeVirtualTextureOutput on %s" % mat.get_name())


def _wire_rvt_sampler(lib, mat, rvt, orig_base, orig_normal, orig_rough, is_paving: bool, ctx):
    if orig_normal[0] is None:
        tangent = bool(mat.get_editor_property("tangent_space_normal"))
        if tangent:
            orig_normal = (_create_tagged_expr(
                lib, mat, "MaterialExpressionConstant3Vector", 120, 260, "Fallback TangentNormal",
                constant=unreal.LinearColor(0.0, 0.0, 1.0, 1.0),
            ), "")
        else:
            orig_normal = (_create_tagged_expr(lib, mat, "MaterialExpressionVertexNormalWS", 120, 260, "Fallback WorldNormal"), "")
    if orig_rough[0] is None:
        orig_rough = (_create_tagged_expr(lib, mat, "MaterialExpressionConstant", 120, 340, "Fallback Rough", r=0.8), "")

    rvt_sample = _create_tagged_expr(
        lib, mat, "MaterialExpressionRuntimeVirtualTextureSampleParameter", 140, 460, "RVT Sample Param"
    )
    rvt_sample.set_editor_property("parameter_name", unreal.Name("RVT_WardGround"))
    rvt_sample.set_editor_property("virtual_texture", rvt)
    rvt_mat_type = _safe_get_any(rvt, ("material_type",), None)
    if rvt_mat_type is not None:
        _try_set_any(rvt_sample, ("material_type",), rvt_mat_type, ctx, warn_if_missing=False)
    single_ps = bool(_safe_get_any(rvt, ("single_physical_space", "b_single_physical_space"), DEFAULT_RVT_CONFIG["single_physical_space"]))
    adaptive = bool(_safe_get_any(rvt, ("adaptive", "b_adaptive"), DEFAULT_RVT_CONFIG["adaptive"]))
    _try_set_any(rvt_sample, ("single_physical_space", "b_single_physical_space"), single_ps, ctx, warn_if_missing=False)
    _try_set_any(rvt_sample, ("adaptive", "b_adaptive"), adaptive, ctx, warn_if_missing=False)
    try:
        addr_mode = ue.enum_value("RuntimeVirtualTextureTextureAddressMode", "RVTTA_CLAMP", "CLAMP")
        _try_set_any(rvt_sample, ("texture_address_mode",), addr_mode, ctx, warn_if_missing=False)
    except Exception:
        pass

    tangent_space = bool(mat.get_editor_property("tangent_space_normal"))
    if tangent_space:
        xform = _create_tagged_expr(lib, mat, "MaterialExpressionTransform", 360, 560, "RVT Normal World->Tangent")
        xform.set_editor_property("transform_source_type", ue.enum_value("MaterialVectorCoordTransformSource", "TRANSFORMSOURCE_WORLD"))
        xform.set_editor_property("transform_type", ue.enum_value("MaterialVectorCoordTransform", "TRANSFORM_TANGENT"))
        _connect_any(lib, rvt_sample, ("Normal",), xform, ("", "Input"))
        rvt_norm_src = (xform, "")
    else:
        rvt_norm_src = (rvt_sample, "Normal")

    wp = _create_tagged_expr(lib, mat, "MaterialExpressionWorldPosition", 140, 680, "RVT Blend WorldPos")
    vnorm = _create_tagged_expr(lib, mat, "MaterialExpressionVertexNormalWS", 140, 760, "RVT Blend VertexNormalWS")
    h_cm, strength = clamp_rvt_blend_params(RVT_BLEND_DEFAULTS["height_cm"], RVT_BLEND_DEFAULTS["strength"])
    p_height = _create_tagged_expr(
        lib, mat, "MaterialExpressionScalarParameter", 140, 840, "RVTBlendHeightCm",
        parameter_name=unreal.Name("RVTBlendHeightCm"), default_value=h_cm,
    )
    p_strength = _create_tagged_expr(
        lib, mat, "MaterialExpressionScalarParameter", 140, 910, "RVTBlendStrength",
        parameter_name=unreal.Name("RVTBlendStrength"), default_value=strength,
    )
    p_dust = _create_tagged_expr(
        lib, mat, "MaterialExpressionVectorParameter", 140, 980, "RVTFallbackDustColor",
        parameter_name=unreal.Name("RVTFallbackDustColor"),
        default_value=unreal.LinearColor(*RVT_BLEND_DEFAULTS["fallback_dust_rgba"]),
    )
    c_paving = _create_tagged_expr(
        lib, mat, "MaterialExpressionConstant", 140, 1070, "RVT IsPaving", r=1.0 if is_paving else 0.0
    )

    blend = _make_custom(
        lib,
        mat,
        RVT_BLEND_HLSL,
        [
            ("OrigBase", orig_base[0], orig_base[1]),
            ("OrigNormal", orig_normal[0], orig_normal[1]),
            ("OrigRough", orig_rough[0], orig_rough[1]),
            ("RvtBase", rvt_sample, "BaseColor"),
            ("RvtNormal", rvt_norm_src[0], rvt_norm_src[1]),
            ("RvtRough", rvt_sample, "Roughness"),
            ("P", wp, ""),
            ("Nws", vnorm, ""),
            ("BlendHeightCm", p_height, ""),
            ("BlendStrength", p_strength, ""),
            ("FallbackDust", p_dust, "RGBA"),
            ("IsPaving", c_paving, ""),
        ],
        output_type="CMOT_FLOAT3",
        outputs=(("NormalOut", "CMOT_FLOAT3"), ("RoughOut", "CMOT_FLOAT1")),
        x=560,
        y=520,
        role="RVT Ground Blend",
    )

    _connect_prop(lib, blend, "", "MP_BASE_COLOR")
    _connect_prop(lib, blend, "NormalOut", "MP_NORMAL")
    _connect_prop(lib, blend, "RoughOut", "MP_ROUGHNESS")
    ctx.info("env_fidelity: wired RVT sampler + 0..%.0f cm blend on %s" % (h_cm, mat.get_name()))


def _wire_nanite_displacement(lib, mat, existing_params: dict, ctx) -> dict:
    name = mat.get_name()
    disp_cfg = validate_displacement_config(name)

    tess_prop = _try_set_any(mat, ("enable_tessellation", "b_enable_tessellation", "bEnableTessellation"), True, ctx, warn_if_missing=False)
    if tess_prop is None:
        ctx.info("env_fidelity: %s enable_tessellation property not exposed to Python; relying on MP_DISPLACEMENT + DisplacementScaling" % name)
    _try_set_any(mat, ("enable_displacement_fade", "b_enable_displacement_fade", "bEnableDisplacementFade"), True, ctx, warn_if_missing=False)

    if hasattr(unreal, "DisplacementScaling"):
        ds = unreal.DisplacementScaling()
        ds.set_editor_property("magnitude", float(disp_cfg["max_cm"]))
        ds.set_editor_property("center", float(disp_cfg["center"]))
        ue.try_set(mat, "displacement_scaling", ds, ctx)
    if hasattr(unreal, "DisplacementFadeRange"):
        dfr = unreal.DisplacementFadeRange()
        dfr.set_editor_property("start_size_pixels", float(disp_cfg["start_fade_px"]))
        dfr.set_editor_property("end_size_pixels", float(disp_cfg["end_fade_px"]))
        ue.try_set(mat, "displacement_fade_range", dfr, ctx)

    wp = _create_tagged_expr(lib, mat, "MaterialExpressionWorldPosition", 220, 1180, "Disp WorldPos")
    p_disp = _create_tagged_expr(
        lib, mat, "MaterialExpressionScalarParameter", 220, 1260, "NaniteDisplacementCm",
        parameter_name=unreal.Name("NaniteDisplacementCm"), default_value=disp_cfg["displacement_cm"],
    )
    c_max = _create_tagged_expr(
        lib, mat, "MaterialExpressionConstant", 220, 1340, "Disp MaxCm", r=disp_cfg["max_cm"]
    )

    inputs = [("P", wp, ""), ("DispCm", p_disp, ""), ("MaxCm", c_max, "")]
    code = DISP_PROCEDURAL_HLSL
    mode = "procedural"

    if name == "M_WardTerrain" and "RockTex" in existing_params and "TerA" in existing_params:
        inputs.extend([("Rock", existing_params["RockTex"], ""), ("TerA", existing_params["TerA"], "RGBA")])
        code = DISP_TERRAIN_HLSL
        mode = "terrain_rock_sample_level"
    elif name == "M_WardBermsGround" and "AH0Tex" in existing_params:
        inputs.append(("AH0", existing_params["AH0Tex"], ""))
        code = DISP_BERMS_HLSL
        mode = "berms_layer_height_sample_level"
    elif name == "M_WardPaving" and all(k in existing_params for k in ("PavingMaskTex", "BaseColorTex", "PavA", "PavB")):
        inputs.extend([
            ("MaskMap", existing_params["PavingMaskTex"], ""),
            ("BaseMap", existing_params["BaseColorTex"], ""),
            ("PavA", existing_params["PavA"], "RGBA"),
            ("PavB", existing_params["PavB"], "RGBA"),
        ])
        code = DISP_PAVING_HLSL
        mode = "paving_flagstone_sample_level"
    elif name == "M_WardMasonry" and "BaseColorTex" in existing_params:
        inputs.append(("BaseRgb", existing_params["BaseColorTex"], "RGB"))
        code = DISP_MASONRY_HLSL
        mode = "masonry_base_contrast"

    disp_node = _make_custom(
        lib,
        mat,
        code,
        inputs,
        output_type="CMOT_FLOAT1",
        outputs=(),
        x=560,
        y=1220,
        role="Nanite Displacement",
    )
    _connect_prop(lib, disp_node, "", "MP_DISPLACEMENT")
    ctx.info("env_fidelity: wired Nanite displacement %.2f cm (%s) on %s" % (disp_cfg["displacement_cm"], mode, name))
    return {"config": disp_cfg, "mode": mode}


def _compile_and_validate(lib, mat, ctx) -> list:
    compile_errors = []
    try:
        ret = lib.recompile_material(mat)
        if ret:
            compile_errors.extend(str(e) for e in ret)
    except Exception as e:
        if "no renderer" in str(e).lower():
            ctx.info("env_fidelity: %s saved uncompiled (no RHI)" % mat.get_name())
        else:
            compile_errors.append(str(e))
    try:
        err_exprs = list(lib.get_material_error_expressions(mat) or [])
        for expr in err_exprs:
            compile_errors.append("error_expression:%s" % (expr.get_name() if expr is not None else "material"))
    except Exception as e:
        if "no renderer" not in str(e).lower():
            compile_errors.append(str(e))
    return compile_errors


def _audit_master(lib, mat) -> dict:
    name = mat.get_name()
    bm = str(mat.get_editor_property("blend_mode"))
    pm = mat.get_editor_property("phys_material")
    exprs = list(lib.get_material_expressions(mat) or [])
    has_rvt_out = any(isinstance(e, unreal.MaterialExpressionRuntimeVirtualTextureOutput) for e in exprs)
    has_rvt_sample = any(isinstance(e, unreal.MaterialExpressionRuntimeVirtualTextureSampleParameter) for e in exprs)
    disp_node, _ = _prop_input(lib, mat, "MP_DISPLACEMENT")
    tess = bool(_safe_get_any(mat, ("enable_tessellation", "b_enable_tessellation", "bEnableTessellation"), disp_node is not None))
    return {
        "name": name,
        "blend_mode": bm,
        "eligible": is_displacement_eligible(bm, name),
        "phys_material": pm.get_path_name() if pm is not None else None,
        "enable_tessellation": tess,
        "has_displacement_pin": disp_node is not None,
        "has_rvt_output": has_rvt_out,
        "has_rvt_sample": has_rvt_sample,
        "expression_count": len(exprs),
    }


def _process_master(lib, mat, rvt, ctx, audit_only: bool, errors_out: list) -> dict:
    name = mat.get_name()
    if audit_only:
        return _audit_master(lib, mat)

    bm = str(mat.get_editor_property("blend_mode"))
    if not is_displacement_eligible(bm, name):
        msg = "material %s ineligible (blend_mode=%s)" % (name, bm)
        ctx.error("env_fidelity: %s" % msg)
        errors_out.append(msg)
        return _audit_master(lib, mat)

    old_pm = mat.get_editor_property("phys_material")
    _cleanup_prior_env_nodes(lib, mat, ctx)

    orig_base = _prop_input(lib, mat, "MP_BASE_COLOR")
    if orig_base[0] is None:
        msg = "material %s has no MP_BASE_COLOR input" % name
        ctx.error("env_fidelity: %s" % msg)
        errors_out.append(msg)
        return _audit_master(lib, mat)
    orig_normal = _prop_input(lib, mat, "MP_NORMAL")
    orig_rough = _prop_input(lib, mat, "MP_ROUGHNESS")
    existing_params = _find_existing_params(lib, mat)

    if is_rvt_writer_master(name):
        _wire_rvt_writer(lib, mat, orig_base, orig_normal, orig_rough, ctx)
    elif is_rvt_sampler_master(name) and rvt is not None:
        _wire_rvt_sampler(lib, mat, rvt, orig_base, orig_normal, orig_rough, is_paving=(name == "M_WardPaving"), ctx=ctx)

    disp_info = _wire_nanite_displacement(lib, mat, existing_params, ctx)

    if old_pm is not None:
        ue.try_set(mat, "phys_material", old_pm, ctx)
    for usage in ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"):
        try:
            lib.set_material_usage(mat, ue.enum_value("MaterialUsage", usage))
        except Exception as e:
            ctx.warn("env_fidelity: %s usage %s: %s" % (name, usage, e))

    compile_errs = _compile_and_validate(lib, mat, ctx)
    if compile_errs:
        msg = "material %s failed compile validation: %s" % (name, compile_errs)
        ctx.error("env_fidelity: %s" % msg)
        errors_out.append(msg)
        return dict(_audit_master(lib, mat), saved=False, compile_errors=compile_errs, displacement=disp_info)

    _save_env_asset(mat)
    info = _audit_master(lib, mat)
    info.update({"saved": True, "compile_errors": [], "displacement": disp_info})
    return info


def run(ctx, opts, scene=None):
    """Entry point invoked by `run_pass.py`."""
    if unreal is None:
        raise RuntimeError("env_fidelity.run requires Unreal Editor Python environment")

    audit_only = os.environ.get("ASHFALL_ENV_AUDIT_ONLY", "").strip().lower() in ("1", "true", "yes")
    errors = []

    rvt, rvt_info = _ensure_rvt_asset(ctx, audit_only=audit_only)
    ue.open_or_create_level(paths.MAP_WARD)

    prim_scan = _scan_level_ground_primitives(rvt, audit_only=audit_only, ctx=ctx)
    vram_res_px = int(rvt_info.get("vram_estimate", {}).get("virtual_resolution_px", 65536))
    bounds_dict = compute_rvt_volume_bounds(
        prim_scan["primitive_bounds"],
        virtual_resolution_px=vram_res_px,
    )
    vol_info, vol_dirty = _ensure_rvt_volume(ctx, rvt, bounds_dict, audit_only=audit_only)

    lib = ue.mel()
    materials_info = {}
    for master_name in DISPLACEMENT_MASTERS:
        mat_path = paths.master_path(master_name)
        mat = ue.load(mat_path)
        if mat is None:
            msg = "missing master material %s" % mat_path
            ctx.error("env_fidelity: %s" % msg)
            errors.append(msg)
            continue
        materials_info[master_name] = _process_master(lib, mat, rvt, ctx, audit_only=audit_only, errors_out=errors)

    level_saved = False
    if not audit_only and (prim_scan["dirty"] or vol_dirty):
        ue.save_level()
        level_saved = True

    ue.gc()
    primitives_info = {
        "writer_primitive_count": prim_scan["writer_primitive_count"],
        "already_attached": prim_scan["already_attached"],
        "newly_attached": prim_scan["newly_attached"],
        "level_saved": level_saved,
    }
    report = build_env_fidelity_report(
        audit_only=audit_only,
        rvt_info=rvt_info,
        volume_info=vol_info,
        materials_info=materials_info,
        primitives_info=primitives_info,
        errors=errors,
    )
    ctx.write_json("env-fidelity-report.json", report)
    ctx.info(
        "env_fidelity: audit=%s rvt_vram=%.2fMiB writers=%d(+%d attached) errors=%d"
        % (
            audit_only,
            rvt_info["vram_estimate"]["total_mib"],
            prim_scan["writer_primitive_count"],
            prim_scan["newly_attached"],
            len(errors),
        )
    )
    return report
