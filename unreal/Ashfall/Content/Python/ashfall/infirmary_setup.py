"""Step `infirmary-setup`: Unseal Nanofab 2 and outfit the full Ward Science Lab / Nano-Infirmary + Shutter Door.

Idempotent: destroys prior `ashfall.infirmary` actors, unseals the Nanofab 2 interior blocker,
front personnel door leaf, and shutter door collider (`COL_Door_-4.85`), hides old fabricator
remnants, prunes static shutter curtain / interior glow from ported Nanofab 2 meshes into clean
derived copies, builds a watertight 11.8m x 8.3m x 3.5m modular Sci-Fi Science Lab across the
entire Nanofab 2 shell, spawns interactive `AAshfallShutterDoor`, places Dr. Lee (`npc_dr_lee`),
writes `infirmary_layout.json`, rebuilds NavMesh, and saves `L_Ward.umap`.
"""
import json
import math
import time

import unreal

from . import paths, ue

TAG = "ashfall.infirmary"
FOLDER = "Ashfall/Infirmary"
INFIRMARY_LAYOUT_PATH = paths.DATA_JSON_DEST / "infirmary_layout.json"
PEOPLE_JSON_PATH = paths.DATA_JSON_DEST / "People" / "people.json"

CLS_NPC = "/Script/Ashfall.AshfallNpc"
CLS_SHUTTER_DOOR = "/Script/Ashfall.AshfallShutterDoor"
PERSON_ABP = "/Game/Ashfall/Characters/Common/ABP_AshfallPeople.ABP_AshfallPeople_C"
FALLBACK_MESH = "/Game/Ashfall/MetaHumans/Assembled/MHC_Hero_DrLee/Body/SKM_MHC_Hero_DrLee_BodyMesh.SKM_MHC_Hero_DrLee_BodyMesh"
REVERB_ASSET = "/Game/Ashfall/Audio/Reverb/RE_InteriorSubtle.RE_InteriorSubtle"

ORIG_GLOW_MESH = "/Game/Ashfall/Ported/Meshes/SM_3bac147de246407d0b63fe28fc863c32_n8160625608454170462.SM_3bac147de246407d0b63fe28fc863c32_n8160625608454170462"
PRUNED_GLOW_PKG = "/Game/Ashfall/Ported/Meshes/SM_Nanofab2_Glow_ExteriorOnly"
ORIG_METAL_MESH = "/Game/Ashfall/Ported/Meshes/SM_3bac147de246407d0b63fe28fc863c32_n6230811743107026172.SM_3bac147de246407d0b63fe28fc863c32_n6230811743107026172"
PRUNED_METAL_PKG = "/Game/Ashfall/Ported/Meshes/SM_Nanofab2_Metal_OpenBay"

# Full Nanofab 2 interior envelope (1400 x 1000 cm outer shell centered at (-3600, -3300)):
# X in [-4190, -3010] (1180 cm), Y in [-3690, -2860] (830 cm), Z in [2, 352] (350 cm).
ROOM_MIN_X = -4190.0
ROOM_MAX_X = -3010.0
ROOM_MIN_Y = -3690.0
ROOM_MAX_Y = -2860.0
ROOM_CENTER_X = -3600.0
ROOM_CENTER_Y = -3275.0
FLOOR_Z = 2.0
CEIL_Z = FLOOR_Z + 350.0
DOOR_X = -3835.0
NORTH_WALL_Y = -2860.0
SHUTTER_MIN_X = -3565.0
SHUTTER_MAX_X = -3115.0
SHUTTER_CENTER_X = -3340.0
SHUTTER_Y = -2825.0

# Hero bed / stand / Dr. Lee / doorway coordinates (UE cm) -- kept identical for intro_crash_awakening
BED_POS_UE = (-3980.0, -3360.0, FLOOR_Z)
BED_HEAD_EYE_UE = (-4055.0, -3360.0, FLOOR_Z + 96.0)
STAND_FEET_UE = (-4040.0, -3190.0, FLOOR_Z)
STAND_EYE_UE = (-4040.0, -3190.0, FLOOR_Z + 165.0)
LEE_FEET_UE = (-3895.0, -3265.0, FLOOR_Z)
LEE_HEAD_UE = (-3895.0, -3265.0, FLOOR_Z + 160.0)
DOOR_EXIT_UE = (DOOR_X, -2710.0, 0.0)

PROP_MAX_DRAW_CM = 4500.0
SHELL_MAX_DRAW_CM = 5500.0
LIGHT_MAX_DRAW_CM = 2400.0


def _vec(xyz):
    return unreal.Vector(float(xyz[0]), float(xyz[1]), float(xyz[2]))


def _rot(pitch=0.0, yaw=0.0, roll=0.0):
    return unreal.Rotator(roll=float(roll), pitch=float(pitch), yaw=float(yaw))


def _norm_deg(a):
    return ((float(a) + 180.0) % 360.0) - 180.0


def _ue_pos_to_unity(xyz):
    return [round(-float(xyz[0]) / 100.0, 3), round(float(xyz[2]) / 100.0, 3), round(float(xyz[1]) / 100.0, 3)]


def _yaw_towards_ue(src_xy, dst_xy):
    dx = float(dst_xy[0]) - float(src_xy[0])
    dy = float(dst_xy[1]) - float(src_xy[1])
    return math.degrees(math.atan2(dy, dx))


def _build_scifi_index():
    """Index StaticMesh and Blueprint assets under /Game/SciFiWorld by asset_name."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    idx = {}
    for a in reg.get_assets_by_path("/Game/SciFiWorld", recursive=True):
        name = str(a.asset_name)
        cls = str(a.asset_class_path.asset_name)
        if cls in ("StaticMesh", "Blueprint"):
            idx[(name, cls)] = str(a.package_name) + "." + name
    return idx


def _load_mesh(idx, name):
    path = idx.get((name, "StaticMesh"))
    return unreal.load_asset(path) if path else None


def _spawn_mesh_actor(idx, mesh_name, label, loc_xyz, yaw_deg=0.0, scale=(1.0, 1.0, 1.0),
                      collision=True, cast_shadow=True, max_draw=PROP_MAX_DRAW_CM,
                      ground_z=None, ceil_z=None):
    sm = _load_mesh(idx, mesh_name)
    if sm is None:
        return None
    a = ue.spawn(unreal.StaticMeshActor, label, tags=(TAG,), folder=FOLDER)
    comp = a.static_mesh_component
    comp.set_static_mesh(sm)
    comp.set_mobility(unreal.ComponentMobility.STATIC)
    comp.set_cast_shadow(bool(cast_shadow))
    comp.set_cull_distance(float(max_draw))
    if collision:
        comp.set_collision_profile_name("BlockAll")
        comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    else:
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_location_and_rotation(_vec(loc_xyz), _rot(yaw=yaw_deg), False, True)
    a.set_actor_scale3d(_vec(scale))
    if ground_z is not None:
        o, e = a.get_actor_bounds(False)
        cur_min_z = float(o.z - e.z)
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (float(ground_z) - cur_min_z)), False, True)
    elif ceil_z is not None:
        o, e = a.get_actor_bounds(False)
        cur_max_z = float(o.z + e.z)
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (float(ceil_z) - cur_max_z)), False, True)
    a.modify()
    return a


def _spawn_bp_actor(ctx, idx, bp_name, label, loc_xyz, yaw_deg=0.0, pitch_deg=0.0, scale=(1.0, 1.0, 1.0),
                    collision=False, max_draw=PROP_MAX_DRAW_CM, ground_z=None, ceil_z=None):
    path = idx.get((bp_name, "Blueprint"))
    if not path:
        return None
    bp = unreal.load_asset(path.split(".")[0])
    if bp is None:
        return None
    gen = bp.generated_class()
    if gen is None:
        return None
    a = ue.spawn(gen, label, tags=(TAG,), folder=FOLDER)
    if a is None:
        return None
    a.set_actor_location_and_rotation(_vec(loc_xyz), _rot(pitch=pitch_deg, yaw=yaw_deg), False, True)
    a.set_actor_scale3d(_vec(scale))
    for comp in a.get_components_by_class(unreal.PrimitiveComponent):
        if isinstance(comp, unreal.MeshComponent):
            comp.set_cull_distance(float(max_draw))
        if collision:
            comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        else:
            comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    for lc in a.get_components_by_class(unreal.LocalLightComponent):
        ue.try_set(lc, "cast_shadows", False, ctx)
        ue.try_set(lc, "max_draw_distance", LIGHT_MAX_DRAW_CM, ctx)
    if ground_z is not None:
        o, e = a.get_actor_bounds(False)
        cur_min_z = float(o.z - e.z)
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (float(ground_z) - cur_min_z)), False, True)
    elif ceil_z is not None:
        o, e = a.get_actor_bounds(False)
        cur_max_z = float(o.z + e.z)
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (float(ceil_z) - cur_max_z)), False, True)
    a.modify()
    return a


def _is_sealed_nanofab2_box(box):
    """True for the Nanofab 2 whole-interior blocker, front door leaf, or shutter bay blocker (COL_Door_-4.85)."""
    tr = box.get_editor_property("transform")
    ext = box.get_editor_property("extent")
    loc = tr.translation
    is_interior_seal = (
        abs(float(loc.x) - (-3600.0)) < 15.0
        and abs(float(loc.y) - (-3318.0)) < 15.0
        and float(ext.x) > 500.0
        and float(ext.y) > 350.0
    )
    is_front_door = (
        abs(float(loc.x) - DOOR_X) < 15.0
        and abs(float(loc.y) - (-2838.0)) < 15.0
        and float(loc.z) < 200.0
        and float(ext.y) < 15.0
    )
    is_shutter_door = (
        abs(float(loc.x) - SHUTTER_CENTER_X) < 20.0
        and abs(float(loc.y) - (-2830.0)) < 20.0
        and float(ext.x) > 180.0
        and float(ext.y) < 15.0
        and float(loc.z) < 250.0
    )
    return is_interior_seal or is_front_door or is_shutter_door


def _unseal_nanofab2(ctx):
    """Remove Nanofab 2 blockers, hide old fabricator ISMs, and prune static shutter/glow geometry."""
    disabled_boxes = []
    hidden_isms = []
    pruned_info = {}
    shutter_mat = None

    shutter_cls = getattr(unreal, "AshfallShutterDoor", None)
    glow_pruned = None
    metal_pruned = None
    if shutter_cls is not None:
        orig_glow = unreal.load_asset(ORIG_GLOW_MESH)
        if orig_glow is not None:
            res_glow = shutter_cls.create_pruned_static_mesh_copy(
                orig_glow,
                PRUNED_GLOW_PKG,
                unreal.Vector(-40.0, -480.0, 0.0),
                unreal.Vector(560.0, -40.0, 420.0),
            )
            glow_pruned, glow_removed, _ = res_glow
            pruned_info["glowRemovedPolys"] = int(glow_removed)
            if glow_removed <= 0:
                ctx.warn("infirmary: glow prune removed 0 polygons")
        else:
            ctx.warn("infirmary: missing original glow mesh %s" % ORIG_GLOW_MESH)

        orig_metal = unreal.load_asset(ORIG_METAL_MESH)
        if orig_metal is not None:
            res_metal = shutter_cls.create_pruned_static_mesh_copy(
                orig_metal,
                PRUNED_METAL_PKG,
                unreal.Vector(44.5, -26.0, 203.0),
                unreal.Vector(475.5, -9.0, 344.5),
            )
            metal_pruned, metal_removed, first_mat = res_metal
            pruned_info["metalRemovedPolys"] = int(metal_removed)
            shutter_mat = first_mat
            if metal_removed <= 0:
                ctx.warn("infirmary: metal shutter prune removed 0 polygons")
        else:
            ctx.warn("infirmary: missing original metal mesh %s" % ORIG_METAL_MESH)
    else:
        ctx.warn("infirmary: AshfallShutterDoor class unavailable for mesh pruning")

    disabled_lights = []
    for actor in ue.all_actors():
        lbl = str(actor.get_actor_label())
        if lbl == "Ported: colliders":
            boxes = list(actor.get_editor_property("boxes") or [])
            kept = []
            for idx_b, b in enumerate(boxes):
                if _is_sealed_nanofab2_box(b):
                    loc = b.get_editor_property("transform").translation
                    disabled_boxes.append("Box[%d]@(%.1f,%.1f,%.1f)" % (idx_b, loc.x, loc.y, loc.z))
                else:
                    kept.append(b)
            if len(kept) != len(boxes):
                actor.set_editor_property("boxes", kept)
                actor.rebuild_colliders()
                actor.modify()
        elif lbl == "Ported: Ward building: Nanofab 2":
            for ism in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
                cname = str(ism.get_name())
                if cname.startswith("ISM_015_") or cname.startswith("ISM_019_") or cname.startswith("ISM_024_"):
                    ism.set_visibility(False)
                    ism.set_hidden_in_game(True)
                    ism.set_cast_shadow(False)
                    ism.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                    ism.modify()
                    hidden_isms.append(cname)
                elif cname.startswith("ISM_017_") and glow_pruned is not None:
                    ism.set_static_mesh(glow_pruned)
                    ism.modify()
                    pruned_info["glowIsm"] = cname
                elif cname.startswith("ISM_021_") and metal_pruned is not None:
                    ism.set_static_mesh(metal_pruned)
                    ism.modify()
                    pruned_info["metalIsm"] = cname
            actor.modify()
        elif not actor.actor_has_tag(TAG):
            if isinstance(actor, (unreal.PointLight, unreal.RectLight, unreal.SpotLight)):
                loc = actor.get_actor_location()
                if -3650.0 <= loc.x <= -3000.0 and -3350.0 <= loc.y <= -2850.0 and 40.0 <= loc.z <= 420.0:
                    lc = actor.get_component_by_class(unreal.LocalLightComponent)
                    if lc is not None:
                        lc.set_visibility(False)
                        lc.set_intensity(0.0)
                    actor.set_actor_hidden_in_game(True)
                    actor.modify()
                    disabled_lights.append(lbl)

    ctx.info("infirmary: removed collider boxes=%s hidden_isms=%s pruned=%s disabled_lights=%s" % (disabled_boxes, hidden_isms, pruned_info, disabled_lights))
    return disabled_boxes, hidden_isms, pruned_info, shutter_mat


def _build_room_shell(ctx, idx):
    """Assemble watertight 1180 x 830 x 350 cm Sci-Fi Science Lab across all of Nanofab 2."""
    placed = []
    # Main floor & ceiling (4 non-overlapping tiles covering X in [-4190, -3010], Y in [-3690, -2860])
    placed.append(_spawn_mesh_actor(idx, "SM_MFloor700x700-1", "Infirmary: FloorWestMain", (-3840.0, -3210.0, FLOOR_Z), yaw_deg=0.0, collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MCeiling700x700-1", "Infirmary: CeilingWestMain", (-3840.0, -3210.0, CEIL_Z), yaw_deg=0.0, collision=True, max_draw=SHELL_MAX_DRAW_CM))

    placed.append(_spawn_mesh_actor(idx, "SM_MFloor700x350-1", "Infirmary: FloorEastMain", (-3250.0, -3210.0, FLOOR_Z), yaw_deg=0.0, scale=(480.0 / 350.0, 1.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MCeiling700x350-1", "Infirmary: CeilingEastMain", (-3250.0, -3210.0, CEIL_Z), yaw_deg=0.0, scale=(480.0 / 350.0, 1.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    placed.append(_spawn_mesh_actor(idx, "SM_MFloor700x350-1", "Infirmary: FloorWestSouth", (-3840.0, -3625.0, FLOOR_Z), yaw_deg=90.0, scale=(130.0 / 350.0, 1.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MCeiling700x350-1", "Infirmary: CeilingWestSouth", (-3840.0, -3625.0, CEIL_Z), yaw_deg=90.0, scale=(130.0 / 350.0, 1.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    placed.append(_spawn_mesh_actor(idx, "SM_MFloor350x350-1", "Infirmary: FloorEastSouth", (-3250.0, -3625.0, FLOOR_Z), yaw_deg=0.0, scale=(480.0 / 350.0, 130.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MCeiling350x350-1", "Infirmary: CeilingEastSouth", (-3250.0, -3625.0, CEIL_Z), yaw_deg=0.0, scale=(480.0 / 350.0, 130.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    # Smooth threshold walkway strips under both north openings
    placed.append(_spawn_mesh_actor(idx, "SM_MFloor350x350-1", "Infirmary: DoorThresholdFloor", (DOOR_X, -2845.0, FLOOR_Z - 0.5), yaw_deg=0.0, scale=(0.40, 0.30, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MFloor350x350-1", "Infirmary: ShutterThresholdFloor", (SHUTTER_CENTER_X, -2838.0, FLOOR_Z - 0.5), yaw_deg=0.0, scale=(456.0 / 350.0, 56.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    # West wall (X=-4190) & East wall (X=-3010)
    placed.append(_spawn_mesh_actor(idx, "SM_MWall700x350-1", "Infirmary: WallWestMain", (ROOM_MIN_X, -3210.0, FLOOR_Z), yaw_deg=0.0, collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: WallWestSouth", (ROOM_MIN_X, -3625.0, FLOOR_Z), yaw_deg=0.0, scale=(1.0, 130.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall700x350-1", "Infirmary: WallEastMain", (ROOM_MAX_X, -3210.0, FLOOR_Z), yaw_deg=180.0, collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: WallEastSouth", (ROOM_MAX_X, -3625.0, FLOOR_Z), yaw_deg=180.0, scale=(1.0, 130.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    # South wall (Y=-3690)
    placed.append(_spawn_mesh_actor(idx, "SM_MWall700x350-1", "Infirmary: WallSouthWest", (-3840.0, ROOM_MIN_Y, FLOOR_Z), yaw_deg=90.0, collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: WallSouthEast", (-3250.0, ROOM_MIN_Y, FLOOR_Z), yaw_deg=90.0, scale=(1.0, 480.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    # North wall (Y=-2860) with personnel doorway (X in [-3887, -3783]) AND shutter bay (X in [-3565, -3115])
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: WallNorthWest", (-4038.5, NORTH_WALL_Y, FLOOR_Z), yaw_deg=-90.0, scale=(1.0, 303.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: DoorHeader", (DOOR_X, NORTH_WALL_Y, FLOOR_Z + 245.0), yaw_deg=-90.0, scale=(1.0, 0.34, 0.30), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: DoorJambWest", (-3887.0, NORTH_WALL_Y + 11.0, FLOOR_Z), yaw_deg=0.0, scale=(1.0, 0.08, 0.72), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: DoorJambEast", (-3783.0, NORTH_WALL_Y + 11.0, FLOOR_Z), yaw_deg=180.0, scale=(1.0, 0.08, 0.72), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: WallNorthMid", (-3674.0, NORTH_WALL_Y, FLOOR_Z), yaw_deg=-90.0, scale=(1.0, 218.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: ShutterHeader", (SHUTTER_CENTER_X, NORTH_WALL_Y, FLOOR_Z + 340.0), yaw_deg=-90.0, scale=(1.0, 450.0 / 350.0, 12.0 / 350.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: ShutterJambWest", (SHUTTER_MIN_X, -2846.0, FLOOR_Z), yaw_deg=0.0, scale=(1.0, 28.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: ShutterJambEast", (SHUTTER_MAX_X, -2846.0, FLOOR_Z), yaw_deg=180.0, scale=(1.0, 28.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MWall350x350-1", "Infirmary: WallNorthEast", (-3062.5, NORTH_WALL_Y, FLOOR_Z), yaw_deg=-90.0, scale=(1.0, 105.0 / 350.0, 1.0), collision=True, max_draw=SHELL_MAX_DRAW_CM))

    # Interior ceiling trim accents for Sci-Fi structure
    placed.append(_spawn_mesh_actor(idx, "SM_MCeilingTrim250x250-1", "Infirmary: CeilingTrimWest", (BED_POS_UE[0] + 60.0, BED_POS_UE[1] + 50.0, CEIL_Z - 2.0), yaw_deg=0.0, collision=False, cast_shadow=False, max_draw=PROP_MAX_DRAW_CM))
    placed.append(_spawn_mesh_actor(idx, "SM_MCeilingTrim250x250-1", "Infirmary: CeilingTrimEast", (-3300.0, -3300.0, CEIL_Z - 2.0), yaw_deg=0.0, collision=False, cast_shadow=False, max_draw=PROP_MAX_DRAW_CM))

    ok_count = sum(1 for x in placed if x is not None)
    ctx.info("infirmary: spawned %d shell pieces" % ok_count)
    return ok_count


def _spawn_shutter_door(ctx, shutter_mat):
    """Spawn the interactive AAshfallShutterDoor inside the Nanofab 2 loading bay."""
    cls = ue.load_project_class(CLS_SHUTTER_DOOR)
    if cls is None:
        raise RuntimeError("AshfallShutterDoor class missing")
    door = ue.spawn(cls, "Infirmary: ShutterDoor", tags=(TAG, "interact.shutterDoor"), folder=FOLDER)
    door.set_actor_location_and_rotation(_vec((SHUTTER_CENTER_X, SHUTTER_Y, 0.0)), _rot(yaw=0.0), False, True)
    door.set_editor_property("width_cm", 430.0)
    door.set_editor_property("closed_bottom_z", 0.0)
    door.set_editor_property("open_bottom_z", 275.0)
    door.set_editor_property("top_hide_z", 342.0)
    door.set_editor_property("start_open", True)
    door.set_editor_property("door_label", "shutter door")
    door.set_editor_property("range_metres", 2.5)
    if shutter_mat is not None:
        door.set_editor_property("shutter_material", shutter_mat)
    door.modify()
    ctx.info("infirmary: spawned AAshfallShutterDoor at (%.1f, %.1f, 0.0)" % (SHUTTER_CENTER_X, SHUTTER_Y))
    return door


def _place_props(ctx, idx):
    """Place West triage bay + East science/diagnostics wing keeping shutter walk-in zone wide open."""
    placed = []
    # West triage bay (hero wakes here facing East-North-East toward Dr. Lee)
    placed.append(_spawn_mesh_actor(idx, "SM_MedBed01", "Infirmary: MedBed", BED_POS_UE, yaw_deg=0.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_mesh_actor(idx, "SM_MedBedPanel01", "Infirmary: BedHeadPanel", (-4182.0, -3360.0, FLOOR_Z + 115.0), yaw_deg=0.0, collision=False))
    placed.append(_spawn_mesh_actor(idx, "SM_MedMobileTerminal01", "Infirmary: MobileTerminal", (-3720.0, -3290.0, FLOOR_Z), yaw_deg=165.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedRoboticArm01", "Infirmary: RoboticArmWest", (-3960.0, -3455.0, CEIL_Z), yaw_deg=15.0, collision=False, ceil_z=CEIL_Z))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedLamp01", "Infirmary: CeilingLampWest", (-3955.0, -3355.0, CEIL_Z), yaw_deg=0.0, collision=False, ceil_z=CEIL_Z))
    placed.append(_spawn_mesh_actor(idx, "SM_MedCaseCart01", "Infirmary: CaseCart", (-3910.0, -3540.0, FLOOR_Z), yaw_deg=90.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_mesh_actor(idx, "SM_MedSurgicalTable01", "Infirmary: SurgicalTable", (-3650.0, -3550.0, FLOOR_Z), yaw_deg=0.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedWasteBin01", "Infirmary: WasteBin", (-3580.0, -3460.0, FLOOR_Z), yaw_deg=0.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedDivider01_1", "Infirmary: PrivacyDivider", (-4090.0, -3020.0, FLOOR_Z), yaw_deg=0.0, collision=True, ground_z=FLOOR_Z))

    # East science & diagnostics wing (shutter entry aisle X in [-3565, -3115], Y in [-3320, -2810] kept clear)
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedDisplay01", "Infirmary: DisplayEastMain", (-3028.0, -3040.0, FLOOR_Z + 125.0), yaw_deg=180.0, collision=False))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedDisplay02_1", "Infirmary: DisplayEastAux", (-3028.0, -3460.0, FLOOR_Z + 125.0), yaw_deg=180.0, collision=False))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedMRIMachine01", "Infirmary: DiagnosticScanner", (-3140.0, -3240.0, FLOOR_Z), yaw_deg=180.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedCryoPod01", "Infirmary: StasisPodWest", (-3440.0, -3585.0, FLOOR_Z), yaw_deg=90.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedCryoPod01", "Infirmary: StasisPodEast", (-3240.0, -3585.0, FLOOR_Z), yaw_deg=90.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_mesh_actor(idx, "SM_MedInstrumentsTable01", "Infirmary: LabBench", (-3460.0, -3420.0, FLOOR_Z), yaw_deg=90.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_mesh_actor(idx, "SM_MedSink01", "Infirmary: ScrubSink", (-3055.0, -3520.0, FLOOR_Z), yaw_deg=180.0, collision=True, ground_z=FLOOR_Z))
    placed.append(_spawn_mesh_actor(idx, "SM_MedDispenserGloves01", "Infirmary: GloveDispenser", (-3022.0, -3600.0, FLOOR_Z + 135.0), yaw_deg=180.0, collision=False))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedRoboticArm01", "Infirmary: RoboticArmEast", (-3240.0, -3420.0, CEIL_Z), yaw_deg=195.0, collision=False, ceil_z=CEIL_Z))
    placed.append(_spawn_bp_actor(ctx, idx, "BP_MedLamp01", "Infirmary: CeilingLampEast", (-3340.0, -3240.0, CEIL_Z), yaw_deg=0.0, collision=False, ceil_z=CEIL_Z))

    ok_count = sum(1 for x in placed if x is not None)
    ctx.info("infirmary: placed %d clinical & science props" % ok_count)
    return ok_count


def _place_lights_and_volumes(ctx):
    """Place clinical key/fill lighting (<= 1 shadow caster), bounded PPV, and AudioVolume."""
    # 1. Single overhead soft clinical key RectLight (CastShadows=True)
    key = ue.spawn(unreal.RectLight, "Infirmary: KeyRectLight", tags=(TAG,), folder=FOLDER)
    key.set_actor_location_and_rotation(_vec((-3930.0, -3290.0, CEIL_Z - 35.0)), _rot(pitch=-90.0, yaw=0.0), False, True)
    kc = key.get_component_by_class(unreal.RectLightComponent)
    if kc:
        kc.set_mobility(unreal.ComponentMobility.MOVABLE)
        kc.set_intensity(12.0)
        kc.set_light_color(unreal.LinearColor(0.92, 0.97, 1.0, 1.0), True)
        ue.try_set(kc, "source_width", 140.0, ctx)
        ue.try_set(kc, "source_height", 100.0, ctx)
        ue.try_set(kc, "attenuation_radius", 1050.0, ctx)
        ue.try_set(kc, "cast_shadows", True, ctx)
        ue.try_set(kc, "max_draw_distance", LIGHT_MAX_DRAW_CM, ctx)
    key.modify()

    # 2. Non-shadow-casting overhead light for East Science & Diagnostics wing
    east_key = ue.spawn(unreal.RectLight, "Infirmary: EastBayOverhead", tags=(TAG,), folder=FOLDER)
    east_key.set_actor_location_and_rotation(_vec((-3320.0, -3275.0, CEIL_Z - 35.0)), _rot(pitch=-90.0, yaw=0.0), False, True)
    ekc = east_key.get_component_by_class(unreal.RectLightComponent)
    if ekc:
        ekc.set_mobility(unreal.ComponentMobility.MOVABLE)
        ekc.set_intensity(10.0)
        ekc.set_light_color(unreal.LinearColor(0.88, 0.96, 1.0, 1.0), True)
        ue.try_set(ekc, "source_width", 180.0, ctx)
        ue.try_set(ekc, "source_height", 140.0, ctx)
        ue.try_set(ekc, "attenuation_radius", 950.0, ctx)
        ue.try_set(ekc, "cast_shadows", False, ctx)
        ue.try_set(ekc, "max_draw_distance", LIGHT_MAX_DRAW_CM, ctx)
    east_key.modify()

    # 3. Gentle warm-neutral portrait fill light aimed softly onto Dr. Lee's face (no shadows)
    fill = ue.spawn(unreal.PointLight, "Infirmary: LeePortraitFill", tags=(TAG,), folder=FOLDER)
    fill.set_actor_location(_vec((-3970.0, -3275.0, FLOOR_Z + 178.0)), False, True)
    fc = fill.get_component_by_class(unreal.PointLightComponent)
    if fc:
        fc.set_mobility(unreal.ComponentMobility.MOVABLE)
        fc.set_intensity(5.5)
        fc.set_light_color(unreal.LinearColor(1.0, 0.94, 0.88, 1.0), True)
        ue.try_set(fc, "attenuation_radius", 500.0, ctx)
        ue.try_set(fc, "source_radius", 28.0, ctx)
        ue.try_set(fc, "cast_shadows", False, ctx)
        ue.try_set(fc, "max_draw_distance", LIGHT_MAX_DRAW_CM, ctx)
    fill.modify()

    # 4. Cool cyan terminal rim accent near East displays (no shadows)
    rim = ue.spawn(unreal.PointLight, "Infirmary: MonitorRimAccent", tags=(TAG,), folder=FOLDER)
    rim.set_actor_location(_vec((-3110.0, -3240.0, FLOOR_Z + 175.0)), False, True)
    rc = rim.get_component_by_class(unreal.PointLightComponent)
    if rc:
        rc.set_mobility(unreal.ComponentMobility.MOVABLE)
        rc.set_intensity(4.5)
        rc.set_light_color(unreal.LinearColor(0.55, 0.88, 1.0, 1.0), True)
        ue.try_set(rc, "attenuation_radius", 600.0, ctx)
        ue.try_set(rc, "source_radius", 24.0, ctx)
        ue.try_set(rc, "cast_shadows", False, ctx)
        ue.try_set(rc, "max_draw_distance", LIGHT_MAX_DRAW_CM, ctx)
    rim.modify()

    # 5. Bounded Interior PostProcessVolume spanning full Nanofab 2 interior
    ppv = ue.spawn(unreal.PostProcessVolume, "Infirmary: PostProcessVolume", tags=(TAG,), folder=FOLDER)
    ppv.set_actor_location(_vec((ROOM_CENTER_X, ROOM_CENTER_Y, FLOOR_Z + 175.0)), False, False)
    sky_lib = getattr(unreal, "AshfallSkyLumenLibrary", None)
    if sky_lib is not None:
        ok_brush = bool(sky_lib.ensure_box_volume_brush(ppv, 600.0, 425.0, 185.0))
        sky_lib.configure_interior_post_process(ppv, 2.5, 120.0, -0.5, 2.5, 0.25, 0.35, 1.2, 0.32)
        if not ok_brush:
            ctx.warn("infirmary: ensure_box_volume_brush failed for PostProcessVolume")
    ppv.modify()

    # 6. Interior AudioVolume spanning full Nanofab 2 interior
    av = ue.spawn(unreal.AudioVolume, "Infirmary: AudioVolume", tags=(TAG,), folder=FOLDER)
    av.set_actor_location(_vec((ROOM_CENTER_X, ROOM_CENTER_Y, FLOOR_Z + 175.0)), False, False)
    reverb = ue.load(REVERB_ASSET)
    ms_builder = getattr(unreal, "AshfallMetaSoundBuilder", None)
    if reverb is not None and ms_builder is not None:
        res = ms_builder.configure_audio_volume_box(
            av,
            _vec((ROOM_CENTER_X, ROOM_CENTER_Y, FLOOR_Z + 175.0)),
            _vec((600.0, 425.0, 185.0)),
            reverb,
            0.38,
            0.45,
            0.35,
            3200.0,
            10.0,
        )
        ctx.info("infirmary: AudioVolume configured: %s" % (res,))
    av.modify()
    ctx.info("infirmary: placed 4 clinical lights, PPV, and AudioVolume")


def _upsert_people_json_and_spawn_dr_lee(ctx):
    """Remove any old Dr. Lee NPC actor, upsert npc_dr_lee in people.json, and spawn AAshfallNpc."""
    # Remove any prior npc.npc_dr_lee or person.npc_dr_lee outside current cleanup
    stale = [a for a in ue.all_actors() if a.actor_has_tag("npc.npc_dr_lee") or a.actor_has_tag("person.npc_dr_lee")]
    if stale:
        ue.actors().destroy_actors(stale)

    doc = json.loads(PEOPLE_JSON_PATH.read_text(encoding="utf-8"))
    lee_yaw_ue = _yaw_towards_ue(LEE_FEET_UE, BED_HEAD_EYE_UE)
    lee_yaw_unity = _norm_deg(lee_yaw_ue - 90.0)
    # Build canonical Unity transform matching convert.unity_rotation_to_ue_facing
    lee_unity_pos = _ue_pos_to_unity(LEE_FEET_UE)

    # Borrow neutral female base entry from npc_linn cleanly without mutating npc_linn
    template = next((p for p in doc["people"] if p.get("id") == "npc_linn"), None)
    if template is None:
        raise RuntimeError("people.json missing npc_linn template")

    rad = math.radians(lee_yaw_unity)
    q_y = math.sin(rad * 0.5)
    q_w = math.cos(rad * 0.5)
    entry = json.loads(json.dumps(template))
    entry["id"] = "npc_dr_lee"
    entry["path"] = "Colonists/npc_dr_lee"
    entry["actorPath"] = "Colonists/npc_dr_lee/WardNpc DrLee"
    entry["character"] = "mira"
    entry["position"] = lee_unity_pos
    entry["rotation"] = [0.0, round(q_y, 6), 0.0, round(q_w, 6)]
    entry["yaw"] = round(lee_yaw_unity, 3)
    entry["variant"] = "modular"
    entry["visual"]["path"] = "Colonists/npc_dr_lee/WardNpc DrLee/Visual/Armature/char1"
    entry["visual"]["position"] = list(lee_unity_pos)
    entry["visual"]["rotation"] = list(entry["rotation"])
    entry["npc"] = {
        "definition": "Assets/AthenHill/Data/npc_dr_lee.asset",
        "id": "npc_dr_lee",
        "countsForCityVisit": True,
        "faceSpeaker": True,
        "faceTurnRate": 6.0,
        "voiceGain": 0.85,
        "talkNeedsSight": False,
        "sceneNpc": "npc_dr_lee",
        "beyondCityEdge": False,
    }
    entry.pop("barker", None)

    doc["people"] = [p for p in doc["people"] if p.get("id") not in ("npc_dr_lee", "npc_tessa_lind")]
    doc["people"].append(entry)
    doc["counts"]["people"] = len(doc["people"])
    by_kind = {}
    for p in doc["people"]:
        k = p.get("kind", "static")
        by_kind[k] = by_kind.get(k, 0) + 1
    doc["counts"]["byKind"] = by_kind
    PEOPLE_JSON_PATH.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")

    # Spawn AAshfallNpc in L_Ward
    npc_cls = ue.load_project_class(CLS_NPC)
    if npc_cls is None:
        raise RuntimeError("AshfallNpc class missing")
    tags = [TAG, "ashfall.people", "person.npc_dr_lee", "npc.npc_dr_lee", "WardNpc DrLee"]
    lee = ue.spawn(npc_cls, "Infirmary: npc_dr_lee", tags=tags, folder=FOLDER)
    lee.set_editor_property("person_id", "npc_dr_lee")
    lee.set_editor_property("character_id", unreal.Name("mira"))
    lee.set_editor_property("npc_id", unreal.Name("npc_dr_lee"))
    lee.set_editor_property("visual_forward_yaw", 0.0)
    lee.set_editor_property("counts_for_city_visit", True)
    lee.set_editor_property("face_turn_rate", 6.0)
    lee.set_editor_property("voice_gain", 0.85)
    lee.set_editor_property("variant", unreal.Name("modular"))

    caps = lee.get_editor_property("capsule_component") if hasattr(lee, "capsule_component") else lee.get_component_by_class(unreal.CapsuleComponent)
    half_h = float(caps.get_unscaled_capsule_half_height()) if caps else 88.0
    lee.set_actor_location_and_rotation(
        _vec((LEE_FEET_UE[0], LEE_FEET_UE[1], LEE_FEET_UE[2] + half_h)),
        _rot(yaw=lee_yaw_ue),
        False,
        True,
    )
    comp = lee.get_editor_property("mesh")
    sk = ue.load(FALLBACK_MESH)
    if comp and sk:
        ue.call(comp, ("set_skeletal_mesh_asset", "set_skinned_asset_and_update"), sk)
    lee.modify()
    ctx.info("infirmary: spawned AAshfallNpc npc_dr_lee at %s yaw=%.1f deg (people=%d)" % (LEE_FEET_UE, lee_yaw_ue, len(doc["people"])))


def _write_layout_json(ctx):
    stand_yaw_ue = _yaw_towards_ue(STAND_EYE_UE, LEE_HEAD_UE)
    stand_yaw_unity = _norm_deg(stand_yaw_ue - 90.0)
    layout = {
        "schema": "ashfall.infirmary_layout.v1",
        "building": "Ported: Ward building: Nanofab 2",
        "bedHeadEyeUnity": _ue_pos_to_unity(BED_HEAD_EYE_UE),
        "standFeetUnity": _ue_pos_to_unity(STAND_FEET_UE),
        "standEyeUnity": _ue_pos_to_unity(STAND_EYE_UE),
        "leeFeetUnity": _ue_pos_to_unity(LEE_FEET_UE),
        "leeHeadUnity": _ue_pos_to_unity(LEE_HEAD_UE),
        "doorExitUnity": _ue_pos_to_unity(DOOR_EXIT_UE),
        "shutterCenterUnity": _ue_pos_to_unity((SHUTTER_CENTER_X, SHUTTER_Y, 0.0)),
        "standYawUnity": round(stand_yaw_unity, 2),
    }
    INFIRMARY_LAYOUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    INFIRMARY_LAYOUT_PATH.write_text(json.dumps(layout, indent=2) + "\n", encoding="utf-8")
    ctx.info("infirmary: wrote %s" % INFIRMARY_LAYOUT_PATH)
    return layout


def run(ctx, opts, scene=None):
    ue.open_or_create_level(paths.MAP_WARD)
    old = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if old:
        ue.actors().destroy_actors(old)
    ctx.info("infirmary: cleared %d prior %s actors" % (len(old), TAG))

    disabled_boxes, hidden_isms, pruned_info, shutter_mat = _unseal_nanofab2(ctx)
    idx = _build_scifi_index()
    shell_count = _build_room_shell(ctx, idx)
    _spawn_shutter_door(ctx, shutter_mat)
    prop_count = _place_props(ctx, idx)
    _place_lights_and_volumes(ctx)
    _upsert_people_json_and_spawn_dr_lee(ctx)
    layout = _write_layout_json(ctx)

    # Rebuild navigation & save L_Ward
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    nav_sys = unreal.NavigationSystemV1.get_navigation_system(w)
    unreal.SystemLibrary.execute_console_command(w, "BUILDPATHS")
    t0 = time.monotonic()
    while nav_sys is not None and nav_sys.is_navigation_being_built(w):
        if time.monotonic() - t0 > 120.0:
            ctx.warn("infirmary: nav build still running after 120s")
            break
        time.sleep(0.1)
    ctx.info("infirmary: rebuilt NavMesh in %.2fs" % (time.monotonic() - t0))
    ue.save_level()
    ctx.info("infirmary: saved %s" % paths.MAP_WARD)
    return {
        "disabledColliders": disabled_boxes,
        "hiddenIsmComps": hidden_isms,
        "prunedMeshes": pruned_info,
        "shellPieces": shell_count,
        "propsPlaced": prop_count,
        "layout": layout,
    }
