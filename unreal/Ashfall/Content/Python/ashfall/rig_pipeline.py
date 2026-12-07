"""Phase 1 rigging, retargeting, ControlRig, and AnimBlueprint scaffolding for Ashfall (UE 5.9).

Creates assets under /Game/Ashfall/Rig/ (or --root override):
  1. IKRig assets:
       - IKR_AshfallHumanoid (canonical humanoid rig, previewed on SK_colonist or target UE5 mannequin)
       - Per-skeleton-family IKRigs: IKR_MeshyHero, IKR_MeshyWard, IKR_Colonist, IKR_RodinHyper3D
  2. IKRetargeter assets (RTG_Humanoid_to_<Family>) + batch retargeting helper (UIKRetargetBatchOperation)
  3. ControlRig asset (CR_AshfallPersonIK):
       - Exposed variables matching UAshfallPersonAnimInstance / FAshfallGaze / FAshfallBodyOverride
       - Graph nodes for Foot/Leg Ground IK (SphereTraceByTraceChannel + TwoBoneIKSimplePerItem),
         Head/Neck Look-At (RigUnit_AimItem), Two-Bone Hand IK (cargo/steering), and Arm Pose Correction
  4. AnimBlueprint (ABP_AshfallPerson) + BlendSpace1D (BS_AshfallLocomotion1D):
       - Parented to UAshfallPersonAnimInstance
       - Wired headlessly via C++ UAshfallAnimBlueprintBuilder.build_person_anim_blueprint(...) when present,
         plus emits abp-spec.json.

Usage (headless editor via ue_pass.sh):
  bash ~/.local/state/ward-programme/unreal-slice/ue_pass.sh rig wave2-rig-pilot
"""
import argparse
import sys
from pathlib import Path

import unreal

if __package__:
    from . import paths, runctx, ue
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from ashfall import paths, runctx, ue

DEFAULT_RIG_ROOT = "/Game/Ashfall/Rig"
_RIG_ALLOWED_PREFIX = "/Game/Ashfall/Rig/"


def _assert_rig_writable(path):
    pkg = paths.object_path_to_package(path)
    if pkg.startswith(_RIG_ALLOWED_PREFIX) or pkg == "/Game/Ashfall/Rig" or paths.is_writable(pkg):
        return pkg
    raise paths.WriteRefused("rig_pipeline refuses to write outside /Game/Ashfall/Rig or Ported: %s" % path)


def _rig_make_dir(folder):
    _assert_rig_writable(folder)
    return ue.assets().make_directory(folder)


def _rig_create_asset(package_path, asset_class, factory):
    _assert_rig_writable(package_path)
    existing = ue.load(package_path)
    if existing is not None:
        return existing
    folder, name = package_path.rsplit("/", 1)
    _rig_make_dir(folder)
    return ue.asset_tools().create_asset(name, folder, asset_class, factory)


def _rig_save(asset):
    _assert_rig_writable(asset.get_path_name())
    return ue.assets().save_loaded_asset(asset, False)

# Canonical chain names shared across IKR_AshfallHumanoid and all 4 Ashfall skeleton families.
CANONICAL_CHAINS = (
    ("Spine", "spine", "chest", None),
    ("Neck", "neck", "neck", None),
    ("Head", "head", "head", "HeadGoal"),
    ("LeftClavicle", "clavicle_l", "clavicle_l", None),
    ("LeftArm", "upperarm_l", "hand_l", "LeftHandGoal"),
    ("RightClavicle", "clavicle_r", "clavicle_r", None),
    ("RightArm", "upperarm_r", "hand_r", "RightHandGoal"),
    ("LeftLeg", "thigh_l", "ball_l", "LeftFootGoal"),
    ("RightLeg", "thigh_r", "ball_r", "RightFootGoal"),
)

# Verified across all 35 SKEL_*.uasset files under Content/Ashfall/Ported/Characters/.
SKELETON_PROFILES = {
    "meshy_hero": {
        "description": "Meshy Hero / Named NPCs (14 chars): Hips->Spine02->Spine01->Spine->neck (chest is Spine!), LeftHandIndex1..3 + mixamorig_*4 + accessory Bone_*",
        "sampleCharacter": "mira",
        "characters": [
            "anso", "brann", "daro", "linn", "mira", "nadje", "oren",
            "ossa", "pell", "rell", "sel", "tamsin", "torr", "vex",
        ],
        "pelvis": "Hips",
        "rootMotion": "Hips",
        "chains": {
            "Spine": ("Spine02", "Spine", None),
            "Neck": ("neck", "neck", None),
            "Head": ("Head", "Head", None),
            "LeftClavicle": ("LeftShoulder", "LeftShoulder", None),
            "LeftArm": ("LeftArm", "LeftHand", "LeftHandGoal"),
            "RightClavicle": ("RightShoulder", "RightShoulder", None),
            "RightArm": ("RightArm", "RightHand", "RightHandGoal"),
            "LeftLeg": ("LeftUpLeg", "LeftToeBase", "LeftFootGoal"),
            "RightLeg": ("RightUpLeg", "RightToeBase", "RightFootGoal"),
        },
        "fingerConvention": "meshy_camel",
        "hasEndBones": True,
    },
    "meshy_ward": {
        "description": "Meshy WardPeople / Crowd Residents (14 chars): Hips->Spine02->Spine01->Spine->neck (chest is Spine!), LeftHandIndex1..3, no mixamorig tips",
        "sampleCharacter": "courtyard_mender",
        "characters": [
            "cistern_watch", "cloth_dyer", "courtyard_boy", "courtyard_girl",
            "courtyard_grower", "courtyard_mender", "freight_watch", "gate_veteran",
            "lane_patrol", "market_baker", "market_watch", "pump_fitter",
            "seed_sorter", "water_tender",
        ],
        "pelvis": "Hips",
        "rootMotion": "Hips",
        "retargetFromIdlePose": True,
        "chains": {
            "Spine": ("Spine02", "Spine", None),
            "Neck": ("neck", "neck", None),
            "Head": ("Head", "Head", None),
            "LeftClavicle": ("LeftShoulder", "LeftShoulder", None),
            "LeftArm": ("LeftArm", "LeftHand", "LeftHandGoal"),
            "RightClavicle": ("RightShoulder", "RightShoulder", None),
            "RightArm": ("RightArm", "RightHand", "RightHandGoal"),
            "LeftLeg": ("LeftUpLeg", "LeftToeBase", "LeftFootGoal"),
            "RightLeg": ("RightUpLeg", "RightToeBase", "RightFootGoal"),
        },
        "fingerConvention": "meshy_camel",
        "hasEndBones": False,
    },
    "colonist_player": {
        "description": "Player Colonist (1 char): Hips->Spine02->Spine01->Spine->neck, UE-style lowercase fingers index_01_l..03_l",
        "sampleCharacter": "colonist",
        "characters": ["colonist"],
        "pelvis": "Hips",
        "rootMotion": "Hips",
        "chains": {
            "Spine": ("Spine02", "Spine", None),
            "Neck": ("neck", "neck", None),
            "Head": ("Head", "Head", None),
            "LeftClavicle": ("LeftShoulder", "LeftShoulder", None),
            "LeftArm": ("LeftArm", "LeftHand", "LeftHandGoal"),
            "RightClavicle": ("RightShoulder", "RightShoulder", None),
            "RightArm": ("RightArm", "RightHand", "RightHandGoal"),
            "LeftLeg": ("LeftUpLeg", "LeftToeBase", "LeftFootGoal"),
            "RightLeg": ("RightUpLeg", "RightToeBase", "RightFootGoal"),
        },
        "fingerConvention": "ue_lower",
        "hasEndBones": False,
    },
    "rodin_hyper3d": {
        "description": "Rodin 2.5 / Hyper3D 52-joint rigs (6 chars): Spine1/2, PascalCase Neck, LeftHandIndex1..3, hip-origin mesh",
        "sampleCharacter": "rodin_yard_mechanic",
        "characters": [
            "rodin_nadje", "rodin_oren", "rodin_pell", "rodin_yard_mechanic",
            "worker_loader", "worker_runner",
        ],
        "pelvis": "Hips",
        "rootMotion": "Hips",
        "chains": {
            "Spine": ("Spine", "Spine2", None),
            "Neck": ("Neck", "Neck", None),
            "Head": ("Head", "Head", None),
            "LeftClavicle": ("LeftShoulder", "LeftShoulder", None),
            "LeftArm": ("LeftArm", "LeftHand", "LeftHandGoal"),
            "RightClavicle": ("RightShoulder", "RightShoulder", None),
            "RightArm": ("RightArm", "RightHand", "RightHandGoal"),
            "LeftLeg": ("LeftUpLeg", "LeftToeBase", "LeftFootGoal"),
            "RightLeg": ("RightUpLeg", "RightToeBase", "RightFootGoal"),
        },
        "fingerConvention": "meshy_camel",
        "hasEndBones": False,
    },
    "ue5_manny": {
        "description": "Canonical UE5 Mannequin / Game Animation Sample source skeleton (/Game/Characters/Mannequins)",
        "sampleCharacter": None,
        "meshPath": "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple",
        "characters": [],
        "pelvis": "pelvis",
        "rootMotion": "root",
        "chains": {
            "Spine": ("spine_01", "spine_05", None),
            "Neck": ("neck_01", "neck_02", None),
            "Head": ("head", "head", None),
            "LeftClavicle": ("clavicle_l", "clavicle_l", None),
            "LeftArm": ("upperarm_l", "hand_l", "LeftHandGoal"),
            "RightClavicle": ("clavicle_r", "clavicle_r", None),
            "RightArm": ("upperarm_r", "hand_r", "RightHandGoal"),
            "LeftLeg": ("thigh_l", "ball_l", "LeftFootGoal"),
            "RightLeg": ("thigh_r", "ball_r", "RightFootGoal"),
        },
        "fingerConvention": "ue_lower",
        "hasEndBones": False,
    },
}

# Attach the 10 five-finger chains uniformly to every profile using its finger naming convention.
_FINGER_DIGITS = ("Thumb", "Index", "Middle", "Ring", "Pinky")
for _prof in SKELETON_PROFILES.values():
    _conv = _prof.get("fingerConvention")
    for _side_idx, (_side_cap, _side_sfx) in enumerate((("Left", "l"), ("Right", "r"))):
        for _d in _FINGER_DIGITS:
            _chain = "%s%s" % (_side_cap, _d)
            if _conv == "ue_lower":
                _b1 = "%s_01_%s" % (_d.lower(), _side_sfx)
                _b3 = "%s_03_%s" % (_d.lower(), _side_sfx)
            else:
                _b1 = "%sHand%s1" % (_side_cap, _d)
                _b3 = "%sHand%s3" % (_side_cap, _d)
            _prof["chains"][_chain] = (_b1, _b3, None)


def build_control_rig_spec():
    """Declarative specification for CR_AshfallPersonIK (shared across Python builder & docs)."""
    return {
        "assetName": "CR_AshfallPersonIK",
        "targetRigFamily": "multi_family_humanoid",
        "variables": [
            {"name": "FootIKAlpha", "cppType": "float", "default": "1.0", "public": True},
            {"name": "LookAtWeight", "cppType": "float", "default": "0.0", "public": True},
            {"name": "GazeYawDeg", "cppType": "float", "default": "0.0", "public": True},
            {"name": "GazePitchDeg", "cppType": "float", "default": "0.0", "public": True},
            {"name": "NeckShare", "cppType": "float", "default": "0.35", "public": True},
            {"name": "HandIKWeight", "cppType": "float", "default": "0.0", "public": True},
            {"name": "LeftHandTargetCS", "cppType": "/Script/CoreUObject.Transform", "default": "", "public": True},
            {"name": "RightHandTargetCS", "cppType": "/Script/CoreUObject.Transform", "default": "", "public": True},
            {"name": "LeftPoleCS", "cppType": "/Script/CoreUObject.Vector", "default": "(X=0.0,Y=-50.0,Z=110.0)", "public": True},
            {"name": "RightPoleCS", "cppType": "/Script/CoreUObject.Vector", "default": "(X=0.0,Y=50.0,Z=110.0)", "public": True},
            {"name": "ArmCorrectionWeight", "cppType": "float", "default": "0.0", "public": True},
            {"name": "FingerCurlDeg", "cppType": "float", "default": "18.0", "public": True},
            {"name": "ThumbCurlDeg", "cppType": "float", "default": "12.0", "public": True},
            {"name": "TorsoClearanceRadiusCm", "cppType": "float", "default": "0.0", "public": True},
            {"name": "BreathingPhase", "cppType": "float", "default": "0.0", "public": True},
            {"name": "BumpRecoilAlpha", "cppType": "float", "default": "0.0", "public": True},
            {"name": "ExpressiveHeadAngles", "cppType": "/Script/CoreUObject.Vector", "default": "(X=0.0,Y=0.0,Z=0.0)", "public": True},
            {"name": "ExpressiveArmWeights", "cppType": "/Script/CoreUObject.Vector", "default": "(X=0.0,Y=0.0,Z=0.0)", "public": True},
            {"name": "ExpressiveLeftHandNorm", "cppType": "/Script/CoreUObject.Vector", "default": "(X=-1.0,Y=0.08,Z=-0.82)", "public": True},
            {"name": "ExpressiveRightHandNorm", "cppType": "/Script/CoreUObject.Vector", "default": "(X=1.0,Y=0.08,Z=-0.82)", "public": True},
            {"name": "ExpressiveLeftPoleBias", "cppType": "/Script/CoreUObject.Vector", "default": "(X=1.0,Y=0.05,Z=-0.7)", "public": True},
            {"name": "ExpressiveRightPoleBias", "cppType": "/Script/CoreUObject.Vector", "default": "(X=1.0,Y=0.05,Z=-0.7)", "public": True},
            {"name": "ExpressiveLeftHandPose", "cppType": "/Script/CoreUObject.Vector", "default": "(X=0.0,Y=0.0,Z=0.0)", "public": True},
            {"name": "ExpressiveRightHandPose", "cppType": "/Script/CoreUObject.Vector", "default": "(X=0.0,Y=0.0,Z=0.0)", "public": True},
            {"name": "ExpressiveSpineAngles", "cppType": "/Script/CoreUObject.Vector", "default": "(X=0.0,Y=0.0,Z=0.0)", "public": True},
            {"name": "ExpressiveShoulderShrug", "cppType": "float", "default": "0.0", "public": True},
            {"name": "LeftHandErrorCm", "cppType": "float", "default": "-1.0", "public": True},
            {"name": "RightHandErrorCm", "cppType": "float", "default": "-1.0", "public": True},
            {"name": "HandSampleCounter", "cppType": "float", "default": "0.0", "public": True},
        ],
        "stages": [
            {
                "id": "1_ArmPoseEnvelope",
                "purpose": "Optional soft-pull arm/shoulder/finger envelope for legacy Meshy/colonist clips (supports LeftHandThumb1..3 & thumb_01_l..pinky_03_l)",
                "units": ["FRigUnit_AshfallArmPoseCorrect"],
                "bones": ["LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand"],
            },
            {
                "id": "2_GroundFootIK",
                "purpose": "Eliminate floating/sinking on stairs & curbs via downward ECC_Visibility sphere traces + Hips drop + 2-bone leg IK",
                "units": ["FRigUnit_AshfallFootGroundIK"],
                "bones": ["Hips", "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot"],
            },
            {
                "id": "2b_ExpressivePose",
                "purpose": "Context-aware idle stances, asymmetric speech gestures, wrist/palm orientation, and finger shapes",
                "units": ["FRigUnit_AshfallExpressivePose"],
                "bones": ["spine_01", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r"],
            },
            {
                "id": "3_TwoBoneHandIK",
                "purpose": "Cargo carry grips & Yard Mule steering wheel reach with live hand-error & sample-counter telemetry",
                "units": ["FRigUnit_AshfallHandTwoBoneIK"],
                "bones": ["LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand"],
                "qaOutputs": ["LeftHandErrorCm", "RightHandErrorCm", "HandSampleCounter"],
            },
            {
                "id": "4_HeadLookAt",
                "purpose": "NPC / player gaze tracking across both Meshy (`neck`) and Rodin (`Neck`) skeletons",
                "units": ["FRigUnit_AshfallHeadLookAt"],
                "bones": ["neck", "Neck", "Head"],
            },
        ],
    }


def build_anim_blueprint_spec():
    """Declarative specification for ABP_AshfallPerson replacing FAshfallPeopleAnimProxy."""
    return {
        "assetName": "ABP_AshfallPerson",
        "parentClass": "/Script/Ashfall.AshfallPersonAnimInstance",
        "fallbackParentClass": "/Script/Ashfall.AshfallLocomotionAnimInstance",
        "headlessPythonLimitation": (
            "UE 5.9 Preview 2 UAnimBlueprintFactory creates the UAnimBlueprint asset shell, but "
            "UAnimationGraph / UAnimationStateMachineGraph node creation and pin wiring are NOT exposed "
            "to Python (use Wave 1B C++ UAshfallAnimBlueprintBuilder or Editor GUI)."
        ),
        "variables": [
            {"name": "Speed", "type": "float", "note": "Ground speed in m/s (idle <= 0.05)"},
            {"name": "bIsMoving", "type": "bool"},
            {"name": "bIsRunning", "type": "bool"},
            {"name": "bIsTalking", "type": "bool"},
            {"name": "bIsInAir", "type": "bool"},
            {"name": "PlayRate", "type": "float", "note": "Speed / StrideSpeed"},
            {"name": "IdleRate", "type": "float", "note": "Per-placement jitter (~0.92..1.08)"},
            {"name": "IdlePhase", "type": "float", "note": "Deterministic hash start phase 0..1"},
            {"name": "IdleClip", "type": "UAnimSequence*"},
            {"name": "WalkClip", "type": "UAnimSequence*"},
            {"name": "RunClip", "type": "UAnimSequence*"},
            {"name": "TalkClip", "type": "UAnimSequence*"},
            {"name": "BodyOverrideClip", "type": "UAnimSequence*"},
            {"name": "BodyOverrideTime", "type": "float"},
            {"name": "BodyOverrideWeight", "type": "float"},
            {"name": "HandIKWeight", "type": "float"},
            {"name": "LeftHandTargetCS", "type": "FTransform"},
            {"name": "RightHandTargetCS", "type": "FTransform"},
            {"name": "LeftPoleCS", "type": "FVector"},
            {"name": "RightPoleCS", "type": "FVector"},
            {"name": "GazeYaw", "type": "float"},
            {"name": "GazePitch", "type": "float"},
            {"name": "GazeWeight", "type": "float"},
            {"name": "NeckShare", "type": "float"},
            {"name": "FootIKAlpha", "type": "float"},
            {"name": "ArmCorrectionWeight", "type": "float"},
            {"name": "bForceInstantPoseSync", "type": "bool", "note": "True for 1 frame on offscreen->visible transition"},
        ],
        "stateMachine": {
            "name": "LocomotionSM",
            "states": [
                {"name": "Idle", "player": "SequencePlayer(IdleClip, PlayRate=IdleRate, StartPos=IdlePhase*Len, Loop=True)"},
                {"name": "Moving", "player": "BlendSpace1D(BS_AshfallLocomotion1D, X=Speed, PlayRate=PlayRate) OR SyncGroup('Locomotion') Walk/Run blend"},
                {"name": "Talk", "player": "SequencePlayer(TalkClip, PlayRate=IdleRate, Loop=True)"},
            ],
            "transitions": [
                {"from": "Idle", "to": "Moving", "cond": "bIsMoving && !bIsTalking", "duration": 0.15, "blendMode": "Inertialization"},
                {"from": "Moving", "to": "Idle", "cond": "!bIsMoving && !bIsTalking", "duration": 0.15, "blendMode": "Inertialization"},
                {"from": "Idle", "to": "Talk", "cond": "bIsTalking", "duration": 0.15, "blendMode": "Inertialization"},
                {"from": "Moving", "to": "Talk", "cond": "bIsTalking", "duration": 0.15, "blendMode": "Inertialization"},
                {"from": "Talk", "to": "Idle", "cond": "!bIsTalking && !bIsMoving", "duration": 0.15, "blendMode": "Inertialization"},
                {"from": "Talk", "to": "Moving", "cond": "!bIsTalking && bIsMoving", "duration": 0.15, "blendMode": "Inertialization"},
            ],
            "syncGroup": {"name": "FootfallSync", "purpose": "Keep walk/run in identical footfall phase"},
        },
        "animGraphChain": [
            "LocomotionSM (Idle / Moving / Talk)",
            "-> BlendPosesByBool(bActive = BodyOverrideWeight > 0.001, True = SequenceEvaluator(BodyOverrideClip, BodyOverrideTime), BlendAlpha = BodyOverrideWeight)",
            "-> Slot('DefaultSlot')  [for one-shot montages: pickup_low, enter_vehicle, exit_vehicle, combat]",
            "-> Inertialization (DefaultBlendTime = 0.15s; RequestInertialization on bForceInstantPoseSync=false)",
            "-> ControlRig(CR_AshfallPersonIK, LODThreshold = 1)  [ArmCorrection + FootIK + HandIK + HeadLookAt]",
            "-> OutputPose",
        ],
    }


def _ikrig_plugins_loaded():
    return hasattr(unreal, "IKRigDefinitionFactory") and hasattr(unreal, "IKRigController")


def _controlrig_plugins_loaded():
    return hasattr(unreal, "ControlRigBlueprintFactory") and hasattr(unreal, "ControlRigBlueprintLibrary")


MANNEQUIN_MESH_PATH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
MANNEQUIN_LOCOMOTION_SOURCES = {
    "idle": "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
    "walk": "/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd",
    "run": "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
}


def _profile_mesh_path(profile):
    if profile.get("meshPath"):
        return profile["meshPath"]
    sample_cid = profile.get("sampleCharacter")
    return paths.character_mesh_path(sample_cid) if sample_cid else None


def _profile_mesh(profile):
    mesh_path = _profile_mesh_path(profile)
    return ue.load(mesh_path) if mesh_path else None


def create_or_update_ik_rig(rig_path, profile_name, profile, ctx, dry_run=False):
    """Create or update a UIKRigDefinition asset with chains, pelvis, root motion, and optional FBIK."""
    if dry_run:
        return {"path": rig_path, "profile": profile_name, "status": "dry_run", "chains": list(profile["chains"].keys())}

    if not _ikrig_plugins_loaded():
        raise RuntimeError("IKRig plugin is not loaded in UnrealEditor; enable IKRig in Ashfall.uproject")

    _assert_rig_writable(rig_path)
    ik_rig = ue.load(rig_path)
    if ik_rig is None:
        folder, name = rig_path.rsplit("/", 1)
        _rig_make_dir(folder)
        ik_rig = unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(folder, name)
        if ik_rig is None:
            raise RuntimeError("CreateNewIKRigAsset returned None for %s" % rig_path)

    ctrl = unreal.IKRigController.get_controller(ik_rig)
    sk = _profile_mesh(profile)
    if sk is not None:
        ctrl.set_skeletal_mesh(sk)

    # Clear existing chains cleanly for idempotency.
    try:
        for existing_chain in list(ctrl.get_retarget_chains()):
            ctrl.remove_retarget_chain(existing_chain.chain_name)
    except Exception:
        pass

    try:
        ctrl.set_retarget_root(unreal.Name(profile["pelvis"]))
    except Exception as e:
        ctx.warn("%s: set_retarget_root(%s) failed: %s" % (rig_path, profile["pelvis"], e))

    try:
        ctrl.set_root_motion_bone(unreal.Name(profile["rootMotion"]))
    except Exception as e:
        ctx.warn("%s: set_root_motion_bone(%s) failed: %s" % (rig_path, profile["rootMotion"], e))

    # Ensure at least one FullBodyIK solver exists if goals are wired.
    solver_idx = -1
    if ctrl.get_num_solvers() == 0:
        try:
            solver_idx = int(ctrl.add_solver("/Script/IKRig.IKRigFullBodyIKSolver"))
            ctrl.set_start_bone(unreal.Name(profile["pelvis"]), solver_idx)
        except Exception as e:
            ctx.warn("%s: add_solver(IKRigFullBodyIKSolver) failed: %s" % (rig_path, e))
    else:
        solver_idx = 0

    added_chains = []
    for chain_name, (start_b, end_b, goal_name) in profile["chains"].items():
        if goal_name and solver_idx >= 0:
            try:
                if ctrl.get_goal(unreal.Name(goal_name)) is None:
                    ctrl.add_new_goal(unreal.Name(goal_name), unreal.Name(end_b))
                ctrl.connect_goal_to_solver(unreal.Name(goal_name), solver_idx)
            except Exception as e:
                ctx.warn("%s: goal %s failed: %s" % (rig_path, goal_name, e))
        g_name = unreal.Name(goal_name) if goal_name else unreal.Name("None")
        ctrl.add_retarget_chain(unreal.Name(chain_name), unreal.Name(start_b), unreal.Name(end_b), g_name)
        added_chains.append(chain_name)

    validation = None
    if sk is not None and hasattr(ctrl, "validate_ik_rig"):
        rep = ctrl.validate_ik_rig(sk)
        validation = {
            "isValid": bool(rep.is_valid),
            "errors": [str(x) for x in rep.errors],
            "warnings": [str(x) for x in rep.warnings],
        }

    _rig_save(ik_rig)
    return {
        "path": rig_path,
        "profile": profile_name,
        "previewMesh": sk.get_path_name() if sk is not None else None,
        "chains": added_chains,
        "validation": validation,
        "status": "saved",
    }


def create_or_update_retargeter(rtg_path, src_rig_path, tgt_rig_path, src_profile, tgt_profile, ctx, dry_run=False):
    """Create or update a UIKRetargeter asset between source and target IK Rigs."""
    if dry_run:
        return {"path": rtg_path, "source": src_rig_path, "target": tgt_rig_path, "status": "dry_run"}

    if not _ikrig_plugins_loaded():
        raise RuntimeError("IKRig plugin is not loaded")

    _assert_rig_writable(rtg_path)
    rtg = ue.load(rtg_path)
    if rtg is None:
        rtg = _rig_create_asset(rtg_path, unreal.IKRetargeter, unreal.IKRetargetFactory())
    if rtg is None:
        raise RuntimeError("Failed to create IKRetargeter %s" % rtg_path)

    src_rig = ue.load(src_rig_path)
    tgt_rig = ue.load(tgt_rig_path)
    if src_rig is None or tgt_rig is None:
        raise RuntimeError("Missing source or target IK Rig for %s" % rtg_path)

    ctrl = unreal.IKRetargeterController.get_controller(rtg)
    src_or_tgt = unreal.RetargetSourceOrTarget
    ctrl.set_ik_rig(src_or_tgt.SOURCE, src_rig)
    ctrl.set_ik_rig(src_or_tgt.TARGET, tgt_rig)

    src_sk = _profile_mesh(src_profile)
    tgt_sk = _profile_mesh(tgt_profile)
    if src_sk is not None:
        ctrl.set_preview_mesh(src_or_tgt.SOURCE, src_sk)
    if tgt_sk is not None:
        ctrl.set_preview_mesh(src_or_tgt.TARGET, tgt_sk)

    if ctrl.get_num_retarget_ops() == 0:
        ctrl.add_default_ops()
    else:
        try:
            ctrl.assign_ik_rig_to_all_ops(src_or_tgt.SOURCE, src_rig)
            ctrl.assign_ik_rig_to_all_ops(src_or_tgt.TARGET, tgt_rig)
        except Exception:
            pass

    # Ashfall glTF skeletons have Bone 0 == Hips (no separate root bone); RootMotionGeneratorOp would overwrite Hips to Z=0.
    if tgt_profile.get("rootMotion") == tgt_profile.get("pelvis"):
        for op_idx in range(ctrl.get_num_retarget_ops() - 1, -1, -1):
            try:
                op_ctrl = ctrl.get_op_controller(op_idx)
                if op_ctrl is not None and "RootMotion" in type(op_ctrl).__name__:
                    ctrl.remove_retarget_op(op_idx)
            except Exception as e:
                ctx.warn("%s: remove RootMotion op warning: %s" % (rtg_path, e))

    try:
        ctrl.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    except Exception:
        pass
    for chain_name in tgt_profile["chains"]:
        if chain_name in src_profile["chains"]:
            ctrl.set_source_chain(unreal.Name(chain_name), unreal.Name(chain_name))

    try:
        ctrl.set_current_retarget_pose(unreal.Name("Default"), src_or_tgt.TARGET)
        ctrl.reset_retarget_pose(unreal.Name("Default"), [], src_or_tgt.TARGET)
    except Exception:
        pass

    if tgt_profile.get("retargetFromIdlePose") and tgt_profile.get("sampleCharacter"):
        try:
            sample_cid = tgt_profile["sampleCharacter"]
            idle_seq = ue.load("/Game/Ashfall/Ported/Characters/%s/A_%s_idle" % (sample_cid, sample_cid))
            if idle_seq is not None:
                try:
                    ctrl.remove_retarget_pose(unreal.Name("StandingIdle"), src_or_tgt.TARGET)
                except Exception:
                    pass
                pose_name = ctrl.import_retarget_pose_from_anim_sequence(idle_seq, 0, src_or_tgt.TARGET, unreal.Name("StandingIdle"))
                ctx.info("%s: imported target retarget pose %s from A_%s_idle" % (rtg_path, pose_name, sample_cid))
        except Exception as e:
            ctx.warn("%s: import_retarget_pose_from_anim_sequence warning: %s" % (rtg_path, e))

    if src_sk is not None and tgt_sk is not None:
        try:
            ctrl.auto_align_all_bones(src_or_tgt.TARGET)
        except Exception as e:
            ctx.warn("%s: auto_align_all_bones warning: %s" % (rtg_path, e))

    if tgt_profile.get("retargetFromIdlePose"):
        try:
            root_off = ctrl.get_root_offset_in_retarget_pose(src_or_tgt.TARGET)
            if float(root_off.z) < 50.0:
                ctrl.set_root_offset_in_retarget_pose(unreal.Vector(0.0, 0.0, 92.2), src_or_tgt.TARGET)
                ctx.info("%s: lifted target retarget pose root Z offset +92.2 cm (was %.2f)" % (rtg_path, float(root_off.z)))
        except Exception as e:
            ctx.warn("%s: set_root_offset_in_retarget_pose warning: %s" % (rtg_path, e))

    validation = None
    if src_sk is not None and tgt_sk is not None and hasattr(ctrl, "validate_retargeter"):
        rep = ctrl.validate_retargeter(src_sk, tgt_sk)
        validation = {
            "isReady": bool(rep.is_ready),
            "errors": [str(x) for x in rep.errors],
            "warnings": [str(x) for x in rep.warnings],
        }

    _rig_save(rtg)
    return {"path": rtg_path, "validation": validation, "status": "saved"}


def batch_retarget_sequences(rtg_path, source_mesh_path, target_mesh_path, sequence_paths, dest_folder, ctx, prefix="A_Retarget_"):
    """Headless wrapper around UIKRetargetBatchOperation.RunBatchRetargetWithResults."""
    if not _ikrig_plugins_loaded():
        raise RuntimeError("IKRig plugin is not loaded")

    rtg = ue.load(rtg_path)
    src_sk = ue.load(source_mesh_path)
    tgt_sk = ue.load(target_mesh_path)
    if not (rtg and src_sk and tgt_sk):
        raise RuntimeError("Missing retargeter or skeletal meshes for batch retarget")

    _assert_rig_writable(dest_folder + "/placeholder")
    _rig_make_dir(dest_folder)

    asset_data = []
    for p in sequence_paths:
        seq = ue.load(p)
        if seq is not None:
            asset_data.append(unreal.AssetRegistryHelpers.create_asset_data(seq))

    inputs = unreal.IKRetargetBatchOperationInputs()
    inputs.set_editor_property("assets_to_retarget", asset_data)
    inputs.set_editor_property("source_mesh", src_sk)
    inputs.set_editor_property("target_mesh", tgt_sk)
    inputs.set_editor_property("ik_retarget_asset", rtg)
    inputs.set_editor_property("prefix", prefix)
    inputs.set_editor_property("target_path", dest_folder)
    inputs.set_editor_property("use_source_path", False)
    inputs.set_editor_property("overwrite_existing_files", True)
    inputs.set_editor_property("include_referenced_assets", False)

    results = unreal.IKRetargetBatchOperation.run_batch_retarget_with_results(inputs)
    out = []
    for r in results:
        out.append({
            "source": str(r.source_asset.package_name),
            "retargeted": str(r.retargeted_asset.package_name),
            "status": str(r.status),
            "reason": str(r.reason),
        })
    ctx.info("batch_retarget: processed %d animations -> %s" % (len(out), dest_folder))
    return out


def _measure_sequence_stride_mps(seq_path, fallback_mps):
    """Measure locomotion ground speed (m/s) from root motion or stance-foot velocity."""
    seq = ue.load(seq_path)
    if seq is None:
        return {"path": seq_path, "loaded": False, "chosenMps": fallback_mps}

    duration = float(seq.get_play_length())
    info = {
        "path": seq_path,
        "loaded": True,
        "durationSec": round(duration, 4),
        "enableRootMotion": bool(seq.get_editor_property("enable_root_motion")),
        "chosenMps": fallback_mps,
        "method": "fallback",
    }
    if duration <= 0.01:
        return info

    try:
        p0 = unreal.AnimationBlueprintLibrary.get_bone_pose_for_time(seq, "root", 0.0, False).translation
        p1 = unreal.AnimationBlueprintLibrary.get_bone_pose_for_time(seq, "root", duration, False).translation
        root_disp_cm = ((float(p1.x) - float(p0.x)) ** 2 + (float(p1.y) - float(p0.y)) ** 2) ** 0.5
        info["rootDispCm"] = round(root_disp_cm, 2)
        if root_disp_cm > 10.0:
            mps = (root_disp_cm / 100.0) / duration
            info["chosenMps"] = round(mps, 4)
            info["method"] = "root_displacement"
            return info

        # In-place locomotion: estimate ground speed from stance-phase foot horizontal velocity.
        steps = 24
        dt = duration / steps
        foot_samples = {"foot_l": [], "foot_r": []}
        for bone in ("foot_l", "foot_r"):
            for i in range(steps + 1):
                t = i * dt
                pos = unreal.AnimationBlueprintLibrary.get_bone_pose_for_time(seq, bone, t, False).translation
                foot_samples[bone].append((t, float(pos.x), float(pos.y), float(pos.z)))
        stance_speeds = []
        for bone, pts in foot_samples.items():
            zs = sorted(p[3] for p in pts)
            z_thresh = zs[int(len(zs) * 0.35)] + 1.5
            for i in range(1, len(pts)):
                if pts[i - 1][3] <= z_thresh and pts[i][3] <= z_thresh:
                    dx = pts[i][1] - pts[i - 1][1]
                    dy = pts[i][2] - pts[i - 1][2]
                    spd_mps = (((dx * dx + dy * dy) ** 0.5) / 100.0) / dt
                    if 0.4 <= spd_mps <= 8.0:
                        stance_speeds.append(spd_mps)
        if stance_speeds:
            stance_speeds.sort()
            med = stance_speeds[len(stance_speeds) // 2]
            info["stanceFootMedianMps"] = round(med, 4)
            info["chosenMps"] = round(med, 4)
            info["method"] = "stance_foot_median"
    except Exception as e:
        info["measureError"] = str(e)
    return info


def measure_manny_strides():
    """Measure Manny idle/walk/jog stride speeds from UE 5.9 Mannequin sequences."""
    return {
        "walk": _measure_sequence_stride_mps(MANNEQUIN_LOCOMOTION_SOURCES["walk"], 3.00),
        "run": _measure_sequence_stride_mps(MANNEQUIN_LOCOMOTION_SOURCES["run"], 6.00),
    }


def collect_pose_diagnostics(rig_root):
    """Inspect bone tracks across orig vs ue5 clips plus retarget ops."""
    out = {}
    for cid in ("colonist", "mira", "courtyard_mender", "rodin_yard_mechanic"):
        entry = {}
        for label, p in [
            ("orig_idle", "/Game/Ashfall/Ported/Characters/%s/A_%s_idle" % (cid, cid)),
            ("ue5_idle", "%s/Locomotion/%s/A_%s_ue5_idle" % (rig_root, cid, cid)),
        ]:
            seq = ue.load(p)
            if seq is None:
                continue
            item = {
                "forceRootLock": bool(seq.get_editor_property("force_root_lock")),
                "enableRootMotion": bool(seq.get_editor_property("enable_root_motion")),
            }
            try:
                model = seq.controller.get_model_interface()
                num_tracks = int(model.get_number_of_tracks())
                item["numTracks"] = num_tracks
                for idx in range(min(3, num_tracks)):
                    tr = model.get_bone_track_by_index(idx)
                    bname = str(tr.name)
                    td = tr.internal_track_data
                    pkeys = list(td.get_positional_keys())
                    if pkeys:
                        t0 = pkeys[0]
                        item["track_" + bname] = [round(float(t0.x), 2), round(float(t0.y), 2), round(float(t0.z), 2)]
            except Exception as e:
                item["err"] = str(e)
            entry[label] = item
        out[cid] = entry
    for rtg_name in ("RTG_Mannequin_to_colonist_player", "RTG_Mannequin_to_meshy_ward"):
        rtg = ue.load("%s/%s" % (rig_root, rtg_name))
        if rtg is not None:
            try:
                ctrl = unreal.IKRetargeterController.get_controller(rtg)
                ops = []
                for i in range(ctrl.get_num_retarget_ops()):
                    op_ctrl = ctrl.get_op_controller(i)
                    ops.append({
                        "idx": i,
                        "name": str(ctrl.get_op_name(i)),
                        "enabled": bool(ctrl.get_retarget_op_enabled(i)),
                        "ctrlType": type(op_ctrl).__name__ if op_ctrl else None,
                    })
                out[rtg_name] = {
                    "ops": ops,
                    "targetPose": str(ctrl.get_current_retarget_pose_name(unreal.RetargetSourceOrTarget.TARGET)),
                }
            except Exception as e:
                out[rtg_name] = {"err": str(e)}
    return out


def prepare_in_place_manny_sequences(rig_root, ctx):
    """Create in-place duplicates of Manny Idle/Walk/Jog under /Game/Ashfall/Rig/MannequinInPlace with zero root translation."""
    in_place_dir = "%s/MannequinInPlace" % rig_root
    _assert_rig_writable(in_place_dir + "/placeholder")
    _rig_make_dir(in_place_dir)
    prepared = {}
    for kind, src_pkg in MANNEQUIN_LOCOMOTION_SOURCES.items():
        dst_pkg = "%s/A_Manny_InPlace_%s" % (in_place_dir, kind)
        if ue.assets().does_asset_exist(dst_pkg):
            ue.assets().delete_asset(dst_pkg)
        if not ue.assets().duplicate_asset(src_pkg, dst_pkg):
            raise RuntimeError("Failed to duplicate %s -> %s" % (src_pkg, dst_pkg))
        seq = ue.load(dst_pkg)
        if seq is None:
            raise RuntimeError("Failed to load %s" % dst_pkg)
        seq.set_editor_property("enable_root_motion", False)
        seq.set_editor_property("force_root_lock", False)
        ctrl = seq.controller
        model = ctrl.get_model_interface()
        if model.is_valid_bone_track_name(unreal.Name("root")):
            tr = model.get_bone_track_by_name(unreal.Name("root"))
            nkeys = int(model.get_number_of_keys())
            pos_keys = [unreal.Vector(0.0, 0.0, 0.0)] * nkeys
            td = tr.internal_track_data
            raw_rot = list(td.get_rotational_keys())
            rot_keys = [unreal.Quat(float(q.x), float(q.y), float(q.z), float(q.w)) for q in raw_rot] if len(raw_rot) == nkeys else [unreal.Quat(0.0, 0.0, 0.0, 1.0)] * nkeys
            raw_scl = list(td.get_scale_keys())
            scl_keys = [unreal.Vector(float(s.x), float(s.y), float(s.z)) for s in raw_scl] if len(raw_scl) == nkeys else [unreal.Vector(1.0, 1.0, 1.0)] * nkeys
            ctrl.open_bracket(unreal.Text("ZeroRootTranslation"), False)
            ctrl.set_bone_track_keys(unreal.Name("root"), pos_keys, rot_keys, scl_keys, False)
            ctrl.close_bracket(False)
        _rig_save(seq)
        prepared[kind] = dst_pkg
    ctx.info("Prepared in-place Manny sequences: %s" % prepared)
    return prepared


def retarget_manny_locomotion_to_all(rig_root, ctx, dry_run=False, force=False):
    """Batch-retarget Manny Idle/Walk/Jog onto all 35 character skeletons under /Game/Ashfall/Rig/Locomotion/<char>/."""
    all_chars = []
    for fam in ("colonist_player", "meshy_hero", "meshy_ward", "rodin_hyper3d"):
        for cid in SKELETON_PROFILES[fam]["characters"]:
            all_chars.append((fam, cid))

    if dry_run:
        return {
            "total": len(all_chars),
            "retargeted": 0,
            "skipped": 0,
            "failed": 0,
            "status": "dry_run",
        }

    in_place_srcs = prepare_in_place_manny_sequences(rig_root, ctx)
    src_seq_paths = [
        in_place_srcs["idle"],
        in_place_srcs["walk"],
        in_place_srcs["run"],
    ]
    src_to_kind = {
        in_place_srcs["idle"]: "idle",
        in_place_srcs["walk"]: "walk",
        in_place_srcs["run"]: "run",
    }

    retargeted = 0
    skipped = 0
    failed = 0
    details = {}

    for fam, cid in all_chars:
        dest_folder = "%s/Locomotion/%s" % (rig_root, cid)
        target_paths = {
            kind: "%s/A_%s_ue5_%s" % (dest_folder, cid, kind)
            for kind in ("idle", "walk", "run")
        }
        if not force and all(ue.load(p) is not None for p in target_paths.values()):
            skipped += 1
            details[cid] = {"family": fam, "status": "skipped_existing", "clips": target_paths}
            continue

        rtg_path = "%s/RTG_Mannequin_to_%s" % (rig_root, fam)
        tgt_mesh_path = paths.character_mesh_path(cid)
        try:
            _assert_rig_writable(dest_folder + "/placeholder")
            _rig_make_dir(dest_folder)
            batch_res = batch_retarget_sequences(
                rtg_path,
                MANNEQUIN_MESH_PATH,
                tgt_mesh_path,
                src_seq_paths,
                dest_folder,
                ctx,
                prefix="_ue5tmp_",
            )
            saved_clips = {}
            for item in batch_res:
                kind = src_to_kind.get(item["source"])
                raw_pkg = item["retargeted"]
                if not kind or not raw_pkg or raw_pkg == "None":
                    continue
                final_pkg = target_paths[kind]
                if raw_pkg != final_pkg:
                    if ue.assets().does_asset_exist(final_pkg):
                        ue.assets().delete_asset(final_pkg)
                    ue.assets().rename_asset(raw_pkg, final_pkg)
                seq = ue.load(final_pkg)
                if seq is not None:
                    seq.set_editor_property("enable_root_motion", False)
                    seq.set_editor_property("force_root_lock", False)
                    _rig_save(seq)
                    saved_clips[kind] = final_pkg
            if len(saved_clips) == 3:
                retargeted += 1
                details[cid] = {"family": fam, "status": "retargeted", "clips": saved_clips}
            else:
                failed += 1
                details[cid] = {"family": fam, "status": "incomplete", "clips": saved_clips, "batch": batch_res}
                ctx.error("retarget_manny_locomotion: %s incomplete (%s)" % (cid, saved_clips))
        except Exception as e:
            failed += 1
            details[cid] = {"family": fam, "status": "error", "error": str(e)}
            ctx.error("retarget_manny_locomotion: %s failed: %s" % (cid, e))

    return {
        "total": len(all_chars),
        "retargeted": retargeted,
        "skipped": skipped,
        "failed": failed,
        "details": details,
    }


def create_or_update_control_rig(cr_path, preview_char_id, ctx, dry_run=False):
    """Create CR_AshfallPersonIK with exposed variables and wired Ashfall RigVM nodes."""
    spec = build_control_rig_spec()
    if dry_run:
        return {"path": cr_path, "status": "dry_run", "spec": spec}

    if not _controlrig_plugins_loaded():
        raise RuntimeError("ControlRig plugin is not loaded in UnrealEditor; enable ControlRig in Ashfall.uproject")

    _assert_rig_writable(cr_path)
    cr_bp = ue.load(cr_path)
    if cr_bp is None:
        folder, _ = cr_path.rsplit("/", 1)
        _rig_make_dir(folder)
        cr_bp = unreal.ControlRigBlueprintFactory.create_new_control_rig_asset(cr_path, False)
        if cr_bp is None:
            raise RuntimeError("CreateNewControlRigAsset returned None for %s" % cr_path)

    lib = unreal.ControlRigBlueprintLibrary
    sk = ue.load(paths.character_mesh_path(preview_char_id))
    if sk is not None:
        lib.set_preview_mesh(cr_bp, sk, True)

    # Populate URigHierarchy with union of colonist + Rodin/Meshy bones so FAnimNode_ControlRig PoseAdapter maps all 35 rigs.
    try:
        hier_ctrl = cr_bp.get_hierarchy_controller()
        hier = hier_ctrl.get_hierarchy() if hier_ctrl is not None else None
        if hier_ctrl is not None and sk is not None and (hier is None or hier.num() == 0):
            hier_ctrl.import_bones_from_skeletal_mesh(sk, unreal.Name(), False, False, False, False, False)
            rodin_sk = ue.load(paths.character_mesh_path("rodin_yard_mechanic"))
            if rodin_sk is not None:
                hier_ctrl.import_bones_from_skeletal_mesh(rodin_sk, unreal.Name(), False, False, False, False, False)
    except Exception as e:
        ctx.warn("%s: import_bones_from_skeletal_mesh warning: %s" % (cr_path, e))

    # Declare member variables idempotently (RigVMBlueprintLegacy.h: AddMemberVariable).
    existing_vars = set()
    try:
        existing_vars = {str(v.name) for v in cr_bp.get_member_variables()}
    except Exception:
        pass
    added_vars = []
    for v in spec["variables"]:
        if v["name"] in existing_vars:
            continue
        try:
            cr_bp.add_member_variable(unreal.Name(v["name"]), v["cppType"], bool(v["public"]), False, v["default"])
            added_vars.append(v["name"])
        except Exception as e:
            ctx.warn("%s: add_member_variable(%s) failed: %s" % (cr_path, v["name"], e))

    # Rebuild the RigVM graph whenever it lacks our Wave 3 Ashfall RigUnits.
    vm_ctrl = lib.get_controller(cr_bp)
    model = lib.get_model(cr_bp)
    nodes_created = []
    links_created = 0
    existing_node_names = {str(n.get_node_title()) for n in model.get_nodes()} if model is not None else set()
    has_ashfall_units = model is not None and any("Ashfall" in str(n.get_fname()) or "Ashfall" in n_name for n, n_name in zip(model.get_nodes(), existing_node_names))
    has_expressive_unit = model is not None and any("Expressive" in str(n.get_fname()) or "Expressive" in n_name for n, n_name in zip(model.get_nodes(), existing_node_names))
    if model is not None and (not has_ashfall_units or not has_expressive_unit or len(added_vars) > 0):
        if len(model.get_nodes()) > 0:
            try:
                vm_ctrl.remove_nodes(list(model.get_nodes()), True, False)
            except Exception as e:
                ctx.warn("%s: remove_nodes failed: %s" % (cr_path, e))

        node_specs = (
            ("/Script/ControlRig.RigUnit_BeginExecution", "Execute", unreal.Vector2D(0.0, 0.0), "ForwardsSolve"),
            ("/Script/Ashfall.RigUnit_AshfallArmPoseCorrect", "Execute", unreal.Vector2D(360.0, 0.0), "AshfallArmPoseCorrect"),
            ("/Script/Ashfall.RigUnit_AshfallFootGroundIK", "Execute", unreal.Vector2D(760.0, 0.0), "AshfallFootGroundIK"),
            ("/Script/Ashfall.RigUnit_AshfallExpressivePose", "Execute", unreal.Vector2D(980.0, 0.0), "AshfallExpressivePose"),
            ("/Script/Ashfall.RigUnit_AshfallHandTwoBoneIK", "Execute", unreal.Vector2D(1320.0, 0.0), "AshfallHandTwoBoneIK"),
            ("/Script/Ashfall.RigUnit_AshfallHeadLookAt", "Execute", unreal.Vector2D(2160.0, 0.0), "AshfallHeadLookAt"),
        )
        created_nodes = {}
        for struct_path, method_name, pos, node_name in node_specs:
            try:
                node = vm_ctrl.add_unit_node_from_struct_path(struct_path, unreal.Name(method_name), pos, node_name, True, False)
                if node is not None:
                    created_nodes[node_name] = node
                    nodes_created.append(node_name)
                else:
                    ctx.error("%s: add_unit_node returned None for %s (%s)" % (cr_path, node_name, struct_path))
            except Exception as e:
                ctx.error("%s: add_unit_node(%s) failed: %s" % (cr_path, node_name, e))

        def _exec_pin(node):
            return node.find_pin("ExecutePin") or node.find_pin("ExecuteContext")

        def _add_var_node(var_name, cpp_type, is_getter, pos, node_name):
            try:
                if cpp_type.startswith("/Script/"):
                    short = "FTransform" if cpp_type.endswith("Transform") else "FVector"
                    vn = vm_ctrl.add_variable_node_from_object_path(unreal.Name(var_name), short, cpp_type, is_getter, "", pos, node_name, True, False)
                else:
                    vn = vm_ctrl.add_variable_node(unreal.Name(var_name), cpp_type, None, is_getter, "", pos, node_name, True, False)
                if vn is not None:
                    created_nodes[node_name] = vn
                    nodes_created.append(node_name)
                return vn
            except Exception as e:
                ctx.error("%s: add_variable_node(%s) failed: %s" % (cr_path, var_name, e))
                return None

        # Output telemetry setter nodes chained after AshfallHandTwoBoneIK and before AshfallHeadLookAt.
        set_l = _add_var_node("LeftHandErrorCm", "float", False, unreal.Vector2D(1480.0, 20.0), "Set_LeftHandErrorCm")
        set_r = _add_var_node("RightHandErrorCm", "float", False, unreal.Vector2D(1660.0, 20.0), "Set_RightHandErrorCm")
        set_c = _add_var_node("HandSampleCounter", "float", False, unreal.Vector2D(1840.0, 20.0), "Set_HandSampleCounter")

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
            na, nb = created_nodes.get(a_name), created_nodes.get(b_name)
            if na is not None and nb is not None:
                pa, pb = _exec_pin(na), _exec_pin(nb)
                if pa is not None and pb is not None and vm_ctrl.add_link(pa.get_pin_path(), pb.get_pin_path(), True, False):
                    links_created += 1
                else:
                    ctx.error("%s: failed execute link %s -> %s" % (cr_path, a_name, b_name))

        # Bind HandTwoBoneIK telemetry outputs -> Variable setter Value pins.
        hand_node = created_nodes.get("AshfallHandTwoBoneIK")
        for out_pin_name, setter in (("LeftHandErrorCm", set_l), ("RightHandErrorCm", set_r), ("HandSampleCounter", set_c)):
            if hand_node is not None and setter is not None:
                po = hand_node.find_pin(out_pin_name)
                pi = setter.find_pin("Value")
                if po is not None and pi is not None and vm_ctrl.add_link(po.get_pin_path(), pi.get_pin_path(), True, False):
                    links_created += 1

        # Bind Input getter variable nodes -> Ashfall RigUnit input pins.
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
            unit_node = created_nodes.get(unit_name)
            if unit_node is None:
                continue
            getter_name = "Get_" + var_name
            getter = created_nodes.get(getter_name)
            if getter is None:
                getter = _add_var_node(var_name, var_types[var_name], True, pos, getter_name)
            if getter is None:
                continue
            po = getter.find_pin("Value")
            pi = unit_node.find_pin(pin_name)
            if po is not None and pi is not None and vm_ctrl.add_link(po.get_pin_path(), pi.get_pin_path(), True, False):
                links_created += 1

    try:
        lib.recompile_vm(cr_bp)
        lib.request_control_rig_init(cr_bp)
    except Exception as e:
        ctx.warn("%s: recompile_vm warning: %s" % (cr_path, e))

    _rig_save(cr_bp)
    return {
        "path": cr_path,
        "addedVariables": added_vars,
        "nodesCreated": nodes_created,
        "linksCreated": links_created,
        "status": "saved",
    }


def create_or_update_anim_blueprint_shell(abp_path, bs_path, skeleton_char_id, ctx, dry_run=False, cr_path=None, is_template=False):
    """Create & wire an ABP_Ashfall* AnimBlueprint (skeleton-bound or template) + BS_AshfallLocomotion1D."""
    spec = build_anim_blueprint_spec()
    if dry_run:
        return {"abpPath": abp_path, "blendSpacePath": bs_path, "isTemplate": is_template, "status": "dry_run", "spec": spec}

    sk = ue.load(paths.character_mesh_path(skeleton_char_id))
    skel = sk.get_editor_property("skeleton") if sk is not None else ue.load("%s/%s/SKEL_%s" % (paths.CHARACTERS, skeleton_char_id, skeleton_char_id))
    if skel is None and not is_template:
        raise RuntimeError("Missing skeleton for %s" % skeleton_char_id)

    bs = None
    if bs_path:
        _assert_rig_writable(bs_path)
        bs = ue.load(bs_path)
        if bs is None and skel is not None:
            bs_factory = unreal.BlendSpaceFactory1D()
            bs_factory.set_editor_property("target_skeleton", skel)
            if sk is not None:
                bs_factory.set_editor_property("preview_skeletal_mesh", sk)
            bs = _rig_create_asset(bs_path, unreal.BlendSpace1D, bs_factory)
            if bs is not None:
                _rig_save(bs)

    _assert_rig_writable(abp_path)
    parent_cls = ue.load_project_class(spec["parentClass"]) or ue.load_project_class(spec["fallbackParentClass"]) or unreal.AnimInstance
    pkg_path, asset_name = abp_path.rsplit("/", 1)
    _rig_make_dir(pkg_path)

    abp = None
    wire_error = ""
    if hasattr(unreal, "AshfallAnimBlueprintBuilder") and hasattr(unreal.AshfallAnimBlueprintBuilder, "create_or_update_person_anim_blueprint_asset"):
        res_create = unreal.AshfallAnimBlueprintBuilder.create_or_update_person_anim_blueprint_asset(
            pkg_path, asset_name, None if is_template else skel, None if is_template else sk, bool(is_template)
        )
        if isinstance(res_create, tuple):
            abp, wire_error = res_create[0], str(res_create[1])
        else:
            abp = res_create
    else:
        abp = ue.load(abp_path)
        if abp is None:
            abp_factory = unreal.AnimBlueprintFactory()
            if not is_template:
                abp_factory.set_editor_property("target_skeleton", skel)
                if sk is not None:
                    abp_factory.set_editor_property("preview_skeletal_mesh", sk)
            abp_factory.set_editor_property("parent_class", parent_cls)
            abp = _rig_create_asset(abp_path, unreal.AnimBlueprint, abp_factory)

    if abp is None:
        raise RuntimeError("Failed to create or load AnimBlueprint %s (%s)" % (abp_path, wire_error))

    cr_bp = ue.load(cr_path) if cr_path else None
    wired = False
    if hasattr(unreal, "AshfallAnimBlueprintBuilder"):
        res = unreal.AshfallAnimBlueprintBuilder.build_person_anim_blueprint(abp, cr_bp, bs)
        if isinstance(res, tuple):
            wired, wire_error = bool(res[0]), str(res[1])
        elif isinstance(res, str):
            wired, wire_error = (res == ""), res
        else:
            wired = bool(res)
        if not wired:
            ctx.error("AshfallAnimBlueprintBuilder failed for %s: %s (raw=%r)" % (abp_path, wire_error, res))
    else:
        ctx.warn(
            "AnimBlueprint shell created at %s, but AshfallAnimBlueprintBuilder is unavailable." % abp_path
        )

    _rig_save(abp)
    return {
        "abpPath": abp_path,
        "blendSpacePath": bs_path,
        "controlRigPath": cr_path if cr_bp is not None else None,
        "isTemplate": bool(is_template),
        "parentClass": getattr(parent_cls, "__name__", None) or str(parent_cls),
        "wired": wired,
        "wireError": wire_error,
        "status": "compiled" if wired else "shell_saved",
    }


def run(ctx, opts, scene=None):
    """Run-pass entrypoint for Phase 1 & Wave 4 rigging/retargeting scaffolding."""
    rig_root = getattr(opts, "root", DEFAULT_RIG_ROOT)
    dry_run = bool(getattr(opts, "dry_run", False))
    phase = getattr(opts, "phase", "all")
    force = bool(getattr(opts, "force", False))

    report = {
        "rigRoot": rig_root,
        "dryRun": dry_run,
        "phase": phase,
        "ikRigs": {},
        "retargeters": {},
        "mannyStrides": None,
        "locomotionRetarget": None,
        "controlRig": None,
        "animBlueprint": None,
        "specs": {
            "profiles": SKELETON_PROFILES,
            "controlRig": build_control_rig_spec(),
            "animBlueprint": build_anim_blueprint_spec(),
        },
    }

    if phase in ("all", "ikrig"):
        canon_path = "%s/IKR_AshfallHumanoid" % rig_root
        report["ikRigs"]["canonical"] = create_or_update_ik_rig(
            canon_path, "colonist_player", SKELETON_PROFILES["colonist_player"], ctx, dry_run=dry_run
        )
        manny_rig_path = "%s/IKR_Mannequin" % rig_root
        report["ikRigs"]["ue5_manny"] = create_or_update_ik_rig(
            manny_rig_path, "ue5_manny", SKELETON_PROFILES["ue5_manny"], ctx, dry_run=dry_run
        )
        for fam in ("meshy_hero", "meshy_ward", "colonist_player", "rodin_hyper3d"):
            rig_path = "%s/IKR_%s" % (rig_root, fam)
            report["ikRigs"][fam] = create_or_update_ik_rig(
                rig_path, fam, SKELETON_PROFILES[fam], ctx, dry_run=dry_run
            )

    if phase in ("all", "retarget"):
        canon_path = "%s/IKR_AshfallHumanoid" % rig_root
        for fam in ("meshy_hero", "meshy_ward", "rodin_hyper3d"):
            rtg_path = "%s/RTG_Humanoid_to_%s" % (rig_root, fam)
            tgt_rig_path = "%s/IKR_%s" % (rig_root, fam)
            report["retargeters"][fam] = create_or_update_retargeter(
                rtg_path, canon_path, tgt_rig_path,
                SKELETON_PROFILES["colonist_player"], SKELETON_PROFILES[fam], ctx, dry_run=dry_run
            )
        manny_rig_path = "%s/IKR_Mannequin" % rig_root
        for fam in ("colonist_player", "meshy_hero", "meshy_ward", "rodin_hyper3d"):
            rtg_path = "%s/RTG_Mannequin_to_%s" % (rig_root, fam)
            tgt_rig_path = "%s/IKR_%s" % (rig_root, fam)
            report["retargeters"]["manny_to_" + fam] = create_or_update_retargeter(
                rtg_path, manny_rig_path, tgt_rig_path,
                SKELETON_PROFILES["ue5_manny"], SKELETON_PROFILES[fam], ctx, dry_run=dry_run
            )

    if phase in ("all", "locomotion"):
        if not dry_run:
            report["mannyStrides"] = measure_manny_strides()
        report["locomotionRetarget"] = retarget_manny_locomotion_to_all(
            rig_root, ctx, dry_run=dry_run, force=force
        )
        if not dry_run:
            report["poseDiagnostics"] = collect_pose_diagnostics(rig_root)

    if phase in ("all", "controlrig"):
        cr_path = "%s/CR_AshfallPersonIK" % rig_root
        report["controlRig"] = create_or_update_control_rig(cr_path, "colonist", ctx, dry_run=dry_run)

    if phase in ("all", "abp"):
        bs_path = "%s/BS_AshfallLocomotion1D" % rig_root
        cr_path = "%s/CR_AshfallPersonIK" % rig_root
        abp_targets = (
            ("ABP_AshfallPerson", "colonist", False),
            ("ABP_AshfallPlayer", "colonist", False),
            ("ABP_AshfallPerson_meshy_hero", "mira", True),
            ("ABP_AshfallPerson_meshy_ward", "courtyard_mender", True),
            ("ABP_AshfallPerson_rodin_hyper3d", "rodin_yard_mechanic", True),
        )
        abps = {}
        for name, sample_char, is_template in abp_targets:
            abp_path = "%s/%s" % (rig_root, name)
            abps[name] = create_or_update_anim_blueprint_shell(
                abp_path,
                bs_path if name == "ABP_AshfallPerson" else None,
                sample_char,
                ctx,
                dry_run=dry_run,
                cr_path=cr_path,
                is_template=is_template,
            )
        report["animBlueprint"] = abps["ABP_AshfallPerson"]
        report["animBlueprints"] = abps

    ctx.write_json("rig-pipeline-report.json", report)
    ctx.write_json("abp-spec.json", build_anim_blueprint_spec())
    ctx.info("rig_pipeline complete (phase=%s, dry_run=%s)" % (phase, dry_run))
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rig_pipeline")
    ap.add_argument("--phase", default="all", choices=("all", "ikrig", "retarget", "locomotion", "controlrig", "abp"))
    ap.add_argument("--root", default=DEFAULT_RIG_ROOT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--tag", default="rig-pipeline")
    opts = ap.parse_args(argv)
    ctx = runctx.RunContext(tag=opts.tag)
    ctx.step = "rig_pipeline"
    res = run(ctx, opts)
    ctx.close({"ok": not ctx.errors, "result": res})
    if ctx.errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
