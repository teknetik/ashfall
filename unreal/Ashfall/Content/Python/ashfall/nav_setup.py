"""Step `nav`: idempotent NavMesh bounds, Recast tuning, NavLinkProxy, and build verification for L_Ward.

Wave 1 deliverable (Phase 2 — Section 2.2 Navigation & Crowd AI).
Do NOT run mutating L_Ward.umap until Wave 2 after plugins/config are approved.

Usage (inside Unreal Editor, Wave 2+):
  UnrealEditor-Cmd <Ashfall.uproject> -ExecutePythonScript="<repo>/unreal/Ashfall/Content/Python/ashfall/nav_setup.py --tag nav1" -nullrhi

Can also be invoked through run_pass.py once registered in STEP_ORDER:
  run(ctx, opts, scene=None)
"""
import argparse
import json
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import convert, paths, runctx  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 syntax/unit check
    unreal = None
    ue = None

TAG = "ashfall.nav"
TAG_BOUNDS = "ashfall.nav.bounds"
TAG_LINK = "ashfall.nav.link"
FOLDER = "Ashfall/Nav"

# Fallback Unreal-space (cm) bounds covering Ward [-14070..6430, -8365..7100] + Outer Berms [6160..49200, -17600..15516]
# with generous margin for droid leashes (30 m), ridges, and hover droids.
DEFAULT_BOUNDS_MIN_CM = (-16000.0, -20000.0, -600.0)
DEFAULT_BOUNDS_MAX_CM = (52000.0, 18000.0, 2200.0)
DEFAULT_CUBE_BRUSH_SIDE_CM = 200.0  # UActorFactoryBoxVolume builds a 200x200x200 cm cube brush

# Tuned from PopulationTrialNetwork.json (3535 pts, 9 zones), ChildrenRoutineNetwork.json (118 pts),
# people.json (0.28 m adult radius, 0.18 m child radius, 1.80 m height), and AshfallCharacter.cpp (0.35 m radius).
RECAST_CONFIG = {
    "agent_radius": 28.0,                  # cm (0.28 m): keeps tight market stalls/doorways navigable
    "agent_height": 180.0,                 # cm (1.80 m): matches adult resident & player capsule height
    "agent_max_slope": 46.0,               # deg: matches 45 deg player limit + 1 deg margin for Works/Berms slopes
    "agent_max_step_height": 40.0,         # cm: clears Works stair risers and street curbs
    "cell_size_low": 30.0,                 # cm
    "cell_size_default": 15.0,             # cm: crisp alley/doorway fidelity
    "cell_size_high": 15.0,                # cm
    "cell_height": 10.0,                   # cm
    "tile_size_uu": 1200.0,                # 12 m tiles (80x80 default cells/tile)
    "min_region_area": 400.0,              # cm^2 (0.04 m^2): prunes tiny unwalkable islands
    "merge_region_size": 300.0,            # cm
    "max_simplification_error": 1.3,
    "simplification_elevation_ratio": 1.0, # preserves vertical stair/ramp contour accuracy
    "default_max_search_nodes": 4096.0,    # raised from 2048 for long Ward <-> Outer Berms paths
    "runtime_generation": "DYNAMIC_MODIFIERS_ONLY",
}

# Targeted bidirectional off-mesh links (Unity metres, converted to UE cm at placement time).
NAV_LINK_SPECS = (
    {
        "name": "NavLink_WestGateThreshold",
        "left_unity": (-58.3, 0.0, 1.0),
        "right_unity": (-62.0, -0.5, 1.0),
        "snap_radius": 60.0,
        "left_project_height": 80.0,
        "right_project_height": 120.0,
        "description": "Ward West Gate threshold <-> Outer Berms checkpoint ramp",
    },
    {
        "name": "NavLink_GrowersWestService",
        "left_unity": (-42.5, 0.03, 54.0),
        "right_unity": (-55.0, -1.27, 53.0),
        "snap_radius": 75.0,
        "left_project_height": 80.0,
        "right_project_height": 160.0,
        "description": "Growers north lane <-> Western service trail",
    },
    {
        "name": "NavLink_WorksRampLower",
        "left_unity": (110.0, 0.0, -51.0),
        "right_unity": (113.0, 0.65, -50.4),
        "snap_radius": 50.0,
        "left_project_height": 60.0,
        "right_project_height": 100.0,
        "description": "Works ground <-> lower elevated stair/ramp",
    },
    {
        "name": "NavLink_WorksRampUpper",
        "left_unity": (86.0, 1.0, -38.0),
        "right_unity": (92.0, 2.0, -41.0),
        "snap_radius": 55.0,
        "left_project_height": 80.0,
        "right_project_height": 120.0,
        "description": "Works mid-catwalk <-> upper deck",
    },
    {
        "name": "NavLink_CourtyardChildrenGate",
        "left_unity": (-11.5, 0.0, -54.85),
        "right_unity": (-11.5, 0.0, -52.5),
        "snap_radius": 50.0,
        "left_project_height": 60.0,
        "right_project_height": 60.0,
        "description": "Courtyard children <-> South court",
    },
)

# Representative POIs across all 9 Ward zones + Courtyard + Outer Berms (Unity metres) for post-bake checks.
VERIFICATION_PROBES_UNITY = (
    ("Core", (13.0, 0.0, -20.0)),
    ("Growers", (20.0, 0.02, 54.0)),
    ("Karaveen", (75.0, 0.0, 12.0)),
    ("Freight", (72.0, 0.0, 50.0)),
    ("Works_Ground", (105.0, 0.0, -48.0)),
    ("Works_Elevated", (134.0, 1.5, -45.0)),
    ("Repair_Court", (35.0, 0.0, -65.0)),
    ("Cistern_Court", (72.0, 0.0, -66.0)),
    ("Seed_Court", (95.0, 0.0, -66.0)),
    ("South_Court", (-5.0, 0.0, -60.0)),
    ("Courtyard_Children", (-10.8, 0.0, -66.6)),
    ("Berms_WestGate", (-68.6, -1.5, 1.0)),
    ("Berms_Cinderline", (-141.0, -0.49, -2.0)),
    ("Berms_Waystation", (-266.0, -0.29, 52.0)),
    ("Berms_RelayOutpost", (-314.0, 0.27, 60.0)),
    ("Berms_Bloomworks", (-337.0, 0.74, -90.0)),
)

VERIFICATION_PATHS = (
    ("Core", "Growers"),
    ("Core", "Karaveen"),
    ("Core", "Works_Elevated"),
    ("South_Court", "Seed_Court"),
    ("Core", "Berms_WestGate"),
    ("Berms_WestGate", "Berms_Waystation"),
)


def unity_point_to_ue_cm(p):
    """Unity metres (x, y_up, z) -> Unreal cm (-x*100, z*100, y*100), matching convert.py/units.py."""
    return (-float(p[0]) * 100.0, float(p[2]) * 100.0, float(p[1]) * 100.0)


def compute_bounds_from_data(json_root=None):
    """Compute (center_cm, full_size_cm, brush_scale) from shipped JSON data, or fallback constants."""
    root = Path(json_root) if json_root else paths.DATA_JSON_DEST
    ue_pts = []

    def add_unity(p):
        if p and len(p) == 3:
            ue_pts.append(unity_point_to_ue_cm(p))

    try:
        for rel in ("People/PopulationTrialNetwork.json", "People/ChildrenRoutineNetwork.json"):
            fp = root / rel
            if fp.exists():
                for pt in json.loads(fp.read_text(encoding="utf-8")).get("points", []):
                    pos = pt.get("position") or {}
                    add_unity((pos.get("x", 0.0), pos.get("y", 0.0), pos.get("z", 0.0)))

        fp_people = root / "People/people.json"
        if fp_people.exists():
            for person in json.loads(fp_people.read_text(encoding="utf-8")).get("people", []):
                add_unity(person.get("position"))
                for wp in (person.get("walker") or {}).get("waypoints", []):
                    add_unity(wp)

        fp_berms = root / "Interact/berms_world.json"
        if fp_berms.exists():
            b = json.loads(fp_berms.read_text(encoding="utf-8"))
            for key in ("slates", "cairns", "lockedCaches", "freightPoints", "notices", "compassPoints", "burnZones"):
                for item in b.get(key, []):
                    add_unity((item.get("transform") or {}).get("position") or item.get("position"))

        fp_combat = root / "Combat/world.json"
        if fp_combat.exists():
            cw = json.loads(fp_combat.read_text(encoding="utf-8"))
            for key in ("encounters", "salvageNodes", "waystations", "rangeTargets", "rangeResetStations"):
                for item in cw.get(key, []):
                    add_unity(item.get("position"))
    except Exception:
        ue_pts = []

    if not ue_pts:
        bmin, bmax = DEFAULT_BOUNDS_MIN_CM, DEFAULT_BOUNDS_MAX_CM
    else:
        xs = [p[0] for p in ue_pts]
        ys = [p[1] for p in ue_pts]
        zs = [p[2] for p in ue_pts]
        bmin = (
            min(DEFAULT_BOUNDS_MIN_CM[0], min(xs) - 2000.0),
            min(DEFAULT_BOUNDS_MIN_CM[1], min(ys) - 2500.0),
            min(DEFAULT_BOUNDS_MIN_CM[2], min(zs) - 450.0),
        )
        bmax = (
            max(DEFAULT_BOUNDS_MAX_CM[0], max(xs) + 3000.0),
            max(DEFAULT_BOUNDS_MAX_CM[1], max(ys) + 2500.0),
            max(DEFAULT_BOUNDS_MAX_CM[2], max(zs) + 1400.0),
        )

    center = tuple((bmin[i] + bmax[i]) * 0.5 for i in range(3))
    full_size = tuple(bmax[i] - bmin[i] for i in range(3))
    scale = tuple(full_size[i] / DEFAULT_CUBE_BRUSH_SIDE_CM for i in range(3))
    return center, full_size, scale, bmin, bmax


def _remove_prior_nav_actors(ctx):
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)
    ctx.info("nav: removed %d earlier nav actors" % len(victims))
    return len(victims)


def _spawn_bounds_volume(ctx, nav_sys):
    center, full_size, scale, bmin, bmax = compute_bounds_from_data()
    vol = ue.spawn(unreal.NavMeshBoundsVolume, "NavMeshBounds_WardAndBerms",
                   tags=(TAG_BOUNDS,), folder=FOLDER)
    vol.set_actor_location(unreal.Vector(*center), False, True)
    vol.set_actor_scale3d(unreal.Vector(*scale))
    ue.try_set(vol, "allow_physics_overlap", False, ctx)
    if nav_sys is not None and hasattr(nav_sys, "on_navigation_bounds_updated"):
        nav_sys.on_navigation_bounds_updated(vol)
    ctx.info("nav: placed NavMeshBoundsVolume center=%s size_cm=%s scale=%s" % (
        tuple(round(v, 1) for v in center),
        tuple(round(v, 1) for v in full_size),
        tuple(round(v, 2) for v in scale),
    ))
    return {"center_cm": list(center), "size_cm": list(full_size), "min_cm": list(bmin), "max_cm": list(bmax)}


def _spawn_nav_links(ctx):
    placed = []
    for spec in NAV_LINK_SPECS:
        l_cm = unity_point_to_ue_cm(spec["left_unity"])
        r_cm = unity_point_to_ue_cm(spec["right_unity"])
        mid = tuple((l_cm[i] + r_cm[i]) * 0.5 for i in range(3))
        proxy = ue.spawn(unreal.NavLinkProxy, spec["name"], tags=(TAG_LINK,), folder=FOLDER)
        proxy.set_actor_location(unreal.Vector(*mid), False, True)

        link = unreal.NavigationLink()
        link.set_editor_property("left", unreal.Vector(*(l_cm[i] - mid[i] for i in range(3))))
        link.set_editor_property("right", unreal.Vector(*(r_cm[i] - mid[i] for i in range(3))))
        link.set_editor_property("direction", ue.enum_value("NavLinkDirection", "BOTH_WAYS"))
        ue.try_set(link, "snap_radius", float(spec["snap_radius"]), ctx)
        ue.try_set(link, "left_project_height", float(spec["left_project_height"]), ctx)
        ue.try_set(link, "max_fall_down_length", float(spec["right_project_height"]), ctx)
        ue.try_set(link, "description", spec["description"], ctx)
        proxy.set_editor_property("point_links", [link])
        ue.try_set(proxy, "smart_link_is_relevant", False, ctx)
        placed.append(spec["name"])
    ctx.info("nav: placed %d NavLinkProxy actors: %s" % (len(placed), placed))
    return placed


def _apply_recast_settings_to_obj(obj, ctx):
    cfg = RECAST_CONFIG
    ue.try_set(obj, "agent_radius", cfg["agent_radius"], ctx)
    ue.try_set(obj, "agent_height", cfg["agent_height"], ctx)
    ue.try_set(obj, "agent_max_slope", cfg["agent_max_slope"], ctx)
    ue.try_set(obj, "tile_size_uu", cfg["tile_size_uu"], ctx)
    ue.try_set(obj, "min_region_area", cfg["min_region_area"], ctx)
    ue.try_set(obj, "merge_region_size", cfg["merge_region_size"], ctx)
    ue.try_set(obj, "max_simplification_error", cfg["max_simplification_error"], ctx)
    ue.try_set(obj, "simplification_elevation_ratio", cfg["simplification_elevation_ratio"], ctx)
    ue.try_set(obj, "sort_navigation_areas_by_cost", True, ctx)
    ue.try_set(obj, "perform_voxel_filtering", True, ctx)
    ue.try_set(obj, "runtime_generation", ue.enum_value("RuntimeGenerationType", cfg["runtime_generation"]), ctx)

    # UE 5.9 deprecates direct CellSize/CellHeight/AgentMaxStepHeight in favor of NavMeshResolutionParams[0..2].
    try:
        res_params = list(obj.get_editor_property("nav_mesh_resolution_params"))
        cell_sizes = (cfg["cell_size_low"], cfg["cell_size_default"], cfg["cell_size_high"])
        for idx, p in enumerate(res_params):
            if idx < len(cell_sizes):
                p.set_editor_property("cell_size", float(cell_sizes[idx]))
            p.set_editor_property("cell_height", float(cfg["cell_height"]))
            p.set_editor_property("agent_max_step_height", float(cfg["agent_max_step_height"]))
        obj.set_editor_property("nav_mesh_resolution_params", res_params)
    except Exception as e:
        ctx.warn("nav: nav_mesh_resolution_params fallback (%s)" % e)
        ue.try_set(obj, "cell_size", cfg["cell_size_default"], ctx)
        ue.try_set(obj, "cell_height", cfg["cell_height"], ctx)
        ue.try_set(obj, "agent_max_step_height", cfg["agent_max_step_height"], ctx)


def _configure_recast_navmesh(ctx):
    # RecastNavMesh.cpp (PostInitProperties, IsVoxelCacheEnabled) enforces CDO parity for TileSizeUU,
    # NavMeshResolutionParams, and AgentMaxSlope when DynamicModifiersOnly is active. Configure CDO + instances.
    cdo = unreal.get_default_object(unreal.RecastNavMesh)
    if cdo is not None:
        _apply_recast_settings_to_obj(cdo, ctx)

    nav_meshes = [a for a in ue.all_actors() if isinstance(a, unreal.RecastNavMesh)]
    for nm in nav_meshes:
        _apply_recast_settings_to_obj(nm, ctx)
    ctx.info("nav: configured %d ARecastNavMesh instance(s) (+ CDO)" % len(nav_meshes))
    return [nm.get_name() for nm in nav_meshes]


def _build_navmesh(world, nav_sys, ctx, timeout_s=120.0):
    unreal.SystemLibrary.execute_console_command(world, "BUILDPATHS")
    t0 = time.monotonic()
    while nav_sys is not None and nav_sys.is_navigation_being_built(world):
        if time.monotonic() - t0 > timeout_s:
            ctx.warn("nav: navmesh build still running after %.1fs" % timeout_s)
            break
        time.sleep(0.1)
    elapsed = round(time.monotonic() - t0, 2)
    ctx.info("nav: BUILDPATHS finished in %.2fs" % elapsed)
    return elapsed


def _verify_navmesh(world, nav_sys, ctx):
    report = {"projections": {}, "paths": {}, "projected_ok": 0, "paths_ok": 0}
    if nav_sys is None:
        ctx.error("nav: UNavigationSystemV1 unavailable")
        return report

    query_extent = unreal.Vector(250.0, 250.0, 400.0)
    proj_points = {}
    for label, u_pt in VERIFICATION_PROBES_UNITY:
        loc = unreal.Vector(*unity_point_to_ue_cm(u_pt))
        res = unreal.NavigationSystemV1.project_point_to_navigation(
            world, loc, None, None, query_extent
        )
        if isinstance(res, tuple):
            ok_proj, out_loc = bool(res[0]), res[1]
        else:
            ok_proj, out_loc = res is not None, res
        report["projections"][label] = {
            "ok": ok_proj,
            "query_cm": [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)],
            "hit_cm": [round(out_loc.x, 1), round(out_loc.y, 1), round(out_loc.z, 1)] if ok_proj and out_loc else None,
        }
        if ok_proj:
            report["projected_ok"] += 1
            proj_points[label] = out_loc
        else:
            ctx.warn("nav: projection failed at %s (%s)" % (label, u_pt))

    for src, dst in VERIFICATION_PATHS:
        key = "%s->%s" % (src, dst)
        if src not in proj_points or dst not in proj_points:
            report["paths"][key] = {"ok": False, "reason": "endpoint_unprojected"}
            ctx.warn("nav: path skipped %s (endpoint unprojected)" % key)
            continue
        nav_path = unreal.NavigationSystemV1.find_path_to_location_synchronously(
            world, proj_points[src], proj_points[dst], None, None
        )
        valid = bool(nav_path and nav_path.is_valid())
        partial = bool(nav_path and nav_path.is_partial()) if nav_path else True
        pts = list(nav_path.path_points) if nav_path else []
        ok_path = valid and not partial and len(pts) >= 2
        report["paths"][key] = {"ok": ok_path, "valid": valid, "partial": partial, "points": len(pts)}
        if ok_path:
            report["paths_ok"] += 1
        else:
            ctx.warn("nav: path check failed %s (valid=%s partial=%s pts=%d)" % (key, valid, partial, len(pts)))

    ctx.info("nav: verification projected=%d/%d paths=%d/%d" % (
        report["projected_ok"], len(VERIFICATION_PROBES_UNITY),
        report["paths_ok"], len(VERIFICATION_PATHS),
    ))
    return report


def _ensure_people_character_meshes(ctx):
    """After AAshfallPerson converted AActor -> ACharacter, re-spawn legacy actors from people.json so CharacterMesh0 & CapsuleComponent serialize cleanly."""
    people_json = paths.DATA_JSON_DEST / "People" / "people.json"
    if not people_json.exists():
        ctx.warn("nav: %s missing; skipping person mesh migration check" % people_json)
        return {"checked": 0, "repaired": 0}

    doc = json.loads(people_json.read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in doc.get("people", [])}
    yaw_m90 = convert.rotator_to_quat(0.0, -90.0, 0.0)
    person_cls = getattr(unreal, "AshfallPerson", None)
    npc_cls = getattr(unreal, "AshfallNpc", None)
    pip_cls = getattr(unreal, "AshfallPip", None)

    checked = 0
    repaired = 0
    to_respawn = []
    for actor in list(ue.all_actors()):
        if person_cls is not None and isinstance(actor, person_cls):
            checked += 1
            pid = str(actor.get_editor_property("person_id") or "")
            comp = actor.get_editor_property("mesh")
            root = actor.get_editor_property("root_component")
            cur_sk = comp.get_editor_property("skeletal_mesh_asset") if comp is not None else None
            needs_respawn = (
                comp is None
                or comp.get_name() != "CharacterMesh0"
                or not isinstance(root, unreal.CapsuleComponent)
                or cur_sk is None
            )
            if needs_respawn and pid in by_id:
                to_respawn.append((actor, by_id[pid]))
        elif pip_cls is not None and isinstance(actor, pip_cls):
            actor.modify()

    if to_respawn:
        ue.actors().destroy_actors([a for a, _ in to_respawn])
        for _, p in to_respawn:
            pid, char_id = p["id"], p["character"]
            npc = p.get("npc")
            is_npc = bool(npc and npc.get("id"))
            spawn_cls = npc_cls if (is_npc and npc_cls is not None) else person_cls
            tags = ["ashfall.people", "person." + pid, p["path"].rsplit("/", 1)[-1], p["path"]]
            if is_npc:
                tags.append("npc." + (npc.get("sceneNpc") or npc["id"]))
            a = ue.spawn(spawn_cls, ("NPC %s" if is_npc else "Person %s") % pid, tags=tags, folder="Ashfall/People")
            a.set_editor_property("person_id", pid)
            a.set_editor_property("character_id", unreal.Name(char_id))
            if is_npc:
                a.set_editor_property("npc_id", unreal.Name(npc["id"]))
                a.set_editor_property("visual_forward_yaw", 0.0)
                a.set_editor_property("counts_for_city_visit", bool(npc.get("countsForCityVisit", True)))
                a.set_editor_property("face_turn_rate", float(npc.get("faceTurnRate") or 6.0))
                a.set_editor_property("voice_gain", float(npc.get("voiceGain") or 0.8))
            ue.set_actor_transform(a, convert.unity_point_to_ue(p["position"]), convert.unity_rotation_to_ue_facing(p["rotation"], "camera"))
            v = p["visual"]
            loc = convert.quat_rotate(yaw_m90, convert.unity_point_to_ue(v["localPosition"]))
            rot = convert.quat_normalize(convert.quat_mul(yaw_m90, convert.unity_quat_to_ue(v["localRotation"])))
            scale = float(v["localScale"]) * float(p.get("rootScale") or 1.0)
            a.set_editor_property("variant", unreal.Name(p.get("variant") or "original"))
            if p.get("originalAvailable") is False:
                rv = p["variants"][p["variant"]]
                loc, rot, scale = (0.0, 0.0, float(rv["liftCm"])), yaw_m90, float(rv["scale"])
            comp = a.get_editor_property("mesh")
            sk = ue.load(paths.character_mesh_path(char_id))
            if sk is not None and comp is not None:
                try:
                    ue.call(comp, ("set_skeletal_mesh_asset", "set_skinned_asset_and_update"), sk)
                except AttributeError:
                    comp.set_editor_property("skeletal_mesh_asset", sk)
                comp.set_relative_scale3d(unreal.Vector(scale, scale, scale))
                comp.set_relative_location(unreal.Vector(*loc), False, False)
                comp.set_relative_rotation(ue.quat(rot).rotator(), False, False)
            roles = (p.get("animation") or {}).get("roles") or {}
            for slot, prop in (("idle", "idle_animation"), ("walk", "walk_animation"), ("run", "run_animation"), ("talk", "talk_animation")):
                role = roles.get(slot)
                if role:
                    anim = ue.load(paths.character_anim_path(char_id, role))
                    if anim is not None:
                        a.set_editor_property(prop, anim)
            repaired += 1
    ctx.info("nav: ACharacter migration checked=%d repaired=%d" % (checked, repaired))
    return {"checked": checked, "repaired": repaired}


def _build_state_trees(ctx, dry_run=False):
    builder = getattr(unreal, "AshfallStateTreeBuilder", None)
    if builder is None:
        ctx.warn("nav: AshfallStateTreeBuilder unavailable; skipping ST_* build")
        return {}
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.StateTreeFactory()
    factory.set_editor_property("state_tree_schema_class", unreal.StateTreeAIComponentSchema)
    built = {}
    for name, fn_name in (("ST_DroidCombat", "build_droid_combat_state_tree"), ("ST_PipCompanion", "build_pip_companion_state_tree")):
        asset_path = "/Game/Ashfall/AI/%s" % name
        tree = unreal.load_asset(asset_path) if unreal.EditorAssetLibrary.does_asset_exist(asset_path) else None
        if tree is None:
            tree = asset_tools.create_asset(name, "/Game/Ashfall/AI", unreal.StateTree, factory)
        if tree is None:
            ctx.error("nav: failed to create/load %s" % asset_path)
            continue
        res = getattr(builder, fn_name)(tree)
        if isinstance(res, tuple):
            ok, err = bool(res[0]), str(res[1])
        elif isinstance(res, str):
            ok, err = (res == ""), res
        else:
            ok, err = bool(res), ""
        if not ok:
            ctx.error("nav: %s compile failed: %s" % (name, err))
            continue
        saved = True if dry_run else bool(unreal.EditorAssetLibrary.save_loaded_asset(tree))
        if not saved:
            ctx.error("nav: failed to save %s" % asset_path)
        built[name] = {"path": asset_path, "compiled": ok, "saved": saved}
        ctx.info("nav: built & compiled %s (saved=%s)" % (asset_path, saved))
    return built


def run(ctx, opts=None, scene=None):
    """Idempotent nav setup pass matching ashfall.run_pass step signature."""
    if unreal is None or ue is None:
        raise RuntimeError("nav_setup.run must be executed inside Unreal Editor Python")
    dry_run = bool(getattr(opts, "dry_run", False))
    skip_links = bool(getattr(opts, "no_links", False))

    # In headless -ExecutePythonScript passes, Slate/core ticker does not pump before run() finishes, so
    # UNavigationSystemV1's AsyncLoadLock (0x20) would never tick clear. Disable the wait on the CDO before loading L_Ward.
    nav_cdo = unreal.get_default_object(unreal.NavigationSystemV1)
    prev_wait_async = None
    if nav_cdo is not None:
        try:
            prev_wait_async = bool(nav_cdo.get_editor_property("wait_for_async_loading_before_building_navigation_automatically"))
            nav_cdo.set_editor_property("wait_for_async_loading_before_building_navigation_automatically", False)
        except Exception as e:
            ctx.warn("nav: could not clear wait_for_async_loading_before_building_navigation_automatically: %s" % e)

    try:
        world = ue.open_or_create_level(paths.MAP_WARD)
        nav_sys = unreal.NavigationSystemV1.get_navigation_system(world)

        char_migration = _ensure_people_character_meshes(ctx)
        removed = _remove_prior_nav_actors(ctx)
        bounds_info = _spawn_bounds_volume(ctx, nav_sys)
        links = [] if skip_links else _spawn_nav_links(ctx)

        # First build spawns ARecastNavMesh-Default if none existed in L_Ward.
        _build_navmesh(world, nav_sys, ctx)
        nav_meshes = _configure_recast_navmesh(ctx)
        build_s = _build_navmesh(world, nav_sys, ctx)
        verify_info = _verify_navmesh(world, nav_sys, ctx)
        state_trees = _build_state_trees(ctx, dry_run=dry_run)

        saved = False
        if not dry_run:
            ue.save_level()
            saved = True
            ctx.info("nav: saved %s" % paths.MAP_WARD)
        else:
            ctx.info("nav: dry-run active; L_Ward not saved")
    finally:
        if nav_cdo is not None and prev_wait_async is not None:
            ue.try_set(nav_cdo, "wait_for_async_loading_before_building_navigation_automatically", prev_wait_async, ctx)

    result = {
        "removed": removed,
        "char_migration": char_migration,
        "bounds": bounds_info,
        "recast_config": RECAST_CONFIG,
        "nav_meshes": nav_meshes,
        "links": links,
        "build_seconds": build_s,
        "verify": verify_info,
        "state_trees": state_trees,
        "saved": saved,
    }
    ctx.write_json("nav-setup-report.json", result)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(prog="nav_setup")
    ap.add_argument("--tag", default="nav")
    ap.add_argument("--run-dir", default=None)
    ap.add_argument("--dry-run", action="store_true", help="Build and verify in memory without saving L_Ward.umap")
    ap.add_argument("--no-links", action="store_true", help="Skip placing NavLinkProxy actors")
    opts = ap.parse_args(sys.argv[1:] if argv is None else argv)

    ctx = runctx.RunContext(opts.run_dir, opts.tag)
    ctx.step = "nav"
    try:
        res = run(ctx, opts)
        ctx.close({"ok": not ctx.errors, "steps": {"nav": {"result": res, "errors": len(ctx.errors)}}})
    except Exception as e:
        ctx.error("nav_setup failed", e)
        ctx.close({"ok": False, "steps": {"nav": {"aborted": str(e), "errors": len(ctx.errors)}}})
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    main()
