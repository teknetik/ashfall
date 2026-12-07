"""Step `living-city`: Smart Object slot placement + Wind-Reactive Cloth (`M_WardClothWind`) on L_Ward.umap.

Supports ASHFALL_LIVING_AUDIT_ONLY=1 to audit L_Ward.umap without modifying assets or saving the level.
Invoked via run_pass.py:
  run(ctx, opts, scene=None)
"""
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths, world_optimize as WO  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import build_materials as BM, import_textures, look_masters as LM, ue  # noqa: E402
except ImportError:  # plain python3 unit tests
    unreal = None
    BM = None
    import_textures = None
    LM = None
    ue = None


SMART_SLOT_TAG = "Ashfall.SmartSlot"
LIVING_CITY_TAG = "ashfall.living_city"
CLOTH_WIND_MASTER = paths.MASTERS + "/M_WardClothWind"
CLOTH_WIND_MASKED_MASTER = paths.MASTERS + "/M_WardClothWind_Masked"
CLOTH_INSTANCES_FOLDER = paths.MATERIALS + "/Cloth"

MAX_SMART_SLOTS = 45
MIN_SLOT_SPACING_CM = 260.0
DEFAULT_CLOTH_AMPLITUDE = 7.5
DEFAULT_CLOTH_FREQUENCY = 1.9

# Visible plaza/landmark hubs in Unreal cm (x_cm, y_cm, radius_cm) prioritized before general Core fill.
PRIORITY_LANDMARK_HUBS_CM = (
    ("EastGate", -5100.0, 600.0, 2400.0),
    ("HillTree", -80.0, -20.0, 2000.0),
)
PRIORITY_SLOT_BUCKETS = ("EastGate", "HillTree", "Core", "Karaveen", "Works")

ACTIVITY_DEFAULT_DURATION = {
    "CookfireWarm": 22.0,
    "MarketBrowse": 18.0,
    "RailingLean": 16.0,
    "AwningShelter": 26.0,
}

ACTIVITY_WEATHER_PRIORITY = {
    "CookfireWarm": 1.15,
    "MarketBrowse": 1.0,
    "RailingLean": 0.9,
    "AwningShelter": 1.5,
}

# Pure HLSL WorldPositionOffset cloth flutter driven by MPC_Ward.Wind (xyz = direction, w = strength).
# PinMode < 0.5 (tensioned shade sails / canopies): planar UV0 sits in [0.03, 0.97], so remapping (UV0 - 0.04) / 0.92
# locks outer perimeter seams against SS_*_Hem_LOD0 and SS_*_Corners_LOD0 at 0.0 while only the belly gently billows.
# PinMode >= 0.5 (banners): UV0.y=0 header pinned.
CLOTH_WIND_HLSL = r"""
float3 p = WSDemote(P);
float3 dir = W.xyz;
float dirLen = length(dir);
dir = dirLen > 1e-4 ? (dir / dirLen) : float3(1.0, 0.0, 0.0);
float windMag = max(clamp(W.w, 0.0, 3.5), 0.45);
float u = saturate((UV0.x - 0.04) / 0.92);
float v = saturate((UV0.y - 0.04) / 0.92);
float interior = sin(3.14159265 * u) * sin(3.14159265 * v);
float canopyMask = pow(saturate(interior), 1.45);
float bannerMask = pow(smoothstep(saturate(AnchorMin), 1.0, saturate(UV0.y)), 1.5);
float freeMask = (PinMode > 0.5) ? bannerMask : canopyMask;
float phase1 = dot(p.xy, dir.xy) * 0.025 + dot(p, float3(0.011, 0.015, 0.013));
float phase2 = dot(p.xy, float2(-dir.y, dir.x)) * 0.040 - T * Freq * 1.15;
float billow = sin(T * Freq + phase1) * 0.65 + sin(T * Freq * 1.85 + phase1 * 1.4 + phase2) * 0.35;
float ripple = sin(T * (Freq * 2.4) + dot(p, float3(0.07, 0.09, 0.06))) * 0.20;
float3 perp = float3(-dir.y, dir.x, 0.0);
float3 offset = (PinMode > 0.5)
    ? (dir * (0.40 + 0.60 * billow) + perp * ripple + float3(0.0, 0.0, 0.20 * billow)) * (Amp * windMag * freeMask)
    : (float3(0.0, 0.0, 0.85 * billow) + dir * (0.25 * billow + 0.15 * ripple) + perp * (0.15 * ripple)) * (Amp * windMag * freeMask);
return clamp(offset, float3(-10.0, -10.0, -10.0), float3(10.0, 10.0, 10.0));
"""

_SLOT_EXCLUDE_KEYWORDS = (
    "collider",
    "col_",
    "col ",
    "navlink",
    "nav_",
    "trigger",
    "decal",
    "ashfall_ism_batch",
    "ashfall.smartslot",
    "smartslot",
    "vehicle",
    "droid",
    "ashfallperson",
    "door",
)

_COOKFIRE_KEYWORDS = (
    "cookfire",
    "cook_fire",
    "brazier",
    "hearth",
    "firepit",
    "fire_pit",
    "firebowl",
    "fire_bowl",
    "firepot",
    "fire_pot",
    "campfire",
    "charcoal",
    "stove",
    "burn_barrel",
    "fire_barrel",
)

_AWNING_KEYWORDS = (
    "awning",
    "canopy",
    "tarp",
    "tent",
    "pergola",
    "gazebo",
    "sunshade",
    "shadecloth",
    "shade_sail",
    "shade sail",
    "shadesail",
    "marque",
    "pavilion",
    "overhang_cloth",
)

_MARKET_KEYWORDS = (
    "stall",
    "market",
    "counter",
    "kiosk",
    "booth",
    "vendor",
    "merchant",
    "display_table",
    "shop_table",
)

_RAILING_KEYWORDS = (
    "railing",
    "balustrade",
    "guardrail",
    "handrail",
    "bench",
    "parapet",
    "seating",
)

_CLOTH_INCLUDE_KEYWORDS = (
    "awning",
    "tarp",
    "cloth",
    "canopy",
    "fabric",
    "banner",
    "flag",
    "tent",
    "curtain",
    "drape",
    "sail",
    "sunshade",
    "shadecloth",
    "marque",
    "rag",
)

_CLOTH_RIGID_EXCLUDE_KEYWORDS = (
    "pole",
    "post",
    "pillar",
    "frame",
    "rod",
    "beam",
    "strut",
    "cable",
    "wire",
    "cord",
    "rope",
    "string",
    "festoon",
    "bulb",
    "lamp",
    "light",
    "lantern",
    "socket",
    "fixture",
    "ballast",
    "footing",
    "anchor",
    "hook",
    "ring",
    "bracket",
    "hem",
    "metal",
    "steel",
    "iron",
    "wood",
    "stone",
    "concrete",
    "glass",
    "emissive",
    "glow",
    "cam_",
    "matineecam",
    "worldgridmaterial",
)

_CLOTH_EXCLUDE_KEYWORDS = (
    "tree",
    "foliage",
    "leaf",
    "leaves",
    "palm",
    "bush",
    "shrub",
    "grass",
    "m_wardfoliage",
    "m_wardterrain",
    "m_wardpaving",
    "m_wardwindow",
    "m_warddecal",
    "m_wardcharacter",
    "m_wardbermsground",
    "m_wardclothwind",
    "collider",
    "col_",
    "col ",
) + _CLOTH_RIGID_EXCLUDE_KEYWORDS

# Exact Unity-verified pure-fabric StaticMesh basenames -> geo kind ('canopy' or 'banner').
# Any other hashed SM_<32hex>_* asset is strictly excluded so poles, hems, corners, festoon cables, and bulbs stay rigid.
VERIFIED_PORTED_CLOTH_MESHES = {
    "sm_f0f1a28e7c8db9fddbaf00fa10c8ce9b_1552570120038216359": "canopy",  # SS_Courtyard_Fabric_LOD0
    "sm_45e268103439ad007b053a8a6ed42f57_442682905463663473": "canopy",   # SS_Courtyard_Fabric_LOD1 (shadow proxy)
    "sm_440ffc4b31f074fe8868b64a9642ad7a_n8229821233729612258": "canopy", # SS_Lattice_Fabric_LOD0
    "sm_60dac5c690804bbb1b68313465b1c953_7721838037634511982": "canopy",  # SS_Lattice_Fabric_LOD1 (shadow proxy)
    "sm_aca204120c56468b18793d8b7185c3da_n2284069236673305917": "canopy", # SS_Market_Fabric_LOD0
    "sm_97997a1d4867fcaadaee7cf13dabd46d_n8842271417702067832": "canopy", # SS_Market_Fabric_LOD1 (shadow proxy)
    "sm_4e549366052d4e480b6be1749c0ba898_n883695078818834052": "canopy",  # SS_Apron_Fabric_LOD0
    "sm_972d0352dd2f4e787af7df5392d8d29e_n7767613046607958711": "canopy", # SS_Apron_Fabric_LOD1 (shadow proxy)
    "sm_0bb51a764b9cbf8998b1cd5b2c344142_n6904289267259519181": "banner", # VH_Banner_LOD0
}

_HASHED_PORTED_MESH_RE = re.compile(r"^sm_[0-9a-f]{32}_", re.IGNORECASE)
_BAD_ASSET_CHARS = re.compile(r"[^A-Za-z0-9_]")


def verified_ported_cloth_kind(mesh_path: str) -> str | None:
    """Return verified geo kind ('canopy' or 'banner') if mesh_path matches an inspected pure-fabric SM asset."""
    leaf = str(mesh_path or "").split(".")[0].rsplit("/", 1)[-1].lower()
    return VERIFIED_PORTED_CLOTH_MESHES.get(leaf)


def original_cloth_source_path(cloth_mat_path: str) -> str:
    """Map a generated Cloth/*_ClothWind material path back to its rigid source material path."""
    clean = str(cloth_mat_path or "").split(".")[0]
    lower = clean.lower()
    if "matineecam_mat_clothwind" in lower:
        return "/Engine/EditorMaterials/MatineeCam_mat"
    if "worldgridmaterial_clothwind" in lower:
        return "/Engine/EngineMaterials/WorldGridMaterial"
    leaf = clean.rsplit("/", 1)[-1]
    if leaf.endswith("_ClothWind"):
        orig_leaf = leaf[: -len("_ClothWind")]
        if lower.startswith((CLOTH_INSTANCES_FOLDER + "/").lower()):
            return f"{paths.MATERIALS}/{orig_leaf}"
    return ""


def classify_cloth_geometry(bounds_extent_cm) -> str | None:
    """Classify StaticMesh full world extents (ex, ey, ez) cm into 'canopy', 'banner', or None."""
    if not bounds_extent_cm or len(bounds_extent_cm) < 3:
        return None
    ex = abs(float(bounds_extent_cm[0]))
    ey = abs(float(bounds_extent_cm[1]))
    ez = abs(float(bounds_extent_cm[2]))
    min_xy = min(ex, ey)
    max_xy = max(ex, ey)
    if min_xy >= 120.0 and max_xy >= 140.0 and ez <= max_xy * 0.70:
        return "canopy"
    if min_xy <= 25.0 and max_xy >= 70.0 and ez >= 90.0:
        return "banner"
    return None


def classify_smart_slot_candidate(label: str, mesh_path: str = "", tags=(), bounds_extent_cm=(0.0, 0.0, 0.0)):
    """Classify a level prop into EAshfallSmartActivity name or None."""
    tag_text = " ".join(str(t) for t in (tags or ()))
    hay = f"{label or ''} {mesh_path or ''} {tag_text}".lower()
    if any(k in hay for k in _SLOT_EXCLUDE_KEYWORDS):
        return None
    if any(k in hay for k in ("tree", "foliage", "palm", "bush", "shrub")):
        return None

    max_horiz = max(float(bounds_extent_cm[0]), float(bounds_extent_cm[1]))
    if any(k in hay for k in _COOKFIRE_KEYWORDS):
        return "CookfireWarm"
    if any(k in hay for k in _AWNING_KEYWORDS):
        if max_horiz > 0.0 and max_horiz < 110.0:
            return None
        return "AwningShelter"
    if any(k in hay for k in _MARKET_KEYWORDS):
        return "MarketBrowse"
    if any(k in hay for k in _RAILING_KEYWORDS):
        if max_horiz > 0.0 and max_horiz < 70.0:
            return None
        return "RailingLean"
    return None


def compute_slot_anchor_pose(prop_center_cm, prop_extent_cm, prop_yaw_deg: float, activity: str):
    """Return (slot_x, slot_y, slot_z, facing_yaw_deg, look_distance_cm) for a prop anchor."""
    cx, cy, cz = float(prop_center_cm[0]), float(prop_center_cm[1]), float(prop_center_cm[2])
    ex, ey, ez = float(prop_extent_cm[0]), float(prop_extent_cm[1]), float(prop_extent_cm[2])
    rad = math.radians(float(prop_yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)

    if activity == "CookfireWarm":
        stand_offset = max(105.0, min(ex, ey) * 0.5 + 75.0)
        sx = cx + fx * stand_offset
        sy = cy + fy * stand_offset
        sz = cz - ez * 0.35
        facing = (float(prop_yaw_deg) + 180.0) % 360.0
        return (sx, sy, sz, facing, stand_offset)

    if activity == "MarketBrowse":
        stand_offset = max(95.0, min(ex, ey) * 0.5 + 60.0)
        sx = cx + fx * stand_offset
        sy = cy + fy * stand_offset
        sz = cz - ez * 0.45
        facing = (float(prop_yaw_deg) + 180.0) % 360.0
        return (sx, sy, sz, facing, stand_offset)

    if activity == "RailingLean":
        stand_offset = max(75.0, min(ex, ey) * 0.5 + 48.0)
        sx = cx + fx * stand_offset
        sy = cy + fy * stand_offset
        sz = cz - ez * 0.45
        facing = (float(prop_yaw_deg) + 180.0) % 360.0
        return (sx, sy, sz, facing, max(90.0, stand_offset))

    # AwningShelter: stand beneath the canopy edge/center looking outward.
    sx = cx + fx * 30.0
    sy = cy + fy * 30.0
    sz = max(0.0, cz - ez * 0.5)
    facing = float(prop_yaw_deg) % 360.0
    return (sx, sy, sz, facing, 180.0)


def classify_slot_hub(x_cm: float, y_cm: float, district: str = "Core") -> str:
    """Return priority landmark hub ('EastGate', 'HillTree') if near plaza/landmark, else district."""
    x = float(x_cm)
    y = float(y_cm)
    for hub_name, hx, hy, radius_cm in PRIORITY_LANDMARK_HUBS_CM:
        if math.hypot(x - hx, y - hy) <= radius_cm:
            return hub_name
    return str(district or "Core")


def filter_and_space_slots(
    candidates: list[dict],
    max_slots: int = MAX_SMART_SLOTS,
    min_spacing_cm: float = MIN_SLOT_SPACING_CM,
    activity_caps: dict | None = None,
) -> list[dict]:
    """Select up to max_slots well-spaced, activity-balanced candidates deterministically."""
    if max_slots <= 0 or not candidates:
        return []

    caps = dict(activity_caps or {
        "AwningShelter": 15,
        "CookfireWarm": 10,
        "MarketBrowse": 12,
        "RailingLean": 12,
    })

    # Deterministic canonical order: by district, activity, label, rounded coords
    ordered = sorted(
        candidates,
        key=lambda c: (
            str(c.get("district", "Core")),
            str(c.get("activity", "")),
            str(c.get("label", "")),
            round(float(c.get("x_cm", 0.0)), 1),
            round(float(c.get("y_cm", 0.0)), 1),
        ),
    )

    min_dist_sq = float(min_spacing_cm) * float(min_spacing_cm)
    selected = []
    selected_ids = set()
    counts = Counter()

    def can_place(cand: dict) -> bool:
        if id(cand) in selected_ids:
            return False
        act = cand.get("activity")
        if act not in ACTIVITY_DEFAULT_DURATION:
            return False
        if counts[act] >= caps.get(act, max_slots):
            return False
        cx, cy, cz = float(cand["x_cm"]), float(cand["y_cm"]), float(cand["z_cm"])
        for s in selected:
            dx = cx - float(s["x_cm"])
            dy = cy - float(s["y_cm"])
            dz = cz - float(s["z_cm"])
            if (dx * dx + dy * dy) < min_dist_sq and abs(dz) < 300.0:
                return False
        return True

    def add_cand(cand: dict):
        selected.append(cand)
        selected_ids.add(id(cand))
        counts[cand["activity"]] += 1

    # Pass 1: Ensure visible landmark hubs (EastGate, HillTree) and major districts (Core, Karaveen, Works)
    # each claim initial spaced slots across distinct activities before general pool fill.
    activities_order = ("AwningShelter", "CookfireWarm", "MarketBrowse", "RailingLean")
    by_hub = {hub: [] for hub in PRIORITY_SLOT_BUCKETS}
    for cand in ordered:
        hub = str(cand.get("hub") or classify_slot_hub(cand.get("x_cm", 0.0), cand.get("y_cm", 0.0), cand.get("district", "Core")))
        if hub in by_hub:
            by_hub[hub].append(cand)

    # Sort each hub's pool closest to landmark center when applicable, keeping determinism.
    hub_centers = {name: (hx, hy) for name, hx, hy, _ in PRIORITY_LANDMARK_HUBS_CM}
    for hub, pool in by_hub.items():
        if hub in hub_centers:
            hx, hy = hub_centers[hub]
            pool.sort(key=lambda c: (round(math.hypot(float(c.get("x_cm", 0.0)) - hx, float(c.get("y_cm", 0.0)) - hy), 1), str(c.get("activity", "")), str(c.get("label", ""))))

    hub_quota = min(3, max(1, max_slots // (len(PRIORITY_SLOT_BUCKETS) * 2)))
    hub_picked = Counter()
    hub_progressed = True
    while len(selected) < max_slots and hub_progressed:
        hub_progressed = False
        for hub in PRIORITY_SLOT_BUCKETS:
            if len(selected) >= max_slots or hub_picked[hub] >= hub_quota:
                continue
            pool = by_hub[hub]
            # Prefer an activity not yet placed in this hub first, then any valid activity.
            hub_acts = {s.get("activity") for s in selected if (s.get("hub") or classify_slot_hub(s.get("x_cm", 0.0), s.get("y_cm", 0.0), s.get("district", "Core"))) == hub}
            chosen = None
            for pass_distinct in (True, False):
                for cand in pool:
                    if pass_distinct and cand.get("activity") in hub_acts:
                        continue
                    if can_place(cand):
                        chosen = cand
                        break
                if chosen is not None:
                    break
            if chosen is not None:
                add_cand(chosen)
                hub_picked[hub] += 1
                hub_progressed = True

    # Pass 2: Round-robin by activity across all remaining candidates so all 4 activity types fill out.
    by_activity = {act: [c for c in ordered if c.get("activity") == act] for act in activities_order}
    cursors = {act: 0 for act in by_activity}

    progressed = True
    while len(selected) < max_slots and progressed:
        progressed = False
        for act in activities_order:
            if len(selected) >= max_slots:
                break
            pool = by_activity[act]
            while cursors[act] < len(pool):
                cand = pool[cursors[act]]
                cursors[act] += 1
                if can_place(cand):
                    add_cand(cand)
                    progressed = True
                    break

    return selected


def is_cloth_actor_or_material_eligible(
    actor_label: str,
    mesh_path: str,
    mat_name: str,
    mat_path: str,
    parent_name: str = "",
    blend_mode: str = "BLEND_OPAQUE",
    comp_name: str = "",
    bounds_extent_cm=None,
    metallic: float = 0.0,
    roughness: float = 0.85,
    has_emissive_or_translucent_slot: bool = False,
) -> bool:
    """Return True only if a component/material slot is pure fabric (canopy sheet or banner), never poles/bulbs/strings/cameras."""
    if str(blend_mode) == "BLEND_TRANSLUCENT" or has_emissive_or_translucent_slot:
        return False
    mesh_lower = (mesh_path or "").lower()
    if mesh_lower.startswith("/engine/"):
        return False
    if float(metallic) >= 0.25:
        return False
    label_lower = (actor_label or "").lower()
    if label_lower.startswith("cam_") or label_lower.startswith("col_") or label_lower.startswith("col "):
        return False
    mat_lower = f"{mat_name or ''} {mat_path or ''} {parent_name or ''}".lower()
    if any(k in mat_lower for k in ("m_wardclothwind", "matineecam", "worldgridmaterial", "emissive", "bulb", "glow", "glass")):
        return False

    mesh_leaf = mesh_lower.split(".")[0].rsplit("/", 1)[-1]
    verified_kind = VERIFIED_PORTED_CLOTH_MESHES.get(mesh_leaf)
    if verified_kind is not None:
        return True
    if _HASHED_PORTED_MESH_RE.match(mesh_leaf):
        return False
    if float(roughness) <= 0.35:
        return False

    hay = f"{label_lower} {comp_name or ''} {mesh_lower} {mat_lower}".lower()
    if any(k in hay for k in _CLOTH_EXCLUDE_KEYWORDS):
        return False
    if not any(k in hay for k in _CLOTH_INCLUDE_KEYWORDS):
        return False
    if bounds_extent_cm is not None:
        return classify_cloth_geometry(bounds_extent_cm) is not None
    return True


def cloth_instance_package_path(source_mat_path: str, suffix: str = "_ClothWind") -> str:
    """Deterministic writable /Game/Ashfall/Ported/Materials/Cloth/ path for a converted material instance."""
    leaf = str(source_mat_path or "ClothMat").split(".")[0].rsplit("/", 1)[-1]
    clean = _BAD_ASSET_CHARS.sub("_", leaf)
    if not clean.endswith(suffix):
        clean += suffix
    return f"{CLOTH_INSTANCES_FOLDER}/{clean}"


def build_cloth_wind_master(material, mpc, defaults, ctx, masked: bool = False):
    """Build /Game/Ashfall/Materials/M_WardClothWind[_Masked] with MPC_Ward.Wind WPO cloth flutter."""
    ue.mel().delete_all_material_expressions(material)
    LM.setup(
        material,
        blend="mask" if masked else "opaque",
        two_sided=True,
        shading="MSM_TWO_SIDED_FOLIAGE" if masked else None,
    )
    if masked:
        material.set_editor_property("opacity_mask_clip_value", BM.MASK_CLIP_VALUE)

    g = BM.Graph(material)
    uv = BM._uv(g)
    core = BM.standard_core(g, mpc, defaults, alpha="mask" if masked else "opaque", uv=uv)
    BM.out_standard_rest(g, core)
    if masked:
        sss = g.mul(core["base_rgb"], g.scalar("Translucency", 0.25))
        g.out(g.mul(sss, g.const(2.0)), "MP_SUBSURFACE_COLOR")

    uv0 = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    g.out(
        LM.custom(
            g,
            CLOTH_WIND_HLSL,
            [
                ("P", LM.world_pos(g), ""),
                ("UV0", uv0, ""),
                ("T", g.expr("MaterialExpressionTime"), ""),
                ("W", g.collection(mpc, "Wind"), ""),
                ("Amp", g.scalar("ClothFlutterAmplitude", DEFAULT_CLOTH_AMPLITUDE), ""),
                ("Freq", g.scalar("ClothFlutterFrequency", DEFAULT_CLOTH_FREQUENCY), ""),
                ("PinMode", g.scalar("ClothPinMode", 0.0), ""),
                ("AnchorMin", g.scalar("ClothAnchorMin", 0.15), ""),
            ],
            desc="Ward wind-reactive cloth WPO",
        ),
        "MP_WORLD_POSITION_OFFSET",
    )
    BM.finish(material, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)


def ensure_cloth_wind_masters(ctx, force: bool = False):
    """Create/update M_WardClothWind and M_WardClothWind_Masked and verify 0 compile errors."""
    if not force and ue.exists(CLOTH_WIND_MASTER) and ue.exists(CLOTH_WIND_MASKED_MASTER):
        m_opaque = ue.load(CLOTH_WIND_MASTER)
        m_masked = ue.load(CLOTH_WIND_MASKED_MASTER)
        if m_opaque is not None and m_masked is not None:
            ctx.info("living_city: reusing existing M_WardClothWind masters")
            return {"opaque": m_opaque, "masked": m_masked}

    mpc = BM.ensure_mpc(ctx)
    defaults_paths = import_textures.ensure_defaults(ctx)
    defaults = {k: ue.load(v) for k, v in defaults_paths.items()}

    out = {}
    for pkg_path, masked in ((CLOTH_WIND_MASTER, False), (CLOTH_WIND_MASKED_MASTER, True)):
        mat = ue.create_asset(pkg_path, unreal.Material, unreal.MaterialFactoryNew())
        build_cloth_wind_master(mat, mpc, defaults, ctx, masked=masked)
        try:
            errs = list(ue.mel().get_material_error_expressions(mat) or [])
            if errs:
                raise RuntimeError(f"{pkg_path} compiled with {len(errs)} error expressions")
        except Exception as e:
            if "no renderer" not in str(e).lower():
                raise
            ctx.info(f"living_city: {pkg_path} saved uncompiled (-nullrhi)")
        out["masked" if masked else "opaque"] = mat
        ctx.info(f"living_city: ready {pkg_path}")
    return out


def _copy_mi_parameters(src_mat, dst_mi):
    """Copy scalar, vector, and texture overrides (including BaseColorTex) onto a M_WardClothWind child MI."""
    lib = ue.mel()
    lib.clear_all_material_instance_parameters(dst_mi)
    if isinstance(src_mat, unreal.MaterialInstance):
        try:
            for item in (src_mat.get_editor_property("scalar_parameter_values") or []):
                pname = item.get_editor_property("parameter_info").get_editor_property("name")
                val = float(item.get_editor_property("parameter_value"))
                lib.set_material_instance_scalar_parameter_value(dst_mi, pname, val)
        except Exception:
            pass
        try:
            for item in (src_mat.get_editor_property("vector_parameter_values") or []):
                pname = item.get_editor_property("parameter_info").get_editor_property("name")
                val = item.get_editor_property("parameter_value")
                lib.set_material_instance_vector_parameter_value(dst_mi, pname, val)
        except Exception:
            pass
        try:
            for item in (src_mat.get_editor_property("texture_parameter_values") or []):
                pname = item.get_editor_property("parameter_info").get_editor_property("name")
                val = item.get_editor_property("parameter_value")
                if val is not None:
                    lib.set_material_instance_texture_parameter_value(dst_mi, pname, val)
        except Exception:
            pass

        # Safety pass via MaterialEditingLibrary getters for core standard parameters
        for tex_name in ("BaseColorTex", "NormalTex", "MetallicTex", "RoughnessTex", "OcclusionTex", "EmissiveTex"):
            try:
                tval = lib.get_material_instance_texture_parameter_value(src_mat, unreal.Name(tex_name))
                if tval is not None:
                    lib.set_material_instance_texture_parameter_value(dst_mi, unreal.Name(tex_name), tval)
            except Exception:
                pass
        for vec_name in ("BaseColor", "EmissiveColor", "UVTransform"):
            try:
                vval = lib.get_material_instance_vector_parameter_value(src_mat, unreal.Name(vec_name))
                if vval is not None:
                    lib.set_material_instance_vector_parameter_value(dst_mi, unreal.Name(vec_name), vval)
            except Exception:
                pass

    lib.update_material_instance(dst_mi)
    ue.save(dst_mi)


def _material_blend_mode_name(mat) -> str:
    try:
        base_mat = mat.get_base_material() if hasattr(mat, "get_base_material") else mat
        bm = str(base_mat.get_editor_property("blend_mode"))
        m = re.search(r"BLEND_[A-Z_]+", bm)
        return m.group(0) if m else "BLEND_OPAQUE"
    except Exception:
        return "BLEND_OPAQUE"


def _material_parent_name(mat) -> str:
    try:
        if isinstance(mat, unreal.MaterialInstance):
            p = mat.get_editor_property("parent")
            if p is not None:
                return str(p.get_name())
        return str(mat.get_name())
    except Exception:
        return ""


def _transform_point(wt, pt):
    fn = getattr(wt, "transform_location", None) or getattr(wt, "transform_position", None)
    if fn is not None:
        return fn(pt)
    return unreal.MathLibrary.transform_location(wt, pt)


def _scan_smart_slot_candidates(actors) -> list[dict]:
    candidates = []
    for actor in actors:
        if actor.actor_has_tag(SMART_SLOT_TAG):
            continue
        try:
            if bool(actor.get_editor_property("hidden")):
                continue
        except Exception:
            pass
        label = str(actor.get_actor_label())
        tags = WO._actor_tags(actor)

        # 1) StaticMeshComponents on normal actors (use per-component world bounds so container actors don't collapse)
        for smc in (actor.get_components_by_class(unreal.StaticMeshComponent) or []):
            if isinstance(smc, unreal.InstancedStaticMeshComponent):
                continue
            try:
                if bool(smc.get_editor_property("hidden_in_game")):
                    continue
            except Exception:
                pass
            sm = smc.get_editor_property("static_mesh")
            mesh_path = str(sm.get_path_name()).split(".")[0] if sm is not None else ""
            if classify_smart_slot_candidate(label, mesh_path, tags) is None:
                continue
            if sm is not None:
                wt = smc.get_world_transform()
                yaw = float(wt.rotation.rotator().yaw)
                sm_bounds = sm.get_bounds()
                center_w = _transform_point(wt, sm_bounds.origin)
                s = wt.scale3d
                origin_tuple = (float(center_w.x), float(center_w.y), float(center_w.z))
                ext_tuple = (
                    abs(float(sm_bounds.box_extent.x) * 2.0 * float(s.x)),
                    abs(float(sm_bounds.box_extent.y) * 2.0 * float(s.y)),
                    abs(float(sm_bounds.box_extent.z) * 2.0 * float(s.z)),
                )
            else:
                origin, extent = actor.get_actor_bounds(False)
                yaw = float(actor.get_actor_rotation().yaw)
                origin_tuple = (float(origin.x), float(origin.y), float(origin.z))
                ext_tuple = (float(extent.x) * 2.0, float(extent.y) * 2.0, float(extent.z) * 2.0)
            act_type = classify_smart_slot_candidate(label, mesh_path, tags, ext_tuple)
            if act_type is None:
                continue
            sx, sy, sz, facing, look_dist = compute_slot_anchor_pose(
                origin_tuple,
                ext_tuple,
                yaw,
                act_type,
            )
            district = WO.classify_district(label, tags, sx, sy)
            candidates.append({
                "activity": act_type,
                "label": label,
                "mesh": mesh_path,
                "district": district,
                "hub": classify_slot_hub(sx, sy, district),
                "x_cm": sx,
                "y_cm": sy,
                "z_cm": sz,
                "facing_yaw": facing,
                "look_distance_cm": look_dist,
            })

        # 2) InstancedStaticMeshComponent batches
        for ismc in (actor.get_components_by_class(unreal.InstancedStaticMeshComponent) or []):
            try:
                if bool(ismc.get_editor_property("hidden_in_game")):
                    continue
            except Exception:
                pass
            sm = ismc.get_editor_property("static_mesh")
            mesh_path = str(sm.get_path_name()).split(".")[0] if sm is not None else ""
            if classify_smart_slot_candidate(label, mesh_path, tags) is None:
                continue
            count = int(ismc.get_instance_count())
            bounds = sm.get_bounds() if sm is not None else None
            box_ext = bounds.box_extent if bounds is not None else unreal.Vector(60.0, 60.0, 60.0)
            for idx in range(count):
                xf = ismc.get_instance_transform(idx, True)
                t = xf.translation
                s = xf.scale3d
                yaw = float(xf.rotation.rotator().yaw)
                ext_tuple = (
                    abs(float(box_ext.x) * 2.0 * float(s.x)),
                    abs(float(box_ext.y) * 2.0 * float(s.y)),
                    abs(float(box_ext.z) * 2.0 * float(s.z)),
                )
                act_type = classify_smart_slot_candidate(label, mesh_path, tags, ext_tuple)
                if act_type is None:
                    continue
                sx, sy, sz, facing, look_dist = compute_slot_anchor_pose(
                    (float(t.x), float(t.y), float(t.z)),
                    ext_tuple,
                    yaw,
                    act_type,
                )
                district = WO.classify_district(label, tags, sx, sy)
                candidates.append({
                    "activity": act_type,
                    "label": f"{label}#ISM{idx}",
                    "mesh": mesh_path,
                    "district": district,
                    "hub": classify_slot_hub(sx, sy, district),
                    "x_cm": sx,
                    "y_cm": sy,
                    "z_cm": sz,
                    "facing_yaw": facing,
                    "look_distance_cm": look_dist,
                })

    return candidates


def _snap_to_ground_z(world, x_cm: float, y_cm: float, hint_z_cm: float, activity: str | None = None) -> float:
    # Overhead canopies/shade sails sit well above the plaza; start trace below canopy and sweep down to street level.
    start_z = (hint_z_cm - 15.0) if (activity == "AwningShelter" and hint_z_cm > 200.0) else (hint_z_cm + 180.0)
    end_z = hint_z_cm - (900.0 if activity == "AwningShelter" else 420.0)
    start = unreal.Vector(x_cm, y_cm, start_z)
    end = unreal.Vector(x_cm, y_cm, end_z)
    try:
        hit = unreal.SystemLibrary.line_trace_single(
            world,
            start,
            end,
            ue.enum_value("TraceTypeQuery", "TraceTypeQuery1"),
            False,
            [],
            ue.enum_value("DrawDebugTrace", "NONE"),
            True,
        )
        if hit is not None:
            impact = hit.to_tuple()[4]
            return float(impact.z)
    except Exception:
        pass
    return hint_z_cm


def _material_scalar(mat, name: str, default: float) -> float:
    try:
        if isinstance(mat, unreal.MaterialInstance):
            v = ue.mel().get_material_instance_scalar_parameter_value(mat, unreal.Name(name))
            if v is not None:
                return float(v)
    except Exception:
        pass
    return default


def _material_is_emissive_or_translucent(mat) -> bool:
    if mat is None:
        return False
    mname = str(mat.get_name()).lower()
    if any(k in mname for k in ("emissive", "bulb", "glow", "filament", "neon", "glass")):
        return True
    if _material_blend_mode_name(mat) == "BLEND_TRANSLUCENT":
        return True
    try:
        if isinstance(mat, unreal.MaterialInstance):
            lib = ue.mel()
            ev = lib.get_material_instance_vector_parameter_value(mat, unreal.Name("EmissiveColor"))
            if ev is not None and max(float(ev.r), float(ev.g), float(ev.b)) > 0.05:
                return True
            et = lib.get_material_instance_texture_parameter_value(mat, unreal.Name("EmissiveTex"))
            if et is not None:
                et_name = str(et.get_name()).lower()
                if "default_white" not in et_name and "default_black" not in et_name and "defaultwhite" not in et_name and "defaultblack" not in et_name:
                    return True
    except Exception:
        pass
    return False


def _restore_prior_cloth_materials(actors, audit_only: bool, ctx) -> list[dict]:
    """Restore any rigid/pole/cable/bulb/camera slot previously overwritten with *_ClothWind."""
    restored = []
    lib = ue.mel()
    for actor in actors:
        if actor.actor_has_tag(SMART_SLOT_TAG):
            continue
        label = str(actor.get_actor_label())
        for comp in (actor.get_components_by_class(unreal.StaticMeshComponent) or []):
            comp_name = str(comp.get_name())
            sm = comp.get_editor_property("static_mesh")
            mesh_path = str(sm.get_path_name()).split(".")[0] if sm is not None else ""
            num_mats = int(comp.get_num_materials())
            for slot_idx in range(num_mats):
                mat = comp.get_material(slot_idx)
                if mat is None:
                    continue
                mat_path = str(mat.get_path_name()).split(".")[0]
                parent_name = _material_parent_name(mat)
                is_cloth_wind = (
                    mat_path.lower().startswith((CLOTH_INSTANCES_FOLDER + "/").lower())
                    or parent_name in ("M_WardClothWind", "M_WardClothWind_Masked")
                    or mat_path in (CLOTH_WIND_MASTER, CLOTH_WIND_MASKED_MASTER)
                )
                if not is_cloth_wind:
                    continue
                orig_path = original_cloth_source_path(mat_path)
                if not orig_path:
                    continue
                orig_mat = ue.load(orig_path) if (orig_path.startswith("/Engine/") or ue.exists(orig_path)) else None
                if orig_mat is None:
                    continue
                restored.append({
                    "actor": label,
                    "component": comp_name,
                    "mesh": mesh_path,
                    "slot": slot_idx,
                    "from_material": mat_path,
                    "restored_to": orig_path,
                })
                if not audit_only:
                    comp.set_material(slot_idx, orig_mat)
    if restored:
        ctx.info(f"living_city: restored {len(restored)} prior ClothWind slots to original materials before filtering")
    return restored


def _scan_and_convert_cloth_materials(actors, masters, audit_only: bool, ctx, force: bool = False):
    restored_slots = _restore_prior_cloth_materials(actors, audit_only=audit_only, ctx=ctx)

    eligible_slots = []
    converted_cache = {}
    converted_instances = 0
    reused_instances = 0
    component_slots_updated = 0
    camera_cls = getattr(unreal, "CameraActor", None)

    for actor in actors:
        if actor.actor_has_tag(SMART_SLOT_TAG):
            continue
        if camera_cls is not None and isinstance(actor, camera_cls):
            continue
        label = str(actor.get_actor_label())
        if label.lower().startswith("cam_"):
            continue
        for comp in (actor.get_components_by_class(unreal.StaticMeshComponent) or []):
            comp_name = str(comp.get_name())
            sm = comp.get_editor_property("static_mesh")
            if sm is None:
                continue
            mesh_path = str(sm.get_path_name()).split(".")[0]
            if mesh_path.lower().startswith("/engine/"):
                continue

            wt = comp.get_world_transform()
            sm_bounds = sm.get_bounds()
            s = wt.scale3d
            ext_tuple = (
                abs(float(sm_bounds.box_extent.x) * 2.0 * float(s.x)),
                abs(float(sm_bounds.box_extent.y) * 2.0 * float(s.y)),
                abs(float(sm_bounds.box_extent.z) * 2.0 * float(s.z)),
            )
            geo_kind = verified_ported_cloth_kind(mesh_path) or classify_cloth_geometry(ext_tuple)
            if geo_kind is None:
                continue

            num_mats = int(comp.get_num_materials())
            slot_mats = [comp.get_material(i) for i in range(num_mats)]
            if any(_material_is_emissive_or_translucent(m) for m in slot_mats):
                continue

            pin_mode = 1.0 if geo_kind == "banner" else 0.0
            for slot_idx, mat in enumerate(slot_mats):
                if mat is None:
                    continue
                mat_name = str(mat.get_name())
                mat_path = str(mat.get_path_name()).split(".")[0]
                parent_name = _material_parent_name(mat)
                blend_mode = _material_blend_mode_name(mat)
                metallic = _material_scalar(mat, "Metallic", 0.0)
                roughness = _material_scalar(mat, "Roughness", 0.85)
                if not is_cloth_actor_or_material_eligible(
                    label,
                    mesh_path,
                    mat_name,
                    mat_path,
                    parent_name=parent_name,
                    blend_mode=blend_mode,
                    comp_name=comp_name,
                    bounds_extent_cm=ext_tuple,
                    metallic=metallic,
                    roughness=roughness,
                    has_emissive_or_translucent_slot=False,
                ):
                    continue
                eligible_slots.append({
                    "actor": label,
                    "component": comp_name,
                    "mesh": mesh_path,
                    "slot": slot_idx,
                    "kind": geo_kind,
                    "pin_mode": pin_mode,
                    "extents_cm": [round(x, 1) for x in ext_tuple],
                    "material": mat_path,
                    "blend_mode": blend_mode,
                })
                if audit_only:
                    continue

                is_masked = (blend_mode == "BLEND_MASKED")
                cache_key = (mat_path, is_masked, pin_mode)
                cloth_mi = converted_cache.get(cache_key)
                if cloth_mi is None:
                    dst_path = cloth_instance_package_path(mat_path)
                    parent_master = masters["masked" if is_masked else "opaque"]
                    existing_mi = ue.load(dst_path) if ue.exists(dst_path) else None
                    existing_parent = existing_mi.get_editor_property("parent") if existing_mi is not None else None
                    if existing_mi is not None and existing_parent == parent_master and not force:
                        cloth_mi = existing_mi
                        ue.mel().set_material_instance_scalar_parameter_value(cloth_mi, unreal.Name("ClothPinMode"), pin_mode)
                        ue.mel().update_material_instance(cloth_mi)
                        ue.save(cloth_mi)
                        reused_instances += 1
                    else:
                        cloth_mi = existing_mi if existing_mi is not None else ue.create_asset(
                            dst_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()
                        )
                        ue.mel().set_material_instance_parent(cloth_mi, parent_master)
                        _copy_mi_parameters(mat, cloth_mi)
                        ue.mel().set_material_instance_scalar_parameter_value(cloth_mi, unreal.Name("ClothPinMode"), pin_mode)
                        ue.mel().update_material_instance(cloth_mi)
                        ue.save(cloth_mi)
                        converted_instances += 1
                        if converted_instances % 15 == 0:
                            ue.gc()
                    converted_cache[cache_key] = cloth_mi
                if comp.get_material(slot_idx) != cloth_mi:
                    comp.set_material(slot_idx, cloth_mi)
                    component_slots_updated += 1

    return {
        "restored_slots": len(restored_slots),
        "restored_samples": restored_slots[:20],
        "eligible_slots": len(eligible_slots),
        "converted_instances": converted_instances,
        "reused_instances": reused_instances,
        "component_slots_updated": component_slots_updated,
        "converted_slots": eligible_slots,
        "sample_slots": eligible_slots[:25],
    }


def _activity_enum(activity_name: str):
    enum_cls = getattr(unreal, "AshfallSmartActivity", None)
    if enum_cls is None:
        return None
    py_names = {
        "CookfireWarm": "COOKFIRE_WARM",
        "RailingLean": "RAILING_LEAN",
        "MarketBrowse": "MARKET_BROWSE",
        "AwningShelter": "AWNING_SHELTER",
    }
    key = py_names.get(activity_name, "NONE")
    return getattr(enum_cls, key, None)


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("living_city.run requires Unreal Editor Python environment")

    audit_only = os.environ.get("ASHFALL_LIVING_AUDIT_ONLY", "0").strip() == "1"
    cloth_masters_only = os.environ.get("ASHFALL_CLOTH_MASTERS_ONLY", "0").strip() == "1"
    force = bool(getattr(opts, "force", False))

    if cloth_masters_only and not audit_only:
        ensure_cloth_wind_masters(ctx, force=(force or cloth_masters_only))
        report = {
            "audit_only": False,
            "cloth_masters_only": True,
            "cloth_masters": [CLOTH_WIND_MASTER, CLOTH_WIND_MASKED_MASTER],
        }
        ctx.write_json("living-city-report.json", report)
        ctx.info("living_city (masters-only): rebuilt M_WardClothWind and M_WardClothWind_Masked")
        return report

    world = ue.open_or_create_level(paths.MAP_WARD)
    actors = ue.all_actors()

    candidates = _scan_smart_slot_candidates(actors)
    planned_slots = filter_and_space_slots(candidates, max_slots=MAX_SMART_SLOTS, min_spacing_cm=MIN_SLOT_SPACING_CM)

    slot_counts_by_activity = dict(Counter(s["activity"] for s in planned_slots))
    slot_counts_by_district = dict(Counter(s["district"] for s in planned_slots))
    slot_counts_by_hub = dict(Counter(s.get("hub") or classify_slot_hub(s["x_cm"], s["y_cm"], s["district"]) for s in planned_slots))

    if audit_only:
        cloth_audit = _scan_and_convert_cloth_materials(actors, None, audit_only=True, ctx=ctx)
        report = {
            "audit_only": True,
            "smart_slot_candidates": len(candidates),
            "planned_smart_slots": len(planned_slots),
            "slots_by_activity": slot_counts_by_activity,
            "slots_by_district": slot_counts_by_district,
            "slots_by_hub": slot_counts_by_hub,
            "cloth": cloth_audit,
        }
        ctx.write_json("living-city-report.json", report)
        ctx.info(
            f"living_city (audit): candidates={len(candidates)} planned={len(planned_slots)} "
            f"hubs={slot_counts_by_hub} cloth={cloth_audit['eligible_slots']}"
        )
        return report

    # 1) Build M_WardClothWind masters and convert eligible awning/tarp/banner instances safely
    masters = ensure_cloth_wind_masters(ctx, force=force)
    cloth_res = _scan_and_convert_cloth_materials(actors, masters, audit_only=False, ctx=ctx, force=force)

    # 2) Idempotently spawn AAshfallSmartSlotActor anchors
    slot_cls = ue.load_project_class("/Script/Ashfall.AshfallSmartSlotActor")
    if slot_cls is None:
        ctx.error("living_city: AAshfallSmartSlotActor class missing (compile C++ module first)")
        return {"error": "AAshfallSmartSlotActor missing", "cloth": cloth_res}

    prior_slots = [a for a in actors if a.actor_has_tag(SMART_SLOT_TAG)]
    if prior_slots:
        ue.actors().destroy_actors(prior_slots)

    spawned = 0
    for idx, slot in enumerate(planned_slots):
        snap_z = _snap_to_ground_z(world, slot["x_cm"], slot["y_cm"], slot["z_cm"], activity=slot["activity"])
        lbl = f"SmartSlot_{slot['activity']}_{idx:02d}"
        actor = ue.actors().spawn_actor_from_class(
            slot_cls,
            unreal.Vector(slot["x_cm"], slot["y_cm"], snap_z),
            unreal.Rotator(0.0, slot["facing_yaw"], 0.0),
        )
        if actor is None:
            continue
        actor.set_actor_label(lbl)
        actor.set_folder_path(unreal.Name("Ashfall/LivingCity"))
        actor.set_editor_property("tags", [unreal.Name(SMART_SLOT_TAG), unreal.Name(LIVING_CITY_TAG)])

        act_enum = _activity_enum(slot["activity"])
        if act_enum is not None:
            ue.try_set(actor, "activity", act_enum, ctx)
        ue.try_set(actor, "facing_yaw_unreal", float(slot["facing_yaw"]), ctx)
        ue.try_set(actor, "interaction_duration_seconds", float(ACTIVITY_DEFAULT_DURATION[slot["activity"]]), ctx)
        ue.try_set(actor, "weather_priority", float(ACTIVITY_WEATHER_PRIORITY[slot["activity"]]), ctx)
        ue.try_set(actor, "look_distance_cm", float(slot["look_distance_cm"]), ctx)
        ue.try_set(actor, "source_prop_label", str(slot["label"]), ctx)
        ue.try_set(actor, "district", str(slot["district"]), ctx)
        spawned += 1

    ue.save_level()

    report = {
        "audit_only": False,
        "removed_prior_slots": len(prior_slots),
        "smart_slot_candidates": len(candidates),
        "spawned_smart_slots": spawned,
        "slots_by_activity": slot_counts_by_activity,
        "slots_by_district": slot_counts_by_district,
        "slots_by_hub": slot_counts_by_hub,
        "cloth_master": CLOTH_WIND_MASTER,
        "cloth": cloth_res,
    }
    ctx.write_json("living-city-report.json", report)
    ctx.info(
        f"living_city: spawned={spawned} slots ({slot_counts_by_activity}) hubs={slot_counts_by_hub} "
        f"cloth_instances={cloth_res['converted_instances']} cloth_slots={cloth_res['component_slots_updated']}"
    )
    return report
