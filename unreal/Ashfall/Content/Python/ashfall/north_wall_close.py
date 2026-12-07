"""Step `north-wall-close`: Restore the North Wall bays behind the greenhouses through Node 07 east.

Restores the 7 cut `PW_NS_*_7p00` masonry bays (slots 14, 13, 12, 11, 10, 8, 7) along
Unity z = 44.5 m (UE Y = 4450.0 cm) using the existing ported limestone meshes and material
instances, leaves intact Slot 9 (`09 PW_NS_impact_7p00`, UE X in [0..+700] behind the Lattice
Gate) untouched visually, keeps the Growers eastern entrance (Unity x in [+14.0..+24.4] m)
open, and places one continuous `BlockAll` BoxComponent barrier sealing UE X in [-1400, +4200].
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import convert, paths  # noqa: E402
from ashfall.convert import yaw_quat  # noqa: E402

try:
    import unreal  # noqa: E402
    if not hasattr(unreal, "Vector") and not hasattr(unreal, "StaticMeshActor"):
        unreal = None
        ue = None
    else:
        from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 unit tests
    unreal = None
    ue = None


TAG = "ashfall.north_wall_close"
FOLDER = "Ashfall/NorthWallClose"

_STONE_MATS = (
    "f7b967f724e2bfb2896ee9d53586d12a_2100000",
    "4549155b17e23ad2d9d0400ebfb09162_2100000",
    "1488b07f7c90cb245a82d6c9948dba4d_2100000",
)
_KIT_MAT = ("d0dbd6441bd60d696832850fe7e05066_2100000",)
_KIT_REPAIR_MATS = (
    "d0dbd6441bd60d696832850fe7e05066_2100000",
    "c93eb03029af4b5469455889ddc9c003_2100000",
)
_WEED_A_MATS = (
    "974dafd5af0be8d5db869c9ce2b28b0c_2100000",
    "9b98e8c297b138a6b9763910fb763c60_2100000",
)
_WEED_B_MAT = ("9b98e8c297b138a6b9763910fb763c60_2100000",)
_WEED_R_MAT = ("974dafd5af0be8d5db869c9ce2b28b0c_2100000",)

PW_NS_MODULES = {
    "PW_NS_intact_a_7p00": (
        ("Stone_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_6260645448619238737", _STONE_MATS, True),
        ("Kit_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_3097089994037493149", _KIT_MAT, True),
        ("Weeds_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_184315959900333225", _WEED_A_MATS, False),
    ),
    "PW_NS_intact_b_7p00": (
        ("Stone_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_2172162099781344171", _STONE_MATS, True),
        ("Kit_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_5323754677020746386", _KIT_MAT, True),
        ("Weeds_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n7266380029388295239", _WEED_B_MAT, False),
    ),
    "PW_NS_intact_c_7p00": (
        ("Stone_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n5214587871942076224", _STONE_MATS, True),
        ("Kit_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n2353695303415425858", _KIT_MAT, True),
        ("Weeds_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n9173447176641096822", _WEED_B_MAT, False),
    ),
    "PW_NS_merlons_7p00": (
        ("Stone_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_7271672561620441452", _STONE_MATS, True),
        ("Kit_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n7085056272517767438", _KIT_MAT, True),
        ("Weeds_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n7860275625606092498", _WEED_B_MAT, False),
    ),
    "PW_NS_repair_7p00": (
        ("Stone_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_6858827468396564649", _STONE_MATS, True),
        ("Kit_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n32264689700641885", _KIT_REPAIR_MATS, True),
        ("Weeds_LOD0", "df8a1825ace0af31abf0ae9ddad7fb05_n3306931151605125417", _WEED_R_MAT, False),
    ),
}

REFERENCE_STONE_MESH = paths.mesh_path("df8a1825ace0af31abf0ae9ddad7fb05_n5214587871942076224")

RESTORE_BAYS = (
    {"slot": 14, "module": "PW_NS_intact_b_7p00", "unity_x": -35.0, "unity_z": 44.5, "yaw_deg": 180.0, "desc": "Behind greenhouse west"},
    {"slot": 13, "module": "PW_NS_intact_a_7p00", "unity_x": -28.0, "unity_z": 44.5, "yaw_deg": 180.0, "desc": "Behind greenhouse east"},
    {"slot": 12, "module": "PW_NS_repair_7p00",   "unity_x": -21.0, "unity_z": 44.5, "yaw_deg": 180.0, "desc": "Behind wall home north 1"},
    {"slot": 11, "module": "PW_NS_merlons_7p00",  "unity_x": -14.0, "unity_z": 44.5, "yaw_deg": 180.0, "desc": "Behind wall home north 2"},
    {"slot": 10, "module": "PW_NS_intact_c_7p00", "unity_x": -7.0,  "unity_z": 44.5, "yaw_deg": 180.0, "desc": "Behind Node 07 west"},
    {"slot": 8,  "module": "PW_NS_intact_b_7p00", "unity_x": 7.0,   "unity_z": 44.5, "yaw_deg": 180.0, "desc": "Lattice east to Node 07 east"},
    {"slot": 7,  "module": "PW_NS_intact_a_7p00", "unity_x": 14.0,  "unity_z": 44.5, "yaw_deg": 180.0, "desc": "Behind Node 07 east"},
)


def bay_ue_transform(unity_x: float, unity_z: float = 44.5, yaw_deg: float = 180.0) -> dict:
    """Convert a Unity North Wall bay pose (m, +Z north, yaw 180) to Unreal (cm)."""
    loc = convert.unity_point_to_ue((float(unity_x), 0.0, float(unity_z)))
    return {
        "location": loc,
        "rotation": yaw_quat(yaw_deg),
        "scale": (1.0, 1.0, 1.0),
    }


def continuous_collider_spec() -> dict:
    """Single airtight BlockAll BoxComponent covering UE X in [-1400, +4200] at Y=4450."""
    return {
        "label": "Ashfall_NorthWall_GreenhouseToNode07_Collider",
        "center_cm": (1400.0, 4450.0, 250.0),
        "half_extent_cm": (2800.0, 85.0, 250.0),
    }


def _find_intact_north_wall_reference() -> tuple | None:
    """Find intact slot 16 (`16 PW_NS_intact_c_7p00`) at Y~4450, |X|>4500 to confirm rotation/Z."""
    for act in ue.all_actors():
        for comp in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
            sm = comp.get_editor_property("static_mesh")
            if sm is None or paths.object_path_to_package(sm.get_path_name()) != REFERENCE_STONE_MESH:
                continue
            for idx in range(comp.get_instance_count()):
                t = comp.get_instance_transform(idx, True)
                if abs(float(t.translation.y) - 4450.0) <= 150.0 and abs(float(t.translation.x)) > 4500.0:
                    q = t.rotation
                    return {
                        "actorLabel": str(act.get_actor_label()),
                        "translation": [round(float(t.translation.x), 2), round(float(t.translation.y), 2), round(float(t.translation.z), 2)],
                        "rotation": (float(q.x), float(q.y), float(q.z), float(q.w)),
                        "scale": (float(t.scale3d.x), float(t.scale3d.y), float(t.scale3d.z)),
                    }
    return None


def run(ctx, opts=None, scene=None):
    del opts, scene
    if unreal is None or ue is None:
        raise RuntimeError("north_wall_close.run requires Unreal Editor Python")

    ue.open_or_create_level(paths.MAP_WARD)
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)

    ref = _find_intact_north_wall_reference()
    rot_q = ref["rotation"] if ref is not None else yaw_quat(180.0)
    base_z = float(ref["translation"][2]) if ref is not None else 0.0

    mesh_cache = {}
    mat_cache = {}

    def get_mesh(key: str):
        p = paths.mesh_path(key)
        if p not in mesh_cache:
            m = ue.load(p)
            if m is None:
                raise RuntimeError(f"Missing wall mesh: {p}")
            mesh_cache[p] = m
        return mesh_cache[p]

    def get_mat(key: str):
        p = paths.material_instance_path(key)
        if p not in mat_cache:
            m = ue.load(p)
            if m is None:
                raise RuntimeError(f"Missing wall material: {p}")
            mat_cache[p] = m
        return mat_cache[p]

    placed_bays = []
    spawned_count = 0
    for bay in RESTORE_BAYS:
        slot = bay["slot"]
        mod = bay["module"]
        xf = bay_ue_transform(bay["unity_x"], bay["unity_z"], bay["yaw_deg"])
        loc = (xf["location"][0], xf["location"][1], base_z)
        stone_bounds = None

        for part_name, mesh_key, mat_keys, cast_shadow in PW_NS_MODULES[mod]:
            sm = get_mesh(mesh_key)
            mats = [get_mat(mk) for mk in mat_keys]
            label = f"NorthWall_Slot{slot:02d}_{mod}_{part_name}"
            act = ue.spawn(
                unreal.StaticMeshActor,
                label,
                tags=(TAG, f"north_wall.slot_{slot:02d}"),
                folder=FOLDER,
            )
            ue.set_actor_transform(act, loc, rot_q, (1.0, 1.0, 1.0))
            smc = act.get_editor_property("static_mesh_component")
            smc.set_static_mesh(sm)
            for mi, mat_obj in enumerate(mats):
                smc.set_material(mi, mat_obj)
            smc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
            smc.set_cast_shadow(bool(cast_shadow))
            smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
            smc.set_collision_profile_name(unreal.Name("NoCollision"))
            ue.try_set(smc, "can_ever_affect_navigation", part_name == "Stone_LOD0", ctx)
            act.modify()
            spawned_count += 1

            if part_name == "Stone_LOD0":
                o, e = act.get_actor_bounds(False)
                stone_bounds = {
                    "minX": round(float(o.x - e.x), 1),
                    "maxX": round(float(o.x + e.x), 1),
                    "minY": round(float(o.y - e.y), 1),
                    "maxY": round(float(o.y + e.y), 1),
                    "minZ": round(float(o.z - e.z), 1),
                    "maxZ": round(float(o.z + e.z), 1),
                }

        placed_bays.append({
            "slot": slot,
            "module": mod,
            "desc": bay["desc"],
            "locationCm": [round(loc[0], 2), round(loc[1], 2), round(loc[2], 2)],
            "stoneBoundsCm": stone_bounds,
        })

    cspec = continuous_collider_spec()
    col_actor = ue.spawn(unreal.Actor, cspec["label"], tags=(TAG,), folder=FOLDER)
    adder = ue.ComponentAdder(col_actor)
    box = adder.add(unreal.BoxComponent, "NorthWallBarrier")
    root_comp = col_actor.get_editor_property("root_component")
    if root_comp is not None:
        root_comp.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
    col_actor.set_actor_location(unreal.Vector(*cspec["center_cm"]), False, True)
    box.set_box_extent(unreal.Vector(*cspec["half_extent_cm"]))
    box.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
    box.set_collision_profile_name(unreal.Name("BlockAll"))
    box.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
    box.set_collision_response_to_channel(
        ue.enum_value("CollisionChannel", "ECC_CAMERA"),
        ue.enum_value("CollisionResponseType", "ECR_BLOCK"),
    )
    box.set_collision_response_to_channel(
        ue.enum_value("CollisionChannel", "ECC_PAWN"),
        ue.enum_value("CollisionResponseType", "ECR_BLOCK"),
    )
    ue.try_set(box, "can_ever_affect_navigation", True, ctx)
    col_actor.modify()
    spawned_count += 1

    ue.save_level()

    report = {
        "removedPrior": len(victims),
        "referenceIntactBay": {
            "actorLabel": ref["actorLabel"],
            "translation": ref["translation"],
            "rotation": [round(x, 6) for x in ref["rotation"]],
        } if ref is not None else None,
        "placedBays": placed_bays,
        "collider": cspec,
        "spawnedActorsTotal": spawned_count,
    }
    ctx.write_json("north-wall-close-report.json", report)
    ctx.info(
        "north-wall-close: restored %d bays (%d actors + 1 continuous collider) along Y=4450 cm"
        % (len(placed_bays), spawned_count - 1)
    )
    return report
