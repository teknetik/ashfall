"""Step `metahuman-probe`: Stage 1 headless probe for MetaHuman + PolyWear packs on UE 5.9 Linux.

1. Imports oa_cyberpunkoutfit01.mhpkg & oa_urbanoutfitset.mhpkg via UMetaHumanPackageFactory.
2. Imports SurvivalOutfits01 FBXs + 2K-capped PBR textures onto the MetaHuman base skeleton.
3. Duplicates built-in Bruce & Ada MetaHuman presets and probes offline assembly/rig/texture state.
4. Writes metahuman-probe.json into the run directory.
"""
import json
from pathlib import Path

import unreal

from . import paths, ue


SOURCE_FAB = paths.PROJECT_DIR / "SourceArt" / "Fab" / "PolyWear"
MHPKG_DIR = SOURCE_FAB / "mhpkg"
SURVIVAL_DIR = SOURCE_FAB / "SurvivalOutfits01" / "Survival_Outfits01"

MH_ROOT = "/Game/Ashfall/MetaHumans"
OUTFITS_DEST = MH_ROOT + "/Outfits"
SURVIVAL_DEST = OUTFITS_DEST + "/Survival01"
SURVIVAL_TEX_DEST = SURVIVAL_DEST + "/Textures"
SURVIVAL_MAT_DEST = SURVIVAL_DEST + "/Materials"
CHARS_DEST = MH_ROOT + "/Characters"
ASSEMBLED_DEST = MH_ROOT + "/Assembled"
COMMON_DEST = MH_ROOT + "/Common"


def _import_mhpkg(mhpkg_path: Path, dest_path: str) -> list[str]:
    task = unreal.AssetImportTask()
    task.filename = str(mhpkg_path)
    task.destination_path = dest_path
    task.automated = True
    task.replace_existing = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return [str(p) for p in (task.imported_object_paths or [])]


def _ad_object_path(ad) -> str:
    if hasattr(ad, "get_soft_object_path"):
        return str(ad.get_soft_object_path())
    return f"{ad.package_name}.{ad.asset_name}"


def _find_assets_under(package_paths: list[str]) -> list[dict]:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    found = []
    for base in package_paths:
        assets = reg.get_assets_by_path(base, recursive=True) or []
        for ad in assets:
            found.append({
                "package": str(ad.package_name),
                "objectPath": _ad_object_path(ad),
                "class": str(ad.asset_class_path.asset_name),
            })
    return found


def _find_metahuman_skeleton(imported_assets: list[dict]) -> tuple[unreal.Skeleton | None, str]:
    candidates = []
    for item in imported_assets:
        if item["class"] == "Skeleton" and "metahuman_base_skel" in item["package"].lower():
            candidates.append(item["objectPath"])
    candidates.extend([
        "/Game/Ashfall/MetaHumans/Outfits/CyberpunkOutfit01/Meshes/metahuman_base_skel.metahuman_base_skel",
        "/Game/Outfits/CyberpunkOutfit01/CyberpunkOutfit01/Meshes/metahuman_base_skel.metahuman_base_skel",
        "/Game/Ashfall/MetaHumans/Outfits/UrbanOutfitSet/Meshes/metahuman_base_skel.metahuman_base_skel",
        "/Game/Outfits/UrbanOutfitSet/UrbanOutfitSet/Meshes/metahuman_base_skel.metahuman_base_skel",
        "/MetaHumanCharacter/Optional/Body/FixedCompatibility/metahuman_base_skel.metahuman_base_skel",
    ])
    for obj_path in candidates:
        skel = unreal.load_asset(obj_path)
        if isinstance(skel, unreal.Skeleton):
            return skel, obj_path

    # Broad fallback search across AssetRegistry
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for base in ("/Game", "/MetaHumanCharacter"):
        for ad in reg.get_assets_by_path(base, recursive=True) or []:
            if str(ad.asset_class_path.asset_name) == "Skeleton" and "metahuman_base_skel" in str(ad.package_name).lower():
                skel = ad.get_asset()
                if isinstance(skel, unreal.Skeleton):
                    return skel, _ad_object_path(ad)
    return None, ""


def _import_texture(src: Path, dest_pkg_dir: str, asset_name: str, is_normal: bool = False, is_linear: bool = False):
    pkg = f"{dest_pkg_dir}/{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(pkg):
        tex = unreal.load_asset(pkg)
        if isinstance(tex, unreal.Texture2D):
            return tex
    task = unreal.AssetImportTask()
    task.filename = str(src)
    task.destination_path = dest_pkg_dir
    task.destination_name = asset_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.load_asset(pkg)
    if isinstance(tex, unreal.Texture2D):
        tex.set_editor_property("max_texture_size", 2048)
        if is_normal:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
        elif is_linear:
            tex.set_editor_property("srgb", False)
        else:
            tex.set_editor_property("srgb", True)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
    return tex


def _create_cloth_mi(name: str, base_tex, normal_tex, orm_tex):
    mat_pkg = f"{SURVIVAL_MAT_DEST}/{name}"
    master = unreal.load_asset("/Game/Ashfall/Characters/Materials/M_AshfallClothing.M_AshfallClothing")
    if master is None:
        return None
    if unreal.EditorAssetLibrary.does_asset_exist(mat_pkg):
        mi = unreal.load_asset(mat_pkg)
    else:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        mi = tools.create_asset(name, SURVIVAL_MAT_DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mi is None:
        return None
    mi.set_editor_property("parent", master)
    mel = unreal.MaterialEditingLibrary
    if base_tex:
        mel.set_material_instance_texture_parameter_value(mi, "BaseColorTex", base_tex)
    if normal_tex:
        mel.set_material_instance_texture_parameter_value(mi, "NormalTex", normal_tex)
    if orm_tex:
        mel.set_material_instance_texture_parameter_value(mi, "RoughnessTex", orm_tex)
    mel.set_material_instance_scalar_parameter_value(mi, "UseORM", 1.0)
    mel.set_material_instance_scalar_parameter_value(mi, "TintStrength", 0.0)
    mel.set_material_instance_scalar_parameter_value(mi, "AlbedoFlatten", 0.0)
    mel.set_material_instance_scalar_parameter_value(mi, "NormalScale", 1.0)
    mel.set_material_instance_scalar_parameter_value(mi, "RoughnessBias", 0.0)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    return mi


def _import_survival_fbx(fbx_path: Path, skel: unreal.Skeleton | None, mi_override, ctx):
    asset_name = fbx_path.stem
    pkg = f"{SURVIVAL_DEST}/{asset_name}"
    if not unreal.EditorAssetLibrary.does_directory_exist(SURVIVAL_DEST):
        unreal.EditorAssetLibrary.make_directory(SURVIVAL_DEST)

    source = unreal.InterchangeManager.create_source_data(str(fbx_path))
    stack = list(unreal.InterchangeProjectSettingsScript.get_pipeline_stack_from_source_data(False, source))
    generic = next((p for p in stack if isinstance(p, unreal.InterchangeGenericAssetsPipeline)), None)
    if generic is None:
        raise RuntimeError(f"No InterchangeGenericAssetsPipeline for {fbx_path}")

    generic.set_editor_property("use_source_name_for_asset", False)
    generic.set_editor_property("scene_name_sub_folder", False)
    generic.set_editor_property("asset_type_sub_folders", False)
    generic.set_editor_property("asset_name", asset_name)

    common = generic.get_editor_property("common_meshes_properties")
    common.set_editor_property("force_all_mesh_as_type", ue.enum_value("InterchangeForceMeshType", "IFMT_SKELETAL_MESH"))
    common.set_editor_property("import_lods", False)
    common.set_editor_property("keep_sections_separate", True)
    common.set_editor_property("recompute_normals", False)
    common.set_editor_property("recompute_tangents", True)

    common_sk = generic.get_editor_property("common_skeletal_meshes_and_animations_properties")
    common_sk.set_editor_property("import_only_animations", False)
    common_sk.set_editor_property("try_auto_select_skeleton", False)
    if skel is not None:
        try:
            common_sk.set_editor_property("skeleton", skel)
        except Exception:
            common_sk.set_editor_property("skeleton", unreal.SoftObjectPath(skel.get_path_name()))

    mesh_pipe = generic.get_editor_property("mesh_pipeline")
    mesh_pipe.set_editor_property("import_static_meshes", False)
    mesh_pipe.set_editor_property("import_skeletal_meshes", True)
    ue.try_set(mesh_pipe, "import_morph_targets", True, ctx)
    ue.try_set(mesh_pipe, "merge_morph_targets_with_same_name", True, ctx)
    ue.try_set(mesh_pipe, "update_skeleton_reference_pose", False, ctx)
    mesh_pipe.set_editor_property("create_physics_asset", False)

    mat_pipe = generic.get_editor_property("material_pipeline")
    mat_pipe.set_editor_property("import_materials", False)
    tex_pipe = mat_pipe.get_editor_property("texture_pipeline")
    if tex_pipe is not None:
        tex_pipe.set_editor_property("import_textures", False)

    anim_pipe = generic.get_editor_property("animation_pipeline")
    if anim_pipe is not None:
        anim_pipe.set_editor_property("import_animations", False)

    override = unreal.InterchangePipelineStackOverride()
    for p in stack:
        override.add_pipeline(p)

    params = unreal.ImportAssetParameters()
    params.set_editor_property("is_automated", True)
    params.set_editor_property("replace_existing", True)
    params.set_editor_property("destination_name", asset_name)
    params.set_editor_property("override_pipelines", override.get_editor_property("override_pipelines"))

    manager = unreal.InterchangeManager.get_interchange_manager_scripted()
    manager.import_asset(SURVIVAL_DEST, source, params)

    mesh = unreal.load_asset(pkg)
    info = {"name": asset_name, "package": pkg, "loaded": mesh is not None}
    if isinstance(mesh, unreal.SkeletalMesh):
        if mi_override is not None:
            mats = list(mesh.get_editor_property("materials"))
            for m in mats:
                m.set_editor_property("material_interface", mi_override)
            mesh.set_editor_property("materials", mats)
        mesh_skel = mesh.get_editor_property("skeleton")
        info["skeleton"] = str(mesh_skel.get_path_name()) if mesh_skel else None
        try:
            info["bones"] = len(mesh.get_ref_skeleton().get_bone_names())
        except Exception:
            info["bones"] = None
        try:
            skel_sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
            info["lods"] = int(skel_sub.get_lod_count(mesh))
        except Exception:
            info["lods"] = None
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return info


def _import_survival_pack(skel: unreal.Skeleton | None, ctx) -> list[dict]:
    fbx_dir = SURVIVAL_DIR / "Clothes_FBXs"
    tex_root = SURVIVAL_DIR / "Textures"
    if not fbx_dir.exists():
        return []

    tex_map = {
        "Sk_Backpack": ("Backpack_Textures", "T_Backpack_BaseColor.png", "T_Backpack_Normal.png", "T_Backpack_OcclusionRoughnessMetallic.png"),
        "Sk_Boots": ("Boots1_Textures", "T_Boots_BaseColor.png", "T_Boots_Normal.png", "T_Boots_OcclusionRoughnessMetallic.png"),
        "Sk_Hoodie": ("Hoodie_Textures", "T_Hoodie_BaseColor.png", "T_Hoodie_Normal.png", "T_Hoodie_OcclusionRoughnessMetallic.png"),
        "Sk_Jacket": ("Jacket_Textures", "T_Jacket_BaseColor.png", "T_Jacket_Normal.png", "T_Jacket_OcclusionRoughnessMetallic.png"),
        "Sk_Pants1": ("Pants1_Textures", "T_Pants1_BaseColor.png", "T_Pants1_Normal.png", "T_Pants1_OcclusionRoughnessMetallic.png"),
        "Sk_Pants2": ("Pants2_Textures", "T_Pants2_BaseColor.png", "T_Pants2_Normal.png", "T_Pants2_OcclusionRoughnessMetallic.png"),
        "Sk_Puffer": ("Puffer_Textures", "T_Puffer_BaseColor.png", "T_Puffer_Normal.png", "T_Puffer_OcclusionRoughnessMetallic.png"),
        "Sk_Scarf": ("Scarf_Textures", "T_Scarf_BaseColor.png", "T_Scarf_Normal.png", "T_Scarf_OcclusionRoughnessMetallic.png"),
        "Sk_Shirt": ("Shirt_Textures", "T_Shirt_BaseColor.png", "T_Shirt_Normal.png", "T_Shirt_OcclusionRoughnessMetallic.png"),
    }

    results = []
    for fbx_path in sorted(fbx_dir.glob("*.fbx")):
        stem = fbx_path.stem
        pkg = f"{SURVIVAL_DEST}/{stem}"
        if unreal.EditorAssetLibrary.does_asset_exist(pkg):
            mesh = unreal.load_asset(pkg)
            mesh_skel = mesh.get_editor_property("skeleton") if isinstance(mesh, unreal.SkeletalMesh) else None
            results.append({
                "name": stem,
                "package": pkg,
                "loaded": mesh is not None,
                "cached": True,
                "skeleton": str(mesh_skel.get_path_name()) if mesh_skel else None,
            })
            continue
        mi = None
        if stem in tex_map:
            sub, d_name, n_name, orm_name = tex_map[stem]
            sub_dir = tex_root / sub
            d_tex = _import_texture(sub_dir / d_name, SURVIVAL_TEX_DEST, Path(d_name).stem) if (sub_dir / d_name).exists() else None
            n_tex = _import_texture(sub_dir / n_name, SURVIVAL_TEX_DEST, Path(n_name).stem, is_normal=True) if (sub_dir / n_name).exists() else None
            o_tex = _import_texture(sub_dir / orm_name, SURVIVAL_TEX_DEST, Path(orm_name).stem, is_linear=True) if (sub_dir / orm_name).exists() else None
            mi = _create_cloth_mi(f"MI_PolyWear_{stem}", d_tex, n_tex, o_tex)
        results.append(_import_survival_fbx(fbx_path, skel, mi, ctx))
    return results


def _dup_preset(src_pkg: str, dst_pkg: str):
    if unreal.EditorAssetLibrary.does_asset_exist(dst_pkg):
        unreal.EditorAssetLibrary.delete_asset(dst_pkg)
    ok = unreal.EditorAssetLibrary.duplicate_asset(src_pkg, dst_pkg)
    return unreal.load_asset(dst_pkg) if ok else None


def _probe_metahuman_assembly(imported_assets: list[dict]) -> dict:
    report = {}
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    report["subsystemMethods"] = [m for m in dir(sub) if not m.startswith("_")]

    male = _dup_preset("/MetaHumanCharacter/Optional/Presets/Bruce", f"{CHARS_DEST}/MHC_Pilot_Male")
    female = _dup_preset("/MetaHumanCharacter/Optional/Presets/Ada", f"{CHARS_DEST}/MHC_Pilot_Female")
    report["duplicatedPresets"] = {"male": male is not None, "female": female is not None}
    if male is None:
        return report

    # Find WardrobeItem assets from imported .mhpkg outfits + built-in hair/beard
    wi_candidates = [a["objectPath"] for a in imported_assets if "WI_" in a["package"] or "WardrobeItem" in a["class"]]
    report["discoveredWardrobeItems"] = wi_candidates

    outfit_wi = None
    for path in wi_candidates:
        obj = unreal.load_asset(path)
        if obj is not None:
            outfit_wi = obj
            report["selectedOutfitWI"] = path
            break

    hair_wi = unreal.load_asset("/MetaHumanCharacter/Optional/Grooms/Bindings/Hair/WI_Hair_M_Short_SidePart.WI_Hair_M_Short_SidePart")
    if hair_wi is None:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        for ad in reg.get_assets_by_path("/MetaHumanCharacter/Optional/Grooms/Bindings/Hair", recursive=True) or []:
            hair_wi = ad.get_asset()
            if hair_wi is not None:
                report["selectedHairWI"] = _ad_object_path(ad)
                break
    else:
        report["selectedHairWI"] = "/MetaHumanCharacter/Optional/Grooms/Bindings/Hair/WI_Hair_M_Short_SidePart.WI_Hair_M_Short_SidePart"

    beard_wi = None
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for ad in reg.get_assets_by_path("/MetaHumanCharacter/Optional/Grooms/Bindings/Beards", recursive=True) or []:
        beard_wi = ad.get_asset()
        if beard_wi is not None:
            report["selectedBeardWI"] = _ad_object_path(ad)
            break

    if not sub.try_add_object_to_edit(male):
        report["editError"] = "try_add_object_to_edit failed"
        return report

    try:
        report["initialRigState"] = str(sub.get_rigging_state(male)) if hasattr(sub, "get_rigging_state") else "not_exposed_to_python"
        report["initialHasFaceDna"] = bool(male.has_face_dna()) if hasattr(male, "has_face_dna") else None
        report["initialHasHighResTextures"] = bool(male.get_editor_property("has_high_resolution_textures")) if hasattr(male, "has_high_resolution_textures") else None
        report["initialHasSynthesizedTextures"] = bool(male.has_synthesized_textures()) if hasattr(male, "has_synthesized_textures") else None
        report["initialCanBuild"] = bool(sub.can_build_meta_human(male, True))

        if outfit_wi is not None:
            key = male.internal_collection.try_add_item_from_wardrobe_item("Outfits", outfit_wi)
            report["outfitAddedKey"] = str(key) if key else None
            if key:
                sel = unreal.MetaHumanPipelineSlotSelection(slot_name="Outfits", selected_item=key)
                report["outfitSelected"] = bool(male.internal_collection.default_instance.try_add_slot_selection(sel))

        if hair_wi is not None:
            key = male.internal_collection.try_add_item_from_wardrobe_item("Hair", hair_wi)
            if key:
                sel = unreal.MetaHumanPipelineSlotSelection(slot_name="Hair", selected_item=key)
                report["hairSelected"] = bool(male.internal_collection.default_instance.try_add_slot_selection(sel))

        if beard_wi is not None:
            key = male.internal_collection.try_add_item_from_wardrobe_item("Beard", beard_wi)
            if key:
                sel = unreal.MetaHumanPipelineSlotSelection(slot_name="Beard", selected_item=key)
                report["beardSelected"] = bool(male.internal_collection.default_instance.try_add_slot_selection(sel))

        try:
            sub.assemble_for_preview(character=male)
            report["assembleForPreviewOk"] = True
        except Exception as exc:
            report["assembleForPreviewOk"] = False
            report["assembleForPreviewErr"] = str(exc)

        can_build = bool(sub.can_build_meta_human(male, True))
        report["canBuildAfterSlotAttach"] = can_build

        if can_build:
            build_params = unreal.MetaHumanCharacterEditorBuildParameters()
            build_params.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
            build_params.pipeline_quality = unreal.MetaHumanQualityLevel.MEDIUM
            build_params.absolute_build_path = ASSEMBLED_DEST
            build_params.common_folder_path = COMMON_DEST
            build_params.enable_wardrobe_item_validation = False
            sub.build_meta_human(character=male, params=build_params)
            report["buildMetaHumanCalled"] = True
            report["assembledAssets"] = _find_assets_under([ASSEMBLED_DEST, COMMON_DEST])
        else:
            report["buildMetaHumanCalled"] = False
    finally:
        if sub.is_object_added_for_editing(male):
            sub.remove_object_to_edit(male)
        unreal.EditorAssetLibrary.save_loaded_asset(male)

    return report


def run(ctx, opts, scene=None):
    ctx.info("metahuman-probe: starting PolyWear + MetaHuman probe")
    out = {}

    mhpkg_imported = {}
    if not unreal.EditorAssetLibrary.does_asset_exist(OUTFITS_DEST + "/OA_CyberpunkOutfit01") or not unreal.EditorAssetLibrary.does_asset_exist(OUTFITS_DEST + "/OA_UrbanOutfitSet"):
        for p in sorted(MHPKG_DIR.glob("*.mhpkg")):
            ctx.info(f"Importing mhpkg: {p.name}")
            mhpkg_imported[p.name] = _import_mhpkg(p, OUTFITS_DEST)
    else:
        mhpkg_imported["cached"] = True
    out["mhpkgImportTasks"] = mhpkg_imported

    discovered = _find_assets_under([OUTFITS_DEST, "/Game/Outfits"])
    out["discoveredOutfitAssetsCount"] = len(discovered)
    out["discoveredOutfitAssets"] = discovered

    skel, skel_path = _find_metahuman_skeleton(discovered)
    out["metahumanBaseSkeleton"] = skel_path
    ctx.info(f"Resolved MetaHuman base skeleton: {skel_path or 'NONE'}")

    out["survivalOutfits01"] = _import_survival_pack(skel, ctx)
    out["pilotProbe"] = _probe_metahuman_assembly(discovered)

    report_path = Path(ctx.run_dir) / "metahuman-probe.json"
    report_path.write_text(json.dumps(out, indent=2) + "\n")
    ctx.info(f"Wrote probe report -> {report_path}")
    return {"report": str(report_path), "outfitAssets": len(discovered), "survivalImported": len(out["survivalOutfits01"])}
