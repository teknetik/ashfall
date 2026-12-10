"""Step `terrain-dress`: Ward-edge grading & static procedural Outer Berms biome dressing.

Creates `/Game/Ashfall/Materials/M_WardTerrainDress` (RVT_WardGround skirt blending,
PerInstanceRandom tint variation, world macro breakup, and Nanite displacement),
imports the 18 shared-atlas PBR textures + 26 procedural GLBs from
`SourceArt/Environment/TerrainDress/`, and idempotently populates `L_Ward.umap`
with 48 m VSM-safe static ISM buckets across:
  1. Mechanic / East Gate Garage / Works / Freight unpaved margins
  2. Garden / Growers & Southern Court edges (terraced beds, runnels, flagstones, herbs)
  3. Outer Berms static procedural biomes (hills, ridges, mesas, boulder->rock->scree
     clusters, arroyo cobbles, and wind-swaying desert foliage).

Supports `ASHFALL_TERRAIN_DRESS_AUDIT_ONLY=1` for dry-run planning without saving `L_Ward.umap`.
Engine-free pure helpers live at module level so `Tools/tests/test_terrain_dress.py` can
validate all keep-out, biome, and bucketing invariants without Unreal.
"""

from __future__ import annotations

import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import editor_helpers as EH  # noqa: E402
from ashfall import nav_setup, paths  # noqa: E402

try:
    import unreal  # type: ignore  # noqa: E402
    if not hasattr(unreal, "Vector") and not hasattr(unreal, "StaticMeshActor"):
        unreal = None
        ue = None
    else:
        from ashfall import interchange, ue  # noqa: E402
except ImportError:  # plain python3 unit tests
    unreal = None
    ue = None


# ---------------------------------------------------------------------------
# Paths, tags, and constants (engine-free)

TAG = "Ashfall.TerrainDress"
FOLDER = "Ashfall/TerrainDress"

HERE = Path(__file__).resolve()
PROJ_DIR = HERE.parents[3]
SRC_DIR = PROJ_DIR / "SourceArt" / "Environment" / "TerrainDress"
SRC_TEX_DIR = SRC_DIR / "Textures"

DEST_ROOT = paths.PORTED + "/TerrainDress"
DEST_TEX = DEST_ROOT + "/Textures"
DEST_MAT = DEST_ROOT + "/Materials"
DEST_MESH = DEST_ROOT + "/Meshes"

MASTER_TERRAIN_DRESS = paths.MASTERS + "/M_WardTerrainDress"
MASTER_FOLIAGE = paths.MASTERS + "/M_WardFoliage"
RVT_ASSET_PATH = paths.MASTERS + "/RVT_WardGround"

CELL_SIZE_CM = 4800.0  # 48 m spatial ISM buckets (VSM safe)

# Materials & slots
OPAQUE_MAT_SPECS = (
    {
        "slot": "TD_SandstoneRock",
        "mi": "MI_TD_SandstoneRock",
        "tex": "T_TD_SandstoneRock",
        "phys_mat": "/Game/Ashfall/Materials/PhysMats/PM_Stone",
        "uv_scale": 1.0,
        "base_color": (0.72, 0.58, 0.46, 1.0),
        "roughness_scale": 1.05,
        "normal_scale": 1.25,
        "dust_amount": 0.20,
        "per_inst_tint": 0.16,
        "rvt_blend": 0.62,
        "disp_cm": 2.5,
    },
    {
        "slot": "TD_CompactedEarth",
        "mi": "MI_TD_CompactedEarth",
        "tex": "T_TD_CompactedEarth",
        "phys_mat": "/Game/Ashfall/Materials/PhysMats/PM_Dirt",
        "uv_scale": 1.0,
        "base_color": (0.68, 0.56, 0.45, 1.0),
        "roughness_scale": 1.02,
        "normal_scale": 1.08,
        "dust_amount": 0.26,
        "per_inst_tint": 0.12,
        "rvt_blend": 0.88,
        "disp_cm": 2.2,
    },
    {
        "slot": "TD_GardenSoil",
        "mi": "MI_TD_GardenSoil",
        "tex": "T_TD_GardenSoil",
        "phys_mat": "/Game/Ashfall/Materials/PhysMats/PM_Dirt",
        "uv_scale": 1.2,
        "base_color": (0.62, 0.54, 0.46, 1.0),
        "roughness_scale": 0.95,
        "normal_scale": 1.10,
        "dust_amount": 0.08,
        "per_inst_tint": 0.10,
        "rvt_blend": 0.52,
        "disp_cm": 2.0,
    },
    {
        "slot": "TD_WeatheredCurb",
        "mi": "MI_TD_WeatheredCurb",
        "tex": "T_TD_WeatheredCurb",
        "phys_mat": "/Game/Ashfall/Materials/PhysMats/PM_Stone",
        "uv_scale": 1.0,
        "base_color": (0.78, 0.74, 0.68, 1.0),
        "roughness_scale": 1.0,
        "normal_scale": 1.05,
        "dust_amount": 0.20,
        "per_inst_tint": 0.10,
        "rvt_blend": 0.58,
        "disp_cm": 1.8,
    },
    {
        "slot": "TD_GradedPath",
        "mi": "MI_TD_GradedPath",
        "tex": "T_TD_GradedPath",
        "phys_mat": "/Game/Ashfall/Materials/PhysMats/PM_Dirt",
        "uv_scale": 1.0,
        "base_color": (0.70, 0.60, 0.48, 1.0),
        "roughness_scale": 1.0,
        "normal_scale": 1.0,
        "dust_amount": 0.18,
        "per_inst_tint": 0.08,
        "rvt_blend": 0.88,
        "disp_cm": 1.6,
    },
)

FOLIAGE_MAT_SPECS = (
    {
        "slot": "TD_Foliage_Dry",
        "mi": "MI_TD_Foliage_Dry",
        "base_color": (1.18, 1.12, 0.94, 1.0),
        "dry_color": (0.64, 0.48, 0.31, 1.0),
        "wind_strength": 0.055,
        "leaf_flutter": 0.008,
        "bend_height": 0.65,
        "saturation": 0.92,
        "translucency": 0.40,
    },
    {
        "slot": "TD_Foliage_Scrub",
        "mi": "MI_TD_Foliage_Scrub",
        "base_color": (1.12, 1.20, 1.04, 1.0),
        "dry_color": (0.58, 0.48, 0.34, 1.0),
        "wind_strength": 0.042,
        "leaf_flutter": 0.006,
        "bend_height": 0.85,
        "saturation": 0.98,
        "translucency": 0.44,
    },
    {
        "slot": "TD_Foliage_Garden",
        "mi": "MI_TD_Foliage_Garden",
        "base_color": (1.08, 1.22, 1.00, 1.0),
        "dry_color": (0.50, 0.56, 0.36, 1.0),
        "wind_strength": 0.036,
        "leaf_flutter": 0.005,
        "bend_height": 0.55,
        "saturation": 1.12,
        "translucency": 0.46,
    },
)

STRUCTURAL_COLLISION_MESHES = frozenset({
    "SM_TD_BermsHill_Broad",
    "SM_TD_BermsRidge_Strata",
    "SM_TD_BermsMesa_Cap",
    "SM_TD_Boulder_Large_A",
    "SM_TD_Boulder_Large_B",
    "SM_TD_EarthMound_Wide",
    "SM_TD_EarthMound_Long",
    "SM_TD_CrackedApronSlab",
    "SM_TD_CurbStone_Seg",
    "SM_TD_GardenTerraceBed",
    "SM_TD_RubbleGravelPile",
})

ALL_MESH_NAMES = (
    "SM_TD_EarthMound_Wide",
    "SM_TD_EarthMound_Long",
    "SM_TD_CrackedApronSlab",
    "SM_TD_YardDrainTrench",
    "SM_TD_CurbStone_Seg",
    "SM_TD_GradedPath_Strip",
    "SM_TD_FlagstoneCluster",
    "SM_TD_GardenTerraceBed",
    "SM_TD_IrrigationRunnel",
    "SM_TD_RubbleGravelPile",
    "SM_TD_BermsHill_Broad",
    "SM_TD_BermsRidge_Strata",
    "SM_TD_BermsMesa_Cap",
    "SM_TD_Boulder_Large_A",
    "SM_TD_Boulder_Large_B",
    "SM_TD_Rock_Med_A",
    "SM_TD_Rock_Med_B",
    "SM_TD_ScreeCluster",
    "SM_TD_WashCobbles",
    "SM_TD_BunchGrass_A",
    "SM_TD_BunchGrass_B",
    "SM_TD_DesertScrub_A",
    "SM_TD_DesertScrub_B",
    "SM_TD_AgaveCluster",
    "SM_TD_DryThornBush",
    "SM_TD_GardenHerbCluster",
)

# Culling tiers (Unreal cm)
CULL_TIERS = {
    "foliage_tiny": {"start": 5200.0, "end": 7200.0, "cast_shadow": False, "affect_df": False},
    "foliage_shrub": {"start": 6500.0, "end": 8500.0, "cast_shadow": True, "affect_df": False},
    "ward_detail": {"start": 6000.0, "end": 8800.0, "cast_shadow": True, "affect_df": False},
    "ward_ground": {"start": 8000.0, "end": 11500.0, "cast_shadow": True, "affect_df": False},
    "berms_med_rock": {"start": 8500.0, "end": 12000.0, "cast_shadow": True, "affect_df": False},
    "berms_hero": {"start": 0.0, "end": 0.0, "cast_shadow": True, "affect_df": True},
}


# ---------------------------------------------------------------------------
# Pure deterministic math & noise helpers (engine-free)


def unity_to_ue_cm(p) -> tuple[float, float, float]:
    """Unity metres (x, y_up, z) -> Unreal cm (-x*100, z*100, y*100)."""
    return (-float(p[0]) * 100.0, float(p[2]) * 100.0, float(p[1]) * 100.0)


def _hash2(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0x1000000)


def _vnoise2(x: float, y: float, seed: int) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    return (a * (1.0 - ux) + b * ux) * (1.0 - uy) + (c * (1.0 - ux) + d * ux) * uy


def fbm2(x: float, y: float, seed: int, octaves: int = 3) -> float:
    val = 0.0
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        val += amp * _vnoise2(x * freq, y * freq, seed + i * 71)
        norm += amp
        amp *= 0.5
        freq *= 2.05
    return val / max(1e-6, norm)


def point_to_segment_dist_2d(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    vx = bx - ax
    vy = by - ay
    wx = px - ax
    wy = py - ay
    c1 = vx * wx + vy * wy
    if c1 <= 0.0:
        return math.hypot(px - ax, py - ay)
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        return math.hypot(px - bx, py - by)
    t = c1 / c2
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def polyline_min_dist_2d(px: float, py: float, poly: list[tuple[float, float]]) -> float:
    best = 1e18
    for i in range(len(poly) - 1):
        d = point_to_segment_dist_2d(px, py, poly[i][0], poly[i][1], poly[i + 1][0], poly[i + 1][1])
        if d < best:
            best = d
    return best


# ---------------------------------------------------------------------------
# Exclusion data & keep-out queries (engine-free)

# Fixed Ward / Garage / Gate structural keep-outs in Unreal cm
EAST_GATE_GARAGE_BOXES_CM = (
    # MainShell 3-bay complex + Bay 1 apron corridor
    (-6350.0, -4900.0, -2550.0, -450.0),
    # Bay 1 test-drive corridor west into Karaveen courtyard
    (-8650.0, -5500.0, -1480.0, -620.0),
    # Wash Gantry
    (-7220.0, -6380.0, -1080.0, -220.0),
    # Fabrication Stalls
    (-6450.0, -5650.0, 1420.0, 2180.0),
    (-7400.0, -6600.0, -650.0, 150.0),
    # Parts Cage
    (-5800.0, -5000.0, 1400.0, 2200.0),
    # Cargo Loading Canopy
    (-7480.0, -6620.0, 1320.0, 2180.0),
    # East Gate Sign Gantry
    (-5450.0, -4850.0, 150.0, 1050.0),
    # Yard Mule & Road Hauler parked bays
    (-8800.0, -7900.0, 750.0, 1650.0),
    (-8750.0, -7850.0, -850.0, 50.0),
)

# Berms main trails (Unreal cm) — keeps hills/boulders off roads while creating roadside_verge bands
BERMS_TRAIL_POLYLINES_CM = (
    # Main West Gate -> Warden Post -> Cinderline -> Waystation -> Relay Knoll -> Post Relay -> West Outpost
    [
        (5800.0, 100.0),
        (6900.0, -300.0),
        (11980.0, 690.0),
        (24854.0, 4763.0),
        (31201.0, 747.0),
        (41004.0, 2071.0),
        (46803.0, -2299.0),
    ],
    # Southern spur: West Gate -> Machine Depot -> Scrapper Camp -> Scrapyard -> Bloomworks
    [
        (6900.0, -300.0),
        (8060.0, -3620.0),
        (19061.0, -3536.0),
        (27560.0, -9857.0),
        (31300.0, -7430.0),
    ],
    # Growers western feeder trail -> Caravan -> Waystation
    [
        (5500.0, 5300.0),
        (18892.0, 6591.0),
        (24854.0, 4763.0),
    ],
    # Waystation -> Reaper Den / North Dunes / Mesa Roost
    [
        (24854.0, 4763.0),
        (22458.0, 12856.0),
        (34866.0, 8116.0),
        (45087.0, 12648.0),
    ],
)


def load_keepout_data(project_dir: Path = PROJ_DIR, repo_dir: Path = paths.REPO) -> dict:
    """Load Growers route, NPC walk nodes, gates, and Berms POIs/encounters/burn zones in Unreal cm."""
    json_root = project_dir / "Content" / "Ashfall" / "Data" / "Json"
    world_map_path = repo_dir / "port" / "data" / "world_map.json"

    growers_poly = []
    growers_fp = json_root / "Vehicles" / "growers_route.json"
    if growers_fp.exists():
        gr = json.loads(growers_fp.read_text(encoding="utf-8"))
        sx, sz = gr.get("start", [83.5, 12.0])
        growers_poly.append((-float(sx) * 100.0, float(sz) * 100.0))
        for wx, wz in gr.get("waypoints", []):
            growers_poly.append((-float(wx) * 100.0, float(wz) * 100.0))

    walk_pts = []
    for rel in ("People/PopulationTrialNetwork.json", "People/ChildrenRoutineNetwork.json"):
        fp = json_root / rel
        if fp.exists():
            for pt in json.loads(fp.read_text(encoding="utf-8")).get("points", []):
                pos = pt.get("position") or {}
                x, y, z = unity_to_ue_cm((pos.get("x", 0.0), pos.get("y", 0.0), pos.get("z", 0.0)))
                walk_pts.append((x, y, z))

    gate_circles = [
        (5800.0, 100.0, 950.0),   # West Gate
        (-5100.0, 600.0, 750.0),  # East Gate
        (5500.0, 5300.0, 750.0),  # Growers west service opening
        (3000.0, 5400.0, 780.0),  # Growers receiving bay
    ]
    for spec in nav_setup.NAV_LINK_SPECS:
        lx, ly, _ = unity_to_ue_cm(spec["left_unity"])
        rx, ry, _ = unity_to_ue_cm(spec["right_unity"])
        gate_circles.append((lx, ly, 450.0))
        gate_circles.append((rx, ry, 450.0))

    berms_site_circles = []
    if world_map_path.exists():
        wm = json.loads(world_map_path.read_text(encoding="utf-8"))
        for pl in wm.get("places", []):
            x, y, _ = unity_to_ue_cm((pl["x"], 0.0, pl["z"]))
            if pl.get("kind") in ("Site", "Waystation", "BermsPlace"):
                berms_site_circles.append((x, y, 1650.0))
            elif pl.get("kind") in ("Gate", "Workshop"):
                gate_circles.append((x, y, 800.0))

    berms_prop_circles = []
    burn_zone_centers = []
    bw_fp = json_root / "Interact" / "berms_world.json"
    if bw_fp.exists():
        bw = json.loads(bw_fp.read_text(encoding="utf-8"))
        for key in ("slates", "cairns", "lockedCaches", "freightPoints", "notices", "compassPoints", "wardenRescuePoints"):
            for item in bw.get(key, []):
                pos = (item.get("transform") or {}).get("position") or item.get("position")
                if pos:
                    x, y, _ = unity_to_ue_cm(pos)
                    berms_prop_circles.append((x, y, 650.0))
        for bz in bw.get("burnZones", []):
            pos = (bz.get("transform") or {}).get("position") or bz.get("position")
            if pos:
                x, y, _ = unity_to_ue_cm(pos)
                burn_zone_centers.append((x, y, float(bz.get("radius", 25.0)) * 100.0))
                berms_prop_circles.append((x, y, 900.0))

    combat_fp = json_root / "Combat" / "world.json"
    if combat_fp.exists():
        cw = json.loads(combat_fp.read_text(encoding="utf-8"))
        for enc in cw.get("encounters", []):
            pos = enc.get("position")
            if pos:
                x, y, _ = unity_to_ue_cm(pos)
                berms_site_circles.append((x, y, 1150.0))
        for key in ("salvageNodes", "waystations", "rangeTargets", "rangeResetStations"):
            for item in cw.get(key, []):
                pos = item.get("position")
                if pos:
                    x, y, _ = unity_to_ue_cm(pos)
                    berms_prop_circles.append((x, y, 600.0))

    # Build a 20 m spatial hash for fast walk_pts lookups
    walk_grid = defaultdict(list)
    for wx, wy, wz in walk_pts:
        walk_grid[(int(math.floor(wx / 500.0)), int(math.floor(wy / 500.0)))].append((wx, wy, wz))

    return {
        "growers_poly": growers_poly,
        "walk_pts": walk_pts,
        "walk_grid": walk_grid,
        "gate_circles": gate_circles,
        "garage_boxes": EAST_GATE_GARAGE_BOXES_CM,
        "berms_site_circles": berms_site_circles,
        "berms_prop_circles": berms_prop_circles,
        "burn_zone_centers": burn_zone_centers,
    }


def min_walk_dist_cm(x_cm: float, y_cm: float, keepout: dict) -> float:
    gx = int(math.floor(x_cm / 500.0))
    gy = int(math.floor(y_cm / 500.0))
    best = 1e18
    wg = keepout["walk_grid"]
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            for wx, wy, _ in wg.get((gx + dx, gy + dy), ()):
                d = math.hypot(x_cm - wx, y_cm - wy)
                if d < best:
                    best = d
    return best


def is_ward_point_clear(
    x_cm: float,
    y_cm: float,
    keepout: dict,
    footprint_radius_cm: float,
    allow_near_walk: bool = False,
) -> bool:
    """True when (x_cm, y_cm) does not collide with garage bays, Growers route, gates, or NPC walk paths."""
    pad = float(footprint_radius_cm)
    for x0, x1, y0, y1 in keepout["garage_boxes"]:
        if (x0 - pad) <= x_cm <= (x1 + pad) and (y0 - pad) <= y_cm <= (y1 + pad):
            return False
    for cx, cy, r in keepout["gate_circles"]:
        if math.hypot(x_cm - cx, y_cm - cy) < (r + pad):
            return False
    if keepout["growers_poly"]:
        route_clear = 550.0 + pad if not allow_near_walk else 360.0 + pad
        if polyline_min_dist_2d(x_cm, y_cm, keepout["growers_poly"]) < route_clear:
            return False
    walk_clear = (90.0 if allow_near_walk else 210.0) + pad * 0.5
    if min_walk_dist_cm(x_cm, y_cm, keepout) < walk_clear:
        return False
    return True


def berms_trail_distance_cm(x_cm: float, y_cm: float) -> float:
    return min(polyline_min_dist_2d(x_cm, y_cm, p) for p in BERMS_TRAIL_POLYLINES_CM)


def is_berms_point_clear(
    x_cm: float,
    y_cm: float,
    keepout: dict,
    kind: str,
    footprint_radius_cm: float = 0.0,
) -> bool:
    """Check Outer Berms keep-out constraints for 'macro' (hills/ridges), 'boulder', or 'scatter' (foliage/scree)."""
    if x_cm < 6400.0 or x_cm > 52500.0 or y_cm < -17500.0 or y_cm > 15200.0:
        return False
    for cx, cy, r in keepout["gate_circles"]:
        if math.hypot(x_cm - cx, y_cm - cy) < (r + footprint_radius_cm):
            return False

    trail_d = berms_trail_distance_cm(x_cm, y_cm)
    if kind == "macro":
        if trail_d < (720.0 + footprint_radius_cm * 0.55):
            return False
        for cx, cy, r in keepout["berms_site_circles"]:
            if math.hypot(x_cm - cx, y_cm - cy) < (r + footprint_radius_cm * 0.5):
                return False
        for cx, cy, r in keepout["berms_prop_circles"]:
            if math.hypot(x_cm - cx, y_cm - cy) < (r + footprint_radius_cm * 0.45):
                return False
    elif kind == "boulder":
        if trail_d < (620.0 + footprint_radius_cm * 0.4):
            return False
        for cx, cy, r in keepout["berms_site_circles"]:
            if math.hypot(x_cm - cx, y_cm - cy) < (r * 0.72 + footprint_radius_cm):
                return False
        for cx, cy, r in keepout["berms_prop_circles"]:
            if math.hypot(x_cm - cx, y_cm - cy) < (r * 0.75 + footprint_radius_cm):
                return False
    else:  # 'scatter' (foliage / scree / wash cobbles)
        if trail_d < 460.0:
            return False
        for cx, cy, r in keepout["berms_site_circles"]:
            if math.hypot(x_cm - cx, y_cm - cy) < (r * 0.48):
                return False
        for cx, cy, r in keepout["berms_prop_circles"]:
            if math.hypot(x_cm - cx, y_cm - cy) < (r * 0.55):
                return False
    return True


def classify_berms_biome(x_cm: float, y_cm: float, keepout: dict) -> str:
    """Deterministic seeded biome classification across the Outer Berms bowl."""
    # 1. Burn-zone fringes (ring outside the inner burn-zone core)
    for bx, by, br in keepout.get("burn_zone_centers", ()):
        if math.hypot(x_cm - bx, y_cm - by) < (br + 3600.0):
            return "burn_fringe"

    # 2. Roadside verge along main Berms corridors
    trail_d = berms_trail_distance_cm(x_cm, y_cm)
    if 460.0 <= trail_d <= 1450.0:
        return "roadside_verge"

    # 3. Winding dry arroyo / wash channels carved via low-frequency domain-warped sine + FBM
    x_m = x_cm * 0.01
    y_m = y_cm * 0.01
    warp = (fbm2(x_m * 0.014, y_m * 0.014, 7101, 3) - 0.5) * 34.0
    wash_channel_a = abs((y_m - 12.0 + warp) - 24.0 * math.sin(x_m * 0.016))
    wash_channel_b = abs((y_m + 68.0 - warp * 0.8) + 18.0 * math.cos(x_m * 0.013))
    if min(wash_channel_a, wash_channel_b) < 12.0:
        return "arroyo_wash"

    # 4. Rocky ridges vs wind-swept dune swells
    ridge_val = fbm2(x_m * 0.018 + 3.7, y_m * 0.018 + 9.1, 7202, 3)
    if ridge_val > 0.56 or abs(y_m) > 125.0:
        return "rocky_ridge"
    return "dune_swell"


# ---------------------------------------------------------------------------
# Pure placement planners (return candidate dicts with Unreal cm transforms)


def _cand(
    mesh: str,
    district: str,
    x_cm: float,
    y_cm: float,
    z_offset_cm: float,
    yaw_deg: float,
    scale_xyz: tuple[float, float, float],
    cull_tier: str,
    tilt_to_normal: float = 0.0,
    biome: str = "",
    requires_ground: bool = True,
    max_ground_z: float = 45.0,
    min_ground_z: float = -300.0,
    max_slope_deg: float = 34.0,
    flatness_radius_cm: float = 0.0,
) -> dict:
    return {
        "mesh": mesh,
        "district": district,
        "x_cm": round(float(x_cm), 2),
        "y_cm": round(float(y_cm), 2),
        "z_offset_cm": round(float(z_offset_cm), 2),
        "yaw_deg": round(float(yaw_deg), 2),
        "scale": [round(float(s), 3) for s in scale_xyz],
        "cull_tier": cull_tier,
        "tilt_to_normal": float(tilt_to_normal),
        "biome": biome,
        "collision": mesh in STRUCTURAL_COLLISION_MESHES,
        "requires_ground": requires_ground,
        "max_ground_z": float(max_ground_z),
        "min_ground_z": float(min_ground_z),
        "max_slope_deg": float(max_slope_deg),
        "flatness_radius_cm": float(flatness_radius_cm),
    }


def plan_ward_mechanic_candidates(keepout: dict) -> list[dict]:
    """Generate Ward Mechanic / East Gate Garage / Works / Freight yard-edge grading candidates."""
    out = []

    # 1. Curated East Gate Garage apron & Wash Gantry drainage / slabs / curbs
    curated = (
        ("SM_TD_YardDrainTrench", "Karaveen", -6800.0, -1180.0, -1.5, 0.0, (1.0, 1.0, 1.0), "ward_detail", 20.0),
        ("SM_TD_YardDrainTrench", "Karaveen", -6300.0, -280.0, -1.5, 90.0, (0.95, 1.0, 1.0), "ward_detail", 20.0),
        ("SM_TD_CrackedApronSlab", "Karaveen", -7560.0, -1620.0, -2.0, 8.0, (1.0, 1.0, 1.0), "ward_ground", 55.0),
        ("SM_TD_CrackedApronSlab", "Karaveen", -6420.0, -2450.0, -2.0, -5.0, (1.0, 0.95, 1.0), "ward_ground", 55.0),
        ("SM_TD_CrackedApronSlab", "Karaveen", -7600.0, 320.0, -2.0, 84.0, (0.95, 1.0, 1.0), "ward_ground", 55.0),
        ("SM_TD_CurbStone_Seg", "Karaveen", -6180.0, -2640.0, -4.0, 2.0, (1.0, 1.0, 1.0), "ward_detail", 50.0),
        ("SM_TD_CurbStone_Seg", "Karaveen", -5820.0, -2640.0, -4.0, -1.0, (1.0, 1.0, 1.0), "ward_detail", 50.0),
        ("SM_TD_CurbStone_Seg", "Karaveen", -7560.0, 2240.0, -4.0, 90.0, (1.0, 1.0, 1.0), "ward_detail", 50.0),
        ("SM_TD_CurbStone_Seg", "Karaveen", -7560.0, 2560.0, -4.0, 92.0, (1.0, 1.0, 1.0), "ward_detail", 50.0),
        ("SM_TD_RubbleGravelPile", "Karaveen", -5180.0, -2780.0, -6.0, 28.0, (1.1, 1.0, 0.85), "ward_detail", 90.0),
        ("SM_TD_RubbleGravelPile", "Freight", -8420.0, 2320.0, -6.0, -42.0, (1.0, 0.95, 0.80), "ward_detail", 90.0),
    )
    for mesh, dist, x, y, dz, yaw, scl, tier, rad in curated:
        if is_ward_point_clear(x, y, keepout, footprint_radius_cm=rad, allow_near_walk=True):
            out.append(_cand(mesh, dist, x, y, dz, yaw, scl, tier, biome="mechanic_curated", max_ground_z=38.0, min_ground_z=-40.0))

    # 2. Graded dirt/gravel yard tracks along Works, Freight & Karaveen shoulders
    track_points = (
        ("Freight", -8250.0, 2800.0, 6.0),
        ("Freight", -8220.0, 3420.0, 2.0),
        ("Freight", -7980.0, 4050.0, -14.0),
        ("Freight", -6800.0, 6150.0, 88.0),
        ("Freight", -6180.0, 6160.0, 90.0),
        ("Works", -9650.0, -3450.0, 74.0),
        ("Works", -10280.0, -3650.0, 68.0),
        ("Works", -11400.0, -3980.0, 82.0),
        ("Works", -12100.0, -4120.0, 88.0),
        ("Works", -12950.0, -4320.0, 92.0),
    )
    for dist, x, y, yaw in track_points:
        if is_ward_point_clear(x, y, keepout, footprint_radius_cm=120.0, allow_near_walk=True):
            out.append(_cand(
                "SM_TD_GradedPath_Strip", dist, x, y, -1.5, yaw, (1.05, 1.0, 1.0),
                "ward_ground", biome="mechanic_track", max_ground_z=40.0, min_ground_z=-40.0,
            ))

    # 3. Perimeter wall embankments along Works, Freight, and Karaveen outer walls
    wall_banks = (
        ("Works", -13850.0, -5600.0, 90.0),
        ("Works", -13850.0, -4600.0, 90.0),
        ("Works", -12900.0, -5880.0, 0.0),
        ("Works", -11850.0, -5880.0, 0.0),
        ("Works", -10400.0, -6100.0, 2.0),
        ("Freight", -8950.0, 5600.0, 88.0),
        ("Freight", -8950.0, 4400.0, 90.0),
        ("Freight", -7200.0, 6580.0, 180.0),
        ("Karaveen", -8850.0, -2450.0, 180.0),
        ("Karaveen", -5200.0, -3950.0, 0.0),
    )
    for idx, (dist, x, y, yaw) in enumerate(wall_banks):
        if is_ward_point_clear(x, y, keepout, footprint_radius_cm=340.0, allow_near_walk=False):
            sx = 0.9 + 0.25 * _hash2(idx, 11, 801)
            sz = 0.72 + 0.28 * _hash2(idx, 12, 801)
            out.append(_cand(
                "SM_TD_EarthMound_Long", dist, x, y, -8.5, yaw, (sx, 0.95, sz),
                "ward_ground", biome="mechanic_bank", max_ground_z=40.0, min_ground_z=-40.0,
            ))
            # Tucked dry bunchgrass along embankment base
            for g_i in range(2):
                ox = x + (_hash2(idx, g_i, 802) - 0.5) * 420.0
                oy = y + (_hash2(idx, g_i, 803) - 0.5) * 160.0
                out.append(_cand(
                    "SM_TD_BunchGrass_A" if g_i == 0 else "SM_TD_BunchGrass_B",
                    dist, ox, oy, -1.0, _hash2(idx, g_i, 804) * 360.0,
                    (0.85, 0.85, 0.85), "foliage_tiny", biome="mechanic_weed",
                    max_ground_z=65.0, min_ground_z=-40.0,
                ))

    # 4. Walkable rough earth swells across open unpaved Mechanic / Works / Freight yards
    for ix in range(-13600, -4900, 620):
        for iy in range(-5700, 6300, 620):
            jx = ix + (_hash2(ix, iy, 811) - 0.5) * 280.0
            jy = iy + (_hash2(ix, iy, 812) - 0.5) * 280.0
            if _hash2(ix, iy, 813) < 0.38:
                continue
            if not is_ward_point_clear(jx, jy, keepout, footprint_radius_cm=190.0, allow_near_walk=False):
                continue
            dist = "Works" if jy < -2500.0 or jx < -9600.0 else ("Freight" if jy > 2800.0 else "Karaveen")
            sxy = 0.78 + 0.34 * _hash2(ix, iy, 814)
            sz = 0.70 + 0.35 * _hash2(ix, iy, 815)
            out.append(_cand(
                "SM_TD_EarthMound_Wide", dist, jx, jy, -5.0, _hash2(ix, iy, 816) * 360.0,
                (sxy, sxy * 0.92, sz), "ward_ground", biome="mechanic_swell",
                max_ground_z=36.0, min_ground_z=-40.0,
            ))
            if _hash2(ix, iy, 817) > 0.68:
                out.append(_cand(
                    "SM_TD_BunchGrass_A", dist, jx + 95.0, jy - 80.0, -1.0,
                    _hash2(ix, iy, 818) * 360.0, (0.75, 0.75, 0.75),
                    "foliage_tiny", biome="mechanic_weed", max_ground_z=55.0, min_ground_z=-40.0,
                ))

    return out


def plan_ward_garden_candidates(keepout: dict) -> list[dict]:
    """Generate Ward Garden / Growers & Southern Courts terraced beds, runnels, flagstones & herbs."""
    out = []

    # 1. Terraced garden beds + irrigation runnels in open Growers pockets (UE X in [-5600..+3800], Y in [2600..6900])
    # Strictly avoid growers_route.json (Y ~ 5380..5420) and walkways!
    bed_zones = (
        # North Growers margin (north of freight lane Y=5400 -> Y ~ 6250..6650)
        (-3800.0, 6420.0, 4.0),
        (-2600.0, 6460.0, -2.0),
        (-1100.0, 6420.0, 3.0),
        (500.0, 6450.0, 0.0),
        (1900.0, 6420.0, -4.0),
        # Mid Growers pockets (between north wall Y=4450 and route Y=5400, plus south pockets Y=2800..4200)
        (-3600.0, 4680.0, 2.0),
        (-2200.0, 4650.0, 0.0),
        (-800.0, 4680.0, -3.0),
        (900.0, 4660.0, 1.0),
        (2200.0, 4640.0, -2.0),
        (-3400.0, 3300.0, 90.0),
        (-1800.0, 3250.0, 88.0),
        (600.0, 3250.0, 92.0),
        (2100.0, 3300.0, 86.0),
        # Cistern & Seed Court outer shoulders (Y ~ -7900..-6800)
        (-6900.0, -7850.0, 2.0),
        (-8900.0, -7850.0, -3.0),
        (-3400.0, -7850.0, 0.0),
        (1100.0, -7850.0, 4.0),
    )

    for idx, (bx, by, yaw) in enumerate(bed_zones):
        dist = "Growers" if by > 0.0 else "Courts"
        if not is_ward_point_clear(bx, by, keepout, footprint_radius_cm=230.0, allow_near_walk=False):
            continue
        out.append(_cand(
            "SM_TD_GardenTerraceBed", dist, bx, by, -3.0, yaw, (0.96, 0.96, 1.0),
            "ward_detail", biome="garden_terrace", max_ground_z=38.0, min_ground_z=-40.0,
        ))
        # Populate 4 herb/scrub plants seated directly onto the raised bed soil (+28 cm local Z)
        rad_yaw = math.radians(yaw)
        ca, sa = math.cos(rad_yaw), math.sin(rad_yaw)
        for p_idx, lx in enumerate((-155.0, -55.0, 55.0, 155.0)):
            ly = (_hash2(idx, p_idx, 901) - 0.5) * 75.0
            px = bx + lx * ca - ly * sa
            py = by + lx * sa + ly * ca
            mesh = "SM_TD_GardenHerbCluster" if p_idx != 2 else "SM_TD_DesertScrub_A"
            tier = "foliage_tiny" if p_idx != 2 else "foliage_shrub"
            pscl = 0.85 + 0.30 * _hash2(idx, p_idx, 902)
            out.append(_cand(
                mesh, dist, px, py, 27.0, _hash2(idx, p_idx, 903) * 360.0,
                (pscl, pscl, pscl), tier, biome="garden_crop",
                max_ground_z=45.0, min_ground_z=-40.0,
            ))

        # Flanking irrigation runnel beside every second terrace bed
        if idx % 2 == 0:
            rx = bx - 175.0 * sa
            ry = by + 175.0 * ca
            if is_ward_point_clear(rx, ry, keepout, footprint_radius_cm=95.0, allow_near_walk=True):
                out.append(_cand(
                    "SM_TD_IrrigationRunnel", dist, rx, ry, -1.5, yaw, (1.0, 1.0, 1.0),
                    "ward_detail", biome="garden_runnel", max_ground_z=38.0, min_ground_z=-40.0,
                ))

    # 2. Flagstone footpaths & graded garden paths connecting beds/courtyards
    path_spots = (
        ("Growers", -4100.0, 5920.0, 90.0, "SM_TD_FlagstoneCluster"),
        ("Growers", -3100.0, 5940.0, 84.0, "SM_TD_FlagstoneCluster"),
        ("Growers", -1800.0, 5920.0, 92.0, "SM_TD_FlagstoneCluster"),
        ("Growers", -400.0, 5920.0, 88.0, "SM_TD_FlagstoneCluster"),
        ("Growers", 1200.0, 5940.0, 90.0, "SM_TD_FlagstoneCluster"),
        ("Growers", -2400.0, 5960.0, 90.0, "SM_TD_GradedPath_Strip"),
        ("Growers", -1100.0, 5960.0, 88.0, "SM_TD_GradedPath_Strip"),
        ("Growers", 600.0, 5960.0, 92.0, "SM_TD_GradedPath_Strip"),
        ("Courts", -7800.0, -7350.0, 90.0, "SM_TD_FlagstoneCluster"),
        ("Courts", -4900.0, -7350.0, 88.0, "SM_TD_FlagstoneCluster"),
        ("Courts", -500.0, -7350.0, 92.0, "SM_TD_FlagstoneCluster"),
    )
    for dist, x, y, yaw, mesh in path_spots:
        if is_ward_point_clear(x, y, keepout, footprint_radius_cm=110.0, allow_near_walk=True):
            out.append(_cand(
                mesh, dist, x, y, -1.8, yaw, (1.0, 1.0, 1.0),
                "ward_ground", biome="garden_path", max_ground_z=38.0, min_ground_z=-40.0,
            ))

    # 3. Gentle walkable earth swells + perimeter embankments + crevice herbs across unpaved Growers margins
    for ix in range(-4400, 3800, 620):
        for iy in range(4600, 6800, 560):
            jx = ix + (_hash2(ix, iy, 921) - 0.5) * 260.0
            jy = iy + (_hash2(ix, iy, 922) - 0.5) * 260.0
            if _hash2(ix, iy, 923) < 0.36:
                continue
            if not is_ward_point_clear(jx, jy, keepout, footprint_radius_cm=190.0, allow_near_walk=False):
                continue
            sxy = 0.72 + 0.32 * _hash2(ix, iy, 924)
            sz = 0.70 + 0.35 * _hash2(ix, iy, 925)
            out.append(_cand(
                "SM_TD_EarthMound_Wide", "Growers", jx, jy, -5.0, _hash2(ix, iy, 926) * 360.0,
                (sxy, sxy * 0.9, sz), "ward_ground", biome="garden_swell",
                max_ground_z=36.0, min_ground_z=-40.0,
            ))
            if _hash2(ix, iy, 927) > 0.52:
                mesh = "SM_TD_GardenHerbCluster" if _hash2(ix, iy, 928) > 0.4 else "SM_TD_BunchGrass_B"
                out.append(_cand(
                    mesh, "Growers", jx + 80.0, jy + 60.0, -1.0,
                    _hash2(ix, iy, 929) * 360.0, (0.85, 0.85, 0.85),
                    "foliage_tiny", biome="garden_edge_herb", max_ground_z=55.0, min_ground_z=-40.0,
                ))

    # Perimeter embankments along Growers north & west walls
    for idx, (gx, gy, yaw) in enumerate((
        (-3900.0, 6880.0, 180.0),
        (-2200.0, 6880.0, 180.0),
        (-500.0, 6880.0, 180.0),
        (1200.0, 6880.0, 180.0),
        (3600.0, 6600.0, 150.0),
        (4150.0, 3800.0, 90.0),
    )):
        if is_ward_point_clear(gx, gy, keepout, footprint_radius_cm=175.0, allow_near_walk=False):
            out.append(_cand(
                "SM_TD_EarthMound_Long", "Growers", gx, gy, -8.5, yaw, (0.95, 0.95, 0.78),
                "ward_ground", biome="garden_bank", max_ground_z=40.0, min_ground_z=-40.0,
            ))

    return out


def plan_berms_biome_candidates(keepout: dict, seed: int = 20261207) -> list[dict]:
    """Deterministic static procedural generation for Outer Berms hills, ridges, boulders, washes & foliage."""
    out = []

    # 1. Macro Landforms (Hills, Stratified Ridges, Mesas) on 34 m jittered grid with 28 m Poisson separation
    macro_placed: list[tuple[float, float]] = []
    for ix in range(7400, 50400, 3400):
        for iy in range(-16200, 14200, 3400):
            hx = ix + (_hash2(ix, iy, seed + 1) - 0.5) * 2200.0
            hy = iy + (_hash2(ix, iy, seed + 2) - 0.5) * 2200.0
            if _hash2(ix, iy, seed + 3) < 0.34:
                continue
            biome = classify_berms_biome(hx, hy, keepout)
            if biome in ("roadside_verge", "arroyo_wash"):
                continue
            if not is_berms_point_clear(hx, hy, keepout, kind="macro", footprint_radius_cm=950.0):
                continue
            if any(math.hypot(hx - px, hy - py) < 2800.0 for px, py in macro_placed):
                continue
            macro_placed.append((hx, hy))

            r_pick = _hash2(ix, iy, seed + 4)
            if biome == "rocky_ridge":
                mesh = "SM_TD_BermsRidge_Strata" if r_pick < 0.62 else "SM_TD_BermsMesa_Cap"
                sxy = 0.88 + 0.34 * _hash2(ix, iy, seed + 5)
                sz = 0.85 + 0.38 * _hash2(ix, iy, seed + 6)
                z_sink = -110.0
                flat_r = 850.0
            else:
                mesh = "SM_TD_BermsHill_Broad"
                sxy = 0.92 + 0.42 * _hash2(ix, iy, seed + 5)
                sz = 0.78 + 0.42 * _hash2(ix, iy, seed + 6)
                z_sink = -95.0
                flat_r = 1050.0
            out.append(_cand(
                mesh, "OuterBerms", hx, hy, z_sink, _hash2(ix, iy, seed + 7) * 360.0,
                (sxy, sxy * (0.85 + 0.25 * _hash2(ix, iy, seed + 8)), sz),
                "berms_hero", tilt_to_normal=0.0, biome=biome,
                max_ground_z=2600.0, min_ground_z=-1000.0, max_slope_deg=13.0,
                flatness_radius_cm=flat_r,
            ))

    # 2. Hierarchical Boulder -> Medium Rock -> Scree Skirt -> Leeward Foliage Clusters (19 m grid)
    boulder_placed: list[tuple[float, float]] = []
    for ix in range(6900, 50800, 1900):
        for iy in range(-16600, 14600, 1900):
            bx = ix + (_hash2(ix, iy, seed + 21) - 0.5) * 1400.0
            by = iy + (_hash2(ix, iy, seed + 22) - 0.5) * 1400.0
            biome = classify_berms_biome(bx, by, keepout)
            thresh = {"rocky_ridge": 0.42, "burn_fringe": 0.50, "arroyo_wash": 0.65, "roadside_verge": 0.74, "dune_swell": 0.76}[biome]
            if _hash2(ix, iy, seed + 23) < thresh:
                continue
            if not is_berms_point_clear(bx, by, keepout, kind="boulder", footprint_radius_cm=260.0):
                continue
            if any(math.hypot(bx - px, by - py) < 1100.0 for px, py in boulder_placed):
                continue
            boulder_placed.append((bx, by))

            b_mesh = "SM_TD_Boulder_Large_A" if _hash2(ix, iy, seed + 24) < 0.52 else "SM_TD_Boulder_Large_B"
            b_scl = 0.78 + 0.58 * _hash2(ix, iy, seed + 25)
            out.append(_cand(
                b_mesh, "OuterBerms", bx, by, -35.0, _hash2(ix, iy, seed + 26) * 360.0,
                (b_scl, b_scl * (0.85 + 0.28 * _hash2(ix, iy, seed + 27)), b_scl * (0.75 + 0.35 * _hash2(ix, iy, seed + 28))),
                "berms_hero", tilt_to_normal=0.35, biome=biome,
                max_ground_z=2600.0, min_ground_z=-1000.0, max_slope_deg=35.0,
            ))

            # 2 satellite medium rocks around parent boulder
            n_sat = 2 if biome in ("rocky_ridge", "burn_fringe") else 1
            for s_i in range(n_sat):
                ang = _hash2(ix, iy, seed + 30 + s_i) * math.tau
                dist = 240.0 + 280.0 * _hash2(ix, iy, seed + 40 + s_i)
                sx = bx + math.cos(ang) * dist
                sy = by + math.sin(ang) * dist
                if is_berms_point_clear(sx, sy, keepout, kind="scatter"):
                    rmesh = "SM_TD_Rock_Med_A" if s_i % 2 == 0 else "SM_TD_Rock_Med_B"
                    rs = 0.75 + 0.60 * _hash2(ix, iy, seed + 50 + s_i)
                    out.append(_cand(
                        rmesh, "OuterBerms", sx, sy, -16.0, _hash2(ix, iy, seed + 60 + s_i) * 360.0,
                        (rs, rs * 0.92, rs * 0.85), "berms_med_rock", tilt_to_normal=0.55,
                        biome=biome, max_ground_z=2600.0, min_ground_z=-1000.0, max_slope_deg=38.0,
                    ))

            # Scree/cobble skirt + leeward (-X/+Y wind-sheltered) foliage pocket
            for k_i in range(2):
                ang = _hash2(ix, iy, seed + 70 + k_i) * math.tau
                dist = 210.0 + 260.0 * _hash2(ix, iy, seed + 80 + k_i)
                kx = bx + math.cos(ang) * dist
                ky = by + math.sin(ang) * dist
                if is_berms_point_clear(kx, ky, keepout, kind="scatter"):
                    sk_mesh = "SM_TD_WashCobbles" if biome == "arroyo_wash" else "SM_TD_ScreeCluster"
                    ks = 0.85 + 0.45 * _hash2(ix, iy, seed + 90 + k_i)
                    out.append(_cand(
                        sk_mesh, "OuterBerms", kx, ky, -6.0, _hash2(ix, iy, seed + 100 + k_i) * 360.0,
                        (ks, ks, ks * 0.85), "foliage_tiny", tilt_to_normal=0.75,
                        biome=biome, max_ground_z=2600.0, min_ground_z=-1000.0, max_slope_deg=40.0,
                    ))

            # Leeward grass/thorn sheltered behind boulder (wind blows mainly -X -> leeward +X/-X offset)
            lx = bx + 200.0 + 130.0 * _hash2(ix, iy, seed + 110)
            ly = by + (_hash2(ix, iy, seed + 111) - 0.5) * 260.0
            if is_berms_point_clear(lx, ly, keepout, kind="scatter"):
                f_mesh = "SM_TD_DryThornBush" if biome == "burn_fringe" else "SM_TD_BunchGrass_B"
                f_tier = "foliage_shrub" if f_mesh == "SM_TD_DryThornBush" else "foliage_tiny"
                fs = 0.85 + 0.50 * _hash2(ix, iy, seed + 112)
                out.append(_cand(
                    f_mesh, "OuterBerms", lx, ly, -4.0, _hash2(ix, iy, seed + 113) * 360.0,
                    (fs, fs, fs), f_tier, tilt_to_normal=0.45,
                    biome=biome, max_ground_z=2600.0, min_ground_z=-1000.0, max_slope_deg=38.0,
                ))

    # 3. Multi-Biome Arroyo Wash, Roadside Verge & Desert Scrub Scatter (11 m grid)
    for ix in range(6800, 50800, 1100):
        for iy in range(-16600, 14600, 1100):
            fx = ix + (_hash2(ix, iy, seed + 201) - 0.5) * 850.0
            fy = iy + (_hash2(ix, iy, seed + 202) - 0.5) * 850.0
            biome = classify_berms_biome(fx, fy, keepout)
            density = {
                "arroyo_wash": 0.58,
                "roadside_verge": 0.34,
                "rocky_ridge": 0.24,
                "dune_swell": 0.20,
                "burn_fringe": 0.16,
            }[biome]
            if _hash2(ix, iy, seed + 203) > density:
                continue
            if not is_berms_point_clear(fx, fy, keepout, kind="scatter"):
                continue

            pick = _hash2(ix, iy, seed + 204)
            if biome == "arroyo_wash":
                if pick < 0.22:
                    mesh, tier, scl_base = "SM_TD_WashCobbles", "foliage_tiny", 1.05
                elif pick < 0.50:
                    mesh, tier, scl_base = ("SM_TD_DesertScrub_A" if pick < 0.36 else "SM_TD_DesertScrub_B"), "foliage_shrub", 1.15
                elif pick < 0.66:
                    mesh, tier, scl_base = "SM_TD_AgaveCluster", "foliage_shrub", 1.0
                else:
                    mesh, tier, scl_base = ("SM_TD_BunchGrass_A" if pick < 0.83 else "SM_TD_BunchGrass_B"), "foliage_tiny", 1.1
            elif biome == "roadside_verge":
                if pick < 0.26:
                    mesh, tier, scl_base = "SM_TD_ScreeCluster", "foliage_tiny", 0.90
                elif pick < 0.42:
                    mesh, tier, scl_base = "SM_TD_Rock_Med_B", "berms_med_rock", 0.72
                else:
                    mesh, tier, scl_base = ("SM_TD_BunchGrass_A" if pick < 0.72 else "SM_TD_BunchGrass_B"), "foliage_tiny", 0.95
            elif biome == "burn_fringe":
                if pick < 0.45:
                    mesh, tier, scl_base = "SM_TD_DryThornBush", "foliage_shrub", 0.95
                else:
                    mesh, tier, scl_base = "SM_TD_ScreeCluster", "foliage_tiny", 0.95
            elif biome == "rocky_ridge":
                if pick < 0.32:
                    mesh, tier, scl_base = "SM_TD_AgaveCluster", "foliage_shrub", 0.95
                elif pick < 0.62:
                    mesh, tier, scl_base = "SM_TD_ScreeCluster", "foliage_tiny", 1.0
                else:
                    mesh, tier, scl_base = "SM_TD_DesertScrub_A", "foliage_shrub", 0.92
            else:  # dune_swell
                if pick < 0.35:
                    mesh, tier, scl_base = "SM_TD_DesertScrub_B", "foliage_shrub", 0.95
                else:
                    mesh, tier, scl_base = ("SM_TD_BunchGrass_A" if pick < 0.68 else "SM_TD_BunchGrass_B"), "foliage_tiny", 1.05

            s = scl_base * (0.78 + 0.48 * _hash2(ix, iy, seed + 205))
            out.append(_cand(
                mesh, "OuterBerms", fx, fy, -4.0, _hash2(ix, iy, seed + 206) * 360.0,
                (s, s, s), tier, tilt_to_normal=0.50,
                biome=biome, max_ground_z=2600.0, min_ground_z=-1000.0, max_slope_deg=38.0,
            ))

    return out


def make_bucket_key(cand: dict) -> tuple:
    """48 m spatial cell + mesh + collision + shadow + cull_tier bucket key."""
    cx = int(math.floor(float(cand["x_cm"]) / CELL_SIZE_CM))
    cy = int(math.floor(float(cand["y_cm"]) / CELL_SIZE_CM))
    return (
        cand["district"],
        cx,
        cy,
        cand["mesh"],
        bool(cand["collision"]),
        cand["cull_tier"],
    )


def quat_from_yaw_and_normal(yaw_deg: float, normal_xyz: tuple[float, float, float], tilt_blend: float) -> tuple[float, float, float, float]:
    """Pure-Python quaternion (x, y, z, w) combining world Z-yaw and partial tilt toward ground normal."""
    half_yaw = 0.5 * math.radians(float(yaw_deg))
    qz = (0.0, 0.0, math.sin(half_yaw), math.cos(half_yaw))
    nx, ny, nz = float(normal_xyz[0]), float(normal_xyz[1]), float(normal_xyz[2])
    nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
    if nlen < 1e-5 or nz < 0.1 or tilt_blend <= 1e-4:
        return qz
    nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
    ux = nx * tilt_blend
    uy = ny * tilt_blend
    uz = (1.0 - tilt_blend) + nz * tilt_blend
    ulen = math.sqrt(ux * ux + uy * uy + uz * uz)
    ux, uy, uz = ux / ulen, uy / ulen, uz / ulen
    # Shortest-arc quaternion from (0, 0, 1) to (ux, uy, uz): cross((0,0,1), u) = (-uy, ux, 0)
    dot_z = max(-1.0, min(1.0, uz))
    if dot_z > 0.99999:
        return qz
    w = 1.0 + dot_z
    qx, qy, qz_t = -uy, ux, 0.0
    qlen = math.sqrt(qx * qx + qy * qy + qz_t * qz_t + w * w)
    qt = (qx / qlen, qy / qlen, qz_t / qlen, w / qlen)
    # Compose qt * qz (tilt in world space after yaw)
    x1, y1, z1, w1 = qt
    x2, y2, z2, w2 = qz
    return (
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
    )


def group_into_48m_buckets(placements: list[dict]) -> dict[tuple, list[dict]]:
    buckets = defaultdict(list)
    for p in placements:
        buckets[make_bucket_key(p)].append(p)
    return dict(buckets)


# ---------------------------------------------------------------------------
# Unreal Editor implementation (only executed inside UE 5.9 Python)

_TD_PREAMBLE = r"""
#ifndef ASHFALL_TD_COMMON
#define ASHFALL_TD_COMMON 1
float TdHash(float2 p)
{
    float3 p3 = frac(float3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return frac((p3.x + p3.y) * p3.z);
}
float TdNoise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(
        lerp(TdHash(i), TdHash(i + float2(1, 0)), f.x),
        lerp(TdHash(i + float2(0, 1)), TdHash(i + float2(1, 1)), f.x),
        f.y);
}
float TdPackDisp(float h01, float dispCm, float maxCm)
{
    float s = saturate(dispCm / max(maxCm, 0.01));
    return saturate(0.5 + (saturate(h01) - 0.5) * s);
}
#endif
"""

_TD_SURFACE_HLSL = r"""
float3 wp = WSDemote(P);
float macroA = TdNoise(wp.xy * 0.0022 + float2(3.1, 7.7));
float macroB = TdNoise(wp.xy * 0.0110 + float2(17.4, 2.3));
float macro = macroA * 0.65 + macroB * 0.35;

// Per-instance subtle warm/cool organic variation
float3 tintShift = lerp(float3(0.90, 0.92, 0.96), float3(1.10, 1.03, 0.92), saturate(InstRand));
float3 instTint = lerp(float3(1.0, 1.0, 1.0), tintShift, saturate(PerInstTint));
float3 localBase = OrigBase * instTint * (0.86 + 0.28 * macro) * saturate(0.65 + 0.35 * VC.g);

// Top-surface desert wind dust accumulation
float dustNoise = TdNoise(wp.xy * 0.018 + float2(9.2, 4.1));
float topDust = smoothstep(0.52, 0.92, Nws.z) * saturate(DustAmt) * saturate(0.45 + 0.75 * dustNoise);
localBase = lerp(localBase, DustCol.rgb * (0.88 + 0.24 * macroB), topDust);
float localRough = clamp(lerp(OrigRough, 0.94, topDust * 0.65) + (macroB - 0.5) * 0.08, 0.08, 0.98);

// Elevation-independent RVT ground skirt blend via VertexColor.r (0 at buried skirt -> 1 on upper body)
float skirtMask = 1.0 - smoothstep(0.02, 0.34, VC.r + (macroB - 0.5) * 0.16);
float blendAlpha = saturate(skirtMask * saturate(RvtStrength));

float rvtEnergy = dot(max(RvtBase, 0.0), float3(1.0, 1.0, 1.0));
float rvtValid = saturate(rvtEnergy * 18.0);
float3 groundBase = lerp(FallbackDust.rgb * (0.86 + 0.24 * macroB), RvtBase, rvtValid);
float groundRough = lerp(0.90, saturate(RvtRough), rvtValid);
float3 safeRvtN = dot(RvtNormal, RvtNormal) > 1e-4 ? normalize(RvtNormal) : OrigNormal;
float3 groundNormal = lerp(OrigNormal, safeRvtN, rvtValid);

NormalOut = normalize(lerp(OrigNormal, groundNormal, blendAlpha));
RoughOut = clamp(lerp(localRough, groundRough, blendAlpha), 0.06, 0.98);
AOOut = saturate(lerp(OrigAO * (0.72 + 0.28 * VC.g), 1.0, blendAlpha * 0.75));
return lerp(localBase, groundBase, blendAlpha);
"""

_TD_DISP_HLSL = r"""
float3 wp = WSDemote(P);
float n = TdNoise(wp.xy * 0.025 + wp.z * 0.018) * 0.65 + TdNoise(wp.xy * 0.090 + 3.7) * 0.35;
return TdPackDisp(n, DispCm, 3.5);
"""


def _import_textures(ctx, force: bool) -> dict[str, dict[str, object]]:
    tex_map: dict[str, dict[str, object]] = {}
    for png in sorted(SRC_TEX_DIR.glob("T_TD_*.png")):
        stem = png.stem
        prefix, suffix = stem.rsplit("_", 1)
        dest = f"{DEST_TEX}/{stem}"
        is_norm = suffix.lower() == "normal"
        is_orm = suffix.lower() == "orm"
        if force or not ue.exists(dest) or EH.asset_is_stale(dest, png, False, PROJ_DIR):
            objs = EH.import_asset(png, dest)
            tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), ue.load(dest))
            if tex is not None:
                tex.set_editor_property("srgb", not (is_norm or is_orm))
                if is_norm:
                    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                elif is_orm:
                    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                EH.save_asset(tex)
        else:
            tex = ue.load(dest)
        if tex is not None:
            tex_map.setdefault(prefix, {})[suffix] = tex
    ctx.info(f"terrain_dress: textures ready ({len(tex_map)} sets)")
    return tex_map


def _build_master_terrain_dress(ctx, defaults: dict):
    from . import build_materials as B

    mat = ue.create_asset(MASTER_TERRAIN_DRESS, unreal.Material, unreal.MaterialFactoryNew())
    lib = ue.mel()
    lib.delete_all_material_expressions(mat)
    mat.set_editor_property("material_domain", ue.enum_value("MaterialDomain", "MD_SURFACE"))
    mat.set_editor_property("blend_mode", ue.enum_value("BlendMode", "BLEND_OPAQUE"))
    mat.set_editor_property("two_sided", False)
    mat.set_editor_property("tangent_space_normal", True)

    ue.try_set(mat, "enable_tessellation", True, ctx)
    ue.try_set(mat, "enable_displacement_fade", True, ctx)
    if hasattr(unreal, "DisplacementScaling"):
        ds = unreal.DisplacementScaling()
        ds.set_editor_property("magnitude", 3.5)
        ds.set_editor_property("center", 0.5)
        ue.try_set(mat, "displacement_scaling", ds, ctx)
    if hasattr(unreal, "DisplacementFadeRange"):
        dfr = unreal.DisplacementFadeRange()
        dfr.set_editor_property("start_size_pixels", 8.0)
        dfr.set_editor_property("end_size_pixels", 2.0)
        ue.try_set(mat, "displacement_fade_range", dfr, ctx)

    g = B.Graph(mat)
    tc = g.expr("MaterialExpressionTextureCoordinate", coordinate_index=0)
    uv = g.mul(tc, g.scalar("UVScale", 1.0))

    t_base = g.texture("BaseColorTex", "color", defaults["T_Default_White"], uv)
    t_norm = g.texture("NormalTex", "normal", defaults["T_Default_Normal"], uv)
    t_orm = g.texture("ORMTex", "data", defaults["T_Default_White_Linear"], uv)

    orig_base = g.mul(g.vector("BaseColor", (1.0, 1.0, 1.0, 1.0)), t_base, ("RGB",), ("RGB",))
    orig_norm = g.lerp(g.const3((0.0, 0.0, 1.0)), t_norm, g.scalar("NormalScale", 1.0), b_out=("RGB",))
    orig_ao = g.mask(t_orm, "R", ("RGBA",))
    orig_rough = g.mul(g.mask(t_orm, "G", ("RGBA",)), g.scalar("RoughnessScale", 1.0))

    rvt = ue.load(RVT_ASSET_PATH)
    rvt_sample = g.expr("MaterialExpressionRuntimeVirtualTextureSampleParameter", parameter_name=unreal.Name("RVT_WardGround"))
    if rvt is not None:
        rvt_sample.set_editor_property("virtual_texture", rvt)
        mt = None
        try:
            mt = rvt.get_editor_property("material_type")
        except Exception:
            pass
        if mt is not None:
            ue.try_set(rvt_sample, "material_type", mt)
        for prop_n, val in (
            ("single_physical_space", True),
            ("b_single_physical_space", True),
            ("adaptive", False),
            ("b_adaptive", False),
        ):
            try:
                rvt_sample.set_editor_property(prop_n, val)
            except Exception:
                pass

    xform = g.expr("MaterialExpressionTransform")
    xform.set_editor_property("transform_source_type", ue.enum_value("MaterialVectorCoordTransformSource", "TRANSFORMSOURCE_WORLD"))
    xform.set_editor_property("transform_type", ue.enum_value("MaterialVectorCoordTransform", "TRANSFORM_TANGENT"))
    g.link(rvt_sample, xform, outs=("Normal",), ins=("", "Input"))

    wp = g.expr("MaterialExpressionWorldPosition")
    vnorm = g.expr("MaterialExpressionVertexNormalWS")
    vc = g.expr("MaterialExpressionVertexColor")
    inst_rand = g.expr("MaterialExpressionPerInstanceRandom")

    p_dust_col = g.vector("DustColor", (0.28, 0.18, 0.10, 1.0))
    p_dust_amt = g.scalar("DustAmount", 0.25)
    p_inst_tint = g.scalar("PerInstanceTintStrength", 0.14)
    p_rvt_str = g.scalar("RVTBlendStrength", 0.85)
    p_fallback = g.vector("RVTFallbackDustColor", (0.24, 0.15, 0.08, 1.0))

    custom = g.expr("MaterialExpressionCustom")
    custom.set_editor_property("description", "Ashfall TerrainDress Surface + RVT Skirt Blend")
    custom.set_editor_property("code", _TD_SURFACE_HLSL)
    custom.set_editor_property("preamble", _TD_PREAMBLE)
    custom.set_editor_property("output_type", ue.enum_value("CustomMaterialOutputType", "CMOT_FLOAT3"))

    inputs = [
        ("OrigBase", orig_base, ""),
        ("OrigNormal", orig_norm, ""),
        ("OrigRough", orig_rough, ""),
        ("OrigAO", orig_ao, ""),
        ("RvtBase", rvt_sample, "BaseColor"),
        ("RvtNormal", xform, ""),
        ("RvtRough", rvt_sample, "Roughness"),
        ("P", wp, ""),
        ("Nws", vnorm, ""),
        ("VC", vc, ""),
        ("InstRand", inst_rand, ""),
        ("DustCol", p_dust_col, "RGBA"),
        ("DustAmt", p_dust_amt, ""),
        ("PerInstTint", p_inst_tint, ""),
        ("RvtStrength", p_rvt_str, ""),
        ("FallbackDust", p_fallback, "RGBA"),
    ]
    ins = []
    for nm, _nd, _pin in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", unreal.Name(nm))
        ins.append(ci)
    custom.set_editor_property("inputs", ins)

    outs = []
    for nm, ot in (("NormalOut", "CMOT_FLOAT3"), ("RoughOut", "CMOT_FLOAT1"), ("AOOut", "CMOT_FLOAT1")):
        co = unreal.CustomOutput()
        co.set_editor_property("output_name", unreal.Name(nm))
        co.set_editor_property("output_type", ue.enum_value("CustomMaterialOutputType", ot))
        outs.append(co)
    custom.set_editor_property("additional_outputs", outs)

    for nm, nd, pin in inputs:
        g.link(nd, custom, outs=(pin,), ins=(nm,))

    g.out(custom, "MP_BASE_COLOR")
    g.out(custom, "MP_NORMAL", outs=("NormalOut",))
    g.out(custom, "MP_ROUGHNESS", outs=("RoughOut",))
    g.out(custom, "MP_AMBIENT_OCCLUSION", outs=("AOOut",))
    g.out(g.const(0.0), "MP_METALLIC")

    # Compute-safe Nanite displacement (no PerInstanceRandom or RVT inside displacement shader)
    disp_wp = g.expr("MaterialExpressionWorldPosition")
    disp_cm = g.scalar("NaniteDisplacementCm", 2.2)
    disp_node = g.expr("MaterialExpressionCustom")
    disp_node.set_editor_property("description", "Ashfall TerrainDress Displacement")
    disp_node.set_editor_property("code", _TD_DISP_HLSL)
    disp_node.set_editor_property("preamble", _TD_PREAMBLE)
    disp_node.set_editor_property("output_type", ue.enum_value("CustomMaterialOutputType", "CMOT_FLOAT1"))
    d_ins = []
    for nm in ("P", "DispCm"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", unreal.Name(nm))
        d_ins.append(ci)
    disp_node.set_editor_property("inputs", d_ins)
    g.link(disp_wp, disp_node, outs=("",), ins=("P",))
    g.link(disp_cm, disp_node, outs=("",), ins=("DispCm",))
    g.out(disp_node, "MP_DISPLACEMENT")

    B.finish(mat, ("MATUSAGE_INSTANCED_STATIC_MESHES", "MATUSAGE_NANITE", "MATUSAGE_STATIC_LIGHTING"), ctx)
    ue.save(mat)
    ctx.info(f"terrain_dress: compiled and saved {MASTER_TERRAIN_DRESS}")
    return mat


def _build_material_instances(ctx, tex_map: dict[str, dict[str, object]], master_td) -> dict[str, object]:
    mel = ue.mel()
    mis = {}

    for spec in OPAQUE_MAT_SPECS:
        mi_path = f"{DEST_MAT}/{spec['mi']}"
        mi = ue.load(mi_path)
        if mi is None:
            mi = ue.create_asset(mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master_td)
        mel.clear_all_material_instance_parameters(mi)

        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("UVScale"), float(spec["uv_scale"]))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("BaseColor"), unreal.LinearColor(*spec["base_color"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("RoughnessScale"), float(spec["roughness_scale"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("NormalScale"), float(spec["normal_scale"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("DustAmount"), float(spec["dust_amount"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("PerInstanceTintStrength"), float(spec["per_inst_tint"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("RVTBlendStrength"), float(spec["rvt_blend"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("NaniteDisplacementCm"), float(spec["disp_cm"]))

        tset = tex_map.get(spec["tex"], {})
        for key, param in (("BaseColor", "BaseColorTex"), ("Normal", "NormalTex"), ("ORM", "ORMTex")):
            if key in tset:
                mel.set_material_instance_texture_parameter_value(mi, unreal.Name(param), tset[key])

        pm = ue.load(spec["phys_mat"])
        if pm is not None:
            ue.try_set(mi, "phys_material", pm, ctx)
        mel.update_material_instance(mi)
        EH.save_asset(mi)
        mis[spec["slot"]] = mi

    master_fol = ue.load(MASTER_FOLIAGE)
    if master_fol is None:
        raise RuntimeError(f"Missing master foliage material: {MASTER_FOLIAGE}")
    fol_tex = tex_map.get("T_TD_DesertFoliage", {})

    for spec in FOLIAGE_MAT_SPECS:
        mi_path = f"{DEST_MAT}/{spec['mi']}"
        mi = ue.load(mi_path)
        if mi is None:
            mi = ue.create_asset(mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master_fol)
        mel.clear_all_material_instance_parameters(mi)

        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("BaseColor"), unreal.LinearColor(*spec["base_color"]))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("UVTransform"), unreal.LinearColor(1.0, 1.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Metallic"), 0.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("MetallicChannel"), unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Roughness"), 1.0)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("RoughnessIsSmoothness"), 0.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("RoughnessChannel"), unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("OcclusionStrength"), 1.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("OcclusionChannel"), unreal.LinearColor(1.0, 0.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("NormalScale"), 1.0)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("AlphaCutoff"), 0.42)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Saturation"), float(spec["saturation"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Translucency"), float(spec["translucency"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("WindStrength"), float(spec["wind_strength"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("LeafFlutter"), float(spec["leaf_flutter"]))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("BendHeight"), float(spec["bend_height"]))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("CanopyA"), unreal.LinearColor(1.0, 0.0, 0.22, 0.65))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("CanopyB"), unreal.LinearColor(0.55, 0.35, 1.0, 0.0))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("DryColor"), unreal.LinearColor(*spec["dry_color"]))

        for key, param in (
            ("BaseColor", "BaseColorTex"),
            ("Normal", "NormalTex"),
            ("ORM", "OcclusionTex"),
            ("ORM", "RoughnessTex"),
            ("ORM", "MetallicTex"),
        ):
            if key in fol_tex:
                mel.set_material_instance_texture_parameter_value(mi, unreal.Name(param), fol_tex[key])
        mel.update_material_instance(mi)
        EH.save_asset(mi)
        mis[spec["slot"]] = mi

    ctx.info(f"terrain_dress: material instances ready ({len(mis)})")
    return mis


def _import_meshes(ctx, mis: dict[str, object], force: bool) -> dict[str, object]:
    meshes = {}
    for glb in sorted(SRC_DIR.glob("SM_TD_*.glb")):
        name = glb.stem
        dest = f"{DEST_MESH}/{name}"
        want_nanite = name in STRUCTURAL_COLLISION_MESHES or "Rock_" in name or "Scree" in name or "Cobbles" in name or "Agave" in name or "GradedPath" in name or "Flagstone" in name or "Drain" in name or "Runnel" in name
        if force or not ue.exists(dest) or EH.asset_is_stale(dest, glb, False, PROJ_DIR):
            objs = interchange.import_file(glb, DEST_MESH, name, lambda g, n=want_nanite: interchange.configure_static(g, n))
            sm = next((o for o in objs if isinstance(o, unreal.StaticMesh)), ue.load(dest))
            if sm is None:
                for path in ue.list_assets(DEST_MESH):
                    if paths.object_path_to_package(path).rsplit("/", 1)[-1] == name:
                        sm = ue.load(paths.object_path_to_package(path))
                        break
            if sm is None:
                raise RuntimeError(f"Failed importing GLB {glb} -> {dest}")
            if paths.object_path_to_package(sm.get_path_name()) != dest:
                if ue.exists(dest):
                    ue.delete(dest)
                ue.rename(paths.object_path_to_package(sm.get_path_name()), dest)
                sm = ue.load(dest)
        else:
            sm = ue.load(dest)

        ns = sm.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", bool(want_nanite))
        sm.set_editor_property("nanite_settings", ns)

        if name in STRUCTURAL_COLLISION_MESHES:
            sme = ue.static_mesh_editor()
            hull_budgets = {
                "SM_TD_BermsHill_Broad": (16, 16, 100000),
                "SM_TD_BermsRidge_Strata": (12, 16, 100000),
                "SM_TD_BermsMesa_Cap": (12, 16, 100000),
                "SM_TD_Boulder_Large_A": (8, 16, 100000),
                "SM_TD_Boulder_Large_B": (8, 16, 100000),
                "SM_TD_RubbleGravelPile": (8, 16, 100000),
            }
            hulls, max_verts, precision = hull_budgets.get(name, (6, 16, 100000))
            sme.remove_collisions(sm)
            sme.set_convex_decomposition_collisions(sm, hulls, max_verts, precision)
            hull_cnt = int(sme.get_convex_collision_count(sm))
            if hull_cnt <= 0:
                sme.add_simple_collisions(sm, ue.enum_value("ScriptingCollisionShapeType", "NDOP18", "BOX"))
                hull_cnt = int(sme.get_convex_collision_count(sm))
            sme.set_collision_complexity(sm, unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
            ctx.info(f"terrain_dress: solid convex collision {name} convex_hulls={hull_cnt}")

        static_mats = list(sm.get_editor_property("static_materials"))
        for idx, smat in enumerate(static_mats):
            sname = str(smat.get_editor_property("material_slot_name"))
            if not sname or sname == "None":
                sname = str(smat.get_editor_property("imported_material_slot_name"))
            for key, mi in mis.items():
                if key.lower() in sname.lower():
                    sm.set_material(idx, mi)
                    break
        EH.save_asset(sm)
        meshes[name] = sm

    ctx.info(f"terrain_dress: meshes ready ({len(meshes)})")
    return meshes


def _project_nav_z(world, x_cm: float, y_cm: float):
    """Project (x_cm, y_cm) onto L_Ward's baked RecastNavMesh, returning (ok, z_cm) or (False, 0.0)."""
    query_extent = unreal.Vector(60.0, 60.0, 2600.0)
    loc = unreal.Vector(float(x_cm), float(y_cm), 200.0)
    try:
        res = unreal.NavigationSystemV1.project_point_to_navigation(world, loc, None, None, query_extent)
    except Exception:
        return False, 0.0
    if isinstance(res, tuple):
        ok_proj, out_loc = bool(res[0]), res[1]
    else:
        ok_proj, out_loc = res is not None, res
    if not ok_proj or out_loc is None:
        return False, 0.0
    if math.hypot(float(out_loc.x) - float(x_cm), float(out_loc.y) - float(y_cm)) > 55.0:
        return False, 0.0
    # Subtract 8 cm to compensate for RecastNavMesh 10 cm cell-height quantization so skirts seat flush.
    return True, float(out_loc.z) - 8.0


def _nav_ground_probe(world, x_cm: float, y_cm: float, max_ground_z: float, min_ground_z: float):
    """Fallback ground probe via baked RecastNavMesh + finite-difference normal estimate."""
    ok0, z0 = _project_nav_z(world, x_cm, y_cm)
    if not ok0:
        return False, 0.0, (0.0, 0.0, 1.0), "no_hit"
    if not (min_ground_z <= z0 <= max_ground_z):
        return False, z0, (0.0, 0.0, 1.0), f"out_of_z_band:{z0:.1f}"

    okx, zx = _project_nav_z(world, x_cm + 180.0, y_cm)
    oky, zy = _project_nav_z(world, x_cm, y_cm + 180.0)
    if okx and oky:
        dx_z = zx - z0
        dy_z = zy - z0
        # cross((180, 0, dx_z), (0, 180, dy_z)) = (-180*dx_z, -180*dy_z, 180*180)
        nx, ny, nz = -180.0 * dx_z, -180.0 * dy_z, 32400.0
        nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
        hn = (nx / nlen, ny / nlen, nz / nlen)
    else:
        hn = (0.0, 0.0, 1.0)
    return True, z0, hn, "ok_nav"


def _ground_probe(world, x_cm: float, y_cm: float, ignore_actors, max_ground_z: float, min_ground_z: float, ctx=None):
    """Downward single trace returning (ok, hit_z_cm, hit_normal_xyz, reason), with NavMesh fallback.

    For Ward locations (max_ground_z < 100 cm), trace from Z=+220 cm so overhanging roofs/canopies
    are bypassed while still catching ground, paving, and yard colliders.
    """
    start_z = 220.0 if max_ground_z < 100.0 else 3200.0
    end_z = -400.0 if max_ground_z < 100.0 else -2400.0
    start = unreal.Vector(float(x_cm), float(y_cm), start_z)
    end = unreal.Vector(float(x_cm), float(y_cm), end_z)
    try:
        res = unreal.SystemLibrary.line_trace_single(
            world,
            start,
            end,
            ue.enum_value("TraceTypeQuery", "TRACE_TYPE_QUERY1", "TraceTypeQuery1"),
            False,
            ignore_actors,
            ue.enum_value("DrawDebugTrace", "NONE"),
            True,
        )
    except Exception as e:
        return False, 0.0, (0.0, 0.0, 1.0), f"trace_err:{e}"

    if res is None:
        return _nav_ground_probe(world, x_cm, y_cm, max_ground_z, min_ground_z)

    hit = res[1] if (isinstance(res, tuple) and len(res) >= 2 and isinstance(res[0], bool)) else res
    if isinstance(res, tuple) and len(res) >= 1 and isinstance(res[0], bool) and not res[0]:
        return _nav_ground_probe(world, x_cm, y_cm, max_ground_z, min_ground_z)
    if hit is None:
        return _nav_ground_probe(world, x_cm, y_cm, max_ground_z, min_ground_z)

    tup = None
    try:
        tup = hit.to_tuple()
    except Exception:
        try:
            tup = unreal.GameplayStatics.break_hit_result(hit)
        except Exception as e:
            return False, 0.0, (0.0, 0.0, 1.0), f"unpack_err:{e}"

    if not tup or not tup[0]:
        return _nav_ground_probe(world, x_cm, y_cm, max_ground_z, min_ground_z)

    loc = tup[5] if len(tup) > 5 and tup[5] is not None else tup[4]
    nrm = tup[7] if len(tup) > 7 and tup[7] is not None else tup[6]
    hz = float(loc.z)
    hn = (float(nrm.x), float(nrm.y), float(nrm.z))

    # Extract hit actor/component safely across UE 5.9 HitResult tuple layouts
    hit_actor = None
    for idx in (9, 10):
        if len(tup) > idx and isinstance(tup[idx], unreal.Actor):
            hit_actor = tup[idx]
            break
    if hit_actor is not None:
        lbl = str(hit_actor.get_actor_label() or "").lower()
        cls_name = str(hit_actor.get_class().get_name())
        if any(k in lbl for k in ("garage", "wallpatch", "mule", "hauler", "bench", "salvage", "terminal")) or cls_name.startswith("AshfallVehicle") or cls_name.startswith("AshfallPerson"):
            return False, hz, hn, f"blocked_actor:{lbl}"

    if not (min_ground_z <= hz <= max_ground_z):
        return False, hz, hn, f"out_of_z_band:{hz:.1f}"

    return True, hz, hn, "ok"


def _run_trace_diag(world, ctx):
    probes = [
        ("Ward_Core", 0.0, 0.0),
        ("Ward_Growers", -1800.0, 5400.0),
        ("Berms_Cinderline", 14100.0, -200.0),
        ("Berms_Waystation", 26600.0, 5200.0),
        ("Berms_Bloomworks", 33700.0, -9000.0),
        ("Berms_Derrick", 28639.0, 13104.0),
    ]
    for label, x, y in probes:
        s = unreal.Vector(x, y, 3200.0)
        e = unreal.Vector(x, y, -2400.0)
        r_sim = unreal.SystemLibrary.line_trace_single(world, s, e, ue.enum_value("TraceTypeQuery", "TRACE_TYPE_QUERY1", "TraceTypeQuery1"), False, [], ue.enum_value("DrawDebugTrace", "NONE"), True)
        r_cmp = unreal.SystemLibrary.line_trace_single(world, s, e, ue.enum_value("TraceTypeQuery", "TRACE_TYPE_QUERY1", "TraceTypeQuery1"), True, [], ue.enum_value("DrawDebugTrace", "NONE"), True)
        r_cam = unreal.SystemLibrary.line_trace_single(world, s, e, ue.enum_value("TraceTypeQuery", "TRACE_TYPE_QUERY2", "TraceTypeQuery2"), True, [], ue.enum_value("DrawDebugTrace", "NONE"), True)
        def _fmt(r):
            if r is None:
                return "None"
            t = r.to_tuple() if hasattr(r, "to_tuple") else str(r)
            if isinstance(t, tuple):
                return f"hit={t[0]} z={t[5].z if t[5] else None:.1f} actor={t[9] if len(t)>9 else None}"
            return str(t)
        ctx.info(f"DIAG {label} ({x},{y}): simple={_fmt(r_sim)} | complex={_fmt(r_cmp)} | cam_complex={_fmt(r_cam)}")

    # Check COL actors covering Outer Berms
    cols = [a for a in ue.all_actors() if str(a.get_actor_label() or "").startswith("COL ") or "berms" in str(a.get_actor_label() or "").lower()]
    ctx.info(f"DIAG berms/COL actor count={len(cols)}")
    for a in cols[:15]:
        o, ext = a.get_actor_bounds(False)
        comps = list(a.get_components_by_class(unreal.PrimitiveComponent) or [])
        ce = comps[0].get_collision_enabled() if comps else None
        cp = comps[0].get_collision_profile_name() if comps else None
        ctx.info(f"  actor={a.get_actor_label()} cls={a.get_class().get_name()} orig=({o.x:.0f},{o.y:.0f},{o.z:.0f}) ext=({ext.x:.0f},{ext.y:.0f},{ext.z:.0f}) coll={ce}/{cp}")


def _remove_prior_actors(ctx) -> int:
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)
    ctx.info(f"terrain_dress: removed {len(victims)} prior {TAG} actors")
    return len(victims)


def _spawn_bucketed_isms(buckets: dict, meshes: dict, ctx) -> dict:
    """Spawn 48 m spatial ISM bucket actors in L_Ward and configure culling/collision."""
    cell_actors = {}
    ism_components = 0
    total_instances = 0

    for (district, cx, cy, mesh_name, collision, cull_tier), items in sorted(buckets.items()):
        sm = meshes.get(mesh_name)
        if sm is None or not items:
            continue

        cell_key = (district, cx, cy)
        if cell_key not in cell_actors:
            label = f"Ashfall_TD_{district}_{cx}_{cy}"
            actor = ue.spawn(
                unreal.Actor,
                label,
                tags=(TAG, f"Ashfall.District.{district}"),
                folder=FOLDER,
            )
            root_comp = actor.get_editor_property("root_component")
            if root_comp is not None:
                root_comp.set_mobility(unreal.ComponentMobility.STATIC)
            cell_actors[cell_key] = (actor, ue.ComponentAdder(actor))

        actor, adder = cell_actors[cell_key]
        comp_name = f"ISM_{mesh_name}_{'col' if collision else 'vis'}_{cull_tier}"
        ism = adder.add(unreal.InstancedStaticMeshComponent, comp_name)
        ism.set_static_mesh(sm)
        num_mats = len(list(sm.get_editor_property("static_materials") or []))
        for mi_idx in range(num_mats):
            m = sm.get_material(mi_idx)
            if m is not None:
                ism.set_material(mi_idx, m)

        ism.set_mobility(unreal.ComponentMobility.STATIC)
        tier_cfg = CULL_TIERS[cull_tier]
        ism.set_cast_shadow(bool(tier_cfg["cast_shadow"]))
        ism.set_editor_property("affect_distance_field_lighting", bool(tier_cfg["affect_df"]))

        if collision:
            ism.set_collision_profile_name(unreal.Name("BlockAll"))
            ism.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
            ue.try_set(ism, "can_ever_affect_navigation", True, ctx)
        else:
            ism.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
            ism.set_collision_profile_name(unreal.Name("NoCollision"))
            ue.try_set(ism, "can_ever_affect_navigation", False, ctx)

        if tier_cfg["end"] > 0.0:
            ism.set_cull_distances(int(tier_cfg["start"]), int(tier_cfg["end"]))
            ue.try_set(ism, "ld_max_draw_distance", float(tier_cfg["end"]), ctx)
        else:
            ism.set_cull_distances(0, 0)

        transforms = []
        for it in items:
            q = quat_from_yaw_and_normal(it["yaw_deg"], it["ground_normal"], it["tilt_to_normal"])
            transforms.append(ue.make_transform(
                (it["x_cm"], it["y_cm"], it["z_cm"]),
                q,
                it["scale"],
            ))
        ism.add_instances(transforms, False, True)
        actor.modify()
        ism_components += 1
        total_instances += len(transforms)

    return {
        "cell_actors": len(cell_actors),
        "ism_components": ism_components,
        "total_instances": total_instances,
    }


def run(ctx, opts=None, scene=None):
    audit_only = os.environ.get("ASHFALL_TERRAIN_DRESS_AUDIT_ONLY", "0") == "1"
    keepout = load_keepout_data()

    ward_mech = plan_ward_mechanic_candidates(keepout)
    ward_garden = plan_ward_garden_candidates(keepout)
    berms_cands = plan_berms_biome_candidates(keepout)
    all_cands = ward_mech + ward_garden + berms_cands

    if audit_only:
        buckets = group_into_48m_buckets(all_cands)
        report = {
            "audit_only": True,
            "candidates": {
                "ward_mechanic": len(ward_mech),
                "ward_garden": len(ward_garden),
                "outer_berms": len(berms_cands),
                "total": len(all_cands),
            },
            "bucket_count": len(buckets),
            "by_biome": dict(Counter(c["biome"] for c in all_cands)),
            "by_mesh": dict(Counter(c["mesh"] for c in all_cands)),
        }
        ctx.write_json("terrain-dress-report.json", report)
        return report

    world = ue.open_or_create_level(paths.MAP_WARD)
    if os.environ.get("ASHFALL_TERRAIN_DRESS_DIAG") == "1":
        _run_trace_diag(world, ctx)
        return {"diag": True}
    defaults = {n: ue.load(paths.DEFAULT_TEXTURES + "/" + n) for n in ("T_Default_White", "T_Default_White_Linear", "T_Default_Normal")}

    force = bool(getattr(opts, "force", False)) if opts is not None else False
    tex_map = _import_textures(ctx, force=force)
    master_td = _build_master_terrain_dress(ctx, defaults)
    mis = _build_material_instances(ctx, tex_map, master_td)
    meshes = _import_meshes(ctx, mis, force=force)

    removed_prior = _remove_prior_actors(ctx)
    if removed_prior > 0:
        import time as _time
        unreal.SystemLibrary.execute_console_command(world, "BUILDPATHS")
        nav_sys = unreal.NavigationSystemV1.get_navigation_system(world)
        t0 = _time.monotonic()
        while nav_sys is not None and nav_sys.is_navigation_being_built(world) and (_time.monotonic() - t0) < 120.0:
            _time.sleep(0.1)
        ctx.info(f"terrain_dress: rebuilt clean NavMesh after removing {removed_prior} prior actors")
    ignore_actors = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]

    placed = []
    rejected = Counter()
    for c in all_cands:
        ok_hit, gz, gn, reason = _ground_probe(world, c["x_cm"], c["y_cm"], ignore_actors, c["max_ground_z"], c["min_ground_z"], ctx=ctx)
        if not ok_hit:
            rejected[reason.split(":", 1)[0]] += 1
            continue
        slope_deg = math.degrees(math.acos(max(-1.0, min(1.0, gn[2]))))
        if slope_deg > c["max_slope_deg"]:
            rejected["too_steep"] += 1
            continue
        base_z = gz
        flat_r = float(c.get("flatness_radius_cm", 0.0))
        if flat_r > 10.0:
            corner_zs = [gz]
            flat_ok = True
            for dx_r, dy_r in ((flat_r, 0.0), (-flat_r, 0.0), (0.0, flat_r), (0.0, -flat_r)):
                cok, cz, _cn, _cr = _ground_probe(world, c["x_cm"] + dx_r, c["y_cm"] + dy_r, ignore_actors, c["max_ground_z"], c["min_ground_z"], ctx=ctx)
                if not cok or abs(cz - gz) > 115.0:
                    flat_ok = False
                    break
                corner_zs.append(cz)
            if not flat_ok:
                rejected["unflat_macro"] += 1
                continue
            base_z = min(corner_zs)
        item = dict(c)
        item["z_cm"] = round(base_z + c["z_offset_cm"], 2)
        item["ground_normal"] = gn
        placed.append(item)

    buckets = group_into_48m_buckets(placed)
    spawn_stats = _spawn_bucketed_isms(buckets, meshes, ctx)
    ue.save_level()

    report = {
        "audit_only": False,
        "removed_prior_actors": removed_prior,
        "candidates_total": len(all_cands),
        "placed_total": len(placed),
        "rejected": dict(rejected),
        "spawn": spawn_stats,
        "by_district": dict(Counter(p["district"] for p in placed)),
        "by_biome": dict(Counter(p["biome"] for p in placed)),
        "by_mesh": dict(Counter(p["mesh"] for p in placed)),
        "by_cull_tier": dict(Counter(p["cull_tier"] for p in placed)),
    }
    ctx.info(
        "terrain_dress: placed=%d/%d across %d actors (%d ISMs), rejected=%s"
        % (len(placed), len(all_cands), spawn_stats["cell_actors"], spawn_stats["ism_components"], dict(rejected))
    )
    ctx.write_json("terrain-dress-report.json", report)
    return report
