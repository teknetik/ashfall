"""Step `garage-setup`: populate L_Ward East Gate courtyard into Ward Engineering & Logistics.

Imports the 37 garage/modular textures + 33 Blender GLBs into:
  /Game/Ashfall/Art/Environment/EastGateGarage
  /Game/Ashfall/Art/Environment/MuleModules
builds PBR M_WardStandard MaterialInstances, places the 3-bay garage complex, cranes,
fabrication stalls, parts cage, wash gantry, sign gantry, cargo canopy, ISM prop batches,
Niagara welding sparks, industrial lighting, Bay 1 modular starter Mule (personal_mule),
Bay 1 Assembly Terminal, Engineering Bay Workbenches, Kess + 5 active garage crew,
and 12 industrial Smart Slot anchors while preserving yard_mule, road_hauler_02,
EastGate_ArchA/B/Catalog, and growers_route.json.

Engine-free pure data helpers are top-level so unit tests can import this module without Unreal.
"""
from __future__ import annotations

import math
from pathlib import Path

from . import editor_helpers as EH
from . import interchange, paths, ue

try:
    import unreal  # type: ignore
except ImportError:  # pragma: no cover
    unreal = None


TAG = "Ashfall.EastGateGarage"
FOLDER = "Ashfall/EastGateGarage"
SMART_SLOT_TAG = "Ashfall.SmartSlot"

HERE = Path(__file__).resolve()
PROJ_DIR = HERE.parents[3]
SRC_GARAGE_DIR = PROJ_DIR / "SourceArt" / "Environment" / "EastGateGarage"
SRC_TEX_DIR = SRC_GARAGE_DIR / "Textures"
SRC_MULE_DIR = PROJ_DIR / "SourceArt" / "Environment" / "MuleModules"

DEST_GARAGE = paths.PORTED + "/EastGateGarage"
DEST_TEX = DEST_GARAGE + "/Textures"
DEST_MAT = DEST_GARAGE + "/Materials"
DEST_MULE = paths.PORTED + "/MuleModules"
MASTER_PATH = "/Game/Ashfall/Materials/M_WardStandard"
REVERB_ASSET = "/Game/Ashfall/Ported/Audio/_Atmosphere/REVERB_WardInterior"
NIAGARA_SPARKS = "/Game/Ashfall/Effects/Niagara/NS_WeldingSparks"

# Keep clear of existing Karaveen buildings (Unity [62..74]x[-24..-16], [62..76]x[22..26]),
# Arches (48, 0/12), Service Posts (X=74.5, Z=[-5.5..12.5]), yard_mule (83.5, 12.0),
# road_hauler_02 (83.0, -4.0), and Growers freight lane (X~80, Z=[10..56]).
GARAGE_SHELL_POS_UE = (-5520.0, -1560.0, 0.0)
GARAGE_SHELL_YAW_UE = 90.0  # Open 3 bays face -X UE (West into courtyard)
GARAGE_SHELL_SCALE_UE = (1.0, 0.84, 1.0)

BAY1_MULE_ORIGIN_UE = (-5720.0, -1050.0, 0.0)
BAY1_MULE_YAW_UE = 90.0  # +Y Vehicle forward rotates to -X UE (drives straight out of Bay 1)


def _rot_yaw(yaw_deg: float):
    """Build a yaw-only Unreal Rotator (UE Python takes roll, pitch, yaw)."""
    return unreal.Rotator(roll=0.0, pitch=0.0, yaw=float(yaw_deg))

MAT_SPECS = (
    {"slot": "Garage_Concrete", "mi": "MI_Garage_Concrete", "tex": "T_Garage_Concrete", "metallic": 0.0, "emissive": 0.0, "emissive_col": (0.0, 0.0, 0.0, 1.0)},
    {"slot": "Garage_Corrugated", "mi": "MI_Garage_Corrugated", "tex": "T_Garage_CorrugatedSteel", "metallic": 0.9, "emissive": 0.0, "emissive_col": (0.0, 0.0, 0.0, 1.0)},
    {"slot": "Garage_FrameSteel", "mi": "MI_Garage_FrameSteel", "tex": "T_Garage_FrameSteel", "metallic": 0.92, "emissive": 0.0, "emissive_col": (0.0, 0.0, 0.0, 1.0)},
    {"slot": "Garage_Hazard", "mi": "MI_Garage_Hazard", "tex": "T_Garage_Hazard", "metallic": 0.25, "emissive": 0.0, "emissive_col": (0.0, 0.0, 0.0, 1.0)},
    {"slot": "Garage_WorkLamp", "mi": "MI_Garage_WorkLamp", "tex": "T_Garage_WorkLamp", "metallic": 0.4, "emissive": 3.8, "emissive_col": (1.0, 0.78, 0.42, 1.0), "has_emissive": True},
    {"slot": "Garage_Diagnostic", "mi": "MI_Garage_Diagnostic", "tex": "T_Garage_Diagnostic", "metallic": 0.1, "emissive": 3.0, "emissive_col": (0.28, 0.92, 1.0, 1.0), "has_emissive": True},
    {"slot": "Garage_Sign", "mi": "MI_Garage_Sign", "tex": "T_Garage_Sign", "metallic": 0.35, "emissive": 1.6, "emissive_col": (1.0, 0.72, 0.22, 1.0), "has_emissive": True},
    {"slot": "MuleMod_Armor", "mi": "MI_MuleMod_Armor", "tex": "T_MuleMod_Armor", "metallic": 0.35, "emissive": 0.0, "emissive_col": (0.0, 0.0, 0.0, 1.0)},
    {"slot": "MuleMod_Rubber", "mi": "MI_MuleMod_Rubber", "tex": "T_MuleMod_Rubber", "metallic": 0.0, "emissive": 0.0, "emissive_col": (0.0, 0.0, 0.0, 1.0)},
    {"slot": "MuleMod_Alloy", "mi": "MI_MuleMod_Alloy", "tex": "T_MuleMod_Alloy", "metallic": 0.92, "emissive": 0.0, "emissive_col": (0.0, 0.0, 0.0, 1.0)},
    {"slot": "MuleMod_Cell", "mi": "MI_MuleMod_Cell", "tex": "T_MuleMod_Cell", "metallic": 0.65, "emissive": 3.6, "emissive_col": (0.22, 0.90, 1.0, 1.0), "has_emissive": True},
)

GARAGE_MESHES_NANITE = {
    "SM_Garage_MainShell",
    "SM_Garage_OverheadCrane",
    "SM_Garage_FabricationStall",
    "SM_Garage_WashGantry",
    "SM_Garage_EastGateSignGantry",
    "SM_Garage_PartsCage",
    "SM_Garage_CargoCanopy",
}

GARAGE_MESHES_COMPLEX_COLLISION = {
    "SM_Garage_MainShell",
    "SM_Garage_FabricationStall",
    "SM_Garage_WashGantry",
    "SM_Garage_PartsCage",
    "SM_Garage_CargoCanopy",
    "SM_Garage_WorkBench",
    "SM_Garage_BayTerminal",
}

STRUCTURES = (
    ("SM_Garage_MainShell", GARAGE_SHELL_POS_UE, GARAGE_SHELL_YAW_UE, GARAGE_SHELL_SCALE_UE, True),
    ("SM_Garage_OverheadCrane", (-5520.0, -1560.0, 0.0), 90.0, (1.0, 0.84, 1.0), False),
    ("SM_Garage_WashGantry", (-6800.0, -650.0, 0.0), 0.0, (1.0, 1.0, 1.0), True),
    ("SM_Garage_PartsCage", (-5400.0, 1800.0, 0.0), 0.0, (1.0, 1.0, 1.0), True),
    ("SM_Garage_FabricationStall", (-6050.0, 1800.0, 0.0), 0.0, (1.0, 1.0, 1.0), True),
    ("SM_Garage_FabricationStall", (-7000.0, -250.0, 0.0), -90.0, (1.0, 1.0, 1.0), True),
    ("SM_Garage_CargoCanopy", (-7050.0, 1750.0, 0.0), 0.0, (1.0, 1.0, 1.0), True),
    ("SM_Garage_EastGateSignGantry", (-5160.0, 600.0, 0.0), 90.0, (1.0, 1.0, 1.0), False),
    ("SM_Mule_StrippedChassis", (-5680.0, -1560.0, 0.0), 0.0, (1.0, 1.0, 1.0), True),
)

# Instanced prop batches (mesh_key, max_draw_cm, has_collision, list of (x, y, z, yaw_deg))
ISM_PROP_BATCHES = (
    ("SM_Garage_WorkBench", 4400.0, True, (
        (-5480.0, -2060.0, 12.0, -90.0),
        (-5980.0, 1780.0, 0.0, 0.0),
        (-6960.0, -250.0, 0.0, -90.0),
    )),
    ("SM_Garage_ToolChest", 4000.0, True, (
        (-5220.0, -920.0, 12.0, 90.0),
        (-5220.0, -1380.0, 12.0, 90.0),
        (-5220.0, -1820.0, 12.0, 90.0),
        (-5860.0, 1700.0, 0.0, 0.0),
        (-6880.0, -40.0, 0.0, 180.0),
        (-6650.0, -880.0, 0.0, 45.0),
    )),
    ("SM_Garage_WheelRack", 4200.0, True, (
        (-5300.0, -2280.0, 12.0, 0.0),
        (-5680.0, -2280.0, 12.0, 0.0),
        (-5520.0, 1650.0, 0.0, 90.0),
        (-6920.0, 1540.0, 0.0, 0.0),
    )),
    ("SM_Garage_NanoCellRack", 4200.0, True, (
        (-5160.0, -1120.0, 12.0, 90.0),
        (-5160.0, -1620.0, 12.0, 90.0),
        (-5240.0, 1920.0, 0.0, 0.0),
        (-7140.0, -420.0, 0.0, -90.0),
    )),
    ("SM_Garage_EngineBlockStand", 4000.0, True, (
        (-5420.0, -1520.0, 12.0, 75.0),
        (-5420.0, -1920.0, 12.0, 110.0),
        (-6140.0, 1650.0, 0.0, 20.0),
    )),
    ("SM_Garage_OilDrum", 3800.0, True, (
        (-6040.0, -820.0, 0.0, 12.0),
        (-6090.0, -870.0, 0.0, 48.0),
        (-6040.0, -2340.0, 0.0, 95.0),
        (-6580.0, -520.0, 0.0, 18.0),
        (-7020.0, -760.0, 0.0, 130.0),
        (-5320.0, 1520.0, 0.0, 0.0),
        (-5380.0, 1490.0, 0.0, 70.0),
        (-6840.0, 1920.0, 0.0, 35.0),
        (-7220.0, 1920.0, 0.0, 160.0),
        (-5900.0, 1460.0, 0.0, 88.0),
    )),
    ("SM_Garage_CableSpool", 3600.0, False, (
        (-5880.0, -1310.0, 12.0, 25.0),
        (-5940.0, -1820.0, 12.0, 115.0),
        (-6680.0, -410.0, 0.0, 50.0),
        (-5560.0, 1940.0, 0.0, 0.0),
        (-7050.0, 1540.0, 0.0, 40.0),
        (-6220.0, 1660.0, 0.0, 85.0),
    )),
    ("SM_Garage_JackStand", 3500.0, False, (
        (-5780.0, -1480.0, 12.0, 0.0),
        (-5580.0, -1480.0, 12.0, 0.0),
        (-5780.0, -1640.0, 12.0, 0.0),
        (-5580.0, -1640.0, 12.0, 0.0),
        (-5340.0, -2120.0, 12.0, 45.0),
    )),
)

# Practical lights (MaxDrawDistance=2400cm, max 2 shadow casters total)
GARAGE_LIGHTS = (
    ("Light_Bay1_Overhead", (-5640.0, -1050.0, 425.0), (1.0, 0.78, 0.45), 22.0, 1150.0, 2400.0, True),
    ("Light_Bay2_WeldWork", (-5640.0, -1560.0, 425.0), (0.88, 0.94, 1.0), 18.0, 1050.0, 2400.0, False),
    ("Light_Bay3_Bench", (-5640.0, -2070.0, 425.0), (1.0, 0.76, 0.42), 18.0, 1050.0, 2400.0, False),
    ("Light_Bay1_TerminalCyan", (-6100.0, -820.0, 210.0), (0.25, 0.88, 1.0), 7.5, 580.0, 2200.0, False),
    ("Light_WashGantry", (-6800.0, -650.0, 390.0), (1.0, 0.82, 0.54), 16.0, 1000.0, 2400.0, True),
    ("Light_FabStall2", (-7000.0, -250.0, 310.0), (1.0, 0.75, 0.40), 12.0, 750.0, 2200.0, False),
    ("Light_CargoCanopy", (-7050.0, 1750.0, 390.0), (1.0, 0.78, 0.44), 14.0, 950.0, 2400.0, False),
)

GARAGE_CREW_ACTORS = (
    ("garage_welder_01", (-6800.0, -1050.0, 0.0), -90.0),
    ("garage_mechanic_01", (-6350.0, -1000.0, 0.0), 45.0),
    ("garage_loader_01", (-7550.0, 750.0, 0.0), 0.0),
    ("garage_fabricator_01", (-5420.0, -650.0, 0.0), 180.0),
    ("garage_diagnostics_01", (-5650.0, 400.0, 0.0), -45.0),
)

INDUSTRIAL_SMART_SLOTS = (
    ("WeldStation", -5740.0, -1480.0, 12.0, 0.0, 18.0),
    ("WeldStation", -5920.0, 1720.0, 0.0, 0.0, 16.0),
    ("WeldStation", -6920.0, -220.0, 0.0, 180.0, 18.0),
    ("UnderVehicleWork", -5540.0, -1160.0, 12.0, 180.0, 20.0),
    ("UnderVehicleWork", -5540.0, -1620.0, 12.0, 180.0, 20.0),
    ("EngineDiagnose", -5950.0, -980.0, 12.0, 90.0, 15.0),
    ("EngineDiagnose", -6680.0, -640.0, 0.0, -90.0, 15.0),
    ("CargoLoad", -7140.0, 1620.0, 0.0, 90.0, 16.0),
    ("CargoLoad", -7740.0, 1340.0, 0.0, -90.0, 16.0),
    ("BenchFabricate", -5560.0, -2060.0, 12.0, 90.0, 18.0),
    ("BenchFabricate", -6050.0, 1880.0, 0.0, -90.0, 18.0),
    ("BenchFabricate", -6840.0, -250.0, 0.0, 180.0, 18.0),
)


def _import_textures(ctx, force: bool) -> dict[str, dict[str, object]]:
    tex_map: dict[str, dict[str, object]] = {}
    for png in sorted(SRC_TEX_DIR.glob("*.png")):
        stem = png.stem
        # Stem format: T_<Name>_<Suffix>
        if "_" not in stem:
            continue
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
    ctx.info(f"garage_setup: textures ready ({len(tex_map)} sets)")
    return tex_map


def _build_material_instances(tex_map: dict[str, dict[str, object]]) -> dict[str, object]:
    master = ue.load(MASTER_PATH)
    if master is None:
        raise RuntimeError(f"Master material missing: {MASTER_PATH}")
    mel = ue.mel()
    mis = {}
    for spec in MAT_SPECS:
        mi_path = f"{DEST_MAT}/{spec['mi']}"
        mi = ue.load(mi_path)
        if mi is None:
            mi = ue.create_asset(mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        mel.clear_all_material_instance_parameters(mi)

        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("BaseColor"), unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("UVTransform"), unreal.LinearColor(1.0, 1.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("NormalScale"), 1.0)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Metallic"), float(spec["metallic"]))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("MetallicChannel"), unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Roughness"), 1.0)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("RoughnessIsSmoothness"), 0.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("RoughnessChannel"), unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("OcclusionStrength"), 1.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("OcclusionChannel"), unreal.LinearColor(1.0, 0.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("UseLampStrength"), 0.0)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("EmissiveScale"), float(spec["emissive"]))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("EmissiveColor"), unreal.LinearColor(*spec["emissive_col"]))

        tset = tex_map.get(spec["tex"], {})
        for key, param in (("BaseColor", "BaseColorTex"), ("Normal", "NormalTex"), ("ORM", "OcclusionTex"), ("ORM", "RoughnessTex"), ("ORM", "MetallicTex")):
            if key in tset:
                mel.set_material_instance_texture_parameter_value(mi, unreal.Name(param), tset[key])
        if spec.get("has_emissive") and "Emissive" in tset:
            mel.set_material_instance_texture_parameter_value(mi, unreal.Name("EmissiveTex"), tset["Emissive"])
        mel.update_material_instance(mi)
        EH.save_asset(mi)
        mis[spec["slot"]] = mi
    return mis


def _import_glb_folder(src_dir: Path, dest_folder: str, mis: dict[str, object], force: bool, ctx) -> dict[str, object]:
    meshes = {}
    for glb in sorted(src_dir.glob("*.glb")):
        name = glb.stem
        dest = f"{dest_folder}/{name}"
        want_nanite = name in GARAGE_MESHES_NANITE
        if force or not ue.exists(dest) or EH.asset_is_stale(dest, glb, False, PROJ_DIR):
            objs = interchange.import_file(glb, dest_folder, name, lambda g, n=want_nanite: interchange.configure_static(g, n))
            sm = next((o for o in objs if isinstance(o, unreal.StaticMesh)), ue.load(dest))
            if sm is None:
                for path in ue.list_assets(dest_folder):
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

        if want_nanite:
            ns = sm.get_editor_property("nanite_settings")
            ns.set_editor_property("enabled", True)
            sm.set_editor_property("nanite_settings", ns)
        if name in GARAGE_MESHES_COMPLEX_COLLISION:
            ue.static_mesh_editor().set_collision_complexity(sm, unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)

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
    ctx.info(f"garage_setup: imported {len(meshes)} GLBs into {dest_folder}")
    return meshes


def _make_part(mesh, pivot: str | None = None, loc=(0.0, 0.0, 0.0), yaw: float = -90.0, slot: str = "", variant: str = "", cast_shadows: bool = True):
    p = unreal.AshfallVehiclePart()
    p.set_editor_property("mesh", mesh)
    p.set_editor_property("materials", [])
    p.set_editor_property("pivot", unreal.Name(pivot or "None"))
    p.set_editor_property("relative", unreal.Transform(location=unreal.Vector(*loc), rotation=_rot_yaw(yaw), scale=unreal.Vector(1.0, 1.0, 1.0)))
    p.set_editor_property("cast_shadows", cast_shadows)
    p.set_editor_property("module_slot", unreal.Name(slot or "None"))
    p.set_editor_property("variant_id", unreal.Name(variant or "None"))
    return p


def _configure_personal_mule(meshes: dict[str, object], garage_meshes: dict[str, object], director, yard_mule, ctx):
    veh_cls = ue.load_project_class("/Script/Ashfall.AshfallVehicle")
    if veh_cls is None:
        raise RuntimeError("AshfallVehicle class missing")

    chassis_centre = unreal.Vector(0.0, 0.0, 71.0)
    spawn_loc = unreal.Vector(BAY1_MULE_ORIGIN_UE[0], BAY1_MULE_ORIGIN_UE[1], BAY1_MULE_ORIGIN_UE[2] + chassis_centre.z + 10.0)
    pm = ue.spawn(veh_cls, "Vehicle personal_mule", tags=(TAG, "vehicle.personal_mule", "personal_mule"), folder=FOLDER)
    pm.set_actor_location_and_rotation(spawn_loc, _rot_yaw(BAY1_MULE_YAW_UE), False, True)

    sp = pm.set_editor_property
    sp("vehicle_id", "personal_mule")
    sp("display_name", "Personal Yard Mule")
    sp("is_personal_starter", True)
    sp("base_mass", 700.0)
    sp("motor_torque", 1093.75)
    sp("brake_torque", 3000.0)
    sp("max_forward_speed", 7.5)
    sp("max_reverse_speed", 3.75)
    sp("upgraded_forward_speed", 11.25)
    sp("max_steer_angle", 24.0)
    sp("steering_wheel_degrees", 65.0)
    sp("steer_rate", 90.0)
    sp("anti_roll", 4200.0)
    sp("axle_reference", 2.04)
    sp("half_track", 0.69)
    sp("max_exit_speed", 0.35)
    sp("entry_range", 2.8)
    sp("base_range_metres", 240.0)
    sp("upgraded_range_metres", 400.0)
    sp("cell_range_metres", 250.0)
    sp("driving_camera_boom", 550.0)
    sp("allow_rear_dismount", True)
    sp("saved_envelope_centre", unreal.Vector(65.0, 0.0, 0.0))
    sp("saved_envelope_size", unreal.Vector(140.0, 12.0, 140.0))
    sp("journey_envelope_centre", unreal.Vector(-205.0, 1.0, 5.0))
    sp("journey_envelope_size", unreal.Vector(650.0, 28.0, 180.0))

    sp("chassis_centre", chassis_centre)
    sp("chassis_half_size", unreal.Vector(61.0, 152.5, 25.0))
    sp("centre_of_mass", unreal.Vector(0.0, 0.0, 46.0))
    sp("seat_hip", unreal.Transform(location=unreal.Vector(12.0, -8.0, 118.0), rotation=_rot_yaw(0.0), scale=unreal.Vector(1.0, 1.0, 1.0)))
    sp("entry_point", unreal.Vector(175.0, 0.0, 0.0))
    sp("left_exit", unreal.Vector(165.0, 0.0, 0.0))
    sp("right_exit", unreal.Vector(-165.0, 0.0, 0.0))
    sp("rear_exit", unreal.Vector(0.0, -260.0, 0.0))
    sp("camera_focus", unreal.Vector(0.0, 0.0, 120.0))
    sp("pip_mount_local", unreal.Transform(location=unreal.Vector(0.0, -44.0, 106.0), rotation=_rot_yaw(0.0), scale=unreal.Vector(1.0, 1.0, 1.0)))
    sp("has_depot", True)
    sp("depot", unreal.Transform(location=unreal.Vector(*BAY1_MULE_ORIGIN_UE), rotation=_rot_yaw(BAY1_MULE_YAW_UE), scale=unreal.Vector(1.0, 1.0, 1.0)))
    if yard_mule is not None:
        ms = yard_mule.get_editor_property("motor_sound")
        if ms is not None:
            sp("motor_sound", ms)

    pivots = []
    for pname, ploc, haxis, hdeg in (
        ("wheel_0", (72.0, 102.0, 43.0), (0, 0, 0), 0.0),
        ("wheel_1", (-72.0, 102.0, 43.0), (0, 0, 0), 0.0),
        ("wheel_2", (72.0, -102.0, 43.0), (0, 0, 0), 0.0),
        ("wheel_3", (-72.0, -102.0, 43.0), (0, 0, 0), 0.0),
        ("hinge_hood", (0.0, 65.0, 99.0), (1, 0, 0), 74.0),
        ("slide_cassette", (0.0, -75.0, 80.0), (0, -1, 0), 0.0),
    ):
        p = unreal.AshfallVehiclePivot()
        p.set_editor_property("name", unreal.Name(pname))
        p.set_editor_property("rest", unreal.Transform(location=unreal.Vector(*ploc), rotation=_rot_yaw(0.0), scale=unreal.Vector(1, 1, 1)))
        p.set_editor_property("hinge_axis", unreal.Vector(*haxis))
        p.set_editor_property("open_degrees", float(hdeg))
        pivots.append(p)
    sp("pivots", pivots)

    wheels = []
    for idx, (wx, wy) in enumerate(((72.0, 102.0), (-72.0, 102.0), (72.0, -102.0), (-72.0, -102.0))):
        ww = unreal.AshfallVehicleWheel()
        ww.set_editor_property("local", unreal.Vector(wx, wy, 57.0))
        ww.set_editor_property("radius", 40.0)
        ww.set_editor_property("suspension_distance", 28.0)
        ww.set_editor_property("spring", 18000.0)
        ww.set_editor_property("damper", 2200.0)
        ww.set_editor_property("target_position", 0.5)
        ww.set_editor_property("forward_grip", 1.6)
        ww.set_editor_property("side_grip", 1.8)
        ww.set_editor_property("wheel_pivot", unreal.Name(f"wheel_{idx}"))
        wheels.append(ww)
    sp("wheels", wheels)

    sp("parts", [
        _make_part(meshes["SM_Mule_ChassisBase"]),
        _make_part(meshes["SM_Mule_NoseHood"], pivot="hinge_hood"),
    ])

    catalog = [
        _make_part(meshes["SM_Mule_Wheel_Stock"], pivot="wheel_0", slot="wheel_fl", variant="stock"),
        _make_part(meshes["SM_Mule_Wheel_AllTerrain"], pivot="wheel_0", slot="wheel_fl", variant="allterrain"),
        _make_part(meshes["SM_Mule_Wheel_Stock"], pivot="wheel_1", slot="wheel_fr", variant="stock"),
        _make_part(meshes["SM_Mule_Wheel_AllTerrain"], pivot="wheel_1", slot="wheel_fr", variant="allterrain"),
        _make_part(meshes["SM_Mule_Wheel_Stock"], pivot="wheel_2", slot="wheel_rl", variant="stock"),
        _make_part(meshes["SM_Mule_Wheel_AllTerrain"], pivot="wheel_2", slot="wheel_rl", variant="allterrain"),
        _make_part(meshes["SM_Mule_Wheel_Stock"], pivot="wheel_3", slot="wheel_rr", variant="stock"),
        _make_part(meshes["SM_Mule_Wheel_AllTerrain"], pivot="wheel_3", slot="wheel_rr", variant="allterrain"),
        _make_part(meshes["SM_Mule_Controller_Burned"], slot="engine", variant="burned"),
        _make_part(meshes["SM_Mule_Controller_Stock"], slot="engine", variant="stock"),
        _make_part(meshes["SM_Mule_Controller_Tuned"], slot="engine", variant="tuned"),
        _make_part(meshes["SM_Mule_PowerCassette_Standard"], pivot="slide_cassette", slot="power_cell", variant="standard"),
        _make_part(meshes["SM_Mule_PowerCassette_HighCap"], pivot="slide_cassette", slot="power_cell", variant="high_cap"),
        _make_part(meshes["SM_Mule_Bed_Flatbed"], slot="bed", variant="flatbed"),
        _make_part(meshes["SM_Mule_Bed_Seating"], slot="bed", variant="seating"),
        _make_part(meshes["SM_Mule_Bed_HeavyRack"], slot="bed", variant="heavy_rack"),
        _make_part(meshes["SM_Mule_ArmorKit"], slot="armor", variant="scrap_armor"),
        _make_part(meshes["SM_Mule_WeaponMount"], slot="weapon_mount", variant="pintle_pulse"),
        _make_part(meshes["SM_Mule_LuggageRack"], slot="luggage_rack", variant="expedition_rack"),
        _make_part(meshes["SM_Mule_PipBracket"], slot="pip_mount", variant="pip_bracket"),
        _make_part(garage_meshes["SM_Garage_JackStand"], loc=(60.0, 96.0, 0.0), yaw=0.0, slot="jack_stands", variant="active", cast_shadows=False),
        _make_part(garage_meshes["SM_Garage_JackStand"], loc=(-60.0, -96.0, 0.0), yaw=0.0, slot="jack_stands", variant="active", cast_shadows=False),
    ]
    sp("modular_catalog_parts", catalog)
    pm.modify()

    if yard_mule is not None:
        yard_mule.set_editor_property("pip_mount_local", unreal.Transform(location=unreal.Vector(0.0, -44.0, 106.0), rotation=_rot_yaw(0.0), scale=unreal.Vector(1, 1, 1)))
        ym_cat = list(yard_mule.get_editor_property("modular_catalog_parts") or [])
        ym_cat = [p for p in ym_cat if str(p.get_editor_property("module_slot")) != "pip_mount"]
        ym_cat.append(_make_part(meshes["SM_Mule_PipBracket"], slot="pip_mount", variant="pip_bracket"))
        yard_mule.set_editor_property("modular_catalog_parts", ym_cat)
        yard_mule.modify()

    if director is not None:
        director.set_editor_property("personal_mule", pm)
        director.set_editor_property("garage_bay1_center", unreal.Vector(*BAY1_MULE_ORIGIN_UE))
        director.modify()

    ctx.info(f"garage_setup: spawned personal_mule at {spawn_loc} and wired AshfallVehicleDirector")
    return pm


def run(ctx, opts, scene=None):
    del scene
    if unreal is None:
        raise RuntimeError("garage_setup.run requires Unreal Editor Python")

    force = bool(getattr(opts, "force", False))
    tex_map = _import_textures(ctx, force)
    mis = _build_material_instances(tex_map)
    garage_meshes = _import_glb_folder(SRC_GARAGE_DIR, DEST_GARAGE, mis, force, ctx)
    mule_meshes = _import_glb_folder(SRC_MULE_DIR, DEST_MULE, mis, force, ctx)

    ue.open_or_create_level(paths.MAP_WARD)

    # Idempotent purge of prior East Gate garage pass + stale crew/personal_mule
    crew_tags = {"person.npc_kess", "npc.npc_kess", "personal_mule", "vehicle.personal_mule"} | {f"person.{c[0]}" for c in GARAGE_CREW_ACTORS}
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG) or any(a.actor_has_tag(t) for t in crew_tags)]
    if victims:
        ue.actors().destroy_actors(victims)

    director = None
    yard_mule = None
    for a in ue.all_actors():
        cname = a.get_class().get_name()
        if cname == "AshfallVehicleDirector":
            director = a
        elif cname == "AshfallVehicle" and str(a.get_editor_property("vehicle_id")) == "yard_mule":
            yard_mule = a

    # 1) Main structures
    for mesh_key, loc, yaw, scl, has_col in STRUCTURES:
        sm = garage_meshes.get(mesh_key) or mule_meshes.get(mesh_key)
        if sm is None:
            raise RuntimeError(f"Missing mesh {mesh_key}")
        act = ue.spawn(unreal.StaticMeshActor, f"Garage_{mesh_key}_{int(loc[0])}_{int(loc[1])}", tags=(TAG,), folder=FOLDER)
        smc = act.get_editor_property("static_mesh_component")
        smc.set_static_mesh(sm)
        smc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
        smc.set_collision_profile_name(unreal.Name("BlockAll" if has_col else "NoCollision"))
        smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS" if has_col else "NO_COLLISION"))
        smc.set_cast_shadow(True)
        act.set_actor_location_and_rotation(unreal.Vector(*loc), _rot_yaw(yaw), False, True)
        act.set_actor_scale3d(unreal.Vector(*scl))
        act.modify()

    # 2) ISM Prop Batches with MaxDrawDistance culling
    ism_holder = ue.spawn(unreal.Actor, "Ashfall_Garage_Props_ISM", tags=(TAG,), folder=FOLDER)
    ism_holder.set_actor_location(unreal.Vector(0.0, 0.0, 0.0), False, False)
    adder = ue.ComponentAdder(ism_holder)

    total_ism_instances = 0
    for mesh_key, max_draw, has_col, placements in ISM_PROP_BATCHES:
        sm = garage_meshes[mesh_key]
        ismc = adder.add(unreal.InstancedStaticMeshComponent, f"ISM_{mesh_key}")
        ismc.set_static_mesh(sm)
        ismc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
        ismc.set_collision_profile_name(unreal.Name("BlockAll" if has_col else "NoCollision"))
        ismc.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS" if has_col else "NO_COLLISION"))
        ue.try_set(ismc, "ld_max_draw_distance", float(max_draw), ctx)
        tfs = [
            unreal.Transform(location=unreal.Vector(px, py, pz), rotation=_rot_yaw(pyaw), scale=unreal.Vector(1.0, 1.0, 1.0))
            for px, py, pz, pyaw in placements
        ]
        ismc.add_instances(tfs, False, True)
        total_ism_instances += len(tfs)
    ism_holder.modify()

    # 3) Niagara welding sparks (Bay 2 & Fab Stall 2)
    ns_sparks = ue.load(NIAGARA_SPARKS)
    if ns_sparks is not None:
        for lbl, spos in (("Garage_WeldSparks_Bay2", (-5740.0, -1480.0, 95.0)), ("Garage_WeldSparks_Stall2", (-6950.0, -240.0, 92.0))):
            na = ue.spawn(unreal.NiagaraActor, lbl, tags=(TAG,), folder=FOLDER)
            na.set_actor_location(unreal.Vector(*spos), False, False)
            nc = na.get_editor_property("niagara_component")
            if nc is not None:
                nc.set_asset(ns_sparks)
            na.modify()

    # 4) Industrial Practical Lights
    for lname, lpos, lcol, intensity, radius, max_draw, shadow in GARAGE_LIGHTS:
        la = ue.spawn(unreal.PointLight, lname, tags=(TAG,), folder=FOLDER)
        la.set_actor_location(unreal.Vector(*lpos), False, False)
        plc = la.get_component_by_class(unreal.PointLightComponent)
        if plc is not None:
            plc.set_mobility(ue.enum_value("ComponentMobility", "MOVABLE"))
            plc.set_intensity(float(intensity))
            plc.set_light_color(unreal.LinearColor(*lcol, 1.0), True)
            ue.try_set(plc, "attenuation_radius", float(radius), ctx)
            ue.try_set(plc, "source_radius", 26.0, ctx)
            ue.try_set(plc, "cast_shadows", bool(shadow), ctx)
            ue.try_set(plc, "max_draw_distance", float(max_draw), ctx)
        la.modify()

    # 5) Bounded Garage Interior PostProcessVolume & AudioVolume
    ppv = ue.spawn(unreal.PostProcessVolume, "Garage_Interior_PostProcess", tags=(TAG,), folder=FOLDER)
    ppv.set_actor_location(unreal.Vector(-5520.0, -1560.0, 260.0), False, False)
    sky_lib = getattr(unreal, "AshfallSkyLumenLibrary", None)
    if sky_lib is not None:
        sky_lib.ensure_box_volume_brush(ppv, 680.0, 820.0, 260.0)
        sky_lib.configure_interior_post_process(ppv, 1.8, 110.0, -0.35, 2.2, 0.25, 0.35, 1.15, 0.28)
    ppv.modify()

    av = ue.spawn(unreal.AudioVolume, "Garage_Interior_AudioVolume", tags=(TAG,), folder=FOLDER)
    av.set_actor_location(unreal.Vector(-5520.0, -1560.0, 260.0), False, False)
    reverb = ue.load(REVERB_ASSET)
    ms_builder = getattr(unreal, "AshfallMetaSoundBuilder", None)
    if reverb is not None and ms_builder is not None:
        ms_builder.configure_audio_volume_box(av, unreal.Vector(-5520.0, -1560.0, 260.0), unreal.Vector(680.0, 820.0, 260.0), reverb, 0.42, 0.45, 0.35, 2800.0, 10.0)
    av.modify()

    # 6) Personal Starter Mule in Bay 1 + Pip Hardpoint upgrade on yard_mule
    _configure_personal_mule(mule_meshes, garage_meshes, director, yard_mule, ctx)

    # 7) Interactive Garage Terminal & Workbenches
    term_cls = ue.load_project_class("/Script/Ashfall.AshfallGarageBayTerminal")
    if term_cls is not None:
        term = ue.spawn(term_cls, "Garage_Bay1_Terminal", tags=(TAG,), folder=FOLDER)
        term.set_actor_location_and_rotation(unreal.Vector(-6120.0, -820.0, 0.0), _rot_yaw(180.0), False, True)
        if director is not None:
            term.set_editor_property("director", director)
        vis = ue.ComponentAdder(term).add(unreal.StaticMeshComponent, "TerminalMesh")
        vis.set_static_mesh(garage_meshes["SM_Garage_BayTerminal"])
        vis.set_collision_profile_name(unreal.Name("BlockAll"))
        term.modify()

    wb_cls = ue.load_project_class("/Script/Ashfall.AshfallGarageWorkbench")
    if wb_cls is not None:
        for lbl, wloc in (("Garage_Workbench_Bay3", (-5480.0, -2060.0, 12.0)), ("Garage_Workbench_FabStall2", (-6960.0, -250.0, 0.0))):
            wb = ue.spawn(wb_cls, lbl, tags=(TAG,), folder=FOLDER)
            wb.set_actor_location(unreal.Vector(*wloc), False, True)
            wb.set_editor_property("station_id", "station_garage_bench")
            wb.modify()

    # 8) Kess NPC + 5 Active Garage Crew
    npc_cls = ue.load_project_class("/Script/Ashfall.AshfallNpc")
    person_cls = ue.load_project_class("/Script/Ashfall.AshfallPerson")
    kess_sk = ue.load(paths.character_mesh_path("mira"))
    crew_sk = ue.load(paths.character_mesh_path("rodin_yard_mechanic"))
    if npc_cls is not None:
        kess = ue.spawn(npc_cls, "Garage_NPC_Kess", tags=(TAG, "ashfall.people", "person.npc_kess", "npc.npc_kess"), folder=FOLDER)
        kess.set_editor_property("person_id", "npc_kess")
        kess.set_editor_property("character_id", unreal.Name("mira"))
        kess.set_editor_property("npc_id", unreal.Name("npc_kess"))
        kess.set_editor_property("variant", unreal.Name("modular"))
        kess.set_editor_property("counts_for_city_visit", True)
        kess.set_actor_location_and_rotation(unreal.Vector(-6250.0, -780.0, 88.0), _rot_yaw(110.0), False, True)
        kcomp = kess.get_editor_property("mesh")
        if kcomp is not None and kess_sk is not None:
            ue.call(kcomp, ("set_skeletal_mesh_asset", "set_skinned_asset_and_update"), kess_sk)
        kess.modify()

    if person_cls is not None:
        for cid, loc, cyaw in GARAGE_CREW_ACTORS:
            crew = ue.spawn(person_cls, f"Garage_Crew_{cid}", tags=(TAG, "ashfall.people", f"person.{cid}"), folder=FOLDER)
            crew.set_editor_property("person_id", cid)
            crew.set_editor_property("character_id", unreal.Name("rodin_yard_mechanic"))
            crew.set_editor_property("variant", unreal.Name("modular"))
            crew.set_actor_location_and_rotation(unreal.Vector(loc[0], loc[1], loc[2] + 88.0), _rot_yaw(cyaw), False, True)
            ccomp = crew.get_editor_property("mesh")
            if ccomp is not None and crew_sk is not None:
                ue.call(ccomp, ("set_skeletal_mesh_asset", "set_skinned_asset_and_update"), crew_sk)
            crew.modify()

    # 9) 12 Industrial Smart Slot Anchors
    slot_cls = ue.load_project_class("/Script/Ashfall.AshfallSmartSlotActor")
    spawned_slots = 0
    activity_py = {
        "WeldStation": "WELD_STATION",
        "UnderVehicleWork": "UNDER_VEHICLE_WORK",
        "EngineDiagnose": "ENGINE_DIAGNOSE",
        "CargoLoad": "CARGO_LOAD",
        "BenchFabricate": "BENCH_FABRICATE",
    }
    if slot_cls is not None:
        for idx, (act_name, sx, sy, sz, syaw, sdur) in enumerate(INDUSTRIAL_SMART_SLOTS):
            sa = ue.spawn(slot_cls, f"Garage_SmartSlot_{act_name}_{idx:02d}", tags=(TAG, SMART_SLOT_TAG), folder=FOLDER)
            sa.set_actor_location_and_rotation(unreal.Vector(sx, sy, sz), _rot_yaw(syaw), False, True)
            ue.try_set(sa, "activity", ue.enum_value("AshfallSmartActivity", activity_py.get(act_name, "NONE"), act_name), ctx)
            ue.try_set(sa, "facing_yaw_unreal", float(syaw), ctx)
            ue.try_set(sa, "interaction_duration_seconds", float(sdur), ctx)
            ue.try_set(sa, "weather_priority", 1.8 if sz > 0 else 1.2, ctx)
            ue.try_set(sa, "look_distance_cm", 140.0, ctx)
            ue.try_set(sa, "district", "EastGateGarage", ctx)
            sa.modify()
            spawned_slots += 1

    ue.save_level()
    report = {
        "structures": len(STRUCTURES),
        "ismInstances": total_ism_instances,
        "lights": len(GARAGE_LIGHTS),
        "smartSlots": spawned_slots,
        "crewCount": 1 + len(GARAGE_CREW_ACTORS),
        "personalMuleBay1": BAY1_MULE_ORIGIN_UE,
        "garageShell": GARAGE_SHELL_POS_UE,
    }
    ctx.write_json("garage-setup-report.json", report)
    ctx.info(f"garage_setup complete: {report}")
    return report
