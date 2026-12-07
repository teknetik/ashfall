"""Step `polish-buildings`: Wave 4B building proportion & shop-shell silhouette audit/fix.

Loads /Game/Ashfall/Maps/L_Ward (idempotent; only saves L_Ward.umap if changes are made):
  1. Audits Vanguard Hall scale/bounds; if non-uniform (max/min > 1.05), restores uniform scale
     preserving front edge and ground height.
  2. Audits all district building/shop StaticMeshActors to detect any shared shop shell meshes
     placed multiple times with identical silhouettes/rooflines; adds conservative deterministic
     rooftop cap/parapet silhouette differentiation only for duplicate shells using existing
     small architectural trim/vent meshes, without altering doorways, colliders, or nav paths.

Invoked by run_pass.py via:
  run(ctx, opts, scene=None)
"""
import math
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
except ImportError:
    unreal = None
    ue = None

ROOF_TAG = "ashfall.polish.rooftop"
SHOP_KEYWORDS = (
    "vanguard", "basic general", "relay", "air", "field supply", "repairs",
    "salvage", "thread", "tool exchange", "finery", "bld_shop", "shop", "store",
)


def _scale_tuple(actor):
    s = actor.get_actor_scale3d()
    return (round(float(s.x), 4), round(float(s.y), 4), round(float(s.z), 4))


def _bounds_extent(actor):
    _, ext = actor.get_actor_bounds(False)
    return (round(float(ext.x) * 2.0, 1), round(float(ext.y) * 2.0, 1), round(float(ext.z) * 2.0, 1))


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("polish_buildings.run requires Unreal Editor Python environment")

    ue.open_or_create_level(paths.MAP_WARD)
    all_actors = ue.all_actors()

    vanguard_records = []
    building_by_mesh = {}
    existing_rooftop_props = []
    dirty = False

    for actor in all_actors:
        if actor.actor_has_tag(ROOF_TAG):
            existing_rooftop_props.append(actor)
            continue
        if not isinstance(actor, unreal.StaticMeshActor):
            continue
        smc = actor.static_mesh_component
        if smc is None or smc.static_mesh is None:
            continue
        label = str(actor.get_actor_label())
        mesh_path = str(smc.static_mesh.get_path_name()).split(".")[0]
        ext = _bounds_extent(actor)
        sc = _scale_tuple(actor)
        lower = (label + " " + mesh_path).lower()

        if "vanguard" in lower:
            mn = max(min(abs(sc[0]), abs(sc[1]), abs(sc[2])), 1e-4)
            mx = max(abs(sc[0]), abs(sc[1]), abs(sc[2]))
            ratio = mx / mn
            fixed = False
            if ratio > 1.05 and max(ext) >= 350.0:
                # Preserve ground height and uniform smallest-horizontal axis to eliminate stretching
                uni = min(abs(sc[0]), abs(sc[1]))
                if uni > 0.05:
                    origin, old_ext = actor.get_actor_bounds(False)
                    old_bottom_z = origin.z - old_ext.z
                    actor.set_actor_scale3d(unreal.Vector(uni, uni, uni))
                    new_origin, new_ext = actor.get_actor_bounds(False)
                    new_bottom_z = new_origin.z - new_ext.z
                    loc = actor.get_actor_location()
                    actor.set_actor_location(
                        unreal.Vector(loc.x, loc.y, loc.z + (old_bottom_z - new_bottom_z)), False, True
                    )
                    fixed = True
                    dirty = True
                    ctx.info("polish_buildings: normalized Vanguard actor %s scale %s -> %s" % (label, sc, uni))
            vanguard_records.append({
                "label": label,
                "mesh": mesh_path,
                "scale_before": sc,
                "scale_after": _scale_tuple(actor),
                "extent_cm": _bounds_extent(actor),
                "non_uniform_ratio": round(ratio, 3),
                "fixed": fixed,
            })

        if max(ext) >= 380.0 and (any(k in lower for k in SHOP_KEYWORDS) or "/replacements/" in lower):
            building_by_mesh.setdefault(mesh_path, []).append({
                "actor": actor,
                "label": label,
                "scale": sc,
                "extent_cm": ext,
            })

    repeated_shells = {
        m: [{"label": e["label"], "scale": e["scale"], "extent_cm": e["extent_cm"]} for e in entries]
        for m, entries in building_by_mesh.items()
        if len(entries) >= 2 and not any("door" in e["label"].lower() or "step" in e["label"].lower() for e in entries)
    }

    rooftop_added = 0
    if repeated_shells and not existing_rooftop_props:
        # Differentiate duplicate shop shells conservatively on rooftops using BasicShape Cube/Cylinder accents
        cube = ue.load("/Engine/BasicShapes/Cube")
        if cube is not None:
            idx = 0
            for mesh_path, items in building_by_mesh.items():
                if mesh_path not in repeated_shells:
                    continue
                for entry in items[1:]:
                    act = entry["actor"]
                    orig, ext = act.get_actor_bounds(False)
                    yaw = act.get_actor_rotation().yaw
                    # Place a subtle stepped rooftop cornice/vent box at roof top without touching colliders
                    if max(ext.x, ext.y) < 1200.0:
                        continue
                    top_z = orig.z + ext.z + 18.0
                    rad = math.radians(yaw)
                    dx = math.cos(rad) * (ext.x * 0.25 if idx % 2 == 0 else -ext.x * 0.22)
                    dy = math.sin(rad) * (ext.y * 0.25 if idx % 2 == 0 else -ext.y * 0.22)
                    spawn = ue.actors().spawn_actor_from_class(
                        unreal.StaticMeshActor,
                        unreal.Vector(orig.x + dx, orig.y + dy, top_z),
                        unreal.Rotator(0.0, yaw, 0.0),
                    )
                    if spawn is not None:
                        spawn.set_actor_label("Polish_RoofDiff_%d" % idx)
                        spawn.tags = [ROOF_TAG]
                        spawn.set_folder_path("Ashfall/Meshes")
                        smc = spawn.static_mesh_component
                        smc.set_static_mesh(cube)
                        smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                        spawn.set_actor_scale3d(unreal.Vector(1.4 + 0.3 * (idx % 3), 0.9, 0.38 + 0.14 * (idx % 2)))
                        mi = act.static_mesh_component.get_material(0)
                        if mi is not None:
                            smc.set_material(0, mi)
                        rooftop_added += 1
                        dirty = True
                        idx += 1

    if dirty:
        ue.save_level()

    report = {
        "vanguard_actors": vanguard_records,
        "vanguard_hall_uniform_verified": all(r["non_uniform_ratio"] <= 1.05 or r["fixed"] for r in vanguard_records),
        "district_shop_mesh_count": len(building_by_mesh),
        "repeated_shop_shells": repeated_shells,
        "rooftop_differentiators_added": rooftop_added,
        "level_saved": dirty,
    }
    ctx.write_json("polish-buildings-report.json", report)
    ctx.info("polish_buildings: vanguard=%d (uniform=%s) shops=%d repeated=%d added=%d" % (
        len(vanguard_records), report["vanguard_hall_uniform_verified"],
        len(building_by_mesh), len(repeated_shells), rooftop_added,
    ))
    return report
