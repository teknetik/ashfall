"""Author M_CombatFX_SnareGrid and MetaHuman backpack DataAssets in a headless UE editor run."""

import sys
import unreal


def ensure_dir(path: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def build_snare_material() -> str:
    pkg_path = "/Game/Ashfall/Ported/Combat/FX/M_CombatFX_SnareGrid"
    ensure_dir("/Game/Ashfall/Ported/Combat/FX")

    if unreal.EditorAssetLibrary.does_asset_exist(pkg_path):
        mat = unreal.load_asset(pkg_path)
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "M_CombatFX_SnareGrid",
            "/Game/Ashfall/Ported/Combat/FX",
            unreal.Material,
            unreal.MaterialFactoryNew(),
        )
    if not isinstance(mat, unreal.Material):
        raise RuntimeError(f"Failed to create/load {pkg_path}")

    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(mat)

    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", False)
    mat.set_editor_property("used_with_skeletal_mesh", True)

    def expr(cls_name, x, y, **props):
        cls = getattr(unreal, cls_name)
        node = mel.create_material_expression(mat, cls, x, y)
        for k, v in props.items():
            node.set_editor_property(k, v)
        return node

    def link(src, dst, out_pin="", in_pin=""):
        mel.connect_material_expressions(src, out_pin, dst, in_pin)

    # Parameters
    p_color = expr(
        "MaterialExpressionVectorParameter", -900, -240,
        parameter_name=unreal.Name("Color"),
        default_value=unreal.LinearColor(0.14, 0.95, 0.78, 1.0),
    )
    p_intensity = expr(
        "MaterialExpressionScalarParameter", -900, -60,
        parameter_name=unreal.Name("Intensity"),
        default_value=1.45,
    )
    p_offset = expr(
        "MaterialExpressionScalarParameter", -900, 420,
        parameter_name=unreal.Name("OutwardOffset"),
        default_value=2.2,
    )
    p_spacing = expr(
        "MaterialExpressionScalarParameter", -900, 60,
        parameter_name=unreal.Name("GridSpacing"),
        default_value=14.0,
    )
    p_thickness = expr(
        "MaterialExpressionScalarParameter", -900, 160,
        parameter_name=unreal.Name("LineThickness"),
        default_value=0.075,
    )
    p_opacity_scale = expr(
        "MaterialExpressionScalarParameter", -900, 260,
        parameter_name=unreal.Name("OpacityScale"),
        default_value=0.58,
    )
    p_scroll = expr(
        "MaterialExpressionScalarParameter", -1200, 120,
        parameter_name=unreal.Name("ScrollSpeed"),
        default_value=0.35,
    )

    # WorldPositionOffset: VertexNormalWS * OutwardOffset
    v_norm = expr("MaterialExpressionVertexNormalWS", -650, 380)
    wpo_mul = expr("MaterialExpressionMultiply", -420, 400)
    link(v_norm, wpo_mul, "", "A")
    link(p_offset, wpo_mul, "", "B")
    mel.connect_material_property(wpo_mul, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)

    # Scrolling world-space 3D grid coordinates
    wpos = expr("MaterialExpressionWorldPosition", -1200, -40)
    time_node = expr("MaterialExpressionTime", -1200, 220)
    up_vec = expr(
        "MaterialExpressionConstant3Vector", -1200, 310,
        constant=unreal.LinearColor(0.0, 0.0, 1.0, 0.0),
    )
    drift_scalar = expr("MaterialExpressionMultiply", -1020, 160)
    link(time_node, drift_scalar, "", "A")
    link(p_scroll, drift_scalar, "", "B")
    drift_step = expr("MaterialExpressionMultiply", -860, 160)
    link(drift_scalar, drift_step, "", "A")
    link(p_spacing, drift_step, "", "B")
    drift_vec = expr("MaterialExpressionMultiply", -700, 240)
    link(up_vec, drift_vec, "", "A")
    link(drift_step, drift_vec, "", "B")

    pos_shifted = expr("MaterialExpressionAdd", -680, 0)
    link(wpos, pos_shifted, "", "A")
    link(drift_vec, pos_shifted, "", "B")

    coord = expr("MaterialExpressionDivide", -540, 0)
    link(pos_shifted, coord, "", "A")
    link(p_spacing, coord, "", "B")

    frac = expr("MaterialExpressionFrac", -400, 0)
    link(coord, frac, "", "Input")

    one_minus_f = expr("MaterialExpressionOneMinus", -260, 60)
    link(frac, one_minus_f, "", "Input")

    dist3 = expr("MaterialExpressionMin", -120, 0)
    link(frac, dist3, "", "A")
    link(one_minus_f, dist3, "", "B")

    def make_axis_line(channel: str, y_off: int):
        mask = expr(
            "MaterialExpressionComponentMask", 20, y_off,
            r=(channel == "R"), g=(channel == "G"), b=(channel == "B"), a=False,
        )
        link(dist3, mask, "", "Input")
        sub = expr("MaterialExpressionSubtract", 160, y_off)
        link(mask, sub, "", "A")
        link(p_thickness, sub, "", "B")
        c_soft = expr("MaterialExpressionConstant", 160, y_off + 65, r=0.035)
        div = expr("MaterialExpressionDivide", 300, y_off)
        link(sub, div, "", "A")
        link(c_soft, div, "", "B")
        clamped = expr("MaterialExpressionClamp", 440, y_off, min_default=0.0, max_default=1.0)
        link(div, clamped, "", "Input")
        line = expr("MaterialExpressionOneMinus", 580, y_off)
        link(clamped, line, "", "Input")
        return line

    line_x = make_axis_line("R", -160)
    line_y = make_axis_line("G", -20)
    line_z = make_axis_line("B", 120)

    max_xy = expr("MaterialExpressionMax", 720, -90)
    link(line_x, max_xy, "", "A")
    link(line_y, max_xy, "", "B")
    grid_mask = expr("MaterialExpressionMax", 860, 10)
    link(max_xy, grid_mask, "", "A")
    link(line_z, grid_mask, "", "B")

    # Subtle Fresnel edge shimmer
    fresnel = expr("MaterialExpressionFresnel", 720, 220, exponent=3.0, base_reflect_fraction=0.04)

    # Emissive = Color * Intensity * (0.28 + 1.35 * GridMask)
    c_grid_boost = expr("MaterialExpressionConstant", 860, -140, r=1.35)
    c_base_glow = expr("MaterialExpressionConstant", 860, -210, r=0.28)
    grid_scaled = expr("MaterialExpressionMultiply", 1020, -100)
    link(grid_mask, grid_scaled, "", "A")
    link(c_grid_boost, grid_scaled, "", "B")
    emissive_factor = expr("MaterialExpressionAdd", 1160, -140)
    link(c_base_glow, emissive_factor, "", "A")
    link(grid_scaled, emissive_factor, "", "B")

    col_int = expr("MaterialExpressionMultiply", 1020, -260)
    link(p_color, col_int, "", "A")
    link(p_intensity, col_int, "", "B")
    emissive_out = expr("MaterialExpressionMultiply", 1300, -200)
    link(col_int, emissive_out, "", "A")
    link(emissive_factor, emissive_out, "", "B")
    mel.connect_material_property(emissive_out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    # Opacity = Clamp((GridMask * 0.42 + Fresnel * 0.12) * OpacityScale, 0, 1)
    c_grid_op = expr("MaterialExpressionConstant", 860, 140, r=0.42)
    c_fres_op = expr("MaterialExpressionConstant", 860, 280, r=0.12)
    grid_op = expr("MaterialExpressionMultiply", 1020, 100)
    link(grid_mask, grid_op, "", "A")
    link(c_grid_op, grid_op, "", "B")
    fres_op = expr("MaterialExpressionMultiply", 1020, 240)
    link(fresnel, fres_op, "", "A")
    link(c_fres_op, fres_op, "", "B")
    op_sum = expr("MaterialExpressionAdd", 1160, 160)
    link(grid_op, op_sum, "", "A")
    link(fres_op, op_sum, "", "B")
    op_scaled = expr("MaterialExpressionMultiply", 1300, 200)
    link(op_sum, op_scaled, "", "A")
    link(p_opacity_scale, op_scaled, "", "B")
    op_clamped = expr("MaterialExpressionClamp", 1440, 200, min_default=0.0, max_default=1.0)
    link(op_scaled, op_clamped, "", "Input")
    mel.connect_material_property(op_clamped, "", unreal.MaterialProperty.MP_OPACITY)

    try:
        mel.recompile_material(mat)
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning(f"recompile_material note (-nullrhi expected): {exc}")
    saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(mat, False))
    print(f"[snare] saved {pkg_path}: {saved}")
    return pkg_path


def _create_or_load_clothing_da(asset_name: str):
    items_dir = "/Game/Ashfall/MetaHumans/Items"
    ensure_dir(items_dir)
    pkg = f"{items_dir}/{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(pkg):
        da = unreal.load_asset(f"{pkg}.{asset_name}")
        if da is not None:
            return da
    fac = unreal.DataAssetFactory()
    fac.set_editor_property("data_asset_class", unreal.AshfallClothingItemData)
    da = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, items_dir, unreal.AshfallClothingItemData, fac
    )
    if da is None:
        raise RuntimeError(f"Failed creating {pkg}")
    return da


def _probe_bounds_and_spine():
    mh_body = unreal.load_asset(
        "/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh.SKM_MHC_Pilot_Male_BodyMesh"
    )
    mh_pack = unreal.load_asset("/Game/Ashfall/MetaHumans/Outfits/Survival01/Sk_Backpack.Sk_Backpack")
    ward_cargo = unreal.load_asset("/Game/Ashfall/Characters/Garments/SK_Cloth_WardCargoRig.SK_Cloth_WardCargoRig")
    ward_field = unreal.load_asset("/Game/Ashfall/Characters/Garments/SK_Cloth_WardPackField.SK_Cloth_WardPackField")
    ruck_sm = unreal.load_asset(
        "/Game/Ashfall/Ported/Meshes/SM_b6f3e917ce2daabcbba486d81f59eca7_n8702613611514126381.SM_b6f3e917ce2daabcbba486d81f59eca7_n8702613611514126381"
    )
    ruck_mi = unreal.load_asset(
        "/Game/Ashfall/Ported/Materials/MI_141aada29032b04968fdb671343627f1_2100000.MI_141aada29032b04968fdb671343627f1_2100000"
    )

    for label, asset in [
        ("mh_body", mh_body),
        ("mh_pack", mh_pack),
        ("ward_cargo", ward_cargo),
        ("ward_field", ward_field),
        ("ruck_sm", ruck_sm),
    ]:
        if asset is None:
            raise RuntimeError(f"Missing required asset: {label}")
        b = asset.get_bounds() if hasattr(asset, "get_bounds") else asset.get_bounding_box()
        print(f"[bounds] {label}: {b}")

    # Measure spine_03 world transform in component space using a transient USkeletalMeshComponent
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world is not None and mh_body is not None:
        tmp = unreal.SkeletalMeshComponent()
        tmp.set_skeletal_mesh_asset(mh_body)
        idx = tmp.get_bone_index(unreal.Name("spine_03"))
        print(f"[spine_03] bone index on mh_body: {idx}")

    return mh_pack, ward_cargo, ward_field, ruck_sm, ruck_mi


def build_pack_data_assets() -> None:
    mh_pack, ward_cargo, ward_field, ruck_sm, ruck_mi = _probe_bounds_and_spine()

    # In MetaHuman SKM_MHC_Pilot_Male_BodyMesh component space:
    #   spine_03 bone sits at roughly (0, 0, ~123 cm) with +X along spine up, +Y forward, +Z left (or similar);
    #   Sk_Backpack bounds tell us where the MetaHuman backpack sits on the back.
    # For SK_Cloth_WardCargoRig / SK_Cloth_WardPackField (authored on SKEL_AshfallHumanoid upright at +Z=up, root at 0):
    #   Wait — their vertices are authored around Z=110..150 in mannequin space!
    #   Let's check their bounds to compute exact offsets relative to spine_03.
    mh_b = mh_pack.get_bounds()
    cargo_b = ward_cargo.get_bounds()
    field_b = ward_field.get_bounds()
    ruck_b = ruck_sm.get_bounds()

    print(
        f"[pack-centers] mh_pack=({mh_b.origin.x:.1f},{mh_b.origin.y:.1f},{mh_b.origin.z:.1f}) ext=({mh_b.box_extent.x:.1f},{mh_b.box_extent.y:.1f},{mh_b.box_extent.z:.1f}) | "
        f"cargo=({cargo_b.origin.x:.1f},{cargo_b.origin.y:.1f},{cargo_b.origin.z:.1f}) ext=({cargo_b.box_extent.x:.1f},{cargo_b.box_extent.y:.1f},{cargo_b.box_extent.z:.1f}) | "
        f"field=({field_b.origin.x:.1f},{field_b.origin.y:.1f},{field_b.origin.z:.1f}) ext=({field_b.box_extent.x:.1f},{field_b.box_extent.y:.1f},{field_b.box_extent.z:.1f}) | "
        f"ruck=({ruck_b.origin.x:.1f},{ruck_b.origin.y:.1f},{ruck_b.origin.z:.1f}) ext=({ruck_b.box_extent.x:.1f},{ruck_b.box_extent.y:.1f},{ruck_b.box_extent.z:.1f})"
    )

    # Measure spine_03 component-space transform via a temporary SkeletalMeshActor in the editor world (never saved).
    mh_body = unreal.load_asset(
        "/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh.SKM_MHC_Pilot_Male_BodyMesh"
    )
    t_spine = unreal.Transform(
        location=unreal.Vector(0.0, 0.0, 122.0),
        rotation=unreal.Rotator(-90.0, 0.0, 0.0),
        scale=unreal.Vector(1.0, 1.0, 1.0),
    )
    actor = None
    try:
        ed_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        actor = ed_sub.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0.0, 0.0, 0.0))
        sk_comp = actor.skeletal_mesh_component
        sk_comp.set_skeletal_mesh_asset(mh_body)
        t_spine = sk_comp.get_socket_transform(unreal.Name("spine_03"), unreal.RelativeTransformSpace.RTS_COMPONENT)
        sl = t_spine.translation
        sr = t_spine.rotation.rotator()
        print(f"[spine_03 CS] loc=({sl.x:.2f},{sl.y:.2f},{sl.z:.2f}) rot=({sr.pitch:.2f},{sr.yaw:.2f},{sr.roll:.2f})")
    except Exception as exc:  # noqa: BLE001
        print(f"[spine_03 CS] fallback note: {exc}")
    finally:
        if actor is not None:
            actor.destroy_actor()

    # Desired component-space transform for upright character-space packs (WardCargoRig & WardPackField)
    # so their pack center lands at mh_b.origin:
    inv_spine = unreal.MathLibrary.invert_transform(t_spine)

    def compute_rel_for_upright_pack(pack_bounds, scale=1.0, yaw_deg=0.0):
        # Pack mesh is upright (+Z up) in its own local space, centered at pack_bounds.origin.
        rot = unreal.Rotator(0.0, yaw_deg, 0.0)
        rot_scale_only = unreal.Transform(
            location=unreal.Vector(0.0, 0.0, 0.0),
            rotation=rot,
            scale=unreal.Vector(scale, scale, scale),
        )
        rotated_origin = unreal.MathLibrary.transform_location(rot_scale_only, pack_bounds.origin)
        desired_comp_loc = mh_b.origin - rotated_origin
        desired_comp = unreal.Transform(
            location=desired_comp_loc,
            rotation=rot,
            scale=unreal.Vector(scale, scale, scale),
        )
        # In UE row-vector convention: Transform_in_parent * Parent_to_component = Child_to_component
        rel = unreal.MathLibrary.compose_transforms(desired_comp, inv_spine)
        check = unreal.MathLibrary.compose_transforms(rel, t_spine)
        err = (check.translation - desired_comp.translation).length()
        if err > 0.5:
            # Fallback if ComposeTransforms order is reversed
            rel = unreal.MathLibrary.compose_transforms(inv_spine, desired_comp)
        return rel

    rel_cargo = compute_rel_for_upright_pack(cargo_b, 0.96, 0.0)
    rel_field = compute_rel_for_upright_pack(field_b, 0.96, 0.0)

    # Static rucksack mesh: compute scale to match mh_pack height (~42-48 cm) and center at mh_b.origin
    ruck_max_dim = max(0.01, ruck_b.box_extent.x * 2.0, ruck_b.box_extent.y * 2.0, ruck_b.box_extent.z * 2.0)
    mh_max_dim = max(20.0, mh_b.box_extent.x * 2.0, mh_b.box_extent.y * 2.0, mh_b.box_extent.z * 2.0)
    ruck_scale = min(1.35, max(0.55, mh_max_dim / ruck_max_dim * 0.92))
    # ruck_sm origin has +Y=+16 (back faces +Y in its own mesh space), so rotate 180 yaw to face character back (-Y)
    rel_ruck = compute_rel_for_upright_pack(ruck_b, ruck_scale, 180.0)

    specs = [
        {
            "asset": "DA_Cloth_MH_FramePack",
            "item_id": "mh_frame_pack",
            "display_name": "Karaveen Frame Pack",
            "linked_id": "frame_pack",
            "sk_mesh": ward_cargo,
            "sm_mesh": None,
            "mat": None,
            "rel": rel_cargo,
        },
        {
            "asset": "DA_Cloth_MH_PatrolPack",
            "item_id": "mh_patrol_pack",
            "display_name": "Warden Patrol Pack",
            "linked_id": "warden_patrol_pack",
            "sk_mesh": ward_field,
            "sm_mesh": None,
            "mat": None,
            "rel": rel_field,
        },
        {
            "asset": "DA_Cloth_MH_CanvasRucksack",
            "item_id": "mh_canvas_rucksack",
            "display_name": "Stitched Canvas Rucksack",
            "linked_id": "canvas_rucksack",
            "sk_mesh": None,
            "sm_mesh": ruck_sm,
            "mat": ruck_mi,
            "rel": rel_ruck,
        },
    ]

    for sp in specs:
        da = _create_or_load_clothing_da(sp["asset"])
        da.set_editor_property("item_id", unreal.Name(sp["item_id"]))
        da.set_editor_property("display_name", unreal.Text(sp["display_name"]))
        da.set_editor_property("slot", unreal.AshfallClothingSlot.BACK_GEAR)
        da.set_editor_property("linked_equipment_id", unreal.Name(sp["linked_id"]))
        da.set_editor_property("attach_socket_name", unreal.Name("spine_03"))
        da.set_editor_property("attach_relative_transform", sp["rel"])
        da.set_editor_property("mesh", sp["sk_mesh"])
        da.set_editor_property("static_mesh", sp["sm_mesh"])
        if sp["mat"] is not None:
            da.set_editor_property("material_override", sp["mat"])
        saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(da, False))
        print(f"[pack-da] saved {sp['asset']}: {saved} rel={sp['rel']}")


def main():
    build_snare_material()
    build_pack_data_assets()
    return 0


if __name__ == "__main__":
    sys.exit(main())
