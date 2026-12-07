"""Step `metahuman-rig`: IKR_AshfallMetaHuman, retargeting of all 12 gameplay clips, CR_AshfallMetaHumanIK, and ABPs."""
import json
from pathlib import Path

import unreal

from . import paths, rig_pipeline, ue, wardrobe_setup


MH_ROOT = "/Game/Ashfall/MetaHumans"
RIG_DIR = MH_ROOT + "/Rig"
ANIMS_DIR = MH_ROOT + "/Animations"

PREVIEW_MESH_PATH = "/Game/Ashfall/MetaHumans/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh"
IKR_PATH = RIG_DIR + "/IKR_AshfallMetaHuman"
CR_PATH = RIG_DIR + "/CR_AshfallMetaHumanIK"
BS_PATH = RIG_DIR + "/BS_AshfallMetaHumanLocomotion1D"
ABP_PERSON_PATH = RIG_DIR + "/ABP_AshfallPersonMetaHuman"
ABP_PLAYER_PATH = RIG_DIR + "/ABP_AshfallPlayerMetaHuman"

COLONIST_ROLES = (
    "carry_box",
    "pickup_low",
    "place_low",
    "load_bed",
    "unload_bed",
    "sit_drive",
    "enter_vehicle",
    "exit_vehicle",
)


def _save(asset):
    pkg = str(asset.get_path_name()).split(".")[0]
    if not pkg.startswith(MH_ROOT + "/"):
        raise RuntimeError(f"Refusing to save outside {MH_ROOT}: {pkg}")
    return unreal.EditorAssetLibrary.save_loaded_asset(asset, False)


def _mkdir(folder: str):
    if not unreal.EditorAssetLibrary.does_directory_exist(folder):
        unreal.EditorAssetLibrary.make_directory(folder)


def _create_asset(package_path: str, asset_class, factory):
    pkg = package_path.split(".")[0]
    if not pkg.startswith(MH_ROOT + "/"):
        raise RuntimeError(f"Refusing write outside {MH_ROOT}: {pkg}")
    existing = ue.load(pkg)
    if existing is not None:
        return existing
    folder, _, name = pkg.rpartition("/")
    _mkdir(folder)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, asset_class, factory)
    if asset is None:
        raise RuntimeError(f"create_asset returned None for {pkg}")
    return asset


def _resolve_metahuman_chains(bones: list[str]) -> tuple[dict[str, tuple[str, str, str | None]], str, str]:
    bone_set = set(bones)
    root_bone = "root" if "root" in bone_set else bones[0]
    pelvis_bone = "pelvis" if "pelvis" in bone_set else root_bone

    spine_candidates = [b for b in ("spine_01", "spine_02", "spine_03", "spine_04", "spine_05") if b in bone_set]
    neck_candidates = [b for b in ("neck_01", "neck_02") if b in bone_set]
    if not spine_candidates or not neck_candidates:
        raise RuntimeError(f"Unexpected MetaHuman spine/neck bones: {bones[:30]}")

    chains = {
        "Spine": (spine_candidates[0], spine_candidates[-1], None),
        "Neck": (neck_candidates[0], neck_candidates[-1], None),
        "Head": ("head", "head", None),
        "LeftClavicle": ("clavicle_l", "clavicle_l", None),
        "LeftArm": ("upperarm_l", "hand_l", "LeftHandGoal"),
        "RightClavicle": ("clavicle_r", "clavicle_r", None),
        "RightArm": ("upperarm_r", "hand_r", "RightHandGoal"),
        "LeftLeg": ("thigh_l", "ball_l", "LeftFootGoal"),
        "RightLeg": ("thigh_r", "ball_r", "RightFootGoal"),
    }
    for side_cap, side_sfx in (("Left", "l"), ("Right", "r")):
        for digit in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            b1 = f"{digit.lower()}_01_{side_sfx}"
            b3 = f"{digit.lower()}_03_{side_sfx}"
            if b1 in bone_set and b3 in bone_set:
                chains[f"{side_cap}{digit}"] = (b1, b3, None)
    return chains, root_bone, pelvis_bone


def _create_ik_rig(sk: unreal.SkeletalMesh, skel: unreal.Skeleton, ctx) -> tuple[dict, dict]:
    bones = wardrobe_setup._skeleton_bone_names(skel)
    if not bones:
        raise RuntimeError(f"Skeleton {skel.get_path_name()} returned 0 bones")
    chains, root_bone, pelvis_bone = _resolve_metahuman_chains(bones)

    ik_rig = ue.load(IKR_PATH)
    if ik_rig is None:
        _mkdir(RIG_DIR)
        ik_rig = unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(RIG_DIR, "IKR_AshfallMetaHuman")
        if ik_rig is None:
            raise RuntimeError(f"create_new_ik_rig_asset returned None for {IKR_PATH}")

    ctrl = unreal.IKRigController.get_controller(ik_rig)
    ctrl.set_skeletal_mesh(sk)

    for ch in list(ctrl.get_retarget_chains() or []):
        ctrl.remove_retarget_chain(ch.chain_name)

    ctrl.set_retarget_root(unreal.Name(pelvis_bone))
    try:
        ctrl.set_root_motion_bone(unreal.Name(root_bone))
    except Exception as exc:
        ctx.warn(f"IKR_AshfallMetaHuman set_root_motion_bone({root_bone}): {exc}")

    solver_idx = 0
    if ctrl.get_num_solvers() == 0:
        try:
            solver_idx = int(ctrl.add_solver("/Script/IKRig.IKRigFullBodyIKSolver"))
            ctrl.set_start_bone(unreal.Name(pelvis_bone), solver_idx)
        except Exception as exc:
            solver_idx = -1
            ctx.warn(f"IKR_AshfallMetaHuman add_solver: {exc}")

    for chain_name, (start_b, end_b, goal_name) in chains.items():
        if goal_name and solver_idx >= 0:
            try:
                if ctrl.get_goal(unreal.Name(goal_name)) is None:
                    ctrl.add_new_goal(unreal.Name(goal_name), unreal.Name(end_b))
                ctrl.connect_goal_to_solver(unreal.Name(goal_name), solver_idx)
            except Exception as exc:
                ctx.warn(f"IKR_AshfallMetaHuman goal {goal_name}: {exc}")
        g_name = unreal.Name(goal_name) if goal_name else unreal.Name("None")
        ctrl.add_retarget_chain(unreal.Name(chain_name), unreal.Name(start_b), unreal.Name(end_b), g_name)

    validation = None
    if hasattr(ctrl, "validate_ik_rig"):
        rep = ctrl.validate_ik_rig(sk)
        validation = {
            "isValid": bool(rep.is_valid),
            "errors": [str(x) for x in rep.errors],
            "warnings": [str(x) for x in rep.warnings],
        }
    _save(ik_rig)
    return chains, {
        "path": IKR_PATH,
        "boneCount": len(bones),
        "firstBones": bones[:25],
        "chains": len(chains),
        "validation": validation,
    }


def _create_retargeter(rtg_path: str, src_rig_path: str, src_mesh_path: str, tgt_sk: unreal.SkeletalMesh, src_chains, target_chains: dict, ctx) -> dict:
    rtg = _create_asset(rtg_path, unreal.IKRetargeter, unreal.IKRetargetFactory())
    src_rig = ue.load(src_rig_path)
    tgt_rig = ue.load(IKR_PATH)
    src_sk = ue.load(src_mesh_path)
    if not (rtg and src_rig and tgt_rig and src_sk and tgt_sk):
        raise RuntimeError(f"Missing rig/mesh for {rtg_path} (src_rig={src_rig_path} src_sk={src_mesh_path})")

    ctrl = unreal.IKRetargeterController.get_controller(rtg)
    sot = unreal.RetargetSourceOrTarget
    ctrl.set_ik_rig(sot.SOURCE, src_rig)
    ctrl.set_ik_rig(sot.TARGET, tgt_rig)
    ctrl.set_preview_mesh(sot.SOURCE, src_sk)
    ctrl.set_preview_mesh(sot.TARGET, tgt_sk)

    if ctrl.get_num_retarget_ops() == 0:
        ctrl.add_default_ops()
    else:
        try:
            ctrl.assign_ik_rig_to_all_ops(sot.SOURCE, src_rig)
            ctrl.assign_ik_rig_to_all_ops(sot.TARGET, tgt_rig)
        except Exception:
            pass

    for op_idx in range(ctrl.get_num_retarget_ops() - 1, -1, -1):
        try:
            op_ctrl = ctrl.get_op_controller(op_idx)
            if op_ctrl is not None and "RootMotion" in type(op_ctrl).__name__:
                ctrl.remove_retarget_op(op_idx)
        except Exception:
            pass

    try:
        ctrl.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    except Exception:
        pass
    for chain_name in target_chains:
        if chain_name in src_chains:
            ctrl.set_source_chain(unreal.Name(chain_name), unreal.Name(chain_name))

    try:
        ctrl.set_current_retarget_pose(unreal.Name("Default"), sot.TARGET)
        ctrl.reset_retarget_pose(unreal.Name("Default"), [], sot.TARGET)
        ctrl.auto_align_all_bones(sot.TARGET)
    except Exception as exc:
        ctx.warn(f"{rtg_path} align warning: {exc}")

    validation = None
    if hasattr(ctrl, "validate_retargeter"):
        rep = ctrl.validate_retargeter(src_sk, tgt_sk)
        validation = {
            "isReady": bool(rep.is_ready),
            "errors": [str(x) for x in rep.errors],
            "warnings": [str(x) for x in rep.warnings],
        }
    _save(rtg)
    return {"path": rtg_path, "validation": validation}


def _rename_overwrite(old_pkg: str, new_pkg: str):
    if old_pkg == new_pkg:
        return
    if unreal.EditorAssetLibrary.does_asset_exist(new_pkg):
        unreal.EditorAssetLibrary.delete_asset(new_pkg)
    if not unreal.EditorAssetLibrary.rename_asset(old_pkg, new_pkg):
        raise RuntimeError(f"Failed rename {old_pkg} -> {new_pkg}")


def _batch_retarget(rtg_path: str, src_mesh_path: str, tgt_sk: unreal.SkeletalMesh, role_to_src_pkg: dict[str, str], ctx, force: bool = False) -> dict:
    _mkdir(ANIMS_DIR)
    pending = {}
    out = {}
    for role, src_pkg in role_to_src_pkg.items():
        dst_pkg = f"{ANIMS_DIR}/A_MetaHuman_{role}"
        if not force and unreal.EditorAssetLibrary.does_asset_exist(dst_pkg):
            seq = ue.load(dst_pkg)
            if seq is not None:
                model = seq.get_data_model() if hasattr(seq, "get_data_model") else None
                out[role] = {
                    "path": dst_pkg,
                    "status": "cached",
                    "durationSec": round(float(seq.get_play_length()), 3),
                    "numKeys": int(model.get_number_of_keys()) if model else None,
                    "numTracks": int(model.get_num_bone_tracks()) if model else None,
                }
                continue
        if not unreal.EditorAssetLibrary.does_asset_exist(src_pkg):
            out[role] = {"path": dst_pkg, "status": "missing_source", "source": src_pkg}
            ctx.error(f"Missing source clip for {role}: {src_pkg}")
            continue
        pending[role] = src_pkg

    if not pending:
        return out

    rtg = ue.load(rtg_path)
    src_sk = ue.load(src_mesh_path)
    asset_data = []
    src_to_role = {}
    for role, src_pkg in pending.items():
        seq = ue.load(src_pkg)
        if seq is not None:
            asset_data.append(unreal.AssetRegistryHelpers.create_asset_data(seq))
            src_to_role[paths.object_path_to_package(src_pkg)] = role

    inputs = unreal.IKRetargetBatchOperationInputs()
    inputs.set_editor_property("assets_to_retarget", asset_data)
    inputs.set_editor_property("source_mesh", src_sk)
    inputs.set_editor_property("target_mesh", tgt_sk)
    inputs.set_editor_property("ik_retarget_asset", rtg)
    inputs.set_editor_property("prefix", "_tmp_mh_")
    inputs.set_editor_property("target_path", ANIMS_DIR)
    inputs.set_editor_property("use_source_path", False)
    inputs.set_editor_property("overwrite_existing_files", True)
    inputs.set_editor_property("include_referenced_assets", False)

    results = unreal.IKRetargetBatchOperation.run_batch_retarget_with_results(inputs)
    for r in results:
        src_p = paths.object_path_to_package(str(r.source_asset.package_name))
        raw_p = paths.object_path_to_package(str(r.retargeted_asset.package_name))
        role = src_to_role.get(src_p)
        if not role or not raw_p or raw_p == "None":
            continue
        final_pkg = f"{ANIMS_DIR}/A_MetaHuman_{role}"
        _rename_overwrite(raw_p, final_pkg)
        seq = ue.load(final_pkg)
        if seq is not None:
            seq.set_editor_property("enable_root_motion", False)
            seq.set_editor_property("force_root_lock", False)
            _save(seq)
            model = seq.get_data_model() if hasattr(seq, "get_data_model") else None
            out[role] = {
                "path": final_pkg,
                "status": "retargeted",
                "durationSec": round(float(seq.get_play_length()), 3),
                "numKeys": int(model.get_number_of_keys()) if model else None,
                "numTracks": int(model.get_num_bone_tracks()) if model else None,
            }
        else:
            out[role] = {"path": final_pkg, "status": "failed_load"}
            ctx.error(f"Failed loading retargeted MetaHuman clip {final_pkg}")
    return out


def _create_control_rig(sk: unreal.SkeletalMesh, ctx) -> dict:
    spec = rig_pipeline.build_control_rig_spec()
    cr_bp = ue.load(CR_PATH)
    if cr_bp is None:
        _mkdir(RIG_DIR)
        cr_bp = unreal.ControlRigBlueprintFactory.create_new_control_rig_asset(CR_PATH, False)
        if cr_bp is None:
            raise RuntimeError(f"create_new_control_rig_asset returned None for {CR_PATH}")

    lib = unreal.ControlRigBlueprintLibrary
    lib.set_preview_mesh(cr_bp, sk, True)
    try:
        hier_ctrl = cr_bp.get_hierarchy_controller()
        hier = hier_ctrl.get_hierarchy() if hier_ctrl is not None else None
        if hier_ctrl is not None and (hier is None or hier.num() == 0):
            hier_ctrl.import_bones_from_skeletal_mesh(sk, unreal.Name(), False, False, False, False, False)
    except Exception as exc:
        ctx.warn(f"CR_AshfallMetaHumanIK import_bones: {exc}")

    existing_vars = {str(v.name) for v in (cr_bp.get_member_variables() or [])}
    added_vars = 0
    for v in spec["variables"]:
        if v["name"] in existing_vars:
            continue
        cr_bp.add_member_variable(unreal.Name(v["name"]), v["cppType"], bool(v["public"]), False, v["default"])
        added_vars += 1

    vm_ctrl = lib.get_controller(cr_bp)
    model = lib.get_model(cr_bp)
    links_created = 0
    existing_titles = {str(n.get_node_title()) for n in model.get_nodes()} if model is not None else set()
    has_units = model is not None and any("Ashfall" in str(n.get_fname()) or "Ashfall" in t for n, t in zip(model.get_nodes(), existing_titles))
    has_expressive = model is not None and any("Expressive" in str(n.get_fname()) or "Expressive" in t for n, t in zip(model.get_nodes(), existing_titles))
    needs_rebuild = (not has_units) or (not has_expressive) or (added_vars > 0)

    if model is not None and needs_rebuild:
        if len(model.get_nodes()) > 0:
            vm_ctrl.remove_nodes(list(model.get_nodes()), True, False)

        node_specs = (
            ("/Script/ControlRig.RigUnit_BeginExecution", "Execute", unreal.Vector2D(0.0, 0.0), "ForwardsSolve"),
            ("/Script/Ashfall.RigUnit_AshfallArmPoseCorrect", "Execute", unreal.Vector2D(360.0, 0.0), "AshfallArmPoseCorrect"),
            ("/Script/Ashfall.RigUnit_AshfallFootGroundIK", "Execute", unreal.Vector2D(760.0, 0.0), "AshfallFootGroundIK"),
            ("/Script/Ashfall.RigUnit_AshfallExpressivePose", "Execute", unreal.Vector2D(980.0, 0.0), "AshfallExpressivePose"),
            ("/Script/Ashfall.RigUnit_AshfallHandTwoBoneIK", "Execute", unreal.Vector2D(1320.0, 0.0), "AshfallHandTwoBoneIK"),
            ("/Script/Ashfall.RigUnit_AshfallHeadLookAt", "Execute", unreal.Vector2D(2160.0, 0.0), "AshfallHeadLookAt"),
        )
        created = {}
        for struct_path, method_name, pos, node_name in node_specs:
            node = vm_ctrl.add_unit_node_from_struct_path(struct_path, unreal.Name(method_name), pos, node_name, True, False)
            if node is not None:
                created[node_name] = node
            else:
                ctx.error(f"CR_AshfallMetaHumanIK: add_unit_node None for {node_name}")

        def _exec_pin(node):
            return node.find_pin("ExecutePin") or node.find_pin("ExecuteContext")

        def _add_var(var_name, cpp_type, is_getter, pos, node_name):
            if cpp_type.startswith("/Script/"):
                short = "FTransform" if cpp_type.endswith("Transform") else "FVector"
                vn = vm_ctrl.add_variable_node_from_object_path(unreal.Name(var_name), short, cpp_type, is_getter, "", pos, node_name, True, False)
            else:
                vn = vm_ctrl.add_variable_node(unreal.Name(var_name), cpp_type, None, is_getter, "", pos, node_name, True, False)
            if vn is not None:
                created[node_name] = vn
            return vn

        set_l = _add_var("LeftHandErrorCm", "float", False, unreal.Vector2D(1480.0, 20.0), "Set_LeftHandErrorCm")
        set_r = _add_var("RightHandErrorCm", "float", False, unreal.Vector2D(1660.0, 20.0), "Set_RightHandErrorCm")
        set_c = _add_var("HandSampleCounter", "float", False, unreal.Vector2D(1840.0, 20.0), "Set_HandSampleCounter")

        exec_order = (
            "ForwardsSolve",
            "AshfallArmPoseCorrect",
            "AshfallFootGroundIK",
            "AshfallExpressivePose",
            "AshfallHandTwoBoneIK",
            "Set_LeftHandErrorCm",
            "Set_RightHandErrorCm",
            "Set_HandSampleCounter",
            "AshfallHeadLookAt",
        )
        for a_name, b_name in zip(exec_order, exec_order[1:]):
            na, nb = created.get(a_name), created.get(b_name)
            if na is not None and nb is not None:
                pa, pb = _exec_pin(na), _exec_pin(nb)
                if pa is not None and pb is not None and vm_ctrl.add_link(pa.get_pin_path(), pb.get_pin_path(), True, False):
                    links_created += 1

        hand_node = created.get("AshfallHandTwoBoneIK")
        for out_pin_name, setter in (("LeftHandErrorCm", set_l), ("RightHandErrorCm", set_r), ("HandSampleCounter", set_c)):
            if hand_node is not None and setter is not None:
                po = hand_node.find_pin(out_pin_name)
                pi = setter.find_pin("Value")
                if po is not None and pi is not None and vm_ctrl.add_link(po.get_pin_path(), pi.get_pin_path(), True, False):
                    links_created += 1

        var_types = {v["name"]: v["cppType"] for v in spec["variables"]}
        input_bindings = (
            ("AshfallArmPoseCorrect", "Weight", "ArmCorrectionWeight", unreal.Vector2D(160.0, 140.0)),
            ("AshfallArmPoseCorrect", "FingerCurlDeg", "FingerCurlDeg", unreal.Vector2D(160.0, 210.0)),
            ("AshfallArmPoseCorrect", "ThumbCurlDeg", "ThumbCurlDeg", unreal.Vector2D(160.0, 280.0)),
            ("AshfallArmPoseCorrect", "TorsoClearanceRadiusCm", "TorsoClearanceRadiusCm", unreal.Vector2D(160.0, 350.0)),
            ("AshfallFootGroundIK", "Weight", "FootIKAlpha", unreal.Vector2D(540.0, 140.0)),
            ("AshfallExpressivePose", "ArmWeights", "ExpressiveArmWeights", unreal.Vector2D(760.0, 140.0)),
            ("AshfallExpressivePose", "LeftHandNorm", "ExpressiveLeftHandNorm", unreal.Vector2D(760.0, 210.0)),
            ("AshfallExpressivePose", "RightHandNorm", "ExpressiveRightHandNorm", unreal.Vector2D(760.0, 280.0)),
            ("AshfallExpressivePose", "LeftPoleBias", "ExpressiveLeftPoleBias", unreal.Vector2D(760.0, 350.0)),
            ("AshfallExpressivePose", "RightPoleBias", "ExpressiveRightPoleBias", unreal.Vector2D(760.0, 420.0)),
            ("AshfallExpressivePose", "LeftHandPose", "ExpressiveLeftHandPose", unreal.Vector2D(760.0, 490.0)),
            ("AshfallExpressivePose", "RightHandPose", "ExpressiveRightHandPose", unreal.Vector2D(760.0, 560.0)),
            ("AshfallExpressivePose", "SpineAngles", "ExpressiveSpineAngles", unreal.Vector2D(760.0, 630.0)),
            ("AshfallExpressivePose", "ShoulderShrug", "ExpressiveShoulderShrug", unreal.Vector2D(760.0, 700.0)),
            ("AshfallExpressivePose", "TorsoClearanceRadiusCm", "TorsoClearanceRadiusCm", unreal.Vector2D(160.0, 350.0)),
            ("AshfallExpressivePose", "SuppressHandIKWeight", "HandIKWeight", unreal.Vector2D(940.0, 140.0)),
            ("AshfallHandTwoBoneIK", "Weight", "HandIKWeight", unreal.Vector2D(940.0, 140.0)),
            ("AshfallHandTwoBoneIK", "LeftHandTargetCS", "LeftHandTargetCS", unreal.Vector2D(940.0, 210.0)),
            ("AshfallHandTwoBoneIK", "RightHandTargetCS", "RightHandTargetCS", unreal.Vector2D(940.0, 280.0)),
            ("AshfallHandTwoBoneIK", "LeftPoleCS", "LeftPoleCS", unreal.Vector2D(940.0, 350.0)),
            ("AshfallHandTwoBoneIK", "RightPoleCS", "RightPoleCS", unreal.Vector2D(940.0, 420.0)),
            ("AshfallHeadLookAt", "Weight", "LookAtWeight", unreal.Vector2D(1800.0, 140.0)),
            ("AshfallHeadLookAt", "GazeYawDeg", "GazeYawDeg", unreal.Vector2D(1800.0, 210.0)),
            ("AshfallHeadLookAt", "GazePitchDeg", "GazePitchDeg", unreal.Vector2D(1800.0, 280.0)),
            ("AshfallHeadLookAt", "NeckShare", "NeckShare", unreal.Vector2D(1800.0, 350.0)),
            ("AshfallHeadLookAt", "BreathingPhase", "BreathingPhase", unreal.Vector2D(1800.0, 420.0)),
            ("AshfallHeadLookAt", "BumpRecoilAlpha", "BumpRecoilAlpha", unreal.Vector2D(1800.0, 490.0)),
            ("AshfallHeadLookAt", "ExpressiveHeadAngles", "ExpressiveHeadAngles", unreal.Vector2D(1800.0, 560.0)),
        )
        for unit_name, pin_name, var_name, pos in input_bindings:
            unit_node = created.get(unit_name)
            if unit_node is None:
                continue
            getter_name = "Get_" + var_name
            getter = created.get(getter_name)
            if getter is None:
                getter = _add_var(var_name, var_types[var_name], True, pos, getter_name)
            if getter is None:
                continue
            po = getter.find_pin("Value")
            pi = unit_node.find_pin(pin_name)
            if po is not None and pi is not None and vm_ctrl.add_link(po.get_pin_path(), pi.get_pin_path(), True, False):
                links_created += 1

    try:
        lib.recompile_vm(cr_bp)
        lib.request_control_rig_init(cr_bp)
    except Exception as exc:
        ctx.warn(f"CR_AshfallMetaHumanIK recompile_vm: {exc}")

    _save(cr_bp)
    return {"path": CR_PATH, "addedVars": added_vars, "linksCreated": links_created}


def _create_anim_blueprints(sk: unreal.SkeletalMesh, skel: unreal.Skeleton, cr_bp, ctx) -> dict:
    bs = ue.load(BS_PATH)
    if bs is None:
        bs_factory = unreal.BlendSpaceFactory1D()
        bs_factory.set_editor_property("target_skeleton", skel)
        bs_factory.set_editor_property("preview_skeletal_mesh", sk)
        bs = _create_asset(BS_PATH, unreal.BlendSpace1D, bs_factory)
        _save(bs)

    out = {"blendSpace": BS_PATH}
    for abp_name, abp_path in (("ABP_AshfallPersonMetaHuman", ABP_PERSON_PATH), ("ABP_AshfallPlayerMetaHuman", ABP_PLAYER_PATH)):
        _mkdir(RIG_DIR)
        wire_error = ""
        res = unreal.AshfallAnimBlueprintBuilder.create_or_update_person_anim_blueprint_asset(
            RIG_DIR, abp_name, skel, sk, False
        )
        if isinstance(res, tuple):
            abp, wire_error = res[0], str(res[1])
        else:
            abp = res
        if abp is None:
            raise RuntimeError(f"Failed creating {abp_path}: {wire_error}")

        res2 = unreal.AshfallAnimBlueprintBuilder.build_person_anim_blueprint(abp, cr_bp, bs)
        if isinstance(res2, tuple):
            wired, wire_error = bool(res2[0]), str(res2[1])
        elif isinstance(res2, str):
            wired, wire_error = (res2 == ""), res2
        else:
            wired = bool(res2)
        if not wired:
            ctx.error(f"AshfallAnimBlueprintBuilder failed for {abp_path}: {wire_error}")
        _save(abp)
        out[abp_name] = {"path": abp_path, "wired": wired, "wireError": wire_error}
    return out


def run(ctx, opts, scene=None):
    force = bool(getattr(opts, "force", False))
    sk = ue.load(PREVIEW_MESH_PATH)
    if not isinstance(sk, unreal.SkeletalMesh):
        raise RuntimeError(f"Missing MetaHuman preview mesh {PREVIEW_MESH_PATH}")
    skel = sk.get_editor_property("skeleton")
    if skel is None:
        raise RuntimeError(f"Missing skeleton on {PREVIEW_MESH_PATH}")

    chains, ik_info = _create_ik_rig(sk, skel, ctx)

    rtg_manny = RIG_DIR + "/RTG_Manny_to_MetaHuman"
    rtg_colonist = RIG_DIR + "/RTG_Colonist_to_MetaHuman"
    rtg_meshy = RIG_DIR + "/RTG_MeshyHero_to_MetaHuman"

    retargeters = {
        "manny": _create_retargeter(
            rtg_manny,
            "/Game/Ashfall/Rig/IKR_Mannequin",
            rig_pipeline.MANNEQUIN_MESH_PATH,
            sk,
            rig_pipeline.SKELETON_PROFILES["ue5_manny"]["chains"],
            chains,
            ctx,
        ),
        "colonist": _create_retargeter(
            rtg_colonist,
            "/Game/Ashfall/Rig/IKR_colonist_player",
            paths.character_mesh_path("colonist"),
            sk,
            rig_pipeline.SKELETON_PROFILES["colonist_player"]["chains"],
            chains,
            ctx,
        ),
        "meshy_hero": _create_retargeter(
            rtg_meshy,
            "/Game/Ashfall/Rig/IKR_meshy_hero",
            paths.character_mesh_path("mira"),
            sk,
            rig_pipeline.SKELETON_PROFILES["meshy_hero"]["chains"],
            chains,
            ctx,
        ),
    }

    anims = {}
    manny_srcs = {k: f"/Game/Ashfall/Rig/MannequinInPlace/A_Manny_InPlace_{k}" for k in ("idle", "walk", "run")}
    anims.update(_batch_retarget(rtg_manny, rig_pipeline.MANNEQUIN_MESH_PATH, sk, manny_srcs, ctx, force=force))
    anims.update(_batch_retarget(rtg_meshy, paths.character_mesh_path("mira"), sk, {"talk": "/Game/Ashfall/Ported/Characters/mira/A_mira_talk"}, ctx, force=force))
    for _cid, _role, _clip in (
        ("brann", "talk_brann", "talk"),
        ("torr", "talk_torr", "talk"),
        ("linn", "talk_linn", "talk"),
        ("nadje", "talk_nadje", "talk"),
        ("daro", "idle_alt1", "idle"),
        ("linn", "idle_alt2", "idle"),
    ):
        _src_mesh = paths.character_mesh_path(_cid)
        _src_clip = f"/Game/Ashfall/Ported/Characters/{_cid}/A_{_cid}_{_clip}"
        if unreal.EditorAssetLibrary.does_asset_exist(_src_mesh) and unreal.EditorAssetLibrary.does_asset_exist(_src_clip):
            anims.update(_batch_retarget(rtg_meshy, _src_mesh, sk, {_role: _src_clip}, ctx, force=force))
    colonist_srcs = {r: f"/Game/Ashfall/Ported/Characters/colonist/A_colonist_{r}" for r in COLONIST_ROLES}
    anims.update(_batch_retarget(rtg_colonist, paths.character_mesh_path("colonist"), sk, colonist_srcs, ctx, force=force))

    cr_info = _create_control_rig(sk, ctx)
    cr_bp = ue.load(CR_PATH)
    abp_info = _create_anim_blueprints(sk, skel, cr_bp, ctx)

    report = {
        "previewMesh": PREVIEW_MESH_PATH,
        "skeleton": str(skel.get_path_name()),
        "ikRig": ik_info,
        "retargeters": retargeters,
        "animations": anims,
        "controlRig": cr_info,
        "animBlueprints": abp_info,
    }
    report_path = Path(ctx.run_dir) / "metahuman-rig-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    ctx.info(f"Wrote metahuman-rig report -> {report_path}")
    return {
        "report": str(report_path),
        "clipsCount": len(anims),
        "personAbpWired": abp_info["ABP_AshfallPersonMetaHuman"]["wired"],
        "playerAbpWired": abp_info["ABP_AshfallPlayerMetaHuman"]["wired"],
    }
