"""Step `metahuman-pilot`: Stage 2A pilot assembly of MHC_Pilot_Male and female EOS auth check.

Supports 3 modes:
  --only-slice : Configure Hair/Beard/Outfits + color-mask tints on MHC_Pilot_Male and save (no build_meta_human).
  --limit 1    : Clamp pipeline texture bake resolutions (<=2048 face, <=1024 body) in memory,
                 build MHC_Pilot_Male via OPTIMIZED/MEDIUM pipeline (requires --rhi for TextureGraph),
                 and inventory output.
  --force      : Test headless Epic EOS cached auth on MHC_Pilot_Female (Ada preset; rig/download check only).
"""
import json
from pathlib import Path

import unreal


CHARS_DEST = "/Game/Ashfall/MetaHumans/Characters"
ASSEMBLED_DEST = "/Game/Ashfall/MetaHumans/Assembled"
COMMON_DEST = "/Game/Ashfall/MetaHumans/Common"

PIPELINE_MEDIUM_BP = "/MetaHumanCharacter/BuildPipeline/BP_DefaultLegacyPipeline_Medium.BP_DefaultLegacyPipeline_Medium_C"
FEMALE_PRESET = "/MetaHumanCharacter/Optional/Presets/Ada.Ada"

WI_CYBERPUNK = "/Game/Ashfall/MetaHumans/Outfits/WI_CyberpunkOutfit01.WI_CyberpunkOutfit01"
WI_URBAN = "/Game/Ashfall/MetaHumans/Outfits/WI_UrbanOutfitSet.WI_UrbanOutfitSet"
WI_HAIR_MALE = "/MetaHumanCharacter/Optional/Grooms/Bindings/Hair/WI_Hair_S_SweptUp.WI_Hair_S_SweptUp"
WI_BEARD_MALE = "/MetaHumanCharacter/Optional/Grooms/Bindings/Beards/WI_Beard_S_Full.WI_Beard_S_Full"
WI_HAIR_FEMALE = "/MetaHumanCharacter/Optional/Grooms/Bindings/Hair/WI_Hair_M_BobMessy.WI_Hair_M_BobMessy"


def _ad_object_path(ad) -> str:
    return f"{ad.package_name}.{ad.asset_name}"


def _set_slot(preview_col, slot_name: str, wi_path: str):
    wi = unreal.load_asset(wi_path)
    if wi is None:
        return None, f"failed to load {wi_path}"

    inst = preview_col.default_instance
    key = preview_col.try_add_item_from_wardrobe_item(slot_name=slot_name, wardrobe_item=wi)
    if key is None:
        return None, f"try_add_item_from_wardrobe_item failed for {slot_name}={wi_path}"

    if hasattr(inst, "set_single_slot_selection"):
        inst.set_single_slot_selection(slot_name=slot_name, item_key=key)
        return key, None

    if hasattr(inst, "get_slot_selection_data") and hasattr(inst, "try_remove_slot_selection"):
        try:
            for data in list(inst.get_slot_selection_data() or []):
                sel = data.selection
                if str(sel.slot_name) == slot_name:
                    inst.try_remove_slot_selection(sel)
        except Exception:
            pass

    sel = unreal.MetaHumanPipelineSlotSelection(slot_name=slot_name, selected_item=key)
    ok = bool(inst.try_add_slot_selection(selection=sel))
    return (key if ok else None), (None if ok else f"try_add_slot_selection failed for {slot_name}")


def _inspect_and_tint(
    preview_col,
    item_key,
    exact_colors: dict[str, tuple[float, float, float, float]],
    scalar_rules: list[tuple[str, float]],
    color_substrings: list[tuple[str, tuple[float, float, float, float]]] | None = None,
) -> list[dict]:
    if item_key is None:
        return []
    item_path = unreal.MetaHumanPaletteItemPath(item_key=item_key)
    params = list(preview_col.default_instance.get_instance_parameters(item_path=item_path) or [])
    out = []
    for p in params:
        pname = str(p.name)
        ptype = str(p.type)
        entry = {"name": pname, "type": ptype}
        try:
            if p.type == unreal.MetaHumanCharacterInstanceParameterType.COLOR:
                cur = p.get_color()
                entry["before"] = [round(cur.r, 4), round(cur.g, 4), round(cur.b, 4), round(cur.a, 4)]
                rgba = exact_colors.get(pname)
                if rgba is None and color_substrings:
                    lname = pname.lower()
                    for substr, candidate_rgba in color_substrings:
                        if substr in lname:
                            rgba = candidate_rgba
                            break
                if rgba is not None:
                    p.set_color(value=unreal.LinearColor(*rgba))
                    entry["after"] = list(rgba)
            elif p.type == unreal.MetaHumanCharacterInstanceParameterType.FLOAT:
                cur = float(p.get_float())
                entry["before"] = round(cur, 4)
                lname = pname.lower()
                for substr, val in scalar_rules:
                    if substr in lname:
                        p.set_float(value=float(val))
                        entry["after"] = float(val)
                        break
            elif p.type == unreal.MetaHumanCharacterInstanceParameterType.BOOL:
                entry["before"] = bool(p.get_bool())
        except Exception as exc:
            entry["error"] = str(exc)
        out.append(entry)
    return out


def _inventory_assembled(base_paths: list[str]) -> list[dict]:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    skel_sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    items = []
    for base in base_paths:
        for ad in reg.get_assets_by_path(base, recursive=True) or []:
            cls = str(ad.asset_class_path.asset_name)
            obj_path = _ad_object_path(ad)
            rec = {"package": str(ad.package_name), "objectPath": obj_path, "class": cls}
            if cls == "SkeletalMesh":
                sk = ad.get_asset()
                if isinstance(sk, unreal.SkeletalMesh):
                    skel = sk.get_editor_property("skeleton")
                    rec["skeleton"] = str(skel.get_path_name()) if skel else None
                    try:
                        bones = [str(b) for b in sk.get_ref_skeleton().get_bone_names()]
                        rec["boneCount"] = len(bones)
                        rec["firstBones"] = bones[:20]
                    except Exception:
                        pass
                    try:
                        rec["lodCount"] = int(skel_sub.get_lod_count(sk))
                    except Exception:
                        pass
                    try:
                        rec["materialSlots"] = [str(m.material_slot_name) for m in sk.get_editor_property("materials")]
                    except Exception:
                        pass
                    try:
                        b = sk.get_bounds()
                        rec["boundingBox"] = {
                            "minZ": round(float(b.origin.z - b.box_extent.z), 2),
                            "maxZ": round(float(b.origin.z + b.box_extent.z), 2),
                            "heightCm": round(float(b.box_extent.z * 2.0), 2),
                            "originY": round(float(b.origin.y), 2),
                        }
                    except Exception:
                        pass
            elif cls == "Texture2D":
                tex = ad.get_asset()
                if isinstance(tex, unreal.Texture2D):
                    try:
                        rec["sizeX"] = int(tex.blueprint_get_size_x())
                        rec["sizeY"] = int(tex.blueprint_get_size_y())
                    except Exception:
                        pass
                    try:
                        rec["virtualTextureStreaming"] = bool(tex.get_editor_property("virtual_texture_streaming"))
                    except Exception:
                        pass
            elif cls == "GroomAsset":
                ga = ad.get_asset()
                if ga is not None:
                    try:
                        rec["numHairGroups"] = int(len(ga.get_editor_property("hair_groups_rendering")))
                    except Exception:
                        pass
                    try:
                        rec["cardsGroups"] = int(len(ga.get_editor_property("hair_groups_cards")))
                    except Exception:
                        pass
                    try:
                        rec["meshesGroups"] = int(len(ga.get_editor_property("hair_groups_meshes")))
                    except Exception:
                        pass
            elif cls == "Blueprint":
                bp = ad.get_asset()
                if bp is not None:
                    try:
                        gc = bp.generated_class()
                        rec["generatedClass"] = str(gc.get_path_name()) if gc else None
                    except Exception:
                        pass
            items.append(rec)
    return items


def _configure_character(
    sub,
    ctx,
    char_name: str,
    slots: tuple[tuple[str, str], ...],
    exact_colors: dict[str, tuple[float, float, float, float]],
    color_substrings: list[tuple[str, tuple[float, float, float, float]]] | None = None,
    hair_melanin: float = 0.72,
) -> dict:
    char_pkg = f"{CHARS_DEST}/{char_name}"
    res = {"mode": "configure", "package": char_pkg}
    char = unreal.load_asset(char_pkg)
    if char is None:
        res["error"] = f"missing {char_pkg}"
        return res
    if not sub.try_add_object_to_edit(char):
        res["error"] = "try_add_object_to_edit returned False"
        return res

    try:
        res["canBuildBefore"] = bool(sub.can_build_meta_human(char, True))
        preview_col = sub.get_preview_collection(char)
        if preview_col is None:
            res["error"] = "get_preview_collection returned None"
            return res

        slot_keys = {}
        slot_errors = {}
        for sname, wi_path in slots:
            key, err = _set_slot(preview_col, sname, wi_path)
            if err:
                slot_errors[sname] = err
            else:
                slot_keys[sname] = key
        res["slotKeys"] = {k: str(v) for k, v in slot_keys.items()}
        if slot_errors:
            res["slotErrors"] = slot_errors

        sub.on_edit_preview_collection(char)
        sub.assemble_for_preview(character=char)

        param_dump = {}
        for sname, key in slot_keys.items():
            if sname in ("Hair", "Beard"):
                param_dump[sname] = _inspect_and_tint(preview_col, key, {}, [("melanin", hair_melanin)])
            else:
                param_dump[sname] = _inspect_and_tint(preview_col, key, exact_colors, [], color_substrings)
        res["instanceParameters"] = param_dump

        sub.on_edit_preview_collection(char)
        if hasattr(preview_col.default_instance, "clear_assembly_output"):
            preview_col.default_instance.clear_assembly_output()
        res["canBuildAfter"] = bool(sub.can_build_meta_human(char, True))
    finally:
        if sub.is_object_added_for_editing(char):
            sub.remove_object_to_edit(char)
        unreal.EditorAssetLibrary.save_loaded_asset(char)
        unreal.SystemLibrary.collect_garbage()
    return res


def _configure_male(sub, ctx) -> dict:
    exact_colors = {
        "JacketMainColor": (0.13, 0.16, 0.09, 1.0),
        "JacketPockets": (0.07, 0.09, 0.06, 1.0),
        "ShirtColor": (0.04, 0.045, 0.05, 1.0),
        "JacketDirt": (0.22, 0.17, 0.12, 1.0),
        "PantsMainColor": (0.08, 0.09, 0.07, 1.0),
        "PantsLogos": (0.05, 0.35, 0.42, 1.0),
        "PantsDirt": (0.20, 0.16, 0.12, 1.0),
        "PantsDetails": (0.05, 0.055, 0.06, 1.0),
        "BootsMainColor1": (0.05, 0.04, 0.035, 1.0),
        "BootsColor2": (0.03, 0.03, 0.03, 1.0),
        "Shoelace": (0.08, 0.09, 0.06, 1.0),
        "BootsDirts": (0.25, 0.20, 0.14, 1.0),
    }
    return _configure_character(
        sub,
        ctx,
        "MHC_Pilot_Male",
        (("Hair", WI_HAIR_MALE), ("Beard", WI_BEARD_MALE), ("Outfits", WI_CYBERPUNK)),
        exact_colors,
        None,
        0.72,
    )


def _configure_female(sub, ctx) -> dict:
    color_substrings = [
        ("dirt", (0.22, 0.17, 0.12, 1.0)),
        ("shoe", (0.05, 0.04, 0.035, 1.0)),
        ("boot", (0.05, 0.04, 0.035, 1.0)),
        ("sole", (0.03, 0.03, 0.03, 1.0)),
        ("lace", (0.08, 0.08, 0.07, 1.0)),
        ("pant", (0.06, 0.065, 0.075, 1.0)),
        ("trouser", (0.06, 0.065, 0.075, 1.0)),
        ("shirt", (0.09, 0.09, 0.095, 1.0)),
        ("hood", (0.24, 0.11, 0.075, 1.0)),
        ("jacket", (0.24, 0.11, 0.075, 1.0)),
        ("top", (0.24, 0.11, 0.075, 1.0)),
        ("main", (0.24, 0.11, 0.075, 1.0)),
        ("accent", (0.06, 0.22, 0.24, 1.0)),
        ("pocket", (0.14, 0.08, 0.06, 1.0)),
        ("detail", (0.06, 0.06, 0.065, 1.0)),
    ]
    return _configure_character(
        sub,
        ctx,
        "MHC_Pilot_Female",
        (("Hair", WI_HAIR_FEMALE), ("Outfits", WI_URBAN)),
        {},
        color_substrings,
        0.65,
    )


def _resolve_build_tex_res_enum() -> dict[int, object]:
    enum_cls = getattr(unreal, "MetaHumanBuildTextureResolution", None)
    if enum_cls is None:
        return {}
    mapping: dict[int, object] = {}
    for attr in dir(enum_cls):
        if attr.startswith("_"):
            continue
        try:
            val = getattr(enum_cls, attr)
            if isinstance(val, enum_cls):
                mapping[int(val.value)] = val
        except Exception:
            pass
    return mapping


def _clamp_pipeline_texture_resolutions(ctx) -> dict:
    info: dict = {"pipelineClass": PIPELINE_MEDIUM_BP}
    enum_by_px = _resolve_build_tex_res_enum()
    if 1024 not in enum_by_px or 2048 not in enum_by_px:
        info["error"] = f"MetaHumanBuildTextureResolution missing 1024/2048: keys={sorted(enum_by_px.keys())}"
        return info

    res_1024 = enum_by_px[1024]
    res_2048 = enum_by_px[2048]

    pipeline_cls = unreal.load_class(None, PIPELINE_MEDIUM_BP)
    if pipeline_cls is None:
        info["error"] = f"failed to load class {PIPELINE_MEDIUM_BP}"
        return info

    cdo = unreal.get_default_object(pipeline_cls)
    if cdo is None:
        info["error"] = "get_default_object returned None"
        return info

    try:
        ep = cdo.get_editor_property("editor_pipeline")
        mbo = ep.get_editor_property("material_baking_options")
        body_opts = mbo.get_editor_property("body_baking_options")
        face_opts = mbo.get_editor_property("face_baking_options")
        # Keep the native unreal.Map instances so FMapProperty preserves int32 EMetaHumanBuildTextureResolution
        # (creating a Map from a Python dict triggers UE PythonScriptPlugin's FByteProperty bug and truncates 1024->0).
        body_tmap = body_opts.get_editor_property("texture_resolutions_overrides")
        face_tmap = face_opts.get_editor_property("texture_resolutions_overrides")
        body_ov = dict(body_tmap or {})
        face_ov = dict(face_tmap or {})
    except Exception as exc:
        info["error"] = f"cannot read pipeline material_baking_options: {exc}"
        return info

    info["beforeBodyOverrides"] = {str(k): int(v.value) for k, v in body_ov.items()}
    info["beforeFaceOverrides"] = {str(k): int(v.value) for k, v in face_ov.items()}

    try:
        for k, v in list(body_ov.items()):
            if int(v.value) > 1024:
                body_tmap[k] = res_1024
        for tex_name in ("T_Body_BC", "T_Body_N", "T_Body_SRMF", "T_Body_Scatter"):
            cur = body_ov.get(unreal.Name(tex_name))
            if cur is None or int(cur.value) > 1024:
                body_tmap[unreal.Name(tex_name)] = res_1024

        for k, v in list(face_ov.items()):
            if int(v.value) > 2048:
                face_tmap[k] = res_2048

        body_opts.set_editor_property("texture_resolutions_overrides", body_tmap)
        face_opts.set_editor_property("texture_resolutions_overrides", face_tmap)
        mbo.set_editor_property("body_baking_options", body_opts)
        mbo.set_editor_property("face_baking_options", face_opts)
        ep.set_editor_property("material_baking_options", mbo)

        # Re-read from editor_pipeline to confirm the mutation persisted in memory with valid 1024/2048 enum values
        verify_mbo = ep.get_editor_property("material_baking_options")
        verify_body = dict(verify_mbo.get_editor_property("body_baking_options").get_editor_property("texture_resolutions_overrides") or {})
        verify_face = dict(verify_mbo.get_editor_property("face_baking_options").get_editor_property("texture_resolutions_overrides") or {})
    except Exception as exc:
        info["error"] = f"cannot write pipeline material_baking_options: {exc}"
        return info

    info["afterBodyOverrides"] = {str(k): int(v.value) for k, v in verify_body.items()}
    info["afterFaceOverrides"] = {str(k): int(v.value) for k, v in verify_face.items()}

    bc_val = info["afterBodyOverrides"].get("T_Body_BC")
    if bc_val is None or bc_val > 1024:
        info["error"] = f"T_Body_BC clamp verification failed: got {bc_val}"
        return info

    ctx.info(f"Clamped MetaHuman MEDIUM pipeline in memory: body={info['afterBodyOverrides']} face={info['afterFaceOverrides']}")
    return info


def _build_character(sub, ctx, char_name: str) -> dict:
    char_pkg = f"{CHARS_DEST}/{char_name}"
    res = {"mode": "build", "package": char_pkg}

    clamp_info = _clamp_pipeline_texture_resolutions(ctx)
    res["pipelineClamp"] = clamp_info
    if clamp_info.get("error"):
        res["error"] = clamp_info["error"]
        res["buildMetaHumanOk"] = False
        ctx.error(f"Aborting build_meta_human before start: {clamp_info['error']}")
        return res

    char = unreal.load_asset(char_pkg)
    if char is None:
        res["error"] = f"missing {char_pkg}"
        return res
    if not sub.try_add_object_to_edit(char):
        res["error"] = "try_add_object_to_edit returned False"
        return res

    try:
        can_build = bool(sub.can_build_meta_human(char, True))
        res["canBuildFinal"] = can_build
        if can_build:
            build_params = unreal.MetaHumanCharacterEditorBuildParameters()
            build_params.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
            build_params.pipeline_quality = unreal.MetaHumanQualityLevel.MEDIUM
            build_params.absolute_build_path = ASSEMBLED_DEST
            # Keep empty to skip Common duplication (avoids UE 5.9 Linux Vulkan bindless exhaustion while recompiling duplicated Face_ControlBoard_CtrlRig).
            build_params.common_folder_path = ""
            build_params.enable_wardrobe_item_validation = False
            sub.build_meta_human(character=char, params=build_params)
            res["buildMetaHumanOk"] = True

            char_assembled_dest = f"{ASSEMBLED_DEST}/{char_name}"
            saved_ok = bool(unreal.EditorAssetLibrary.save_directory(char_assembled_dest, only_if_is_dirty=False, recursive=True))
            res["savedAssembledDir"] = saved_ok
            if not saved_ok:
                saved_pkgs = 0
                for asset_path in list(unreal.EditorAssetLibrary.list_assets(char_assembled_dest, recursive=True, include_folder=False) or []):
                    pkg_path = str(asset_path).split(".")[0]
                    if pkg_path.startswith(char_assembled_dest):
                        if unreal.EditorAssetLibrary.save_asset(pkg_path, only_if_is_dirty=False):
                            saved_pkgs += 1
                res["savedIndividualPackages"] = saved_pkgs
        else:
            res["buildMetaHumanOk"] = False
        ctx.info(f"{char_pkg} buildMetaHumanOk={res['buildMetaHumanOk']} canBuildFinal={can_build}")
    finally:
        if sub.is_object_added_for_editing(char):
            sub.remove_object_to_edit(char)
        unreal.EditorAssetLibrary.save_loaded_asset(char)
    return res


def _test_female_headless_auth(sub, ctx) -> dict:
    char_pkg = f"{CHARS_DEST}/MHC_Pilot_Female"
    preset_pkg = FEMALE_PRESET.split(".")[0]
    res = {"mode": "female-auth", "package": char_pkg, "sourcePreset": preset_pkg}

    if not unreal.EditorAssetLibrary.does_asset_exist(char_pkg):
        dup_ok = bool(unreal.EditorAssetLibrary.duplicate_asset(preset_pkg, char_pkg))
        res["duplicated"] = dup_ok
        if not dup_ok:
            res["error"] = f"duplicate_asset failed for {preset_pkg} -> {char_pkg}"
            return res
    else:
        res["duplicated"] = False

    char = unreal.load_asset(char_pkg)
    if char is None:
        res["error"] = f"failed to load {char_pkg}"
        return res
    if not sub.try_add_object_to_edit(char):
        res["error"] = "try_add_object_to_edit returned False"
        return res

    try:
        can_before = bool(sub.can_build_meta_human(char, True))
        res["canBuildBefore"] = can_before
        ctx.info(f"{char_pkg} canBuildBefore={can_before}")

        if not can_before:
            try:
                rig_params = unreal.MetaHumanCharacterAutoRiggingRequestParams()
                rig_params.rig_type = unreal.MetaHumanRigType.JOINTS_ONLY
                rig_params.report_progress = False
                rig_params.blocking = True
                sub.request_auto_rigging(character=char, params=rig_params)
                res["requestAutoRiggingOk"] = True
            except Exception as exc:
                res["requestAutoRiggingOk"] = False
                res["requestAutoRiggingError"] = str(exc)
                ctx.warn(f"request_auto_rigging failed: {exc}")

            try:
                tex_params = unreal.MetaHumanCharacterTextureRequestParams()
                tex_params.report_progress = False
                tex_params.blocking = True
                sub.request_texture_sources(character=char, params=tex_params)
                res["requestTextureSourcesOk"] = True
            except Exception as exc:
                res["requestTextureSourcesOk"] = False
                res["requestTextureSourcesError"] = str(exc)
                ctx.warn(f"request_texture_sources failed: {exc}")

        can_after = bool(sub.can_build_meta_human(char, True))
        res["canBuildAfter"] = can_after
        ctx.info(f"{char_pkg} canBuildAfter={can_after}")
    finally:
        if sub.is_object_added_for_editing(char):
            sub.remove_object_to_edit(char)
        if res.get("canBuildAfter"):
            res["savedFemale"] = bool(unreal.EditorAssetLibrary.save_loaded_asset(char))
        else:
            res["savedFemale"] = False
    return res


def _safe_prop(obj, prop: str, default=None):
    try:
        return obj.get_editor_property(prop)
    except Exception:
        return default


def _obj_path(obj) -> str | None:
    if obj is None:
        return None
    try:
        return str(obj.get_path_name())
    except Exception:
        return str(obj)


def _diagnose_grooms() -> dict:
    grooms = [
        ("MHC_Pilot_Male", "Hair_S_SweptUp", "Hair_S_SweptUp_Binding"),
        ("MHC_Pilot_Male", "Beard_S_Full", "Beard_S_Full_Binding"),
        ("MHC_Pilot_Male", "Eyebrows_M_FlatThick", "Eyebrows_M_FlatThick_Binding"),
        ("MHC_Pilot_Male", "Mustache_S_Horseshoe", "Mustache_S_Horseshoe_Binding"),
        ("MHC_Pilot_Female", "Hair_M_BobMessy", "Hair_M_BobMessy_Binding"),
        ("MHC_Pilot_Female", "Eyebrows_M_SlightArch", "Eyebrows_M_SlightArch_Binding"),
    ]
    out = {}
    for char_name, groom_name, binding_name in grooms:
        base = f"{ASSEMBLED_DEST}/{char_name}/Grooms"
        ga = unreal.load_asset(f"{base}/{groom_name}.{groom_name}")
        gb = unreal.load_asset(f"{base}/{binding_name}.{binding_name}")
        rec = {"groomLoaded": ga is not None, "bindingLoaded": gb is not None}
        if ga is not None:
            lods_out = []
            for gi, grp in enumerate(list(_safe_prop(ga, "hair_groups_lod") or [])):
                grp_lods = []
                for li, lod in enumerate(list(_safe_prop(grp, "lo_ds") or _safe_prop(grp, "lods") or [])):
                    grp_lods.append({
                        "lod": li,
                        "geometryType": str(_safe_prop(lod, "geometry_type")),
                        "bindingType": str(_safe_prop(lod, "binding_type")),
                        "visible": bool(_safe_prop(lod, "visible")),
                        "screenSize": round(float(_safe_prop(lod, "screen_size", 0.0)), 4),
                        "curveDecimation": round(float(_safe_prop(lod, "curve_decimation", 0.0)), 4),
                    })
                lods_out.append({"group": gi, "lods": grp_lods})
            rec["hairGroupsLod"] = lods_out

            cards_out = []
            for ci, c in enumerate(list(_safe_prop(ga, "hair_groups_cards") or [])):
                cards_out.append({
                    "idx": ci,
                    "groupIndex": _safe_prop(c, "group_index"),
                    "lodIndex": _safe_prop(c, "lod_index"),
                    "importedMesh": _obj_path(_safe_prop(c, "imported_mesh")),
                })
            rec["hairGroupsCards"] = cards_out

            meshes_out = []
            for mi, m in enumerate(list(_safe_prop(ga, "hair_groups_meshes") or [])):
                meshes_out.append({
                    "idx": mi,
                    "groupIndex": _safe_prop(m, "group_index"),
                    "lodIndex": _safe_prop(m, "lod_index"),
                    "importedMesh": _obj_path(_safe_prop(m, "imported_mesh")),
                })
            rec["hairGroupsMeshes"] = meshes_out

            mats_out = []
            for m in list(_safe_prop(ga, "hair_groups_materials") or []):
                mats_out.append({
                    "slotName": str(_safe_prop(m, "slot_name")),
                    "material": _obj_path(_safe_prop(m, "material")),
                })
            rec["hairGroupsMaterials"] = mats_out

        if gb is not None:
            rec["binding"] = {
                "groom": _obj_path(_safe_prop(gb, "groom")),
                "sourceSkeletalMesh": _obj_path(_safe_prop(gb, "source_skeletal_mesh")),
                "targetSkeletalMesh": _obj_path(_safe_prop(gb, "target_skeletal_mesh")),
                "groomBindingType": str(_safe_prop(gb, "groom_binding_type")),
                "matchingSection": _safe_prop(gb, "matching_section"),
            }
        out[f"{char_name}/{groom_name}"] = rec
    return out


def _inspect_component(comp) -> dict:
    cls = comp.get_class().get_name()
    rec = {"name": str(comp.get_name()), "class": cls}
    if "LODSync" in cls:
        sync_list = []
        for c in list(_safe_prop(comp, "components_to_sync") or []):
            sync_list.append({
                "component": str(_safe_prop(c, "component_name")),
                "syncOption": str(_safe_prop(c, "sync_option")),
            })
        mapping_out = {}
        try:
            cmap = _safe_prop(comp, "custom_lod_mapping") or {}
            for k, v in cmap.items():
                mapping_out[str(k)] = list(getattr(v, "mapping", []) or _safe_prop(v, "mapping") or [])
        except Exception as exc:
            mapping_out["error"] = str(exc)
        rec["lodSync"] = {
            "numLods": _safe_prop(comp, "num_lo_ds") if _safe_prop(comp, "num_lo_ds") is not None else _safe_prop(comp, "num_lods"),
            "forcedLod": _safe_prop(comp, "forced_lod"),
            "componentsToSync": sync_list,
            "customLodMapping": mapping_out,
        }
    elif "GroomComponent" in cls:
        slots = []
        try:
            slot_names = list(comp.get_material_slot_names() or [])
        except Exception:
            slot_names = []
        overrides = list(_safe_prop(comp, "override_materials") or [])
        for i, mat in enumerate(overrides):
            slots.append({
                "idx": i,
                "slotName": str(slot_names[i]) if i < len(slot_names) else None,
                "material": _obj_path(mat),
            })
        rec["groom"] = {
            "groomAsset": _obj_path(_safe_prop(comp, "groom_asset")),
            "bindingAsset": _obj_path(_safe_prop(comp, "binding_asset")),
            "attachmentName": str(_safe_prop(comp, "attachment_name")),
            "useCards": _safe_prop(comp, "use_cards"),
            "lodForcedIndex": _safe_prop(comp, "lod_forced_index"),
            "overrideMaterials": slots,
        }
    return rec


def _diagnose_blueprints() -> dict:
    out = {}
    sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    for char_name in ("MHC_Pilot_Male", "MHC_Pilot_Female"):
        bp_path = f"{ASSEMBLED_DEST}/{char_name}/BP_{char_name}.BP_{char_name}"
        bp = unreal.load_asset(bp_path)
        rec = {"loaded": bp is not None, "components": []}
        seen_names = set()
        if bp is not None:
            if sub_sys is not None:
                try:
                    handles = list(sub_sys.k2_gather_subobject_data_for_blueprint(bp) or [])
                    for h in handles:
                        obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(h)
                        if isinstance(obj, unreal.ActorComponent):
                            cname = str(obj.get_name())
                            if cname not in seen_names:
                                seen_names.add(cname)
                                rec["components"].append(_inspect_component(obj))
                except Exception as exc:
                    rec["subobjectError"] = str(exc)
            try:
                scs = _safe_prop(bp, "simple_construction_script")
                if scs is not None:
                    for node in list(scs.get_all_nodes() or []):
                        tmpl = _safe_prop(node, "component_template")
                        if isinstance(tmpl, unreal.ActorComponent):
                            cname = str(tmpl.get_name())
                            if cname not in seen_names:
                                seen_names.add(cname)
                                rec["components"].append(_inspect_component(tmpl))
            except Exception as exc:
                rec["scsError"] = str(exc)
        out[char_name] = rec
    return out


def _xform_dict(xf) -> dict:
    loc = xf.translation
    rot = xf.rotation.rotator()
    scl = xf.scale3d
    return {
        "loc": [round(float(loc.x), 4), round(float(loc.y), 4), round(float(loc.z), 4)],
        "rot": [round(float(rot.pitch), 3), round(float(rot.yaw), 3), round(float(rot.roll), 3)],
        "scale": [round(float(scl.x), 4), round(float(scl.y), 4), round(float(scl.z), 4)],
    }


def _diagnose_hands_and_meshes() -> dict:
    from . import wardrobe_setup

    skel_path = "/MetaHumanCharacter/Female/Medium/NormalWeight/Body/metahuman_base_skel.metahuman_base_skel"
    skel = unreal.load_asset(skel_path)
    skel_sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)

    mesh_paths = {
        "maleBody": f"{ASSEMBLED_DEST}/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh.SKM_MHC_Pilot_Male_BodyMesh",
        "femaleBody": f"{ASSEMBLED_DEST}/MHC_Pilot_Female/Body/SKM_MHC_Pilot_Female_BodyMesh.SKM_MHC_Pilot_Female_BodyMesh",
        "maleOutfits": f"{ASSEMBLED_DEST}/MHC_Pilot_Male/Clothing/MHC_Pilot_Male_Outfits.MHC_Pilot_Male_Outfits",
        "femaleOutfits": f"{ASSEMBLED_DEST}/MHC_Pilot_Female/Clothing/MHC_Pilot_Female_Outfits.MHC_Pilot_Female_Outfits",
    }
    meshes_info = {}
    for label, mp in mesh_paths.items():
        sk = unreal.load_asset(mp)
        if sk is None:
            meshes_info[label] = {"loaded": False, "path": mp}
            continue
        lod_count = int(skel_sub.get_lod_count(sk)) if skel_sub else 0
        lods = []
        for li in range(lod_count):
            lod_rec = {"lod": li}
            if skel_sub:
                for fn, key in (
                    ("get_num_verts", "verts"),
                    ("get_num_sections", "sections"),
                ):
                    if hasattr(skel_sub, fn):
                        try:
                            lod_rec[key] = int(getattr(skel_sub, fn)(sk, li))
                        except Exception as exc:
                            lod_rec[f"{key}Err"] = str(exc)
            lods.append(lod_rec)
        meshes_info[label] = {
            "loaded": True,
            "skeleton": _obj_path(_safe_prop(sk, "skeleton")),
            "postProcessAnimBP": _obj_path(_safe_prop(sk, "post_process_anim_blueprint")),
            "lodCount": lod_count,
            "lods": lods,
            "lodInfo": [
                {
                    "idx": idx,
                    "screenSize": _safe_prop(_safe_prop(li_obj, "screen_size"), "default")
                    if hasattr(_safe_prop(li_obj, "screen_size"), "get_editor_property")
                    else str(_safe_prop(li_obj, "screen_size")),
                    "bonesToRemove": [
                        str(_safe_prop(br, "bone_name")) for br in (_safe_prop(li_obj, "bones_to_remove") or [])
                    ],
                    "skinCacheUsage": str(_safe_prop(li_obj, "skin_cache_usage")),
                    "allowCpuAccess": _safe_prop(li_obj, "allow_cpu_access"),
                    "bakePose": _obj_path(_safe_prop(li_obj, "bake_pose")),
                    "bakePoseOverride": _obj_path(_safe_prop(li_obj, "bake_pose_override")),
                }
                for idx, li_obj in enumerate(list(_safe_prop(sk, "lod_info") or []))
            ],
            "meshClothingAssets": [_obj_path(c) for c in (_safe_prop(sk, "mesh_clothing_assets") or [])],
            "morphTargetCount": len(list(_safe_prop(sk, "morph_targets") or [])),
            "materials": {
                str(m.material_slot_name): _obj_path(m.material_interface)
                for m in (_safe_prop(sk, "materials") or [])
            },
            "bounds": (
                lambda b: {
                    "origin": [round(float(b.origin.x), 2), round(float(b.origin.y), 2), round(float(b.origin.z), 2)],
                    "extent": [round(float(b.box_extent.x), 2), round(float(b.box_extent.y), 2), round(float(b.box_extent.z), 2)],
                }
            )(sk.get_bounds()),
            "importedBounds": (
                lambda b: {
                    "origin": [round(float(b.origin.x), 2), round(float(b.origin.y), 2), round(float(b.origin.z), 2)],
                    "extent": [round(float(b.box_extent.x), 2), round(float(b.box_extent.y), 2), round(float(b.box_extent.z), 2)],
                }
            )(sk.get_imported_bounds()),
        }

    retargeting_modes = {}
    if skel is not None:
        bones = wardrobe_setup._skeleton_bone_names(skel)
        retargeting_modes["boneCount"] = len(bones)
        retargeting_modes["hasGetBoneRetargetingMode"] = hasattr(skel, "get_bone_translation_retargeting_mode")

    clips_info = {}
    for role in ("idle", "walk", "run", "talk"):
        cpath = f"/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_{role}.A_MetaHuman_{role}"
        cseq = unreal.load_asset(cpath)
        if cseq is None:
            clips_info[role] = {"loaded": False}
            continue
        clips_info[role] = {
            "loaded": True,
            "skeleton": _obj_path(_safe_prop(cseq, "skeleton")),
            "retargetSource": str(_safe_prop(cseq, "retarget_source")),
            "retargetSourceAsset": _obj_path(_safe_prop(cseq, "retarget_source_asset")),
        }

    scratch_dir = Path("/home/teknetik/.gemini/antigravity/brain/dc7d455e-d4fc-40c8-84c5-eb7fbfb894e6/scratch")
    scratch_dir.mkdir(parents=True, exist_ok=True)
    fbx_exports = {}
    for label, mp in (
        ("SKM_MHC_Pilot_Female_BodyMesh", mesh_paths["femaleBody"]),
        ("MHC_Pilot_Female_Outfits", mesh_paths["femaleOutfits"]),
        ("SKM_MHC_Pilot_Male_BodyMesh", mesh_paths["maleBody"]),
    ):
        sk = unreal.load_asset(mp)
        dst = scratch_dir / f"{label}.fbx"
        if sk is None:
            fbx_exports[label] = {"exported": False, "error": "missing mesh"}
            continue
        try:
            task = unreal.AssetExportTask()
            task.object = sk
            task.filename = str(dst)
            task.automated = True
            task.prompt = False
            task.replace_identical = True
            if hasattr(unreal, "SkeletalMeshExporterFBX"):
                task.exporter = unreal.SkeletalMeshExporterFBX()
            ok = bool(unreal.Exporter.run_asset_export_task(task))
            fbx_exports[label] = {"exported": ok, "path": str(dst), "exists": dst.exists(), "bytes": dst.stat().st_size if dst.exists() else 0}
        except Exception as exc:
            fbx_exports[label] = {"exported": False, "error": str(exc)}

    probe_bones = [
        "hand_l",
        "hand_r",
        "lowerarm_l",
        "lowerarm_twist_01_l",
        "lowerarm_twist_02_l",
        "index_metacarpal_l",
        "index_01_l",
        "thumb_01_l",
        "wrist_inner_l",
        "wrist_outer_l",
    ]
    idle_path = "/Game/Ashfall/MetaHumans/Animations/A_MetaHuman_idle.A_MetaHuman_idle"
    seq = unreal.load_asset(idle_path)
    anim_info = {"loaded": seq is not None, "trackCount": 0, "tracks": {}}
    if seq is not None:
        model = seq.get_data_model() if hasattr(seq, "get_data_model") else None
        if model is not None:
            try:
                t_names = [str(n) for n in (model.get_bone_track_names() or [])]
                anim_info["trackCount"] = len(t_names)
                anim_info["hasWristCorrectives"] = [n for n in t_names if "wrist" in n.lower() or "metacarpal" in n.lower()]
                for b in probe_bones:
                    if b in t_names:
                        try:
                            xforms = list(model.get_bone_track_transforms(unreal.Name(b)) or [])
                            anim_info["tracks"][b] = _xform_dict(xforms[0]) if xforms else "empty"
                        except Exception as exc:
                            anim_info["tracks"][b] = f"err: {exc}"
                    else:
                        anim_info["tracks"][b] = "missing"
            except Exception as exc:
                anim_info["error"] = str(exc)

    # Read ref-pose bone transforms from transient RigHierarchy imported from maleBody & femaleBody.
    ref_poses = {}
    for label in ("maleBody", "femaleBody"):
        sk = unreal.load_asset(mesh_paths[label])
        if sk is None:
            continue
        try:
            temp_cr = unreal.ControlRigBlueprintFactory.create_new_control_rig_asset(
                f"/Game/Ashfall/MetaHumans/Rig/_TmpDiag_{label}", False
            )
            if temp_cr is not None:
                try:
                    hc = temp_cr.get_hierarchy_controller()
                    hc.import_bones_from_skeletal_mesh(sk, unreal.Name(), False, False, False, False, False)
                    hier = hc.get_hierarchy()
                    bones_out = {}
                    for b in probe_bones:
                        try:
                            key = unreal.RigElementKey(type=unreal.RigElementType.BONE, name=unreal.Name(b))
                            if hier.contains(key):
                                bones_out[b] = {
                                    "local": _xform_dict(hier.get_local_transform(key, True)),
                                    "global": _xform_dict(hier.get_global_transform(key, True)),
                                }
                            else:
                                bones_out[b] = "missing"
                        except Exception as exc:
                            bones_out[b] = f"err: {exc}"
                    ref_poses[label] = bones_out
                finally:
                    unreal.EditorAssetLibrary.delete_asset(f"/Game/Ashfall/MetaHumans/Rig/_TmpDiag_{label}")
        except Exception as exc:
            ref_poses[label] = {"error": str(exc)}

    return {
        "meshes": meshes_info,
        "clips": clips_info,
        "fbxExports": fbx_exports,
        "retargetingModes": retargeting_modes,
        "idleAnim": anim_info,
        "refPoses": ref_poses,
    }


def _diagnose_survival01() -> list[dict]:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    skel_sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    out = []
    for ad in reg.get_assets_by_path("/Game/Ashfall/MetaHumans/Outfits/Survival01", recursive=True) or []:
        if str(ad.asset_class_path.asset_name) != "SkeletalMesh":
            continue
        sk = ad.get_asset()
        if not isinstance(sk, unreal.SkeletalMesh):
            continue
        bb = sk.get_bounds().box_extent
        orig = sk.get_bounds().origin
        out.append({
            "name": str(ad.asset_name),
            "objectPath": _ad_object_path(ad),
            "skeleton": _obj_path(_safe_prop(sk, "skeleton")),
            "lodCount": int(skel_sub.get_lod_count(sk)) if skel_sub else None,
            "materialSlots": [str(m.material_slot_name) for m in (_safe_prop(sk, "materials") or [])],
            "boundingBox": {
                "minZ": round(float(orig.z - bb.z), 2),
                "maxZ": round(float(orig.z + bb.z), 2),
                "heightCm": round(float(bb.z * 2.0), 2),
            },
        })
    return sorted(out, key=lambda r: r["name"])


def _prep_meta_human_assets(ctx) -> dict:
    """One-time prep under /Game/Ashfall/MetaHumans/ (--limit 8, -nullrhi):
    1. Re-assign Survival01 SkeletalMeshes onto the canonical MetaHuman engine skeleton.
    2. Create/update DA_Cloth_MH_Backpack wrapping Survival01/Sk_Backpack.
    3. Cap 4K PolyWear textures (1024 for ORM/MASK/Dirt, 2048 for Color/Normal).
    """
    ctx.info("metahuman-pilot: prep mode (--limit 8)")
    mh_skel_path = "/MetaHumanCharacter/Female/Medium/NormalWeight/Body/metahuman_base_skel.metahuman_base_skel"
    mh_skel = unreal.load_asset(mh_skel_path)
    if not isinstance(mh_skel, unreal.Skeleton):
        raise RuntimeError(f"Failed to load canonical skeleton {mh_skel_path}")

    from . import metahuman_probe

    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    fbx_dir = metahuman_probe.SURVIVAL_DIR / "Clothes_FBXs"
    surv_out = []
    for ad in reg.get_assets_by_path("/Game/Ashfall/MetaHumans/Outfits/Survival01", recursive=True) or []:
        if str(ad.asset_class_path.asset_name) != "SkeletalMesh":
            continue
        stem = str(ad.asset_name)
        sk = ad.get_asset()
        if not isinstance(sk, unreal.SkeletalMesh):
            continue
        before = _obj_path(_safe_prop(sk, "skeleton"))
        changed = False
        if _safe_prop(sk, "skeleton") != mh_skel:
            fbx_path = fbx_dir / f"{stem}.fbx"
            if not fbx_path.exists():
                raise RuntimeError(f"Missing FBX {fbx_path} to reassign skeleton for {stem}")
            mi_override = unreal.load_asset(f"{metahuman_probe.SURVIVAL_MAT_DEST}/MI_PolyWear_{stem}.MI_PolyWear_{stem}")
            reimported = metahuman_probe._import_survival_fbx(fbx_path, mh_skel, mi_override, ctx)
            sk = unreal.load_asset(f"{metahuman_probe.SURVIVAL_DEST}/{stem}.{stem}")
            changed = True
            surv_out.append({
                "name": stem,
                "beforeSkeleton": before,
                "afterSkeleton": reimported.get("skeleton"),
                "changed": changed,
            })
        else:
            surv_out.append({
                "name": stem,
                "beforeSkeleton": before,
                "afterSkeleton": before,
                "changed": False,
            })

    items_dir = "/Game/Ashfall/MetaHumans/Items"
    da_pkg = f"{items_dir}/DA_Cloth_MH_Backpack"
    if not unreal.EditorAssetLibrary.does_directory_exist(items_dir):
        unreal.EditorAssetLibrary.make_directory(items_dir)
    da = unreal.load_asset(f"{da_pkg}.DA_Cloth_MH_Backpack") if unreal.EditorAssetLibrary.does_asset_exist(da_pkg) else None
    if da is None:
        fac = unreal.DataAssetFactory()
        fac.set_editor_property("data_asset_class", unreal.AshfallClothingItemData)
        da = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "DA_Cloth_MH_Backpack", items_dir, unreal.AshfallClothingItemData, fac
        )
    if da is None:
        raise RuntimeError(f"Failed creating {da_pkg}")
    backpack_sk = unreal.load_asset("/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Backpack.Sk_Backpack")
    if not isinstance(backpack_sk, unreal.SkeletalMesh):
        raise RuntimeError("Missing /Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Backpack.Sk_Backpack")
    da.set_editor_property("item_id", unreal.Name("mh_field_backpack"))
    da.set_editor_property("display_name", unreal.Text("Field Backpack"))
    da.set_editor_property("slot", unreal.AshfallClothingSlot.BACK_GEAR)
    da.set_editor_property("mesh", backpack_sk)
    da.set_editor_property("linked_equipment_id", unreal.Name("field_backpack"))
    backpack_saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(da, False))

    tex_capped = []
    tex_scanned = 0
    for ad in reg.get_assets_by_path("/Game/Ashfall/MetaHumans/Outfits", recursive=True) or []:
        if str(ad.asset_class_path.asset_name) != "Texture2D":
            continue
        tex = ad.get_asset()
        if not isinstance(tex, unreal.Texture2D):
            continue
        tex_scanned += 1
        tname = str(ad.asset_name)
        lname = tname.lower()
        target = 1024 if any(k in lname for k in ("orm", "occlusionroughnessmetallic", "mask", "dirt")) else 2048
        cur = int(_safe_prop(tex, "max_texture_size", 0) or 0)
        if cur == 0 or cur > target:
            tex.set_editor_property("max_texture_size", target)
            unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
            tex_capped.append({"name": tname, "package": str(ad.package_name), "beforeMax": cur, "afterMax": target})

    return {
        "mode": "prep",
        "survival01": surv_out,
        "backpackDataAsset": {
            "path": f"{da_pkg}.DA_Cloth_MH_Backpack",
            "saved": backpack_saved,
            "meshSkeleton": _obj_path(_safe_prop(backpack_sk, "skeleton")),
        },
        "texturesScanned": tex_scanned,
        "texturesCapped": tex_capped,
    }


def _diagnose_pilots(ctx) -> dict:
    ctx.info("metahuman-pilot: read-only diagnostic mode (--limit 9)")
    return {
        "mode": "diagnose",
        "grooms": _diagnose_grooms(),
        "blueprints": _diagnose_blueprints(),
        "handsAndMeshes": _diagnose_hands_and_meshes(),
        "survival01": _diagnose_survival01(),
    }


def run(ctx, opts, scene=None):
    sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    only_slice = bool(getattr(opts, "only_slice", False))
    force = bool(getattr(opts, "force", False))
    limit = int(getattr(opts, "limit", 1) or 1)
    if limit == 8:
        prep = _prep_meta_human_assets(ctx)
        report_path = Path(ctx.run_dir) / "metahuman-pilot-report.json"
        report_path.write_text(json.dumps(prep, indent=2) + "\n")
        ctx.info(f"Wrote prep pilot report -> {report_path}")
        return {
            "report": str(report_path),
            "mode": "prep",
            "survival01Count": len(prep.get("survival01", [])),
            "texturesCapped": len(prep.get("texturesCapped", [])),
            "backpackSaved": prep.get("backpackDataAsset", {}).get("saved"),
        }
    if limit == 9:
        diag = _diagnose_pilots(ctx)
        report_path = Path(ctx.run_dir) / "metahuman-pilot-report.json"
        report_path.write_text(json.dumps(diag, indent=2) + "\n")
        ctx.info(f"Wrote diagnostic pilot report -> {report_path}")
        return {
            "report": str(report_path),
            "mode": "diagnose",
            "groomsChecked": len(diag.get("grooms", {})),
            "survival01Count": len(diag.get("survival01", [])),
        }
    target = "female" if limit == 2 else "male"

    if force:
        ctx.info("metahuman-pilot: female headless EOS auth check (--force)")
        report = {"femalePilotAuth": _test_female_headless_auth(sub, ctx)}
        mode = "female-auth"
    elif only_slice:
        ctx.info(f"metahuman-pilot: configure-only pass ({target}, --only-slice)")
        cfg = _configure_female(sub, ctx) if target == "female" else _configure_male(sub, ctx)
        report = {f"{target}Pilot": cfg}
        mode = f"configure-{target}"
    else:
        ctx.info(f"metahuman-pilot: build-only pass ({target})")
        char_name = "MHC_Pilot_Female" if target == "female" else "MHC_Pilot_Male"
        report = {f"{target}Pilot": _build_character(sub, ctx, char_name)}
        report["assembledInventory"] = _inventory_assembled([f"{ASSEMBLED_DEST}/{char_name}"])
        mode = f"build-{target}"

    report_path = Path(ctx.run_dir) / "metahuman-pilot-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    ctx.info(f"Wrote pilot report -> {report_path}")
    key = f"{target}Pilot"
    return {
        "report": str(report_path),
        "mode": mode,
        f"{target}Ok": report.get(key, {}).get("canBuildAfter" if only_slice else "buildMetaHumanOk"),
        "femaleCanBuild": report.get("femalePilotAuth", {}).get("canBuildAfter"),
        "assembledCount": len(report.get("assembledInventory", [])),
    }
