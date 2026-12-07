"""Step `lattice-setup`: Import the Blender-rebuilt Ward Lattice Gate into UE 5.9 and place it on L_Ward.

Replaces the legacy Meshy Ring Gate (`SM_31de6be2fe4bf8a46bb6294aee4914e9_5461320835613783329`)
with `/Game/Ashfall/Ported/LatticeGate/SM_LatticeGate` (Nanite + complex-as-simple collision,
5 material slots bound to 2K PBR instances of `M_WardStandard`), preserves the exact Lattice Jack
interaction site (`AAshfallLatticeJack` at UE (0, 3445, 50) cm), hides legacy Ring Gate geometry
and mesh colliders, and places 2 zero-shadow cyan accent point lights.
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402
from ashfall.convert import yaw_quat  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import import_meshes, import_textures, ue  # noqa: E402
except ImportError:  # plain python3 unit tests
    unreal = None
    import_meshes = None
    import_textures = None
    ue = None


TAG = "ashfall.lattice_gate"
FOLDER = "Ashfall/LatticeGate"
DEST_ROOT = paths.PORTED + "/LatticeGate"
DEST_TEX = DEST_ROOT + "/Textures"
DEST_MAT = DEST_ROOT + "/Materials"
MESH_DEST = DEST_ROOT + "/SM_LatticeGate"
MASTER_PATH = paths.master_path("M_WardStandard")

SOURCE_DIR = paths.REPO / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "LatticeGate"
SOURCE_GLB = SOURCE_DIR / "SM_LatticeGate.glb"
SOURCE_TEX_DIR = SOURCE_DIR / "Textures"

LEGACY_RING_MESH_PKG = paths.mesh_path("31de6be2fe4bf8a46bb6294aee4914e9_5461320835613783329")
DEFAULT_BOTTOM_CENTER_UE = (0.0, 3610.0, 0.0)
HERO_YAW_DEG = 180.0

SLOT_SPECS = (
    {
        "slot": "Lattice_StonePlinth",
        "mi": "MI_Lattice_StonePlinth",
        "tex_prefix": "T_Lattice_Stone",
        "metallic": 0.0,
        "emissive_scale": 0.0,
        "emissive_color": (0.0, 0.0, 0.0, 1.0),
    },
    {
        "slot": "Lattice_DarkSteel",
        "mi": "MI_Lattice_DarkSteel",
        "tex_prefix": "T_Lattice_Steel",
        "metallic": 1.0,
        "emissive_scale": 0.0,
        "emissive_color": (0.0, 0.0, 0.0, 1.0),
    },
    {
        "slot": "Lattice_TrimAlloy",
        "mi": "MI_Lattice_TrimAlloy",
        "tex_prefix": "T_Lattice_Alloy",
        "metallic": 1.0,
        "emissive_scale": 0.0,
        "emissive_color": (0.0, 0.0, 0.0, 1.0),
    },
    {
        "slot": "Lattice_ConduitGlow",
        "mi": "MI_Lattice_ConduitGlow",
        "tex_prefix": "T_Lattice_Conduit",
        "metallic": 1.0,
        "emissive_scale": 5.0,
        "emissive_color": (1.0, 1.0, 1.0, 1.0),
    },
    {
        "slot": "Lattice_ConsoleScreen",
        "mi": "MI_Lattice_ConsoleScreen",
        "tex_prefix": "T_Lattice_Console",
        "metallic": 0.0,
        "emissive_scale": 3.2,
        "emissive_color": (1.0, 1.0, 1.0, 1.0),
    },
)


def texture_import_settings(suffix: str) -> dict:
    """Return import_textures settings for a LatticeGate texture suffix."""
    if suffix in ("BaseColor", "Emissive"):
        return {"role": "color", "srgb": True, "compression": "default", "flip_green": False, "conflict": False}
    if suffix == "Normal":
        return {"role": "normal", "srgb": False, "compression": "normal", "flip_green": True, "conflict": False}
    if suffix == "ORM":
        return {"role": "data", "srgb": False, "compression": "masks", "flip_green": False, "conflict": False}
    raise ValueError(f"Unsupported Lattice texture suffix: {suffix}")


def required_texture_files() -> list[tuple[dict, str, Path, str]]:
    """Return [(spec, suffix, src_png, ue_dest_pkg), ...] for all 17 Lattice PBR textures."""
    out = []
    for spec in SLOT_SPECS:
        suffixes = ["BaseColor", "Normal", "ORM"]
        if spec["emissive_scale"] > 0.0:
            suffixes.append("Emissive")
        for sfx in suffixes:
            fname = f"{spec['tex_prefix']}_{sfx}.png"
            out.append((spec, sfx, SOURCE_TEX_DIR / fname, f"{DEST_TEX}/{spec['tex_prefix']}_{sfx}"))
    return out


def compute_hero_yaw_deg() -> float:
    """Blender -Y -> glTF +Z -> UE +Y under Interchange; 180 deg yaw turns console to UE -Y (plaza)."""
    return HERO_YAW_DEG


def compute_grounded_z(actor_z: float, bounds_origin_z: float, bounds_extent_z: float, target_min_z: float) -> float:
    """Shift actor Z so its world AABB bottom lands cleanly at target_min_z."""
    cur_min_z = float(bounds_origin_z) - float(bounds_extent_z)
    return float(actor_z) + (float(target_min_z) - cur_min_z)


def validate_mesh_slot_names(slot_names: list[str]) -> dict[int, str]:
    """Verify every expected Lattice slot name exists on the imported StaticMesh."""
    spec_names = {s["slot"] for s in SLOT_SPECS}
    matched = {}
    for idx, raw_name in enumerate(slot_names):
        name = str(raw_name)
        if name in spec_names:
            matched[idx] = name
    missing = sorted(spec_names - set(matched.values()))
    if missing:
        raise RuntimeError(f"SM_LatticeGate missing material slots {missing}; got {list(slot_names)}")
    return matched


def accent_light_specs(center_xy: tuple[float, float], min_z: float) -> list[dict]:
    """Return 2 lightweight zero-shadow cyan PointLight specs matching Ward NODE 06/07 accents."""
    cx, cy = float(center_xy[0]), float(center_xy[1])
    z0 = float(min_z)
    return [
        {
            "label": "Ashfall_LatticeGate_ConsoleLight",
            "location": (cx, cy - 125.0, z0 + 130.0),
            "intensity_cd": 3.5,
            "radius": 200.0,
            "color": (0.17, 0.89, 1.0, 1.0),
            "max_draw_distance": 3000.0,
        },
        {
            "label": "Ashfall_LatticeGate_CoreLight",
            "location": (cx, cy, z0 + 210.0),
            "intensity_cd": 6.0,
            "radius": 360.0,
            "color": (0.17, 0.89, 1.0, 1.0),
            "max_draw_distance": 3000.0,
        },
    ]


def _import_textures(ctx, force: bool) -> dict[str, dict]:
    tex_by_prefix = {}
    for spec, sfx, src, dest in required_texture_files():
        if not src.exists():
            raise FileNotFoundError(f"Missing source texture: {src}")
        settings = texture_import_settings(sfx)
        if force or not ue.exists(dest) or not paths.is_newer_than(dest, src):
            tex = import_textures.import_texture(src, dest, settings, ctx)
        else:
            tex = ue.load(dest)
        tex_by_prefix.setdefault(spec["tex_prefix"], {})[sfx] = tex
    return tex_by_prefix


def _build_material_instances(tex_by_prefix: dict[str, dict]) -> dict[str, object]:
    master = ue.load(MASTER_PATH)
    if master is None:
        raise RuntimeError(f"Master material missing: {MASTER_PATH}")
    lib = ue.mel()
    mis = {}
    for spec in SLOT_SPECS:
        mi_path = f"{DEST_MAT}/{spec['mi']}"
        mi = ue.create_asset(mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        lib.set_material_instance_parent(mi, master)
        lib.clear_all_material_instance_parameters(mi)

        lib.set_material_instance_vector_parameter_value(mi, unreal.Name("BaseColor"), unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name("UVTransform"), unreal.LinearColor(1.0, 1.0, 0.0, 0.0))
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("NormalScale"), 1.0)
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("Metallic"), float(spec["metallic"]))
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name("MetallicChannel"), unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("Roughness"), 1.0)
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("RoughnessIsSmoothness"), 0.0)
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name("RoughnessChannel"), unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("OcclusionStrength"), 1.0)
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name("OcclusionChannel"), unreal.LinearColor(1.0, 0.0, 0.0, 0.0))
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("UseLampStrength"), 0.0)
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("EmissiveScale"), float(spec["emissive_scale"]))
        lib.set_material_instance_vector_parameter_value(
            mi, unreal.Name("EmissiveColor"), unreal.LinearColor(*spec["emissive_color"])
        )

        tmap = tex_by_prefix[spec["tex_prefix"]]
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("BaseColorTex"), tmap["BaseColor"])
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("NormalTex"), tmap["Normal"])
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("OcclusionTex"), tmap["ORM"])
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("RoughnessTex"), tmap["ORM"])
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("MetallicTex"), tmap["ORM"])
        if "Emissive" in tmap:
            lib.set_material_instance_texture_parameter_value(mi, unreal.Name("EmissiveTex"), tmap["Emissive"])

        lib.update_material_instance(mi)
        ue.save(mi)
        mis[spec["slot"]] = mi
    return mis


def _import_and_configure_mesh(force: bool, mis: dict[str, object]) -> tuple[object, list[str]]:
    if not SOURCE_GLB.exists():
        raise FileNotFoundError(f"Missing source GLB: {SOURCE_GLB}")
    if force or not ue.exists(MESH_DEST) or not paths.is_newer_than(MESH_DEST, SOURCE_GLB):
        sm = import_meshes.import_static_mesh(SOURCE_GLB, MESH_DEST, build_nanite=True)
    else:
        sm = ue.load(MESH_DEST)
    if sm is None:
        raise RuntimeError(f"Failed to load/import {MESH_DEST}")

    ns = sm.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    ns.set_editor_property("fallback_target", ue.enum_value("NaniteFallbackTarget", "PERCENT_TRIANGLES"))
    ns.set_editor_property("fallback_percent_triangles", 1.0)
    sm.set_editor_property("nanite_settings", ns)
    ue.static_mesh_editor().set_collision_complexity(sm, ue.enum_value("CollisionTraceFlag", "CTF_USE_COMPLEX_AS_SIMPLE"))

    static_mats = list(sm.get_editor_property("static_materials"))
    slot_names = []
    for smat in static_mats:
        sname = str(smat.get_editor_property("material_slot_name"))
        if not sname or sname == "None":
            sname = str(smat.get_editor_property("imported_material_slot_name"))
        slot_names.append(sname)

    matched = validate_mesh_slot_names(slot_names)
    for idx, sname in matched.items():
        sm.set_material(idx, mis[sname])
    ue.save(sm)
    return sm, slot_names


def _suppress_legacy_ring_gate() -> dict:
    """Hide legacy Meshy Ring Gate ISM + mesh collider + REPL ring_gate and read world bottom-center."""
    hidden_isms = 0
    hidden_colliders = 0
    hidden_repls = 0
    bottom_center = None

    for act in list(ue.all_actors()):
        tags = {str(t) for t in act.tags}
        if "replacement.ring_gate" in tags:
            act.set_actor_hidden_in_game(True)
            smc = act.get_editor_property("static_mesh_component") if hasattr(act, "static_mesh_component") else None
            if smc is not None:
                smc.set_visibility(False)
                smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
                smc.set_collision_profile_name(unreal.Name("NoCollision"))
            hidden_repls += 1
            continue

        if "collider.mesh" in tags:
            smc = act.get_component_by_class(unreal.StaticMeshComponent)
            sm = smc.get_editor_property("static_mesh") if smc is not None else None
            if sm is not None and paths.object_path_to_package(sm.get_path_name()) == LEGACY_RING_MESH_PKG:
                smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
                smc.set_collision_profile_name(unreal.Name("NoCollision"))
                smc.set_visibility(False)
                act.set_actor_hidden_in_game(True)
                hidden_colliders += 1
            continue

        for comp in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
            sm = comp.get_editor_property("static_mesh")
            if sm is None or paths.object_path_to_package(sm.get_path_name()) != LEGACY_RING_MESH_PKG:
                continue
            count = comp.get_instance_count()
            if count == 1:
                t = comp.get_instance_transform(0, True)
                bottom_center = (float(t.translation.x), float(t.translation.y), 0.0)
                comp.set_visibility(False)
                comp.set_hidden_in_game(True)
                comp.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
                hidden_isms += 1
            elif count > 1:
                # Only remove instances sitting near the Ward plaza site if batched
                for idx in range(count - 1, -1, -1):
                    t = comp.get_instance_transform(idx, True)
                    dx = float(t.translation.x) - DEFAULT_BOTTOM_CENTER_UE[0]
                    dy = float(t.translation.y) - DEFAULT_BOTTOM_CENTER_UE[1]
                    if dx * dx + dy * dy < 600.0 * 600.0:
                        if bottom_center is None:
                            bottom_center = (float(t.translation.x), float(t.translation.y), 0.0)
                        comp.remove_instance(idx)
                        hidden_isms += 1

    return {
        "bottomCenter": bottom_center or DEFAULT_BOTTOM_CENTER_UE,
        "foundOriginalBounds": bottom_center is not None,
        "hiddenIsms": hidden_isms,
        "hiddenColliders": hidden_colliders,
        "hiddenRepls": hidden_repls,
    }


def run(ctx, opts, scene=None):
    del scene
    if unreal is None:
        raise RuntimeError("lattice_setup.run requires Unreal Editor Python")

    tex_by_prefix = _import_textures(ctx, opts.force)
    mis = _build_material_instances(tex_by_prefix)
    sm, slot_names = _import_and_configure_mesh(opts.force, mis)

    ue.open_or_create_level(paths.MAP_WARD)
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)

    legacy_info = _suppress_legacy_ring_gate()
    cx, cy, min_z = legacy_info["bottomCenter"]
    # Keep Z=0 ground plane if original bounds hovered slightly due to step offset
    if abs(min_z) > 25.0:
        min_z = 0.0

    yaw = compute_hero_yaw_deg()
    hero = ue.spawn(unreal.StaticMeshActor, "Ashfall_LatticeGate_Hero", tags=(TAG,), folder=FOLDER)
    smc = hero.get_editor_property("static_mesh_component")
    smc.set_static_mesh(sm)
    smc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
    smc.set_collision_profile_name(unreal.Name("BlockAll"))
    smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
    smc.set_cast_shadow(True)
    ue.set_actor_transform(hero, (cx, cy, min_z), yaw_quat(yaw), (1.0, 1.0, 1.0))

    o, e = hero.get_actor_bounds(False)
    cur_loc = hero.get_actor_location()
    snapped_z = compute_grounded_z(cur_loc.z, o.z, e.z, min_z)
    hero.set_actor_location(unreal.Vector(cur_loc.x, cur_loc.y, snapped_z), False, True)
    hero.modify()
    o2, e2 = hero.get_actor_bounds(False)

    lights_placed = []
    for lspec in accent_light_specs((cx, cy), min_z):
        la = ue.spawn(unreal.PointLight, lspec["label"], tags=(TAG,), folder=FOLDER)
        la.set_actor_location(unreal.Vector(*lspec["location"]), False, True)
        plc = la.get_component_by_class(unreal.PointLightComponent)
        if plc is not None:
            plc.set_mobility(ue.enum_value("ComponentMobility", "MOVABLE"))
            plc.set_intensity_units(ue.enum_value("LightUnits", "CANDELAS"))
            plc.set_intensity(float(lspec["intensity_cd"]))
            plc.set_light_color(unreal.LinearColor(*lspec["color"]), True)
            ue.try_set(plc, "attenuation_radius", float(lspec["radius"]), ctx)
            ue.try_set(plc, "source_radius", 22.0, ctx)
            ue.try_set(plc, "cast_shadows", False, ctx)
            ue.try_set(plc, "max_draw_distance", float(lspec["max_draw_distance"]), ctx)
        la.modify()
        lights_placed.append(lspec["label"])

    ue.save_level()

    box = sm.get_bounding_box()
    report = {
        "mesh": MESH_DEST,
        "localBoundsCm": {
            "min": [round(float(box.min.x), 2), round(float(box.min.y), 2), round(float(box.min.z), 2)],
            "max": [round(float(box.max.x), 2), round(float(box.max.y), 2), round(float(box.max.z), 2)],
            "size": [
                round(float(box.max.x - box.min.x), 2),
                round(float(box.max.y - box.min.y), 2),
                round(float(box.max.z - box.min.z), 2),
            ],
        },
        "slots": slot_names,
        "actorWorldBoundsCm": {
            "origin": [round(float(o2.x), 2), round(float(o2.y), 2), round(float(o2.z), 2)],
            "extent": [round(float(e2.x), 2), round(float(e2.y), 2), round(float(e2.z), 2)],
            "minZ": round(float(o2.z - e2.z), 2),
            "maxZ": round(float(o2.z + e2.z), 2),
        },
        "yawDeg": yaw,
        "legacy": legacy_info,
        "lights": lights_placed,
        "texturesImported": len(required_texture_files()),
        "materialsBuilt": list(mis.keys()),
    }
    ctx.write_json("lattice-setup-report.json", report)
    ctx.info(
        "lattice-setup: placed %s at (%.1f, %.1f, %.1f) yaw=%.1f boundsZ=[%.1f..%.1f] hiddenIsms=%d hiddenColliders=%d"
        % (
            MESH_DEST,
            cx,
            cy,
            snapped_z,
            yaw,
            o2.z - e2.z,
            o2.z + e2.z,
            legacy_info["hiddenIsms"],
            legacy_info["hiddenColliders"],
        )
    )
    return report
