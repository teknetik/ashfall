"""Step `wall-fortify`: Survey Ward perimeter walls, detect unintended gaps, and fortify outer perimeter.

Classifies outer Ward perimeter wall segments vs internal expansion walls (never touching
internal walls between Core, Growers, Freight, Karaveen, Works, and the Courts) vs far
Outer Berms basin boundaries. Preserves all intentional gates, checkpoints, roads, and
NavLink thresholds (West Gate, East Gate, Growers western service opening, etc.).

Supports:
  - ASHFALL_WALL_SURVEY_ONLY=1: writes `wall-survey.json` and exits without modifying L_Ward.umap.
  - Idempotent apply mode: removes prior `Ashfall.PerimeterPatch` actors, discovers matching
    Ward masonry mesh/material (`M_WardMasonry`), ground-snaps via downward trace, and spawns
    STATIC `BlockAll` `StaticMeshActor` patches tagged `Ashfall.PerimeterPatch` and
    `Ashfall.District.<district>`.

Invoked via run_pass.py signature:
  run(ctx, opts=None, scene=None)
"""
import argparse
import math
import os
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import nav_setup, paths, runctx, world_optimize  # noqa: E402
from ashfall.editor_helpers import actor_tags as _actor_tags  # noqa: E402

try:
    import unreal  # noqa: E402
    if not hasattr(unreal, "Vector") and not hasattr(unreal, "StaticMeshActor"):
        # Repo root contains an `unreal/` folder (PEP 420 namespace package outside UE Editor).
        unreal = None
        ue = None
    else:
        from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 unit tests / offline survey
    unreal = None
    ue = None

TAG_PATCH = "Ashfall.PerimeterPatch"
FOLDER = "Ashfall/PerimeterPatches"

MIN_GAP_CM = 180.0
MAX_PATCH_SPAN_CM = 500.0
DEFAULT_WALL_HEIGHT_CM = 300.0
DEFAULT_WALL_THICKNESS_CM = 180.0
DEFAULT_PATCH_OVERLAP_CM = 20.0
DEFAULT_GROUND_EMBED_CM = 25.0
DEFAULT_LATERAL_TOLERANCE_CM = 450.0
DEFAULT_CORRIDOR_PADDING_CM = 150.0

MASONRY_MASTER_PATH = "/Game/Ashfall/Materials/M_WardMasonry"
FALLBACK_MESH_PATH = "/Engine/BasicShapes/Cube"

# Expanded Ward outer perimeter polygon in Unreal space (cm):
# Unity (x, y_up, z) -> Unreal (-x*100, z*100, y*100).
# Outer Berms lies at +X (> +5900 cm) and surrounding the outer Ward envelope.
# Each entry: (p0_xy, p1_xy, edge_name, district, outward_normal_xy)
WARD_OUTER_PERIMETER_EDGES = (
    ((5900.0, 4450.0), (5900.0, -4450.0), "Core_West", "Core", (1.0, 0.0)),
    ((5900.0, -4450.0), (3010.0, -4450.0), "Core_SouthWest_Shoulder", "Core", (0.0, -1.0)),
    ((3010.0, -4450.0), (3010.0, -8620.0), "SouthCourt_West", "Core", (1.0, 0.0)),
    ((3010.0, -8620.0), (-11020.0, -8620.0), "Courts_South", "Core", (0.0, -1.0)),
    ((-11020.0, -8620.0), (-11020.0, -6200.0), "SeedCourt_East_Lower", "Works", (-1.0, 0.0)),
    ((-11020.0, -6200.0), (-14400.0, -6200.0), "Works_South", "Works", (0.0, -1.0)),
    ((-14400.0, -6200.0), (-14400.0, -4000.0), "Works_East", "Works", (-1.0, 0.0)),
    ((-14400.0, -4000.0), (-9800.0, -4000.0), "Works_North", "Works", (0.0, 1.0)),
    ((-9800.0, -4000.0), (-9800.0, 3200.0), "Karaveen_East", "Karaveen", (-1.0, 0.0)),
    ((-9800.0, 3200.0), (-9200.0, 3200.0), "Freight_East_Step", "Freight", (0.0, -1.0)),
    ((-9200.0, 3200.0), (-9200.0, 6800.0), "Freight_East", "Freight", (-1.0, 0.0)),
    ((-9200.0, 6800.0), (-5800.0, 6800.0), "Freight_North", "Freight", (0.0, 1.0)),
    ((-5800.0, 6800.0), (-5800.0, 7200.0), "Freight_North_Step", "Freight", (-1.0, 0.0)),
    ((-5800.0, 7200.0), (4400.0, 7200.0), "Growers_North", "Growers", (0.0, 1.0)),
    ((4400.0, 7200.0), (4400.0, 5400.0), "Growers_West_Upper", "Growers", (1.0, 0.0)),
    ((4400.0, 5400.0), (6000.0, 5400.0), "Growers_West_Apron_Step", "Growers", (0.0, 1.0)),
    ((6000.0, 5400.0), (6000.0, 4450.0), "Growers_West_Lower", "Growers", (1.0, 0.0)),
    ((6000.0, 4450.0), (5900.0, 4450.0), "Core_NorthWest_Join", "Core", (0.0, 1.0)),
)


def _unity_xz_to_ue_xy(ux, uz):
    return (-float(ux) * 100.0, float(uz) * 100.0)


def build_default_intentional_openings():
    """Canonical gates, checkpoints, roads, and NavLink thresholds that must remain unobstructed."""
    openings = [
        {
            "name": "WestGate_Portal",
            "kind": "gate",
            "center_xy": _unity_xz_to_ue_xy(-59.0, 1.0),
            "half_width_cm": 400.0,  # 7 m portal (-2.5..+4.5 m Z) + margin
            "radius_cm": 500.0,
        },
        {
            "name": "WestGate_CheckpointRoad",
            "kind": "road",
            "center_xy": _unity_xz_to_ue_xy(-63.0, 0.5),
            "half_width_cm": 450.0,
            "radius_cm": 550.0,
        },
        {
            "name": "LongGate_CameraCorridor",
            "kind": "gate",
            "center_xy": _unity_xz_to_ue_xy(-61.0, -1.0),
            "half_width_cm": 450.0,
            "radius_cm": 550.0,
        },
        {
            "name": "EastGate_ArchA",
            "kind": "gate",
            "center_xy": _unity_xz_to_ue_xy(48.0, 0.0),
            "half_width_cm": 350.0,
            "radius_cm": 450.0,
        },
        {
            "name": "EastGate_ArchB",
            "kind": "gate",
            "center_xy": _unity_xz_to_ue_xy(48.0, 12.0),
            "half_width_cm": 350.0,
            "radius_cm": 450.0,
        },
        {
            "name": "EastGate_Catalog",
            "kind": "gate",
            "center_xy": _unity_xz_to_ue_xy(51.0, 6.0),
            "half_width_cm": 400.0,
            "radius_cm": 500.0,
        },
        {
            "name": "Growers_WesternServiceOpening",
            "kind": "road",
            "center_xy": _unity_xz_to_ue_xy(-60.0, 50.0),
            "half_width_cm": 350.0,  # 6 m opening (47..53 m Z)
            "radius_cm": 500.0,
        },
    ]

    for spec in nav_setup.NAV_LINK_SPECS:
        l_cm = nav_setup.unity_point_to_ue_cm(spec["left_unity"])
        r_cm = nav_setup.unity_point_to_ue_cm(spec["right_unity"])
        mx = 0.5 * (l_cm[0] + r_cm[0])
        my = 0.5 * (l_cm[1] + r_cm[1])
        span = math.hypot(r_cm[0] - l_cm[0], r_cm[1] - l_cm[1])
        openings.append({
            "name": spec["name"],
            "kind": "navlink",
            "center_xy": (mx, my),
            "p0_xy": (l_cm[0], l_cm[1]),
            "p1_xy": (r_cm[0], r_cm[1]),
            "half_width_cm": max(250.0, span * 0.5 + 150.0),
            "radius_cm": max(300.0, span * 0.5 + 180.0),
        })

    return openings


DEFAULT_INTENTIONAL_OPENINGS = tuple(build_default_intentional_openings())

INTERNAL_WALL_KEYWORDS = (
    "retained north wall",
    "retained shared boundary",
    "retained outer strip",
    "retained courts east wall",
    "east passage",
    "west passage",
    "south wall connections",
    "north wall",
    "south wall",
    "east rampart",
    "strip wall",
    "gate infill",
    "opensharededge",
    "repaircourtcut",
    "walk-in repair bay",
    "potting",
    "wall home",
    "wallhome",
    "courtyard",
    "shared boundary",
    "north retaining",
)

OUTER_PERIMETER_KEYWORDS = (
    "berms wall",
    "pw_bw_",
    "west terrace edge",
    "south terrace edge",
    "terrace retaining",
    "retained boundary segment",
    "worksyard_retaining",
    "south retaining",
    "east retaining",
    "previousboundary",
    "perimeter",
    "rampart",
    "boundary",
)

BERMS_BASIN_KEYWORDS = (
    "edge wall",
    "boundary colliders",
    "boundary west",
    "boundary north",
    "boundary south",
)

NON_WALL_KEYWORDS = (
    "lamp",
    "lantern",
    "light",
    "decal",
    "weed",
    "grass",
    "sand",
    "film",
    "sign",
    "stencil",
    "poster",
    "notice",
    "apron",
    "ground",
    "paving",
    "floor",
    "toe",
    "sky",
    "cloud",
    "smoke",
    "dust",
    "bolt",
    "washer",
    "clamp",
    "pipe",
    "hook",
    "cable",
    "wire",
    "crate",
    "barrel",
    "drum",
    "bench",
    "chair",
    "stool",
    "table",
    "cam_",
    "waypoint",
    "navlink",
    "wallpatch_",
)

GATE_OR_ROAD_KEYWORDS = (
    "west gate",
    "west_gate",
    "east gate",
    "east_gate",
    "long gate",
    "long_gate",
    "checkpoint",
    "portal",
    "gate arch",
    "navlink",
    "service opening",
    "service trail",
    "road",
    "passage",
)


def _point_to_segment_distance_2d(px, py, ax, ay, bx, by):
    """Return (distance, t in [0, 1], closest_x, closest_y) from P to 2D segment AB."""
    dx = bx - ax
    dy = by - ay
    len_sq = dx * dx + dy * dy
    if len_sq <= 1e-9:
        return math.hypot(px - ax, py - ay), 0.0, ax, ay
    t = ((px - ax) * dx + (py - ay) * dy) / len_sq
    t = max(0.0, min(1.0, t))
    cx = ax + t * dx
    cy = ay + t * dy
    return math.hypot(px - cx, py - cy), t, cx, cy


def _segment_to_segment_distance_2d(a0, a1, b0, b1):
    """Minimum 2D Euclidean distance between segments a0-a1 and b0-b1."""
    # Check intersection via orientation
    def _ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) - (p2[1] - p1[1]) * (p3[0] - p1[0])

    def _on_seg(p, q, r):
        return (
            min(p[0], r[0]) - 1e-6 <= q[0] <= max(p[0], r[0]) + 1e-6
            and min(p[1], r[1]) - 1e-6 <= q[1] <= max(p[1], r[1]) + 1e-6
        )

    d1 = _ccw(b0, b1, a0)
    d2 = _ccw(b0, b1, a1)
    d3 = _ccw(a0, a1, b0)
    d4 = _ccw(a0, a1, b1)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return 0.0
    if abs(d1) <= 1e-6 and _on_seg(b0, a0, b1):
        return 0.0
    if abs(d2) <= 1e-6 and _on_seg(b0, a1, b1):
        return 0.0
    if abs(d3) <= 1e-6 and _on_seg(a0, b0, a1):
        return 0.0
    if abs(d4) <= 1e-6 and _on_seg(a0, b1, a1):
        return 0.0

    return min(
        _point_to_segment_distance_2d(a0[0], a0[1], b0[0], b0[1], b1[0], b1[1])[0],
        _point_to_segment_distance_2d(a1[0], a1[1], b0[0], b0[1], b1[0], b1[1])[0],
        _point_to_segment_distance_2d(b0[0], b0[1], a0[0], a0[1], a1[0], a1[1])[0],
        _point_to_segment_distance_2d(b1[0], b1[1], a0[0], a0[1], a1[0], a1[1])[0],
    )


def _is_on_internal_divider(x_cm, y_cm, tol_cm=350.0):
    """True when (x_cm, y_cm) lies on a known internal Ward wall separating sub-districts."""
    # Original North wall between Core and Growers (Y ~ +4450, X in [-5850, +5850])
    if abs(y_cm - 4450.0) <= tol_cm and -5850.0 <= x_cm <= 5850.0:
        return True
    # Original South wall between Core and South/Repair/Cistern/Seed Courts (Y ~ -4450, X in [-10800, +2850] or Core/SW [-5850, +5850])
    if abs(y_cm + 4450.0) <= tol_cm and -10850.0 <= x_cm <= 2850.0:
        return True
    # Original East Rampart (X ~ -4800, Y in [-4400, +4400])
    if abs(x_cm + 4800.0) <= tol_cm and -4400.0 <= y_cm <= 4400.0:
        return True
    # Original Strip Wall between East Gate apron and Karaveen (X ~ -5900, Y in [-4350, +4350])
    if abs(x_cm + 5900.0) <= tol_cm and -4350.0 <= y_cm <= 4350.0:
        return True
    # Internal dividers between South Court, Repair Court, Cistern Court, Seed Court (Y in [-8450, -4550])
    if -8450.0 <= y_cm <= -4550.0:
        if any(abs(x_cm - ix) <= tol_cm for ix in (-1600.0, -6010.0, -8620.0)):
            return True
    # Seed Court <-> Works boundary around the dogleg opening (X ~ -11020, Y in [-6100, -4550])
    if abs(x_cm + 11020.0) <= tol_cm and -6100.0 <= y_cm <= -4550.0:
        return True
    return False


def _min_distance_to_perimeter(x_cm, y_cm, perimeter_edges=None):
    edges = perimeter_edges or WARD_OUTER_PERIMETER_EDGES
    best_dist = float("inf")
    best_edge = None
    for a_xy, b_xy, edge_name, district, normal in edges:
        d, _, _, _ = _point_to_segment_distance_2d(x_cm, y_cm, a_xy[0], a_xy[1], b_xy[0], b_xy[1])
        if d < best_dist:
            best_dist = d
            best_edge = (edge_name, district, normal)
    return best_dist, best_edge


def classify_wall_segment(
    segment,
    perimeter_edges=None,
    perimeter_band_cm=550.0,
    min_wall_height_cm=100.0,
    min_wall_span_cm=60.0,
):
    """Classify a wall/barrier segment into:
      - 'outer_perimeter': outer Ward perimeter wall separating Ward from Outer Berms
      - 'internal_expansion': internal Ward divider/expansion wall (DO NOT TOUCH)
      - 'outer_berms_basin': far Outer Berms boundary collider outside Ward envelope
      - 'non_wall': flat ground/apron/prop/decal/small object
    """
    label = str(segment.get("label") or "")
    mesh_name = str(segment.get("mesh_name") or "")
    tags = [str(t) for t in (segment.get("tags") or ())]
    hay = (label + " " + mesh_name + " " + " ".join(tags)).lower()

    center = segment.get("center_cm") or (0.0, 0.0, 0.0)
    extent = segment.get("extent_cm") or (0.0, 0.0, 0.0)
    x_cm, y_cm, z_cm = float(center[0]), float(center[1]), float(center[2])
    full_x = abs(float(extent[0])) * 2.0
    full_y = abs(float(extent[1])) * 2.0
    full_z = abs(float(extent[2])) * 2.0
    max_horiz = max(full_x, full_y)

    # 1. Explicit non-wall exclusions (except known masonry/retaining/wall names)
    if any(tok in hay for tok in NON_WALL_KEYWORDS) and not any(
        w in hay for w in ("pw_bw_", "pw_ns_", "pw_ex_", "retaining", "boundary", "rampart")
    ):
        return "non_wall"

    # Reject flat slabs (floors, aprons, roads) or tiny props or overhead cables
    if full_z < min_wall_height_cm or max_horiz < min_wall_span_cm:
        return "non_wall"
    if (z_cm - abs(float(extent[2]))) > 600.0:  # floating high above ground
        return "non_wall"

    # 2. Far Outer Berms basin boundary (e.g. Edge wall 0..28 out at 100..550 m)
    if any(tok in hay for tok in BERMS_BASIN_KEYWORDS):
        # Edge wall 7/8 or Retained boundary segment at X ~ +6000 sits right on Ward west line
        dist_p, _ = _min_distance_to_perimeter(x_cm, y_cm, perimeter_edges)
        if dist_p > perimeter_band_cm or "edge wall" in hay and x_cm > 6200.0:
            return "outer_berms_basin"
        if "boundary west" in hay or "boundary north" in hay or "boundary south" in hay:
            return "outer_berms_basin"

    if x_cm > 6600.0 or x_cm < -15000.0 or y_cm > 7900.0 or y_cm < -9300.0:
        return "outer_berms_basin"

    # 3. Internal expansion walls (NEVER modify or classify as outer perimeter)
    # Check explicit internal markers first unless clearly on the Core West Berms wall
    is_berms_west_wall = ("berms wall" in hay or "pw_bw_" in hay) and abs(x_cm - 5900.0) <= perimeter_band_cm
    if not is_berms_west_wall:
        if any(tok in hay for tok in INTERNAL_WALL_KEYWORDS):
            # Special care: 'Strip wall' is at X=-5900 (internal to Karaveen), 'North wall'/'South wall'
            # are at Y=+-4450 (internal to Growers/Courts).
            return "internal_expansion"
        if _is_on_internal_divider(x_cm, y_cm):
            return "internal_expansion"

    # 4. Outer Ward perimeter proximity check
    dist_perim, _ = _min_distance_to_perimeter(x_cm, y_cm, perimeter_edges)
    is_wall_named = any(tok in hay for tok in OUTER_PERIMETER_KEYWORDS) or segment.get("is_collider_box", False)
    if dist_perim <= perimeter_band_cm:
        # Reject huge courtyard multi-wall meshes centered inside internal area unless wall-like along edge
        if is_wall_named or min(full_x, full_y) <= 500.0:
            return "outer_perimeter"

    # 5. Any remaining upright structure inside the Ward interior is internal
    if -14400.0 <= x_cm <= 6000.0 and -8620.0 <= y_cm <= 7200.0:
        return "internal_expansion"

    return "outer_berms_basin"


def classify_wall_segments(segments, perimeter_edges=None, perimeter_band_cm=550.0):
    """Group segments into outer_perimeter, internal_expansion, outer_berms_basin, and non_wall."""
    out = {
        "outer_perimeter": [],
        "internal_expansion": [],
        "outer_berms_basin": [],
        "non_wall": [],
    }
    for seg in segments:
        kind = classify_wall_segment(seg, perimeter_edges=perimeter_edges, perimeter_band_cm=perimeter_band_cm)
        out[kind].append(seg)
    return out


def matching_intentional_opening(
    p0_xy,
    p1_xy,
    intentional_openings=None,
    corridor_padding_cm=DEFAULT_CORRIDOR_PADDING_CM,
    label_or_tags="",
):
    """Return the matching intentional gate/road/NavLink opening dict if [p0_xy, p1_xy] crosses one, else None."""
    if label_or_tags:
        low = str(label_or_tags).lower()
        if any(tok in low for tok in GATE_OR_ROAD_KEYWORDS):
            return {"name": label_or_tags, "kind": "named_corridor"}

    openings = DEFAULT_INTENTIONAL_OPENINGS if intentional_openings is None else intentional_openings
    a0 = (float(p0_xy[0]), float(p0_xy[1]))
    a1 = (float(p1_xy[0]), float(p1_xy[1]))
    for op in openings:
        radius = float(op.get("radius_cm") or op.get("half_width_cm") or 350.0) + float(corridor_padding_cm)
        if "p0_xy" in op and "p1_xy" in op:
            dist = _segment_to_segment_distance_2d(a0, a1, op["p0_xy"], op["p1_xy"])
        else:
            cx, cy = op["center_xy"]
            dist, _, _, _ = _segment_to_segment_distance_2d_pt(a0, a1, (float(cx), float(cy)))
        if dist <= radius:
            return op
    return None


def _segment_to_segment_distance_2d_pt(a0, a1, pt):
    return _point_to_segment_distance_2d(pt[0], pt[1], a0[0], a0[1], a1[0], a1[1])


def is_intentional_gate_opening(
    p0_xy,
    p1_xy,
    intentional_openings=None,
    corridor_padding_cm=DEFAULT_CORRIDOR_PADDING_CM,
    label_or_tags="",
):
    """True when segment [p0_xy, p1_xy] overlaps a preserved gate, checkpoint, road, or NavLink threshold."""
    return (
        matching_intentional_opening(
            p0_xy,
            p1_xy,
            intentional_openings=intentional_openings,
            corridor_padding_cm=corridor_padding_cm,
            label_or_tags=label_or_tags,
        )
        is not None
    )


def _segment_footprint_interval_on_edge(seg, ax, ay, ux, uy, edge_len, lateral_tol_cm):
    """Project an oriented/AABB wall segment onto edge unit vector (ux, uy) if within lateral tolerance."""
    cx, cy = float(seg["center_cm"][0]), float(seg["center_cm"][1])
    ex, ey = abs(float(seg["extent_cm"][0])), abs(float(seg["extent_cm"][1]))
    yaw = math.radians(float(seg.get("yaw_deg") or 0.0))

    # Effective half-extents projected onto edge tangent (ux, uy) and edge normal (-uy, ux)
    nx, ny = -uy, ux
    if abs(yaw) > 1e-4 and seg.get("local_extent_cm"):
        lx, ly = abs(float(seg["local_extent_cm"][0])), abs(float(seg["local_extent_cm"][1]))
        c_y, s_y = math.cos(yaw), math.sin(yaw)
        ax_x, ax_y = c_y, s_y
        ay_x, ay_y = -s_y, c_y
        half_along = abs(lx * (ax_x * ux + ax_y * uy)) + abs(ly * (ay_x * ux + ay_y * uy))
        half_perp = abs(lx * (ax_x * nx + ax_y * ny)) + abs(ly * (ay_x * nx + ay_y * ny))
    else:
        half_along = abs(ex * ux) + abs(ey * uy)
        half_perp = abs(ex * nx) + abs(ey * ny)

    dx = cx - ax
    dy = cy - ay
    s_center = dx * ux + dy * uy
    perp_dist = abs(dx * nx + dy * ny)
    if perp_dist > (lateral_tol_cm + half_perp):
        return None

    s0 = max(0.0, s_center - half_along)
    s1 = min(edge_len, s_center + half_along)
    if s1 - s0 <= 1.0:
        return None
    return (s0, s1)


def _merge_intervals(intervals):
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda iv: (iv[0], iv[1]))
    merged = [list(ordered[0])]
    for s0, s1 in ordered[1:]:
        if s0 <= merged[-1][1] + 5.0:  # weld tiny <= 5 cm seams
            merged[-1][1] = max(merged[-1][1], s1)
        else:
            merged.append([s0, s1])
    return [(a, b) for a, b in merged]


def _subtract_intervals(base_intervals, cut_intervals):
    cur = list(base_intervals)
    for c0, c1 in cut_intervals:
        nxt = []
        for b0, b1 in cur:
            if c1 <= b0 or c0 >= b1:
                nxt.append((b0, b1))
            else:
                if c0 > b0:
                    nxt.append((b0, c0))
                if c1 < b1:
                    nxt.append((c1, b1))
        cur = nxt
    return cur


def _opening_interval_on_edge(op, ax, ay, ux, uy, edge_len, corridor_padding_cm):
    """Compute [s0, s1] along edge occupied by an intentional gate/road/NavLink opening."""
    radius = float(op.get("radius_cm") or op.get("half_width_cm") or 350.0) + float(corridor_padding_cm)
    if "p0_xy" in op and "p1_xy" in op:
        pts = (op["p0_xy"], op["p1_xy"])
    else:
        pts = (op["center_xy"],)
    nx, ny = -uy, ux
    min_s, max_s = float("inf"), float("-inf")
    min_perp = float("inf")
    for px, py in pts:
        dx = float(px) - ax
        dy = float(py) - ay
        s = dx * ux + dy * uy
        perp = abs(dx * nx + dy * ny)
        min_s = min(min_s, s)
        max_s = max(max_s, s)
        min_perp = min(min_perp, perp)
    if min_perp > radius:
        return None
    along_pad = math.sqrt(max(0.0, radius * radius - min_perp * min_perp))
    s0 = max(0.0, min_s - along_pad)
    s1 = min(edge_len, max_s + along_pad)
    if s1 <= s0:
        return None
    return (s0, s1)


def find_perimeter_gaps(
    wall_segments,
    perimeter_edges=None,
    intentional_openings=None,
    min_gap_cm=MIN_GAP_CM,
    lateral_tolerance_cm=DEFAULT_LATERAL_TOLERANCE_CM,
    corridor_padding_cm=DEFAULT_CORRIDOR_PADDING_CM,
):
    """Detect unintended gaps (>= min_gap_cm) along the outer Ward perimeter edges.

    Internal expansion walls and far Outer Berms basin colliders are filtered out so only
    outer Ward perimeter walls count as coverage. Intentional gates, checkpoints, roads,
    and NavLink thresholds are subtracted before reporting unintended gaps.
    """
    edges = WARD_OUTER_PERIMETER_EDGES if perimeter_edges is None else perimeter_edges
    openings = DEFAULT_INTENTIONAL_OPENINGS if intentional_openings is None else intentional_openings

    classified = classify_wall_segments(wall_segments, perimeter_edges=edges)
    outer_walls = classified["outer_perimeter"]

    gaps = []
    for edge in edges:
        a_xy, b_xy, edge_name, district, outward_normal = edge
        ax, ay = float(a_xy[0]), float(a_xy[1])
        bx, by = float(b_xy[0]), float(b_xy[1])
        edge_len = math.hypot(bx - ax, by - ay)
        if edge_len < min_gap_cm:
            continue
        ux, uy = (bx - ax) / edge_len, (by - ay) / edge_len
        yaw_deg = math.degrees(math.atan2(uy, ux))

        covered = []
        for seg in outer_walls:
            iv = _segment_footprint_interval_on_edge(seg, ax, ay, ux, uy, edge_len, lateral_tolerance_cm)
            if iv is not None:
                covered.append(iv)
        merged_covered = _merge_intervals(covered)

        uncovered = _subtract_intervals([(0.0, edge_len)], merged_covered)

        gate_cuts = []
        for op in openings:
            giv = _opening_interval_on_edge(op, ax, ay, ux, uy, edge_len, corridor_padding_cm)
            if giv is not None:
                gate_cuts.append(giv)
        merged_cuts = _merge_intervals(gate_cuts)

        remaining = _subtract_intervals(uncovered, merged_cuts)
        for g0, g1 in remaining:
            glen = g1 - g0
            if glen < min_gap_cm:
                continue
            p0_xy = (round(ax + ux * g0, 2), round(ay + uy * g0, 2))
            p1_xy = (round(ax + ux * g1, 2), round(ay + uy * g1, 2))
            cx = round(0.5 * (p0_xy[0] + p1_xy[0]), 2)
            cy = round(0.5 * (p0_xy[1] + p1_xy[1]), 2)
            # Gate intervals were already subtracted above; verify midpoint isn't inside any opening.
            if is_intentional_gate_opening((cx, cy), (cx, cy), openings, corridor_padding_cm=0.0):
                continue
            gaps.append({
                "edge_name": edge_name,
                "district": district,
                "p0_xy": p0_xy,
                "p1_xy": p1_xy,
                "center_xy": (cx, cy),
                "length_cm": round(glen, 2),
                "yaw_deg": round(yaw_deg, 3),
                "outward_normal": (float(outward_normal[0]), float(outward_normal[1])),
                "edge_span_cm": [round(g0, 2), round(g1, 2)],
            })
    return gaps


def find_angular_perimeter_gaps(
    wall_segments,
    center_xy=(0.0, 0.0),
    radius_cm=6000.0,
    radial_tolerance_cm=1500.0,
    intentional_openings=None,
    min_gap_cm=MIN_GAP_CM,
    num_bins=360,
):
    """Angular ring gap detector around (center_xy, radius_cm) for circular perimeter verification."""
    openings = DEFAULT_INTENTIONAL_OPENINGS if intentional_openings is None else intentional_openings
    cx0, cy0 = float(center_xy[0]), float(center_xy[1])
    covered = [False] * num_bins
    dtheta = (2.0 * math.pi) / float(num_bins)

    for seg in wall_segments:
        hay = (str(seg.get("label") or "") + " " + str(seg.get("mesh_name") or "")).lower()
        if any(tok in hay for tok in INTERNAL_WALL_KEYWORDS) or any(tok in hay for tok in NON_WALL_KEYWORDS):
            continue
        sx, sy = float(seg["center_cm"][0]) - cx0, float(seg["center_cm"][1]) - cy0
        r = math.hypot(sx, sy)
        if abs(r - radius_cm) > radial_tolerance_cm:
            continue
        half_w = max(abs(float(seg["extent_cm"][0])), abs(float(seg["extent_cm"][1])))
        ang = math.atan2(sy, sx) % (2.0 * math.pi)
        ang_span = math.atan2(half_w, max(r, 1.0))
        steps = max(1, int(math.ceil((2.0 * ang_span) / dtheta)))
        start_idx = int(math.floor((ang - ang_span) / dtheta))
        for k in range(steps + 1):
            covered[(start_idx + k) % num_bins] = True

    # Mark intentional gate angles as covered (preserved)
    for idx in range(num_bins):
        theta = (idx + 0.5) * dtheta
        px = cx0 + radius_cm * math.cos(theta)
        py = cy0 + radius_cm * math.sin(theta)
        if is_intentional_gate_opening((px, py), (px, py), openings, corridor_padding_cm=100.0):
            covered[idx] = True

    gaps = []
    visited = [False] * num_bins
    for i in range(num_bins):
        if covered[i] or visited[i]:
            continue
        # Find contiguous uncovered run
        start = i
        while not covered[(start - 1) % num_bins] and not visited[(start - 1) % num_bins]:
            start = (start - 1) % num_bins
            if start == i:
                break
        run = []
        cur = start
        while not covered[cur] and not visited[cur]:
            visited[cur] = True
            run.append(cur)
            cur = (cur + 1) % num_bins
        arc_cm = len(run) * dtheta * radius_cm
        if arc_cm >= min_gap_cm:
            a0 = run[0] * dtheta
            a1 = (run[-1] + 1) * dtheta
            am = 0.5 * (a0 + a1)
            p0 = (round(cx0 + radius_cm * math.cos(a0), 2), round(cy0 + radius_cm * math.sin(a0), 2))
            p1 = (round(cx0 + radius_cm * math.cos(a1), 2), round(cy0 + radius_cm * math.sin(a1), 2))
            gaps.append({
                "p0_xy": p0,
                "p1_xy": p1,
                "center_xy": (round(cx0 + radius_cm * math.cos(am), 2), round(cy0 + radius_cm * math.sin(am), 2)),
                "length_cm": round(arc_cm, 2),
                "angle_deg_range": [round(math.degrees(a0), 2), round(math.degrees(a1), 2)],
            })
    return gaps


def plan_wall_patches(
    gaps,
    max_segment_cm=MAX_PATCH_SPAN_CM,
    wall_height_cm=DEFAULT_WALL_HEIGHT_CM,
    wall_thickness_cm=DEFAULT_WALL_THICKNESS_CM,
    overlap_cm=DEFAULT_PATCH_OVERLAP_CM,
    default_z_cm=0.0,
):
    """Subdivide detected outer perimeter gaps into modular masonry patch specs."""
    patches = []
    for g_idx, gap in enumerate(gaps):
        p0 = gap["p0_xy"]
        p1 = gap["p1_xy"]
        dx = float(p1[0]) - float(p0[0])
        dy = float(p1[1]) - float(p0[1])
        total_len = math.hypot(dx, dy)
        if total_len < 1.0:
            continue
        ux, uy = dx / total_len, dy / total_len
        yaw_deg = float(gap.get("yaw_deg", math.degrees(math.atan2(uy, ux))))
        edge_name = gap.get("edge_name") or ("Perimeter_%02d" % g_idx)
        district = gap.get("district") or world_optimize.classify_district(
            edge_name, (), 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        )
        outward_normal = gap.get("outward_normal") or (-uy, ux)

        n_bays = max(1, int(math.ceil(total_len / float(max_segment_cm))))
        bay_len = total_len / float(n_bays)
        for b_idx in range(n_bays):
            s_mid = (b_idx + 0.5) * bay_len
            cx = float(p0[0]) + ux * s_mid
            cy = float(p0[1]) + uy * s_mid
            eff_len = bay_len + float(overlap_cm)
            patch_id = "%s_%02d_%02d" % (edge_name, g_idx, b_idx)
            patches.append({
                "patch_id": patch_id,
                "label": "WallPatch_%s" % patch_id,
                "edge_name": edge_name,
                "district": district,
                "center_cm": (round(cx, 2), round(cy, 2), round(float(default_z_cm), 2)),
                "size_cm": (round(eff_len, 2), round(float(wall_thickness_cm), 2), round(float(wall_height_cm), 2)),
                "yaw_deg": round(yaw_deg, 3),
                "outward_normal": (round(float(outward_normal[0]), 4), round(float(outward_normal[1]), 4)),
            })
    return patches


def compute_mesh_patch_transform(
    patch,
    mesh_bounds_min=(-50.0, -50.0, -50.0),
    mesh_bounds_max=(50.0, 50.0, 50.0),
    ground_z_cm=0.0,
    embed_cm=DEFAULT_GROUND_EMBED_CM,
):
    """Compute world (location, rotation, scale) so any StaticMesh (centered or pivot-offset)
    matches the patch's center_xy, length/thickness/height, yaw, and ground height."""
    bmin = [float(v) for v in mesh_bounds_min]
    bmax = [float(v) for v in mesh_bounds_max]
    raw_x = max(bmax[0] - bmin[0], 1.0)
    raw_y = max(bmax[1] - bmin[1], 1.0)
    raw_z = max(bmax[2] - bmin[2], 1.0)

    tgt_len, tgt_thick, tgt_height = (float(v) for v in patch["size_cm"])
    yaw_deg = float(patch["yaw_deg"])

    # Orient mesh's longer horizontal axis along the patch tangent (local +X).
    if raw_y > raw_x * 1.15:
        sx = tgt_thick / raw_x
        sy = tgt_len / raw_y
        mesh_yaw = yaw_deg + 90.0
    else:
        sx = tgt_len / raw_x
        sy = tgt_thick / raw_y
        mesh_yaw = yaw_deg
    sz = tgt_height / raw_z

    # Local bbox center & bottom relative to actor pivot
    lcx = 0.5 * (bmin[0] + bmax[0]) * sx
    lcy = 0.5 * (bmin[1] + bmax[1]) * sy
    rad = math.radians(mesh_yaw)
    c_r, s_r = math.cos(rad), math.sin(rad)
    world_offset_x = lcx * c_r - lcy * s_r
    world_offset_y = lcx * s_r + lcy * c_r

    px, py = float(patch["center_cm"][0]), float(patch["center_cm"][1])
    loc_x = px - world_offset_x
    loc_y = py - world_offset_y
    loc_z = (float(ground_z_cm) - float(embed_cm)) - (bmin[2] * sz)

    return {
        "location": (round(loc_x, 3), round(loc_y, 3), round(loc_z, 3)),
        "rotation": (0.0, 0.0, round(mesh_yaw, 3)),  # (roll, pitch, yaw)
        "scale": (round(sx, 5), round(sy, 5), round(sz, 5)),
    }


# ---------------------------------------------------------------------------
# Unreal Editor extraction, ground-snap, and idempotent spawning
# ---------------------------------------------------------------------------


def _transform_bounds_2d(local_min, local_max, transform):
    """Compute world-space AABB center, half-extents, and yaw from local box + FTransform."""
    tr = transform.translation
    rot = transform.rotation.rotator()
    sc = transform.scale3d
    lx = 0.5 * (float(local_max.x) - float(local_min.x)) * abs(float(sc.x))
    ly = 0.5 * (float(local_max.y) - float(local_min.y)) * abs(float(sc.y))
    lz = 0.5 * (float(local_max.z) - float(local_min.z)) * abs(float(sc.z))
    lcx = 0.5 * (float(local_max.x) + float(local_min.x)) * float(sc.x)
    lcy = 0.5 * (float(local_max.y) + float(local_min.y)) * float(sc.y)
    lcz = 0.5 * (float(local_max.z) + float(local_min.z)) * float(sc.z)
    rad = math.radians(float(rot.yaw))
    c_y, s_y = math.cos(rad), math.sin(rad)
    wx = float(tr.x) + lcx * c_y - lcy * s_y
    wy = float(tr.y) + lcx * s_y + lcy * c_y
    wz = float(tr.z) + lcz
    ex = abs(lx * c_y) + abs(ly * s_y)
    ey = abs(lx * s_y) + abs(ly * c_y)
    return (wx, wy, wz), (ex, ey, lz), (lx, ly, lz), float(rot.yaw)


def _collect_level_segments(actors):
    """Extract wall/barrier candidate segments from StaticMeshActors, ISMs, and AshfallColliderSet."""
    segments = []
    collider_set_cls = ue.load_project_class("/Script/Ashfall.AshfallColliderSet")

    for actor in actors:
        if actor.actor_has_tag(TAG_PATCH):
            continue
        tags = _actor_tags(actor)
        label = str(actor.get_actor_label())
        cname = actor.get_class().get_name()

        if collider_set_cls is not None and isinstance(actor, collider_set_cls):
            try:
                boxes = list(actor.get_editor_property("boxes") or [])
            except Exception:
                boxes = []
            for idx, b in enumerate(boxes):
                tf = b.get_editor_property("transform")
                ext = b.get_editor_property("extent")
                tr = tf.translation
                yaw = float(tf.rotation.rotator().yaw)
                rad = math.radians(yaw)
                c_y, s_y = math.cos(rad), math.sin(rad)
                lx, ly, lz = abs(float(ext.x)), abs(float(ext.y)), abs(float(ext.z))
                ex = abs(lx * c_y) + abs(ly * s_y)
                ey = abs(lx * s_y) + abs(ly * c_y)
                segments.append({
                    "label": "%s_Box_%04d" % (label, idx),
                    "mesh_name": "AshfallBoxCollider",
                    "tags": tags,
                    "center_cm": (float(tr.x), float(tr.y), float(tr.z)),
                    "extent_cm": (ex, ey, lz),
                    "local_extent_cm": (lx, ly, lz),
                    "yaw_deg": yaw,
                    "is_collider_box": True,
                })
            continue

        if isinstance(actor, unreal.StaticMeshActor):
            smc = actor.get_editor_property("static_mesh_component")
            sm = smc.get_editor_property("static_mesh") if smc is not None else None
            if sm is None:
                continue
            orig, ext = actor.get_actor_bounds(False)
            yaw = float(actor.get_actor_rotation().yaw)
            mat_paths = []
            for mi in range(int(smc.get_num_materials())):
                m = smc.get_material(mi)
                if m is not None:
                    mat_paths.append(str(m.get_path_name()))
            segments.append({
                "label": label,
                "mesh_name": str(sm.get_name()),
                "mesh_path": str(sm.get_path_name()).split(".")[0],
                "material_paths": mat_paths,
                "tags": tags,
                "center_cm": (float(orig.x), float(orig.y), float(orig.z)),
                "extent_cm": (float(ext.x), float(ext.y), float(ext.z)),
                "yaw_deg": yaw,
                "is_collider_box": False,
            })
            continue

        if cname in ("Actor",):
            for comp in (actor.get_components_by_class(unreal.InstancedStaticMeshComponent) or []):
                if bool(comp.get_editor_property("hidden_in_game")):
                    continue
                sm = comp.get_editor_property("static_mesh")
                if sm is None:
                    continue
                n_inst = int(comp.get_instance_count())
                if n_inst <= 0:
                    continue
                bbox = sm.get_bounding_box()
                bmin, bmax = bbox.min, bbox.max
                mat_paths = []
                for mi in range(int(comp.get_num_materials())):
                    m = comp.get_material(mi)
                    if m is not None:
                        mat_paths.append(str(m.get_path_name()))
                sm_name = str(sm.get_name())
                sm_path = str(sm.get_path_name()).split(".")[0]
                for idx in range(n_inst):
                    tf = comp.get_instance_transform(idx, True)
                    ctr, ext, local_ext, yaw = _transform_bounds_2d(bmin, bmax, tf)
                    segments.append({
                        "label": "%s_%s_%03d" % (label, sm_name, idx),
                        "mesh_name": sm_name,
                        "mesh_path": sm_path,
                        "material_paths": mat_paths,
                        "tags": tags,
                        "center_cm": ctr,
                        "extent_cm": ext,
                        "local_extent_cm": local_ext,
                        "yaw_deg": yaw,
                        "is_collider_box": False,
                    })
    return segments


def _collect_level_openings(actors):
    """Combine canonical intentional openings with live NavLinkProxy and Gate landmarks in L_Ward."""
    openings = list(DEFAULT_INTENTIONAL_OPENINGS)
    for actor in actors:
        if isinstance(actor, unreal.NavLinkProxy):
            loc = actor.get_actor_location()
            lbl = str(actor.get_actor_label())
            try:
                links = list(actor.get_editor_property("point_links") or [])
            except Exception:
                links = []
            if links:
                for idx, lnk in enumerate(links):
                    l_vec = lnk.get_editor_property("left")
                    r_vec = lnk.get_editor_property("right")
                    p0 = (float(loc.x + l_vec.x), float(loc.y + l_vec.y))
                    p1 = (float(loc.x + r_vec.x), float(loc.y + r_vec.y))
                    span = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                    openings.append({
                        "name": "%s_%d" % (lbl, idx),
                        "kind": "navlink_actor",
                        "center_xy": (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])),
                        "p0_xy": p0,
                        "p1_xy": p1,
                        "half_width_cm": max(250.0, span * 0.5 + 150.0),
                        "radius_cm": max(300.0, span * 0.5 + 180.0),
                    })
            else:
                openings.append({
                    "name": lbl,
                    "kind": "navlink_actor",
                    "center_xy": (float(loc.x), float(loc.y)),
                    "half_width_cm": 350.0,
                    "radius_cm": 400.0,
                })
        else:
            lbl = str(actor.get_actor_label()).lower()
            if any(k in lbl for k in ("west gate", "east gate", "long gate", "west_gate", "east_gate")):
                loc = actor.get_actor_location()
                openings.append({
                    "name": str(actor.get_actor_label()),
                    "kind": "actor_gate",
                    "center_xy": (float(loc.x), float(loc.y)),
                    "half_width_cm": 400.0,
                    "radius_cm": 450.0,
                })
    return openings


def _discover_wall_mesh_and_material(outer_segments, ctx):
    """Discover a Ward masonry StaticMesh & material from existing outer perimeter walls,
    falling back cleanly to /Engine/BasicShapes/Cube + /Game/Ashfall/Materials/M_WardMasonry."""
    mesh_counts = Counter()
    mat_by_mesh = {}
    for seg in outer_segments:
        mp = seg.get("mesh_path") or ""
        if not mp or "AshfallBoxCollider" in mp:
            continue
        mesh_counts[mp] += 1
        if mp not in mat_by_mesh and seg.get("material_paths"):
            mat_by_mesh[mp] = seg["material_paths"]

    chosen_sm = None
    chosen_mats = []
    # Prefer PW_BW / PW_NS / PW_EX masonry stone segments or repeated wall meshes
    for mp, _ in mesh_counts.most_common():
        obj = ue.load(mp)
        if obj is not None:
            chosen_sm = obj
            for mat_p in mat_by_mesh.get(mp, ()):
                m_obj = unreal.load_object(None, mat_p)
                if m_obj is not None:
                    chosen_mats.append(m_obj)
            break

    if chosen_sm is None:
        chosen_sm = ue.load(FALLBACK_MESH_PATH)
    if not chosen_mats:
        m_ward = ue.load(MASONRY_MASTER_PATH)
        if m_ward is not None:
            chosen_mats = [m_ward]

    if chosen_sm is None:
        raise RuntimeError("wall_fortify: failed to load wall StaticMesh or %s" % FALLBACK_MESH_PATH)

    bbox = chosen_sm.get_bounding_box()
    bmin = (float(bbox.min.x), float(bbox.min.y), float(bbox.min.z))
    bmax = (float(bbox.max.x), float(bbox.max.y), float(bbox.max.z))
    ctx.info(
        "wall-fortify: selected mesh=%s mats=%s bounds=(%s..%s)"
        % (chosen_sm.get_path_name(), [m.get_name() for m in chosen_mats], bmin, bmax)
    )
    return chosen_sm, chosen_mats, bmin, bmax


def _ground_z_at(world, x_cm, y_cm, ignore_actors, fallback_z=0.0):
    """Downward line trace to snap wall patch base onto terrain/paving."""
    start = unreal.Vector(float(x_cm), float(y_cm), 3500.0)
    end = unreal.Vector(float(x_cm), float(y_cm), -3500.0)
    try:
        res = unreal.SystemLibrary.line_trace_single(
            world,
            start,
            end,
            ue.enum_value("TraceTypeQuery", "TRACE_TYPE_QUERY1"),
            False,
            ignore_actors,
            ue.enum_value("DrawDebugTrace", "NONE"),
            True,
        )
    except Exception:
        return float(fallback_z)

    if res is None:
        return float(fallback_z)
    if isinstance(res, tuple):
        if not res[0]:
            return float(fallback_z)
        hit = res[1]
    else:
        hit = res

    try:
        broken = unreal.GameplayStatics.break_hit_result(hit)
        if isinstance(broken, tuple) and len(broken) >= 5 and broken[0]:
            loc = broken[4]
            return float(loc.z)
    except Exception:
        pass
    try:
        loc = hit.get_editor_property("impact_point")
        return float(loc.z)
    except Exception:
        return float(fallback_z)


def _remove_prior_patches(ctx):
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG_PATCH)]
    if victims:
        ue.actors().destroy_actors(victims)
    ctx.info("wall-fortify: removed %d prior %s actors" % (len(victims), TAG_PATCH))
    return len(victims)


def _mesh_has_simple_collision(sm):
    try:
        bs = sm.get_editor_property("body_setup")
        if bs is None:
            return False
        agg = bs.get_editor_property("agg_geom")
        total = (
            len(agg.get_editor_property("box_elems") or [])
            + len(agg.get_editor_property("convex_elems") or [])
            + len(agg.get_editor_property("sphere_elems") or [])
            + len(agg.get_editor_property("sphyl_elems") or [])
        )
        return total > 0
    except Exception:
        return False


def _spawn_patches(world, patches, sm, mats, bmin, bmax, ctx):
    ignore_actors = [a for a in ue.all_actors() if a.actor_has_tag(TAG_PATCH)]
    needs_box_blocker = not _mesh_has_simple_collision(sm)
    spawned = []

    for patch in patches:
        gz = _ground_z_at(world, patch["center_cm"][0], patch["center_cm"][1], ignore_actors, fallback_z=0.0)
        xf = compute_mesh_patch_transform(patch, bmin, bmax, ground_z_cm=gz)

        actor = ue.spawn(
            unreal.StaticMeshActor,
            patch["label"],
            tags=(TAG_PATCH, "Ashfall.District.%s" % patch["district"]),
            folder=FOLDER,
        )
        loc = xf["location"]
        rot = xf["rotation"]
        scl = xf["scale"]
        actor.set_actor_location_and_rotation(
            unreal.Vector(*loc),
            unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]),
            False,
            True,
        )
        actor.set_actor_scale3d(unreal.Vector(*scl))

        smc = actor.get_editor_property("static_mesh_component")
        smc.set_static_mesh(sm)
        for mi, mat_obj in enumerate(mats):
            smc.set_material(mi, mat_obj)
        smc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
        smc.set_cast_shadow(True)
        smc.set_collision_profile_name(unreal.Name("BlockAll"))
        smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
        smc.set_collision_response_to_channel(
            ue.enum_value("CollisionChannel", "ECC_CAMERA"),
            ue.enum_value("CollisionResponseType", "ECR_BLOCK"),
        )
        smc.set_collision_response_to_channel(
            ue.enum_value("CollisionChannel", "ECC_PAWN"),
            ue.enum_value("CollisionResponseType", "ECR_BLOCK"),
        )
        ue.try_set(smc, "can_ever_affect_navigation", True, ctx)

        # If the discovered visual mesh has no authored simple collision hulls, attach a BoxComponent
        # matching its exact bounds so BlockAll & NavMesh generation remain airtight without altering .uassets.
        if needs_box_blocker:
            adder = ue.ComponentAdder(actor)
            box = adder.add(unreal.BoxComponent, "PatchCollider")
            box.set_box_extent(unreal.Vector(
                0.5 * max(bmax[0] - bmin[0], 1.0),
                0.5 * max(bmax[1] - bmin[1], 1.0),
                0.5 * max(bmax[2] - bmin[2], 1.0),
            ))
            box.set_relative_location(unreal.Vector(
                0.5 * (bmin[0] + bmax[0]),
                0.5 * (bmin[1] + bmax[1]),
                0.5 * (bmin[2] + bmax[2]),
            ), False, False)
            box.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
            box.set_collision_profile_name(unreal.Name("BlockAll"))
            box.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
            ue.try_set(box, "can_ever_affect_navigation", True, ctx)

        actor.modify()
        spawned.append({
            "patch_id": patch["patch_id"],
            "label": patch["label"],
            "district": patch["district"],
            "edge_name": patch["edge_name"],
            "ground_z_cm": round(gz, 2),
            "location": list(loc),
            "rotation": list(rot),
            "scale": list(scl),
        })

    ctx.info("wall-fortify: spawned %d perimeter patches (needs_box_blocker=%s)" % (len(spawned), needs_box_blocker))
    return spawned


def run(ctx, opts=None, scene=None):
    """Idempotent perimeter wall survey & fortification pass matching ashfall.run_pass signature."""
    if unreal is None or ue is None:
        raise RuntimeError("wall_fortify.run requires Unreal Editor Python environment")

    dry_run = bool(getattr(opts, "dry_run", False))
    survey_only = (os.environ.get("ASHFALL_WALL_SURVEY_ONLY") == "1") or bool(getattr(opts, "survey_only", False))

    world = ue.open_or_create_level(paths.MAP_WARD)
    actors = ue.all_actors()

    segments = _collect_level_segments(actors)
    openings = _collect_level_openings(actors)
    classified = classify_wall_segments(segments)
    gaps = find_perimeter_gaps(segments, intentional_openings=openings)
    planned_patches = plan_wall_patches(gaps)

    survey = {
        "total_candidate_segments": len(segments),
        "classification_counts": {k: len(v) for k, v in classified.items()},
        "intentional_openings_count": len(openings),
        "intentional_openings": [o["name"] for o in openings],
        "outer_gaps_found": len(gaps),
        "gaps": gaps,
        "planned_patches_count": len(planned_patches),
        "planned_patches": planned_patches,
        "survey_only": survey_only,
    }
    ctx.write_json("wall-survey.json", survey)
    ctx.info(
        "wall-fortify survey: outer=%d internal=%d berms_basin=%d non_wall=%d gaps=%d patches=%d"
        % (
            len(classified["outer_perimeter"]),
            len(classified["internal_expansion"]),
            len(classified["outer_berms_basin"]),
            len(classified["non_wall"]),
            len(gaps),
            len(planned_patches),
        )
    )

    if survey_only:
        ctx.info("wall-fortify: ASHFALL_WALL_SURVEY_ONLY=1; exiting without modifying L_Ward.umap")
        return survey

    removed = _remove_prior_patches(ctx)
    sm, mats, bmin, bmax = _discover_wall_mesh_and_material(classified["outer_perimeter"], ctx)
    spawned = _spawn_patches(world, planned_patches, sm, mats, bmin, bmax, ctx)

    saved = False
    if not dry_run:
        ue.save_level()
        saved = True
        ctx.info("wall-fortify: saved %s" % paths.MAP_WARD)
    else:
        ctx.info("wall-fortify: dry-run active; L_Ward.umap not saved")
    ue.gc()

    report = {
        "survey": survey,
        "removed_prior_patches": removed,
        "spawned_patches_count": len(spawned),
        "spawned_patches": spawned,
        "mesh_path": str(sm.get_path_name()),
        "material_paths": [str(m.get_path_name()) for m in mats],
        "saved": saved,
    }
    ctx.write_json("wall-fortify-report.json", report)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wall_fortify")
    ap.add_argument("--tag", default="wall-fortify")
    ap.add_argument("--run-dir", default=None)
    ap.add_argument("--dry-run", action="store_true", help="Run without saving L_Ward.umap")
    ap.add_argument("--survey-only", action="store_true", help="Write wall-survey.json and exit without editing")
    opts = ap.parse_args(sys.argv[1:] if argv is None else argv)

    ctx = runctx.RunContext(opts.run_dir, opts.tag)
    ctx.step = "wall-fortify"
    try:
        res = run(ctx, opts)
        ctx.close({"ok": not ctx.errors, "steps": {"wall-fortify": {"result": res, "errors": len(ctx.errors)}}})
    except Exception as e:
        ctx.error("wall_fortify failed", e)
        ctx.close({"ok": False, "steps": {"wall-fortify": {"aborted": str(e), "errors": len(ctx.errors)}}})
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    main()
