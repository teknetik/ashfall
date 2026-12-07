"""Step `metahuman-motion-matching`: Synthesize PoseSearch root-motion clips (steady, idle, start, stop, pivot, strafe),
build/index PSD_AshfallMetaHumanLocomotion, and upgrade MetaHuman ABPs with Motion Matching + AnimationWarping.
"""
import json
import math
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402

try:
    import unreal  # noqa: E402
    if not hasattr(unreal, "EditorAssetLibrary"):
        unreal = None
        metahuman_rig = None
        ue = None
    else:
        from ashfall import metahuman_rig, ue  # noqa: E402
except ImportError:  # plain python3 unit tests
    unreal = None
    metahuman_rig = None
    ue = None


MH_ROOT = metahuman_rig.MH_ROOT if metahuman_rig is not None else "/Game/Ashfall/MetaHumans"
RIG_DIR = metahuman_rig.RIG_DIR if metahuman_rig is not None else (MH_ROOT + "/Rig")
ANIMS_DIR = metahuman_rig.ANIMS_DIR if metahuman_rig is not None else (MH_ROOT + "/Animations")
PREVIEW_MESH_PATH = (
    metahuman_rig.PREVIEW_MESH_PATH
    if metahuman_rig is not None
    else (MH_ROOT + "/Assembled/MHC_Pilot_Male/Body/SKM_MHC_Pilot_Male_BodyMesh")
)
CR_PATH = metahuman_rig.CR_PATH if metahuman_rig is not None else (RIG_DIR + "/CR_AshfallMetaHumanIK")
BS_PATH = metahuman_rig.BS_PATH if metahuman_rig is not None else (RIG_DIR + "/BS_AshfallMetaHumanLocomotion1D")
ABP_PERSON_PATH = metahuman_rig.ABP_PERSON_PATH if metahuman_rig is not None else (RIG_DIR + "/ABP_AshfallPersonMetaHuman")
ABP_PLAYER_PATH = metahuman_rig.ABP_PLAYER_PATH if metahuman_rig is not None else (RIG_DIR + "/ABP_AshfallPlayerMetaHuman")

MM_ANIMS_DIR = ANIMS_DIR + "/MotionMatching"
SCHEMA_NAME = "PSS_AshfallMetaHuman"
DB_NAME = "PSD_AshfallMetaHumanLocomotion"
SCHEMA_PATH = RIG_DIR + "/" + SCHEMA_NAME
DB_PATH = RIG_DIR + "/" + DB_NAME

# MetaHuman mesh yaw=-90 places +Y along actor forward (+X) and -X along actor right (+Y).
FORWARD_AXIS = (0.0, 1.0, 0.0)
BACK_AXIS = (0.0, -1.0, 0.0)
LEFT_AXIS = (1.0, 0.0, 0.0)
RIGHT_AXIS = (-1.0, 0.0, 0.0)
_INV_SQRT2 = 0.7071067811865475
FWD_LEFT_AXIS = (_INV_SQRT2, _INV_SQRT2, 0.0)
FWD_RIGHT_AXIS = (-_INV_SQRT2, _INV_SQRT2, 0.0)
BACK_LEFT_AXIS = (_INV_SQRT2, -_INV_SQRT2, 0.0)
BACK_RIGHT_AXIS = (-_INV_SQRT2, -_INV_SQRT2, 0.0)


CLIP_SPECS = (
    ("walk_stroll", ANIMS_DIR + "/A_MetaHuman_walk", "A_MH_MM_WalkStroll", 100.0),
    ("walk_slow", ANIMS_DIR + "/A_MetaHuman_walk", "A_MH_MM_WalkSlow", 160.0),
    ("walk_med", ANIMS_DIR + "/A_MetaHuman_walk", "A_MH_MM_WalkMed", 240.0),
    ("walk", ANIMS_DIR + "/A_MetaHuman_walk", "A_MH_MM_Walk", 340.0),
    ("jog", ANIMS_DIR + "/A_MetaHuman_run", "A_MH_MM_Jog", 460.0),
    ("run", ANIMS_DIR + "/A_MetaHuman_run", "A_MH_MM_Run", 600.0),
)


DIRECTIONAL_CLIP_SPECS = (
    # Idle variations (stationary root motion)
    {
        "role": "idle",
        "category": "idle",
        "profile": "steady",
        "dst_name": "A_MH_MM_Idle",
        "speed_cm_s": 0.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_idle",
            "/Game/Ashfall/Rig/MannequinInPlace/A_Manny_InPlace_idle",
        ),
    },
    {
        "role": "idle_alt1",
        "category": "idle",
        "profile": "steady",
        "dst_name": "A_MH_MM_IdleAlt1",
        "speed_cm_s": 0.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (ANIMS_DIR + "/A_MetaHuman_idle_alt1",),
    },
    {
        "role": "idle_alt2",
        "category": "idle",
        "profile": "steady",
        "dst_name": "A_MH_MM_IdleAlt2",
        "speed_cm_s": 0.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (ANIMS_DIR + "/A_MetaHuman_idle_alt2",),
    },
    # Directional starts (0 -> target speed)
    {
        "role": "start_fwd",
        "category": "start",
        "profile": "start",
        "dst_name": "A_MH_MM_StartFwd",
        "speed_cm_s": 240.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_start",
            ANIMS_DIR + "/A_MetaHuman_start_fwd",
            "/Game/Ashfall/Rig/MannequinInPlace/A_Manny_InPlace_walk_start",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "start_left",
        "category": "start",
        "profile": "start",
        "dst_name": "A_MH_MM_StartLeft",
        "speed_cm_s": 220.0,
        "direction_axis": LEFT_AXIS,
        "turn_angle_deg": -90.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_start_l",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "start_right",
        "category": "start",
        "profile": "start",
        "dst_name": "A_MH_MM_StartRight",
        "speed_cm_s": 220.0,
        "direction_axis": RIGHT_AXIS,
        "turn_angle_deg": 90.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_start_r",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "start_back",
        "category": "start",
        "profile": "start",
        "dst_name": "A_MH_MM_StartBack",
        "speed_cm_s": 200.0,
        "direction_axis": BACK_AXIS,
        "turn_angle_deg": 180.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_start_b",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "run_start_fwd",
        "category": "start",
        "profile": "start",
        "dst_name": "A_MH_MM_RunStartFwd",
        "speed_cm_s": 520.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_run_start",
            ANIMS_DIR + "/A_MetaHuman_run",
        ),
    },
    # Directional stops (target speed -> 0)
    {
        "role": "stop_fwd",
        "category": "stop",
        "profile": "stop",
        "dst_name": "A_MH_MM_StopFwd",
        "speed_cm_s": 240.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_stop",
            ANIMS_DIR + "/A_MetaHuman_stop_fwd",
            "/Game/Ashfall/Rig/MannequinInPlace/A_Manny_InPlace_walk_stop",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "stop_left",
        "category": "stop",
        "profile": "stop",
        "dst_name": "A_MH_MM_StopLeft",
        "speed_cm_s": 200.0,
        "direction_axis": LEFT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_stop_l",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "stop_right",
        "category": "stop",
        "profile": "stop",
        "dst_name": "A_MH_MM_StopRight",
        "speed_cm_s": 200.0,
        "direction_axis": RIGHT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_stop_r",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "run_stop_fwd",
        "category": "stop",
        "profile": "stop",
        "dst_name": "A_MH_MM_RunStopFwd",
        "speed_cm_s": 480.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_run_stop",
            ANIMS_DIR + "/A_MetaHuman_run",
        ),
    },
    # Directional pivots (decelerate -> turn -> accelerate)
    {
        "role": "pivot_180_l",
        "category": "pivot",
        "profile": "pivot",
        "dst_name": "A_MH_MM_Pivot180L",
        "speed_cm_s": 240.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": -180.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_pivot_180_l",
            ANIMS_DIR + "/A_MetaHuman_pivot_180",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "pivot_180_r",
        "category": "pivot",
        "profile": "pivot",
        "dst_name": "A_MH_MM_Pivot180R",
        "speed_cm_s": 240.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 180.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_pivot_180_r",
            ANIMS_DIR + "/A_MetaHuman_pivot_180",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "pivot_90_l",
        "category": "pivot",
        "profile": "pivot",
        "dst_name": "A_MH_MM_Pivot90L",
        "speed_cm_s": 240.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": -90.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_pivot_90_l",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "pivot_90_r",
        "category": "pivot",
        "profile": "pivot",
        "dst_name": "A_MH_MM_Pivot90R",
        "speed_cm_s": 240.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 90.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_pivot_90_r",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "run_pivot_180",
        "category": "pivot",
        "profile": "pivot",
        "dst_name": "A_MH_MM_RunPivot180",
        "speed_cm_s": 460.0,
        "direction_axis": FORWARD_AXIS,
        "turn_angle_deg": 180.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_run_pivot_180",
            ANIMS_DIR + "/A_MetaHuman_run",
        ),
    },
    # Directional strafes (steady velocity along lateral / diagonal / backward axes)
    {
        "role": "strafe_l",
        "category": "strafe",
        "profile": "steady",
        "dst_name": "A_MH_MM_StrafeL",
        "speed_cm_s": 220.0,
        "direction_axis": LEFT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_strafe_l",
            ANIMS_DIR + "/A_MetaHuman_walk_l",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "strafe_r",
        "category": "strafe",
        "profile": "steady",
        "dst_name": "A_MH_MM_StrafeR",
        "speed_cm_s": 220.0,
        "direction_axis": RIGHT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_strafe_r",
            ANIMS_DIR + "/A_MetaHuman_walk_r",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "strafe_fwd_l",
        "category": "strafe",
        "profile": "steady",
        "dst_name": "A_MH_MM_StrafeFwdL",
        "speed_cm_s": 240.0,
        "direction_axis": FWD_LEFT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_strafe_fl",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "strafe_fwd_r",
        "category": "strafe",
        "profile": "steady",
        "dst_name": "A_MH_MM_StrafeFwdR",
        "speed_cm_s": 240.0,
        "direction_axis": FWD_RIGHT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_strafe_fr",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "strafe_back_l",
        "category": "strafe",
        "profile": "steady",
        "dst_name": "A_MH_MM_StrafeBackL",
        "speed_cm_s": 180.0,
        "direction_axis": BACK_LEFT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_strafe_bl",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "strafe_back_r",
        "category": "strafe",
        "profile": "steady",
        "dst_name": "A_MH_MM_StrafeBackR",
        "speed_cm_s": 180.0,
        "direction_axis": BACK_RIGHT_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_strafe_br",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
    {
        "role": "walk_back",
        "category": "strafe",
        "profile": "steady",
        "dst_name": "A_MH_MM_WalkBack",
        "speed_cm_s": 180.0,
        "direction_axis": BACK_AXIS,
        "turn_angle_deg": 0.0,
        "sources": (
            ANIMS_DIR + "/A_MetaHuman_walk_b",
            ANIMS_DIR + "/A_MetaHuman_walk",
        ),
    },
)


def _normalize_xy(vec):
    dx, dy = float(vec[0]), float(vec[1])
    dz = float(vec[2]) if len(vec) > 2 else 0.0
    mag = math.hypot(dx, dy)
    if mag <= 1e-6:
        return FORWARD_AXIS
    return (dx / mag, dy / mag, dz if abs(dz) <= 1e-6 else 0.0)


def _rotate_xy_deg(vec, yaw_deg):
    rad = math.radians(float(yaw_deg))
    c = math.cos(rad)
    s = math.sin(rad)
    x, y, z = vec
    return (x * c - y * s, x * s + y * c, z)


def _yaw_quat(yaw_deg):
    half = 0.5 * math.radians(float(yaw_deg))
    return (0.0, 0.0, math.sin(half), math.cos(half))


def _smoothstep(edge0, edge1, x):
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def compute_root_motion_curve(profile, num_keys, duration_sec, speed_cm_s, direction_axis=FORWARD_AXIS, turn_angle_deg=0.0):
    """Pure Python root-motion key generator returning (pos_keys, rot_keys) for steady/start/stop/pivot clips."""
    keys = max(2, int(num_keys))
    dur = max(0.05, float(duration_sec))
    spd = max(0.0, float(speed_cm_s))
    entry_dir = _normalize_xy(direction_axis)
    exit_dir = _rotate_xy_deg(entry_dir, turn_angle_deg)
    prof = str(profile or "steady").lower()
    total_dist = spd * dur

    pos_keys = []
    rot_keys = []
    for k in range(keys):
        u = float(k) / float(keys - 1)
        if prof == "start":
            # Zero initial speed -> smooth acceleration to full speed at u=1
            dist = 0.5 * total_dist * (u * u)
            pos = (entry_dir[0] * dist, entry_dir[1] * dist, 0.0)
            yaw = float(turn_angle_deg) * _smoothstep(0.0, 0.75, u)
        elif prof == "stop":
            # Full initial speed -> smooth deceleration to zero speed at u=1
            dist = total_dist * (u - 0.5 * u * u)
            pos = (entry_dir[0] * dist, entry_dir[1] * dist, 0.0)
            yaw = 0.0
        elif prof == "pivot":
            # C1 continuous deceleration to apex at u=0.5 followed by acceleration along exit_dir
            if u <= 0.5:
                dist = total_dist * (u - u * u)
                pos = (entry_dir[0] * dist, entry_dir[1] * dist, 0.0)
            else:
                apex_dist = 0.25 * total_dist
                s = u - 0.5
                exit_dist = total_dist * (s * s)
                pos = (
                    entry_dir[0] * apex_dist + exit_dir[0] * exit_dist,
                    entry_dir[1] * apex_dist + exit_dir[1] * exit_dist,
                    0.0,
                )
            yaw = float(turn_angle_deg) * _smoothstep(0.2, 0.8, u)
        else:
            dist = total_dist * u
            pos = (entry_dir[0] * dist, entry_dir[1] * dist, 0.0)
            yaw = 0.0

        pos_keys.append(pos)
        rot_keys.append(_yaw_quat(yaw))

    return pos_keys, rot_keys


def resolve_clip_source(candidates, available_assets=None):
    """Return the first existing source package path from candidates, or None."""
    if not candidates:
        return None
    if callable(available_assets):
        exists_fn = available_assets
    elif available_assets is not None:
        normalized = {paths.object_path_to_package(str(p)) for p in available_assets}
        exists_fn = lambda pkg: paths.object_path_to_package(str(pkg)) in normalized
    elif unreal is not None:
        exists_fn = lambda pkg: bool(unreal.EditorAssetLibrary.does_asset_exist(paths.object_path_to_package(str(pkg))))
    else:
        return None

    for cand in candidates:
        pkg = paths.object_path_to_package(str(cand))
        if exists_fn(pkg):
            return pkg
    return None


def build_motion_matching_plan(available_assets=None, include_directional=True):
    """Pure Python planner returning core steady + directional start/stop/pivot/strafe/idle clip entries."""
    planned = []
    skipped = []
    counts_by_category = {}

    # 1. Core steady-state forward locomotion clips (CLIP_SPECS preserved verbatim)
    for role, src_pkg, dst_name, speed_cm_s in CLIP_SPECS:
        resolved = resolve_clip_source((src_pkg,), available_assets)
        entry = {
            "role": role,
            "category": "steady",
            "profile": "steady",
            "source": resolved or src_pkg,
            "dst_name": dst_name,
            "dst_path": f"{MM_ANIMS_DIR}/{dst_name}",
            "speed_cm_s": float(speed_cm_s),
            "direction_axis": FORWARD_AXIS,
            "turn_angle_deg": 0.0,
        }
        if resolved:
            planned.append(entry)
            counts_by_category["steady"] = counts_by_category.get("steady", 0) + 1
        else:
            entry["status"] = "missing_source"
            skipped.append(entry)

    # 2. Directional start, stop, pivot, strafe, and idle variations
    if include_directional:
        for spec in DIRECTIONAL_CLIP_SPECS:
            resolved = resolve_clip_source(spec["sources"], available_assets)
            entry = {
                "role": spec["role"],
                "category": spec["category"],
                "profile": spec["profile"],
                "source": resolved or spec["sources"][0],
                "dst_name": spec["dst_name"],
                "dst_path": f"{MM_ANIMS_DIR}/{spec['dst_name']}",
                "speed_cm_s": float(spec["speed_cm_s"]),
                "direction_axis": tuple(float(v) for v in spec["direction_axis"]),
                "turn_angle_deg": float(spec.get("turn_angle_deg", 0.0)),
            }
            if resolved:
                planned.append(entry)
                cat = spec["category"]
                counts_by_category[cat] = counts_by_category.get(cat, 0) + 1
            else:
                entry["status"] = "missing_source"
                skipped.append(entry)

    return {
        "schema": SCHEMA_PATH,
        "database": DB_PATH,
        "clips": planned,
        "skipped": skipped,
        "countsByCategory": counts_by_category,
        "isValid": len(planned) >= 3,
    }


def probe_pose_search_capabilities(unreal_mod=None):
    """Defensive UE 5.9 PoseSearch & AnimSequence controller capability probe."""
    u = unreal_mod if unreal_mod is not None else unreal
    if u is None:
        return {
            "hasUnreal": False,
            "hasBuilder": False,
            "hasSynthesize": False,
            "hasBuildMM": False,
            "hasBuildABP": False,
            "hasPoseSearchDatabase": False,
            "hasPoseSearchSchema": False,
            "hasEditorAssetLib": False,
        }
    builder = getattr(u, "AshfallAnimBlueprintBuilder", None)
    return {
        "hasUnreal": True,
        "hasBuilder": builder is not None,
        "hasSynthesize": bool(builder and hasattr(builder, "synthesize_root_motion_copy")),
        "hasBuildMM": bool(builder and hasattr(builder, "build_motion_matching_assets")),
        "hasBuildABP": bool(builder and hasattr(builder, "build_person_anim_blueprint")),
        "hasPoseSearchDatabase": hasattr(u, "PoseSearchDatabase"),
        "hasPoseSearchSchema": hasattr(u, "PoseSearchSchema"),
        "hasEditorAssetLib": hasattr(u, "EditorAssetLibrary"),
    }


def _save(asset):
    pkg = str(asset.get_path_name()).split(".")[0]
    if not pkg.startswith(MH_ROOT + "/"):
        raise RuntimeError(f"Refusing save outside {MH_ROOT}: {pkg}")
    return unreal.EditorAssetLibrary.save_loaded_asset(asset, False)


def _mkdir(folder: str):
    if not unreal.EditorAssetLibrary.does_directory_exist(folder):
        unreal.EditorAssetLibrary.make_directory(folder)


def _load_compatible_source(entry, target_skel, ctx):
    """Loads source AnimSequence, verifying skeleton compatibility with fallback to MetaHuman walk/idle."""
    src_pkg = entry["source"]
    src_seq = ue.load(src_pkg)
    if isinstance(src_seq, unreal.AnimSequence):
        if target_skel is not None and hasattr(src_seq, "get_skeleton"):
            try:
                if src_seq.get_skeleton() == target_skel:
                    return src_seq, src_pkg
            except Exception:
                return src_seq, src_pkg
        else:
            return src_seq, src_pkg

    # Fallback to canonical MetaHuman skeleton clips if candidate was missing or different skeleton
    fallback_pkg = (
        ANIMS_DIR + "/A_MetaHuman_idle"
        if entry["category"] == "idle"
        else (ANIMS_DIR + "/A_MetaHuman_run" if entry["speed_cm_s"] >= 450.0 else ANIMS_DIR + "/A_MetaHuman_walk")
    )
    if fallback_pkg != src_pkg:
        fb_seq = ue.load(fallback_pkg)
        if isinstance(fb_seq, unreal.AnimSequence):
            ctx.warn(f"Using MetaHuman fallback source {fallback_pkg} for {entry['role']} (from {src_pkg})")
            return fb_seq, fallback_pkg
    return None, src_pkg


def _apply_custom_root_profile(seq, entry, ctx):
    """Refines root bone track keys for non-steady profiles (start/stop/pivot) when UE 5.9 controller is exposed."""
    profile = entry.get("profile", "steady")
    if profile == "steady":
        return False
    ctrl = getattr(seq, "controller", None)
    if ctrl is None and hasattr(seq, "get_controller"):
        try:
            ctrl = seq.get_controller()
        except Exception:
            ctrl = None
    if ctrl is None or not hasattr(ctrl, "get_model_interface") or not hasattr(ctrl, "set_bone_track_keys"):
        ctx.warn(f"Skipping custom root curve refinement for {entry['role']}: UE 5.9 controller API unavailable")
        return False

    try:
        model = ctrl.get_model_interface()
        if model is None or not model.is_valid_bone_track_name(unreal.Name("root")):
            return False
        nkeys = max(2, int(model.get_number_of_keys()))
        dur = max(0.05, float(seq.get_play_length()))
        pos_tuples, rot_tuples = compute_root_motion_curve(
            profile,
            nkeys,
            dur,
            entry["speed_cm_s"],
            entry["direction_axis"],
            entry.get("turn_angle_deg", 0.0),
        )
        pos_keys = [unreal.Vector(float(p[0]), float(p[1]), float(p[2])) for p in pos_tuples]
        rot_keys = [unreal.Quat(float(q[0]), float(q[1]), float(q[2]), float(q[3])) for q in rot_tuples]
        scl_keys = [unreal.Vector(1.0, 1.0, 1.0)] * nkeys

        ctrl.open_bracket(unreal.Text("AshfallDirectionalRootMotion"), False)
        ctrl.set_bone_track_keys(unreal.Name("root"), pos_keys, rot_keys, scl_keys, False)
        ctrl.close_bracket(False)
        seq.set_editor_property("enable_root_motion", True)
        seq.set_editor_property("force_root_lock", True)
        return True
    except Exception as exc:
        ctx.warn(f"Root curve refinement failed for {entry['role']} ({profile}): {exc}")
        return False


def run(ctx, opts, scene=None):
    if unreal is None or ue is None or metahuman_rig is None:
        raise RuntimeError("metahuman_motion_matching.run requires Unreal Editor Python runtime")

    caps = probe_pose_search_capabilities(unreal)
    if not (caps["hasBuilder"] and caps["hasSynthesize"] and caps["hasBuildMM"]):
        raise RuntimeError(f"Missing UE 5.9 PoseSearch builder capabilities: {caps}")

    sk = ue.load(PREVIEW_MESH_PATH)
    if not isinstance(sk, unreal.SkeletalMesh):
        raise RuntimeError(f"Missing MetaHuman preview mesh {PREVIEW_MESH_PATH}")
    skel = sk.get_editor_property("skeleton")
    if skel is None:
        raise RuntimeError(f"Missing skeleton on {PREVIEW_MESH_PATH}")

    _mkdir(MM_ANIMS_DIR)
    _mkdir(RIG_DIR)

    plan = build_motion_matching_plan(include_directional=True)
    synthesized = []
    clip_report = {}

    for skipped in plan["skipped"]:
        ctx.warn(f"Skipping missing source clip for {skipped['role']}: {skipped['source']}")
        clip_report[skipped["role"]] = {
            "status": "missing_source",
            "category": skipped["category"],
            "source": skipped["source"],
        }

    for entry in plan["clips"]:
        role = entry["role"]
        src_seq, used_src = _load_compatible_source(entry, skel, ctx)
        if src_seq is None:
            ctx.warn(f"Skipping missing/incompatible source clip for {role}: {entry['source']}")
            clip_report[role] = {"status": "missing_source", "category": entry["category"], "source": entry["source"]}
            continue

        dx, dy, dz = entry["direction_axis"]
        dir_vec = unreal.Vector(float(dx), float(dy), float(dz))
        res = unreal.AshfallAnimBlueprintBuilder.synthesize_root_motion_copy(
            src_seq, MM_ANIMS_DIR, entry["dst_name"], float(entry["speed_cm_s"]), dir_vec
        )
        if isinstance(res, tuple):
            dup_seq, err = res[0], str(res[1])
        else:
            dup_seq, err = res, ""
        if dup_seq is None:
            ctx.error(f"synthesize_root_motion_copy failed for {role}: {err}")
            clip_report[role] = {"status": "error", "category": entry["category"], "error": err}
            continue

        refined = _apply_custom_root_profile(dup_seq, entry, ctx)
        _save(dup_seq)
        synthesized.append(dup_seq)
        clip_report[role] = {
            "path": entry["dst_path"],
            "category": entry["category"],
            "profile": entry["profile"],
            "source": used_src,
            "speedCmPerSec": entry["speed_cm_s"],
            "directionAxis": list(entry["direction_axis"]),
            "turnAngleDeg": entry["turn_angle_deg"],
            "customRootRefined": refined,
            "durationSec": round(float(dup_seq.get_play_length()), 3),
        }

    if len(synthesized) < 3:
        raise RuntimeError(f"Too few synthesized clips ({len(synthesized)}) for PoseSearch database")

    db_res = unreal.AshfallAnimBlueprintBuilder.build_motion_matching_assets(
        RIG_DIR,
        SCHEMA_NAME,
        DB_NAME,
        skel,
        sk,
        synthesized,
    )
    if isinstance(db_res, tuple):
        db, db_err = db_res[0], str(db_res[1])
    else:
        db, db_err = db_res, ""
    if db is None:
        raise RuntimeError(f"build_motion_matching_assets failed: {db_err}")

    schema = ue.load(SCHEMA_PATH)
    if schema is not None:
        _save(schema)
    _save(db)

    cr_bp = ue.load(CR_PATH)
    bs = ue.load(BS_PATH)
    abp_report = {}
    if caps["hasBuildABP"]:
        for abp_name, abp_path in (
            ("ABP_AshfallPersonMetaHuman", ABP_PERSON_PATH),
            ("ABP_AshfallPlayerMetaHuman", ABP_PLAYER_PATH),
        ):
            res = unreal.AshfallAnimBlueprintBuilder.create_or_update_person_anim_blueprint_asset(
                RIG_DIR, abp_name, skel, sk, False
            )
            abp = res[0] if isinstance(res, tuple) else res
            if abp is None:
                raise RuntimeError(f"Missing or failed creating {abp_path}")

            res2 = unreal.AshfallAnimBlueprintBuilder.build_person_anim_blueprint(
                abp, cr_bp, bs, db, True
            )
            if isinstance(res2, tuple):
                wired, wire_err = bool(res2[0]), str(res2[1])
            elif isinstance(res2, str):
                wired, wire_err = (res2 == ""), res2
            else:
                wired, wire_err = bool(res2), ""
            if not wired:
                ctx.error(f"BuildPersonAnimBlueprint (MotionMatching+Warping) failed for {abp_path}: {wire_err}")
            _save(abp)
            abp_report[abp_name] = {"path": abp_path, "wired": wired, "wireError": wire_err}
    else:
        ctx.warn("Skipping AnimBlueprint wiring: build_person_anim_blueprint unavailable")

    num_db_assets = len(synthesized)
    if hasattr(db, "get_num_animation_assets"):
        try:
            num_db_assets = int(db.get_num_animation_assets())
        except Exception:
            pass

    report = {
        "schema": SCHEMA_PATH,
        "database": DB_PATH,
        "capabilities": caps,
        "numDatabaseAssets": num_db_assets,
        "countsByCategory": plan["countsByCategory"],
        "clips": clip_report,
        "animBlueprints": abp_report,
    }
    report_path = Path(ctx.run_dir) / "metahuman-motion-matching-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    ctx.info(f"metahuman-motion-matching built {len(synthesized)} clips -> {DB_PATH}")
    return report
