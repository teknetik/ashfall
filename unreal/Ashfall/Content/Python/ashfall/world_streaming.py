"""Step `world-streaming`: Outer Berms streaming/culling + World Partition & HLOD readiness audit.

Complements `perf_cull.py`, `world_optimize.py`, and `wall_fortify.py` without undoing any
existing tighter draw-distance limits or touching inner Ward districts or protected actors:
  1. Applies conservative per-category `DesiredMaxDrawDistance` / `CachedMaxDrawDistance` /
     shadow culling ONLY on Outer Berms small scatter props (`bounds <= 250 cm`, non-quest,
     non-wall, non-enemy, non-vehicle, non-landmark) and far secondary decorative point/spot
     lights (`> 120 m` from district hubs).
  2. Never culls West/East Gate, waypoints, slates, NPCs, droids, vehicles,
     `Ashfall.PerimeterPatch`, or quest actors.
  3. Performs a non-destructive World Partition & HLOD readiness audit (`world-streaming-report.json`)
     without converting `L_Ward.umap` destructively.

Supports ASHFALL_WORLD_STREAMING_AUDIT_ONLY=1 to write `world-streaming-report.json`
without modifying or saving `L_Ward.umap`.

Invoked by run_pass.py via:
  run(ctx, opts=None, scene=None)
"""
import argparse
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths, runctx, world_optimize as WO  # noqa: E402
from ashfall.editor_helpers import actor_tags as _actor_tags  # noqa: E402

try:
    import unreal  # noqa: E402
    if not hasattr(unreal, "Vector") and not hasattr(unreal, "StaticMeshActor"):
        # Repo root contains an `unreal/` folder (PEP 420 namespace package outside UE Editor).
        unreal = None
        ue = None
    else:
        from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 unit tests / offline checks
    unreal = None
    ue = None


# Spatial and culling constants (Unreal cm)
OUTER_BERMS_PROP_MAX_BOUNDS_CM = 250.0
TINY_SCATTER_MAX_CM = 55.0
SMALL_SCATTER_MAX_CM = 120.0
MEDIUM_SCATTER_MAX_CM = 250.0

TINY_SCATTER_CULL_CM = 5500.0     # 55 m
SMALL_SCATTER_CULL_CM = 8000.0    # 80 m
MEDIUM_SCATTER_CULL_CM = 12000.0  # 120 m
TINY_SHADOW_DISABLE_CM = 55.0
SMALL_DF_DISABLE_CM = 120.0

LIGHT_HUB_EXCLUSION_RADIUS_CM = 12000.0  # 120 m
FAR_LIGHT_MAX_DRAW_DISTANCE_CM = 4500.0  # 45 m
FAR_LIGHT_FADE_RANGE_CM = 1000.0         # 10 m

WP_GRID_CELL_CM = 12800.0    # 128 m World Partition cell audit bucket
HLOD_GRID_CELL_CM = 12800.0  # 128 m HLOD cluster audit bucket

# Inner Ward outer polygon envelope (from wall_fortify.WARD_OUTER_PERIMETER_EDGES + 100 cm safety margin)
INNER_WARD_ENVELOPE_CM = (-14500.0, 6050.0, -8700.0, 7300.0)  # x_min, x_max, y_min, y_max

# Canonical Ward & Gate hubs in Unreal cm (UE (X, Y) = (-Unity_x * 100, Unity_z * 100))
DISTRICT_HUBS_CM = {
    "Core": (-80.0, -20.0),
    "WestGate": (5800.0, 100.0),
    "EastGate": (-5100.0, 600.0),
    "Growers": (-2000.0, 5400.0),
    "Karaveen": (-7500.0, 1200.0),
    "Freight": (-7200.0, 5000.0),
    "Works": (-10500.0, -4800.0),
    "Courts": (-5000.0, -6400.0),
}

GATE_PROTECTION_ZONES_CM = (
    ("WestGate", 5800.0, 100.0, 3000.0),
    ("EastGate", -5100.0, 600.0, 3000.0),
)

ELIGIBLE_PROP_ACTOR_CLASSES = ("Actor", "StaticMeshActor")
ELIGIBLE_LIGHT_COMPONENT_CLASSES = ("PointLightComponent", "SpotLightComponent")
ELIGIBLE_LIGHT_ACTOR_CLASSES = ("Actor", "PointLight", "SpotLight")

PROTECTED_CLASS_PREFIXES = (
    "Ashfall",
    "NavLink",
    "Navigation",
    "NavMesh",
    "Camera",
    "CineCamera",
    "Trigger",
    "PostProcess",
    "AudioVolume",
    "PlayerStart",
    "WorldSettings",
    "DirectionalLight",
    "SkyLight",
    "SkyAtmosphere",
    "VolumetricCloud",
    "ExponentialHeightFog",
)

PROTECTED_EXACT_TAGS = frozenset({
    "ashfall.perimeterpatch",
    "ashfall.people",
    "ashfall.combat",
    "ashfall.vehicles",
    "ashfall.interact",
    "ashfall.benches",
    "ashfall.nav",
    "ashfall.living_city",
    "ashfall.smartslot",
    "ashfall.protected",
    "collider.mesh",
    "light.directional",
})

PROTECTED_TAG_PREFIXES = (
    "ashfall.perimeterpatch",
    "ashfall.protected",
    "person.",
    "npc.",
    "combat.",
    "vehicle.",
    "interact.",
    "bench.",
    "nav.",
    "collider.",
    "look2.",
    "circuit.",
    "quest.",
    "waypoint.",
    "slate.",
)

PROTECTED_PROP_KEYWORDS = (
    "west gate",
    "west_gate",
    "westgate",
    "east gate",
    "east_gate",
    "eastgate",
    "long gate",
    "long_gate",
    "perimeterpatch",
    "perimeter",
    "wall",
    "rampart",
    "retaining",
    "palisade",
    "barricade",
    "barrier",
    "fence",
    "gate",
    "arch",
    "checkpoint",
    "tower",
    "guardhouse",
    "outpost",
    "building",
    "roof",
    "floor",
    "foundation",
    "platform",
    "stair",
    "ramp",
    "bridge",
    "road",
    "terrain",
    "berms_ground",
    "waypoint",
    "slate",
    "cairn",
    "quest",
    "mission",
    "objective",
    "cache",
    "locker",
    "salvage",
    "terminal",
    "relay",
    "lattice",
    "notice",
    "warden",
    "rescue",
    "rifle",
    "freight",
    "burn",
    "bench",
    "door",
    "trigger",
    "spawn",
    "interact",
    "range_target",
    "range_reset",
    "plate",
    "npc",
    "person",
    "resident",
    "droid",
    "reaper",
    "pip",
    "vehicle",
    "mule",
    "hauler",
    "truck",
    "cart",
    "landmark",
    "beacon",
    "derrick",
    "pylon",
    "sign",
    "lamp",
    "lantern",
    "fixture",
    "collider",
    "col ",
    "col_",
)

PROTECTED_LIGHT_KEYWORDS = (
    "gate",
    "west gate",
    "east gate",
    "long gate",
    "waystation",
    "waypoint",
    "slate",
    "cairn",
    "quest",
    "npc",
    "droid",
    "vehicle",
    "mule",
    "hauler",
    "pip",
    "warden",
    "checkpoint",
    "outpost",
    "beacon",
    "derrick",
    "relay",
    "tower",
    "landmark",
    "plaza",
    "square",
    "avenue",
    "flood",
    "highmast",
    "searchlight",
    "sign",
    "terminal",
    "lattice",
    "locker",
    "salvage",
    "burn",
    "cinderline",
    "bloomworks",
    "reaper",
    "practical lights/post",
    "hero",
    "sun",
    "moon",
    "sky",
)

ALWAYS_LOADED_CLASSES = frozenset({
    "DirectionalLight",
    "SkyLight",
    "SkyAtmosphere",
    "VolumetricCloud",
    "ExponentialHeightFog",
    "NavMeshBoundsVolume",
    "RecastNavMesh",
    "PlayerStart",
    "WorldSettings",
    "AshfallDayCycle",
    "AshfallBurnSubsystem",
    "AshfallVehicleDirector",
    "CameraActor",
    "CineCameraActor",
})


def is_inside_inner_ward(x_cm: float, y_cm: float) -> bool:
    """Return True if (x_cm, y_cm) lies within the fortified inner Ward envelope."""
    x_min, x_max, y_min, y_max = INNER_WARD_ENVELOPE_CM
    return x_min <= float(x_cm) <= x_max and y_min <= float(y_cm) <= y_max


def is_near_gate_protection_zone(x_cm: float, y_cm: float) -> bool:
    """Return True if (x_cm, y_cm) is within the West Gate or East Gate safety zone."""
    for _, gx, gy, radius in GATE_PROTECTION_ZONES_CM:
        if math.hypot(float(x_cm) - gx, float(y_cm) - gy) <= radius:
            return True
    return False


def distance_to_nearest_district_hub_cm(x_cm: float, y_cm: float, hubs=None) -> tuple[float, str]:
    """Return (distance_cm, hub_name) to the closest Ward/Gate district hub."""
    hub_map = hubs or DISTRICT_HUBS_CM
    best_dist = float("inf")
    best_name = ""
    for name, (hx, hy) in hub_map.items():
        d = math.hypot(float(x_cm) - float(hx), float(y_cm) - float(hy))
        if d < best_dist:
            best_dist = d
            best_name = name
    return best_dist, best_name


def is_in_outer_berms(label: str, tags, x_cm: float, y_cm: float) -> bool:
    """Return True only when outside the inner Ward polygon and classified/located in Outer Berms."""
    if is_inside_inner_ward(x_cm, y_cm):
        return False
    if WO.classify_district(label, tags, x_cm, y_cm) == "OuterBerms":
        return True
    return float(x_cm) > INNER_WARD_ENVELOPE_CM[1]


def is_protected_actor(label: str = "", class_name: str = "", tags=(), mesh_name: str = "", extra_keywords=()) -> tuple[bool, str]:
    """Return (is_protected, reason) for gameplay, gate, perimeter, NPC, droid, vehicle, and quest actors."""
    cname = str(class_name or "")
    for prefix in PROTECTED_CLASS_PREFIXES:
        if cname.startswith(prefix):
            return True, f"class:{cname}"

    tag_list = [str(t).strip().lower() for t in (tags or ()) if str(t).strip()]
    for tl in tag_list:
        if tl in PROTECTED_EXACT_TAGS:
            return True, f"tag:{tl}"
        for pfx in PROTECTED_TAG_PREFIXES:
            if tl.startswith(pfx):
                return True, f"tag:{tl}"

    haystack = " ".join([str(label or ""), str(mesh_name or "")] + tag_list).lower()
    for kw in PROTECTED_PROP_KEYWORDS:
        if kw in haystack:
            return True, f"keyword:{kw}"
    for kw in (extra_keywords or ()):
        if kw in haystack:
            return True, f"keyword:{kw}"

    return False, ""


def classify_outer_berms_prop(
    bounds_extent_cm: float,
    label: str = "",
    class_name: str = "StaticMeshActor",
    mesh_name: str = "",
    tags=(),
    x_cm: float = 0.0,
    y_cm: float = 0.0,
    is_collider: bool = False,
    hidden_in_game: bool = False,
    existing_max_draw_distance_cm: float = 0.0,
):
    """Return conservative Outer Berms scatter prop culling spec, or None if ineligible/protected."""
    if is_collider or hidden_in_game:
        return None
    if str(class_name or "") not in ELIGIBLE_PROP_ACTOR_CLASSES:
        return None
    if bounds_extent_cm <= 0.0 or bounds_extent_cm > OUTER_BERMS_PROP_MAX_BOUNDS_CM:
        return None
    if is_near_gate_protection_zone(x_cm, y_cm):
        return None
    if not is_in_outer_berms(label, tags, x_cm, y_cm):
        return None

    protected, _ = is_protected_actor(label=label, class_name=class_name, tags=tags, mesh_name=mesh_name)
    if protected:
        return None

    if bounds_extent_cm <= TINY_SCATTER_MAX_CM:
        tier = "outer_berms_tiny_scatter"
        target_cull = TINY_SCATTER_CULL_CM
    elif bounds_extent_cm <= SMALL_SCATTER_MAX_CM:
        tier = "outer_berms_small_scatter"
        target_cull = SMALL_SCATTER_CULL_CM
    else:
        tier = "outer_berms_medium_scatter"
        target_cull = MEDIUM_SCATTER_CULL_CM

    existing = float(existing_max_draw_distance_cm or 0.0)
    preserved_tighter = existing > 0.0 and existing <= target_cull
    effective_cull = existing if preserved_tighter else target_cull

    return {
        "tier": tier,
        "desired_max_draw_distance_cm": float(effective_cull),
        "cached_max_draw_distance_cm": float(effective_cull),
        "disable_shadow": bounds_extent_cm <= TINY_SHADOW_DISABLE_CM,
        "disable_distance_field_lighting": bounds_extent_cm <= SMALL_DF_DISABLE_CM,
        "preserved_tighter_cull": preserved_tighter,
    }


def classify_far_decorative_light(
    light_class_name: str,
    label: str = "",
    actor_class_name: str = "PointLight",
    tags=(),
    x_cm: float = 0.0,
    y_cm: float = 0.0,
    existing_max_draw_distance_cm: float = 0.0,
    existing_fade_range_cm: float = 0.0,
    cast_shadows: bool = False,
    hubs=None,
):
    """Return draw-distance culling spec for far (>120 m) secondary decorative point/spot lights, or None."""
    if str(light_class_name or "") not in ELIGIBLE_LIGHT_COMPONENT_CLASSES:
        return None
    if str(actor_class_name or "") not in ELIGIBLE_LIGHT_ACTOR_CLASSES:
        return None
    if is_inside_inner_ward(x_cm, y_cm) or is_near_gate_protection_zone(x_cm, y_cm):
        return None

    protected, _ = is_protected_actor(
        label=label,
        class_name=actor_class_name,
        tags=tags,
        extra_keywords=PROTECTED_LIGHT_KEYWORDS,
    )
    if protected:
        return None

    hub_dist_cm, nearest_hub = distance_to_nearest_district_hub_cm(x_cm, y_cm, hubs=hubs)
    if hub_dist_cm <= LIGHT_HUB_EXCLUSION_RADIUS_CM:
        return None

    existing_mdd = float(existing_max_draw_distance_cm or 0.0)
    preserved_tighter = existing_mdd > 0.0 and existing_mdd <= FAR_LIGHT_MAX_DRAW_DISTANCE_CM
    effective_mdd = existing_mdd if preserved_tighter else FAR_LIGHT_MAX_DRAW_DISTANCE_CM

    existing_fade = float(existing_fade_range_cm or 0.0)
    effective_fade = existing_fade if (preserved_tighter and existing_fade > 0.0) else min(FAR_LIGHT_FADE_RANGE_CM, effective_mdd * 0.35)

    return {
        "tier": "far_outer_decorative",
        "max_draw_distance_cm": float(effective_mdd),
        "max_distance_fade_range_cm": float(effective_fade),
        "disable_shadows": bool(cast_shadows),
        "nearest_hub": nearest_hub,
        "nearest_hub_distance_cm": round(hub_dist_cm, 1),
        "preserved_tighter_cull": preserved_tighter,
    }


def grid_cell_key(x_cm: float, y_cm: float, cell_size_cm: float = WP_GRID_CELL_CM) -> tuple[int, int]:
    return (int(math.floor(float(x_cm) / cell_size_cm)), int(math.floor(float(y_cm) / cell_size_cm)))


def recommend_hlod_layer(district: str, actor_count: int, instance_count: int, max_bounds_cm: float) -> str:
    """Recommend a World Partition HLOD layer policy for a spatial cluster."""
    if district == "OuterBerms" and instance_count >= 12 and max_bounds_cm < 450.0:
        return "HLOD_Instanced"
    if actor_count >= 4 or max_bounds_cm >= 600.0:
        return "HLOD_Merged"
    return "HLOD_Simplified"


def build_readiness_audit_from_records(actor_records, light_records, world_info=None) -> dict:
    """Pure World Partition & HLOD readiness audit builder shared by Editor pass and unit tests."""
    info = dict(world_info or {})
    district_counts = Counter()
    class_counts = Counter()
    grid_buckets = defaultdict(lambda: {"count": 0, "districts": Counter(), "gx": 0, "gy": 0})
    hlod_buckets = defaultdict(lambda: {
        "actor_count": 0,
        "component_count": 0,
        "instance_count": 0,
        "max_bounds_cm": 0.0,
        "sample_labels": [],
    })

    always_loaded_candidates = []
    zero_origin_wide_span_actors = []
    protected_gameplay_actors = 0

    for rec in actor_records:
        label = str(rec.get("label", ""))
        cname = str(rec.get("class_name", "Actor"))
        tags = rec.get("tags") or ()
        x_cm = float(rec.get("x_cm", 0.0))
        y_cm = float(rec.get("y_cm", 0.0))
        ax_cm = float(rec.get("actor_x_cm", x_cm))
        ay_cm = float(rec.get("actor_y_cm", y_cm))
        span_cm = float(rec.get("bounds_span_cm", 0.0))
        max_mesh_cm = float(rec.get("max_mesh_extent_cm", 0.0))
        comp_count = int(rec.get("static_mesh_components", 0))
        inst_count = int(rec.get("static_mesh_instances", 0))
        hidden = bool(rec.get("hidden", False))

        district = WO.classify_district(label, tags, x_cm, y_cm)
        district_counts[district] += 1
        class_counts[cname] += 1

        gx, gy = grid_cell_key(x_cm, y_cm, WP_GRID_CELL_CM)
        gkey = f"{gx},{gy}"
        gb = grid_buckets[gkey]
        gb["count"] += 1
        gb["districts"][district] += 1
        gb["gx"] = gx
        gb["gy"] = gy

        protected, _ = is_protected_actor(label=label, class_name=cname, tags=tags)
        if protected:
            protected_gameplay_actors += 1

        if cname in ALWAYS_LOADED_CLASSES or bool(rec.get("unbound_volume", False)):
            always_loaded_candidates.append({"label": label, "class": cname})

        if abs(ax_cm) < 1.0 and abs(ay_cm) < 1.0 and span_cm > WP_GRID_CELL_CM:
            zero_origin_wide_span_actors.append({
                "label": label,
                "class": cname,
                "district": district,
                "span_cm": round(span_cm, 1),
                "instances": inst_count,
            })

        # Candidate HLOD clusters: non-hidden, non-protected static geometry >= 150 cm or multi-instance blocks
        if (
            not hidden
            and cname in ELIGIBLE_PROP_ACTOR_CLASSES
            and not protected
            and comp_count > 0
            and (max_mesh_cm >= 150.0 or inst_count >= 4)
        ):
            hx, hy = grid_cell_key(x_cm, y_cm, HLOD_GRID_CELL_CM)
            hb = hlod_buckets[(district, hx, hy)]
            hb["actor_count"] += 1
            hb["component_count"] += comp_count
            hb["instance_count"] += inst_count
            hb["max_bounds_cm"] = max(hb["max_bounds_cm"], max_mesh_cm)
            if len(hb["sample_labels"]) < 5:
                hb["sample_labels"].append(label)

    # Light audit
    mobility_counts = Counter()
    lights_by_district = Counter()
    movable_shadow_lights = 0
    unculled_local_lights = 0
    far_gt_120m_lights = 0

    for lrec in light_records:
        mob = str(lrec.get("mobility", "Movable"))
        mobility_counts[mob] += 1
        lx = float(lrec.get("x_cm", 0.0))
        ly = float(lrec.get("y_cm", 0.0))
        ldist = WO.classify_district(lrec.get("label", ""), lrec.get("tags", ()), lx, ly)
        lights_by_district[ldist] += 1
        cast_sh = bool(lrec.get("cast_shadows", False))
        mdd = float(lrec.get("max_draw_distance_cm", 0.0))
        is_local = str(lrec.get("light_class", "")) in ("PointLightComponent", "SpotLightComponent", "RectLightComponent")
        if mob == "Movable" and cast_sh:
            movable_shadow_lights += 1
        if is_local and mdd <= 0.0:
            unculled_local_lights += 1
        if is_local:
            hub_d, _ = distance_to_nearest_district_hub_cm(lx, ly)
            if hub_d > LIGHT_HUB_EXCLUSION_RADIUS_CM:
                far_gt_120m_lights += 1

    formatted_grid = {}
    for gkey, gb in sorted(grid_buckets.items()):
        primary_dist = gb["districts"].most_common(1)[0][0] if gb["districts"] else "Core"
        formatted_grid[gkey] = {
            "count": gb["count"],
            "primary_district": primary_dist,
            "districts": dict(gb["districts"]),
            "cell_center_cm": [
                round((gb["gx"] + 0.5) * WP_GRID_CELL_CM, 1),
                round((gb["gy"] + 0.5) * WP_GRID_CELL_CM, 1),
            ],
        }

    densest_cells = [
        {"cell": gkey, **vals}
        for gkey, vals in sorted(formatted_grid.items(), key=lambda kv: kv[1]["count"], reverse=True)[:15]
    ]

    candidate_hlod_clusters = []
    for (district, hx, hy), hb in sorted(hlod_buckets.items()):
        if hb["actor_count"] < 2 and hb["instance_count"] < 5:
            continue
        candidate_hlod_clusters.append({
            "cluster_id": f"HLOD_{district}_{hx}_{hy}",
            "district": district,
            "grid_cell": f"{hx},{hy}",
            "cell_center_cm": [
                round((hx + 0.5) * HLOD_GRID_CELL_CM, 1),
                round((hy + 0.5) * HLOD_GRID_CELL_CM, 1),
            ],
            "actor_count": hb["actor_count"],
            "component_count": hb["component_count"],
            "instance_count": hb["instance_count"],
            "max_mesh_extent_cm": round(hb["max_bounds_cm"], 1),
            "recommended_hlod_layer": recommend_hlod_layer(
                district, hb["actor_count"], hb["instance_count"], hb["max_bounds_cm"]
            ),
            "sample_labels": hb["sample_labels"],
        })

    recommendations = [
        "Keep L_Ward.umap non-partitioned until WP conversion is run in an explicit dedicated milestone with DataLayers per district (Core, Growers, Karaveen, Freight, Works, OuterBerms).",
    ]
    if zero_origin_wide_span_actors:
        recommendations.append(
            f"Split {len(zero_origin_wide_span_actors)} zero-origin wide-span (>128 m) container/ISM actors into <=128 m cell actors before WorldPartitionConvertCommandlet so cells stream independently."
        )
    if candidate_hlod_clusters:
        recommendations.append(
            f"Build HLODs across {len(candidate_hlod_clusters)} identified 128 m district clusters (HLOD_Merged for Ward blocks, HLOD_Instanced for OuterBerms repetition)."
        )
    if always_loaded_candidates:
        recommendations.append(
            f"Mark {len(always_loaded_candidates)} sky/fog/nav/director actors bIsSpatiallyLoaded=False (AlwaysLoaded) during WP conversion."
        )

    return {
        "world": {
            "world_name": info.get("world_name", "L_Ward"),
            "is_world_partition_enabled": bool(info.get("is_world_partition_enabled", False)),
            "wp_grid_cell_cm": WP_GRID_CELL_CM,
            "hlod_grid_cell_cm": HLOD_GRID_CELL_CM,
            "total_actors": len(actor_records),
        },
        "district_histogram": dict(district_counts),
        "class_histogram": dict(class_counts),
        "grid_bucket_histogram": formatted_grid,
        "densest_grid_cells": densest_cells,
        "movable_lights": {
            "total_lights": len(light_records),
            "mobility_counts": dict(mobility_counts),
            "movable_light_count": mobility_counts.get("Movable", 0),
            "shadow_casting_movable_lights": movable_shadow_lights,
            "unculled_local_lights": unculled_local_lights,
            "far_gt_120m_lights": far_gt_120m_lights,
            "by_district": dict(lights_by_district),
        },
        "candidate_hlod_clusters": candidate_hlod_clusters,
        "candidate_hlod_cluster_count": len(candidate_hlod_clusters),
        "wp_readiness_findings": {
            "is_world_partition_enabled": bool(info.get("is_world_partition_enabled", False)),
            "always_loaded_candidate_count": len(always_loaded_candidates),
            "always_loaded_candidates": always_loaded_candidates[:50],
            "zero_origin_wide_span_actor_count": len(zero_origin_wide_span_actors),
            "zero_origin_wide_span_actors": zero_origin_wide_span_actors[:30],
            "protected_gameplay_actor_count": protected_gameplay_actors,
            "recommendations": recommendations,
        },
    }


# ---------------------------------------------------------------------------
# Unreal Editor live helpers (only called when unreal is available)
# ---------------------------------------------------------------------------

def _component_max_extent_cm(comp, sm) -> float:
    bounds = sm.get_bounds()
    ext = bounds.box_extent
    if isinstance(comp, unreal.InstancedStaticMeshComponent):
        n_inst = int(comp.get_instance_count())
        if n_inst > 0:
            sx, sy, sz = 0.0, 0.0, 0.0
            for idx in range(n_inst):
                it = comp.get_instance_transform(idx, True)
                sx = max(sx, abs(float(it.scale3d.x)))
                sy = max(sy, abs(float(it.scale3d.y)))
                sz = max(sz, abs(float(it.scale3d.z)))
            return 2.0 * max(float(ext.x) * sx, float(ext.y) * sy, float(ext.z) * sz)
    wt = comp.get_world_transform() if hasattr(comp, "get_world_transform") else None
    scale = wt.scale3d if wt is not None else unreal.Vector(1.0, 1.0, 1.0)
    return 2.0 * max(
        abs(float(ext.x) * float(scale.x)),
        abs(float(ext.y) * float(scale.y)),
        abs(float(ext.z) * float(scale.z)),
    )


def _component_world_centroid_and_span(comp, fallback_loc) -> tuple[float, float, float, bool]:
    """Return (cx_cm, cy_cm, max_xy_span_cm, has_protected_instance_zone)."""
    if isinstance(comp, unreal.InstancedStaticMeshComponent):
        n_inst = int(comp.get_instance_count())
        if n_inst > 0:
            xs, ys = [], []
            near_protected = False
            for idx in range(n_inst):
                tr = comp.get_instance_transform(idx, True).translation
                ix, iy = float(tr.x), float(tr.y)
                xs.append(ix)
                ys.append(iy)
                if is_inside_inner_ward(ix, iy) or is_near_gate_protection_zone(ix, iy):
                    near_protected = True
            cx = sum(xs) / float(n_inst)
            cy = sum(ys) / float(n_inst)
            span = max(max(xs) - min(xs), max(ys) - min(ys))
            return cx, cy, span, near_protected
    if hasattr(comp, "get_world_transform"):
        tr = comp.get_world_transform().translation
        return float(tr.x), float(tr.y), 0.0, False
    return float(fallback_loc.x), float(fallback_loc.y), 0.0, False


def _actor_world_summary(actor):
    loc = actor.get_actor_location()
    ax, ay = float(loc.x), float(loc.y)
    smcs = list(actor.get_components_by_class(unreal.StaticMeshComponent) or [])
    xs, ys = [], []
    max_mesh_cm = 0.0
    total_insts = 0
    for comp in smcs:
        if bool(comp.get_editor_property("hidden_in_game")):
            continue
        sm = comp.get_editor_property("static_mesh")
        if sm is None:
            continue
        max_mesh_cm = max(max_mesh_cm, _component_max_extent_cm(comp, sm))
        if isinstance(comp, unreal.InstancedStaticMeshComponent):
            n_inst = int(comp.get_instance_count())
            total_insts += n_inst
            for idx in range(n_inst):
                tr = comp.get_instance_transform(idx, True).translation
                xs.append(float(tr.x))
                ys.append(float(tr.y))
        else:
            total_insts += 1
            tr = comp.get_world_transform().translation if hasattr(comp, "get_world_transform") else loc
            xs.append(float(tr.x))
            ys.append(float(tr.y))

    if xs:
        cx = sum(xs) / float(len(xs))
        cy = sum(ys) / float(len(ys))
        span = max(max(xs) - min(xs), max(ys) - min(ys))
    else:
        cx, cy, span = ax, ay, 0.0

    unbound = False
    if actor.get_class().get_name() == "PostProcessVolume":
        try:
            unbound = bool(actor.get_editor_property("unbound"))
        except Exception:
            unbound = False

    return {
        "label": str(actor.get_actor_label()),
        "class_name": str(actor.get_class().get_name()),
        "tags": _actor_tags(actor),
        "x_cm": cx,
        "y_cm": cy,
        "actor_x_cm": ax,
        "actor_y_cm": ay,
        "bounds_span_cm": span,
        "max_mesh_extent_cm": max_mesh_cm,
        "static_mesh_components": len(smcs),
        "static_mesh_instances": total_insts,
        "hidden": bool(actor.get_editor_property("hidden")),
        "unbound_volume": unbound,
    }


def _collect_light_records(actors) -> list[dict]:
    records = []
    for a in actors:
        lbl = str(a.get_actor_label())
        tags = _actor_tags(a)
        loc = a.get_actor_location()
        for comp in (a.get_components_by_class(unreal.LightComponentBase) or []):
            tr = comp.get_world_transform().translation if hasattr(comp, "get_world_transform") else loc
            mob = "Movable"
            try:
                mob_val = comp.get_editor_property("mobility")
                mob = str(mob_val).split(".")[-1].title()
            except Exception:
                pass
            mdd = 0.0
            try:
                mdd = float(comp.get_editor_property("max_draw_distance"))
            except Exception:
                pass
            records.append({
                "label": lbl,
                "actor_class": str(a.get_class().get_name()),
                "light_class": type(comp).__name__,
                "tags": tags,
                "x_cm": float(tr.x),
                "y_cm": float(tr.y),
                "mobility": mob,
                "cast_shadows": bool(comp.get_editor_property("cast_shadows")),
                "max_draw_distance_cm": mdd,
            })
    return records


def _is_world_partition_enabled(world) -> bool:
    if world is None:
        return False
    for attr in ("is_partitioned_world", "get_world_partition"):
        if hasattr(world, attr):
            try:
                val = getattr(world, attr)()
                return bool(val)
            except Exception:
                pass
    return False


def audit_level(ctx, world=None) -> dict:
    """Collect read-only World Partition & HLOD readiness metrics from L_Ward.umap."""
    actors = ue.all_actors()
    actor_records = [_actor_world_summary(a) for a in actors]
    light_records = _collect_light_records(actors)
    world_info = {
        "world_name": str(world.get_name()) if world is not None else "L_Ward",
        "is_world_partition_enabled": _is_world_partition_enabled(world),
    }
    report = build_readiness_audit_from_records(actor_records, light_records, world_info=world_info)
    ctx.info(
        "world-streaming audit: actors=%d districts=%s movable_lights=%d hlod_clusters=%d wp_enabled=%s"
        % (
            report["world"]["total_actors"],
            report["district_histogram"],
            report["movable_lights"]["movable_light_count"],
            report["candidate_hlod_cluster_count"],
            report["world"]["is_world_partition_enabled"],
        )
    )
    return report


def apply_streaming_culling(ctx) -> dict:
    """Apply conservative Outer Berms small-prop & far decorative light distance culling."""
    actors = ue.all_actors()

    prop_components = Counter()
    prop_instances = Counter()
    prop_shadows_disabled = 0
    prop_df_disabled = 0
    prop_preserved_tighter = 0
    prop_skipped_wide_ism = 0

    for a in actors:
        cname = str(a.get_class().get_name())
        if cname not in ELIGIBLE_PROP_ACTOR_CLASSES:
            continue
        if bool(a.get_editor_property("hidden")):
            continue
        lbl = str(a.get_actor_label())
        tags = _actor_tags(a)
        is_collider = a.actor_has_tag("collider.mesh") or lbl.startswith("COL ")
        loc = a.get_actor_location()

        for comp in (a.get_components_by_class(unreal.StaticMeshComponent) or []):
            hidden_in_game = bool(comp.get_editor_property("hidden_in_game"))
            sm = comp.get_editor_property("static_mesh")
            if sm is None:
                continue

            cx_cm, cy_cm, span_cm, near_protected = _component_world_centroid_and_span(comp, loc)
            if near_protected:
                continue

            is_ism = isinstance(comp, unreal.InstancedStaticMeshComponent)
            if is_ism and span_cm > WP_GRID_CELL_CM:
                # Never assign component-level culling to an unsplit >128 m multi-zone ISM container.
                prop_skipped_wide_ism += 1
                continue

            existing_cull = 0.0
            try:
                existing_cull = float(comp.get_editor_property("ld_max_draw_distance"))
            except Exception:
                try:
                    existing_cull = float(comp.get_editor_property("cached_max_draw_distance"))
                except Exception:
                    existing_cull = 0.0
            if is_ism:
                try:
                    end_cull = float(comp.get_editor_property("instance_end_cull_distance"))
                    if end_cull > 0.0 and (existing_cull <= 0.0 or end_cull < existing_cull):
                        existing_cull = end_cull
                except Exception:
                    pass

            full_max = _component_max_extent_cm(comp, sm)
            spec = classify_outer_berms_prop(
                full_max,
                label=lbl,
                class_name=cname,
                mesh_name=str(sm.get_name()),
                tags=tags,
                x_cm=cx_cm,
                y_cm=cy_cm,
                is_collider=is_collider,
                hidden_in_game=hidden_in_game,
                existing_max_draw_distance_cm=existing_cull,
            )
            if spec is None:
                continue

            cull_dist = spec["desired_max_draw_distance_cm"]
            if spec["preserved_tighter_cull"]:
                prop_preserved_tighter += 1

            comp.set_cull_distance(float(cull_dist))
            if hasattr(comp, "set_cached_max_draw_distance"):
                comp.set_cached_max_draw_distance(float(spec["cached_max_draw_distance_cm"]))

            if spec["disable_shadow"] and bool(comp.get_editor_property("cast_shadow")):
                comp.set_cast_shadow(False)
                prop_shadows_disabled += 1
            if spec["disable_distance_field_lighting"]:
                try:
                    if bool(comp.get_editor_property("affect_distance_field_lighting")):
                        comp.set_editor_property("affect_distance_field_lighting", False)
                        prop_df_disabled += 1
                except Exception:
                    pass

            if is_ism:
                n_inst = int(comp.get_instance_count())
                comp.set_cull_distances(int(cull_dist * 0.85), int(cull_dist))
                prop_components[f"ism_{spec['tier']}"] += 1
                prop_instances[f"ism_{spec['tier']}"] += n_inst
            else:
                prop_components[f"smc_{spec['tier']}"] += 1
                prop_instances[f"smc_{spec['tier']}"] += 1
            a.modify()

    lights_culled = 0
    light_shadows_disabled = 0
    lights_preserved_tighter = 0
    light_types = Counter()

    for a in actors:
        acname = str(a.get_class().get_name())
        if acname not in ELIGIBLE_LIGHT_ACTOR_CLASSES:
            continue
        lbl = str(a.get_actor_label())
        tags = _actor_tags(a)
        loc = a.get_actor_location()
        for comp in (a.get_components_by_class(unreal.LocalLightComponent) or []):
            lcname = type(comp).__name__
            tr = comp.get_world_transform().translation if hasattr(comp, "get_world_transform") else loc
            existing_mdd = float(comp.get_editor_property("max_draw_distance"))
            existing_fade = float(comp.get_editor_property("max_distance_fade_range"))
            cast_sh = bool(comp.get_editor_property("cast_shadows"))

            spec = classify_far_decorative_light(
                lcname,
                label=lbl,
                actor_class_name=acname,
                tags=tags,
                x_cm=float(tr.x),
                y_cm=float(tr.y),
                existing_max_draw_distance_cm=existing_mdd,
                existing_fade_range_cm=existing_fade,
                cast_shadows=cast_sh,
            )
            if spec is None:
                continue

            if spec["preserved_tighter_cull"]:
                lights_preserved_tighter += 1
            comp.set_max_draw_distance(float(spec["max_draw_distance_cm"]))
            comp.set_max_distance_fade_range(float(spec["max_distance_fade_range_cm"]))
            if spec["disable_shadows"]:
                comp.set_cast_shadows(False)
                light_shadows_disabled += 1
            lights_culled += 1
            light_types[lcname] += 1
            a.modify()

    result = {
        "outer_berms_props_culled_components": dict(prop_components),
        "outer_berms_props_culled_instances": dict(prop_instances),
        "outer_berms_props_culled_total_instances": sum(prop_instances.values()),
        "outer_berms_prop_shadows_disabled": prop_shadows_disabled,
        "outer_berms_prop_df_disabled": prop_df_disabled,
        "outer_berms_props_preserved_tighter": prop_preserved_tighter,
        "outer_berms_wide_isms_skipped": prop_skipped_wide_ism,
        "far_decorative_lights_culled": lights_culled,
        "far_decorative_light_types": dict(light_types),
        "far_decorative_light_shadows_disabled": light_shadows_disabled,
        "far_decorative_lights_preserved_tighter": lights_preserved_tighter,
    }
    ctx.info(
        "world-streaming applied: outer_berms_props=%d insts (%s) shadow_off=%d df_off=%d far_lights=%d"
        % (
            result["outer_berms_props_culled_total_instances"],
            result["outer_berms_props_culled_components"],
            prop_shadows_disabled,
            prop_df_disabled,
            lights_culled,
        )
    )
    return result


def run(ctx, opts=None, scene=None):
    if unreal is None:
        raise RuntimeError("world_streaming.run requires Unreal Editor Python environment")

    world = ue.open_or_create_level(paths.MAP_WARD)
    audit_before = audit_level(ctx, world=world)
    if os.environ.get("ASHFALL_WORLD_STREAMING_AUDIT_ONLY") == "1":
        report = {"mode": "audit_only", "audit": audit_before, "applied": None}
        ctx.write_json("world-streaming-report.json", report)
        ctx.info("world-streaming: ASHFALL_WORLD_STREAMING_AUDIT_ONLY=1; exiting without modifying L_Ward.umap")
        return report

    applied = apply_streaming_culling(ctx)
    audit_after = audit_level(ctx, world=world)
    ue.save_level()
    ue.gc()
    report = {
        "mode": "apply",
        "audit": audit_after,
        "audit_before": audit_before,
        "applied": applied,
    }
    ctx.write_json("world-streaming-report.json", report)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(prog="world_streaming")
    ap.add_argument("--tag", default="world-streaming")
    ap.add_argument("--run-dir", default=None)
    ap.add_argument("--audit-only", action="store_true")
    args = ap.parse_args(argv)
    if args.audit_only:
        os.environ["ASHFALL_WORLD_STREAMING_AUDIT_ONLY"] = "1"
    ctx = runctx.RunContext(args.run_dir, args.tag)
    ctx.step = "world-streaming"
    try:
        res = run(ctx)
        ctx.close({"ok": not ctx.errors, "result": res})
    except Exception as e:
        ctx.error("world_streaming failed", e)
        ctx.close({"ok": False})
        raise


if __name__ == "__main__":
    main()
