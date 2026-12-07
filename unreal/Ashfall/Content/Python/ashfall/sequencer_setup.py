"""Step `sequencer`: create/update skippable LevelSequence story beats under /Game/Ashfall/Cinematics/.

Creates:
  - /Game/Ashfall/Cinematics/LS_WardenIntro
  - /Game/Ashfall/Cinematics/LS_SpanCollapse
  - /Game/Ashfall/Cinematics/LS_WardenRescue

Each sequence receives a CineCameraActor binding (spawnable when Sequencer editor
allows, or empty possessable binding in headless -nullrhi fallback), a
MovieScene3DTransformTrack with smooth start/mid/end keyframes, and a
MovieSceneCameraCutTrack bound to the camera.

Invoked by run_pass.py via:
  run(ctx, opts, scene=None)

Supports ASHFALL_SEQUENCER_AUDIT_ONLY=1 for non-destructive inspection.
Writes sequencer-setup-report.json into the run directory.
"""
import math
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

try:
    import unreal  # noqa: E402
except ImportError:  # plain python3 unit tests / syntax check
    unreal = None

DEST_FOLDER = "/Game/Ashfall/Cinematics"

BEAT_SPECS = (
    {
        "beat": "WardenIntro",
        "name": "LS_WardenIntro",
        "package_path": f"{DEST_FOLDER}/LS_WardenIntro",
        "duration_seconds": 6.0,
        "fps": 30,
        "cam_start": (5200.0, 800.0, 650.0),
        "cam_mid": (6350.0, 120.0, 510.0),
        "cam_end": (7600.0, -500.0, 400.0),
        "look_start": (6940.0, -325.0, 150.0),
        "look_mid": (6940.0, -325.0, 165.0),
        "look_end": (8200.0, -250.0, 175.0),
        "fov_deg": 42.0,
    },
    {
        "beat": "SpanCollapse",
        "name": "LS_SpanCollapse",
        "package_path": f"{DEST_FOLDER}/LS_SpanCollapse",
        "duration_seconds": 4.0,
        "fps": 30,
        "cam_start": (33100.0, -10850.0, 824.2),
        "cam_mid": (33260.0, -10710.0, 745.0),
        "cam_end": (33430.0, -10580.0, 674.2),
        "look_start": (33850.0, -10200.0, 440.0),
        "look_mid": (33850.0, -10200.0, 360.0),
        "look_end": (33850.0, -10200.0, 280.0),
        "fov_deg": 44.0,
    },
    {
        "beat": "WardenRescue",
        "name": "LS_WardenRescue",
        "package_path": f"{DEST_FOLDER}/LS_WardenRescue",
        "duration_seconds": 5.5,
        "fps": 30,
        "cam_start": (31200.0, 3200.0, 650.0),
        "cam_mid": (31680.0, 3540.0, 460.0),
        "cam_end": (32100.0, 3850.0, 290.0),
        "look_start": (32600.0, 4200.0, 160.0),
        "look_mid": (32600.0, 4200.0, 168.0),
        "look_end": (32600.0, 4200.0, 175.0),
        "fov_deg": 38.0,
    },
)


def compute_look_rotation(cam_pos, look_target):
    """Return Unreal (pitch, yaw, roll) in degrees aiming +X from cam_pos toward look_target."""
    dx = float(look_target[0]) - float(cam_pos[0])
    dy = float(look_target[1]) - float(cam_pos[1])
    dz = float(look_target[2]) - float(cam_pos[2])
    horiz = math.hypot(dx, dy)
    if horiz <= 1e-6 and abs(dz) <= 1e-6:
        return (0.0, 0.0, 0.0)
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, max(horiz, 1e-6)))
    return (round(pitch, 3), round(yaw, 3), 0.0)


def total_frames_for_spec(spec):
    """Compute integer frame count from duration_seconds and fps."""
    return max(1, int(round(float(spec["duration_seconds"]) * int(spec["fps"]))))


def build_keyframes_for_spec(spec):
    """Build deterministic start/mid/end camera keyframes for a story beat spec."""
    end_frame = total_frames_for_spec(spec)
    mid_frame = max(1, end_frame // 2)
    fov = float(spec.get("fov_deg", 40.0))
    return [
        {
            "frame": 0,
            "location": tuple(float(v) for v in spec["cam_start"]),
            "rotation_pyr": compute_look_rotation(spec["cam_start"], spec["look_start"]),
            "fov_deg": fov,
        },
        {
            "frame": mid_frame,
            "location": tuple(float(v) for v in spec["cam_mid"]),
            "rotation_pyr": compute_look_rotation(spec["cam_mid"], spec["look_mid"]),
            "fov_deg": fov,
        },
        {
            "frame": end_frame,
            "location": tuple(float(v) for v in spec["cam_end"]),
            "rotation_pyr": compute_look_rotation(spec["cam_end"], spec["look_end"]),
            "fov_deg": fov,
        },
    ]


def validate_beat_spec(spec):
    """Return a list of validation problem strings (empty when valid)."""
    problems = []
    required = ("beat", "name", "package_path", "duration_seconds", "fps", "cam_start", "cam_mid", "cam_end", "look_start", "look_mid", "look_end")
    for key in required:
        if key not in spec:
            problems.append(f"missing key: {key}")
    if problems:
        return problems
    if not str(spec["package_path"]).startswith(DEST_FOLDER + "/"):
        problems.append(f"package_path outside {DEST_FOLDER}: {spec['package_path']}")
    if not str(spec["name"]).startswith("LS_"):
        problems.append(f"sequence name must start with LS_: {spec['name']}")
    if float(spec["duration_seconds"]) <= 0.0:
        problems.append("duration_seconds must be positive")
    if int(spec["fps"]) <= 0:
        problems.append("fps must be positive")
    for vec_key in ("cam_start", "cam_mid", "cam_end", "look_start", "look_mid", "look_end"):
        vec = spec[vec_key]
        if len(vec) != 3 or not all(math.isfinite(float(v)) for v in vec):
            problems.append(f"invalid 3D vector for {vec_key}")
    if tuple(spec["cam_start"]) == tuple(spec["cam_end"]):
        problems.append("cam_start and cam_end must differ for camera motion")
    return problems


def build_report(entries, audit_only=False, probes=None):
    """Build deterministic report dict for sequencer-setup-report.json."""
    ok_count = sum(1 for e in entries if e.get("ok"))
    return {
        "folder": DEST_FOLDER,
        "audit_only": bool(audit_only),
        "total_beats": len(entries),
        "ok_count": ok_count,
        "probes": dict(probes or {}),
        "sequences": list(entries),
    }


# --- UE 5.9 defensive editor wrappers --------------------------------------------------------------

def _probe_capabilities(ue_mod):
    """Probe available Sequencer/LevelSequence Python classes without throwing."""
    return {
        "LevelSequence": hasattr(ue_mod, "LevelSequence"),
        "LevelSequenceFactoryNew": hasattr(ue_mod, "LevelSequenceFactoryNew"),
        "LevelSequenceEditorBlueprintLibrary": hasattr(ue_mod, "LevelSequenceEditorBlueprintLibrary"),
        "LevelSequenceEditorSubsystem": hasattr(ue_mod, "LevelSequenceEditorSubsystem"),
        "MovieSceneSequenceExtensions": hasattr(ue_mod, "MovieSceneSequenceExtensions"),
        "MovieSceneBindingExtensions": hasattr(ue_mod, "MovieSceneBindingExtensions"),
        "MovieSceneTrackExtensions": hasattr(ue_mod, "MovieSceneTrackExtensions"),
        "MovieSceneSectionExtensions": hasattr(ue_mod, "MovieSceneSectionExtensions"),
        "MovieScene3DTransformTrack": hasattr(ue_mod, "MovieScene3DTransformTrack"),
        "MovieSceneCameraCutTrack": hasattr(ue_mod, "MovieSceneCameraCutTrack"),
        "CineCameraActor": hasattr(ue_mod, "CineCameraActor"),
    }


def _seq_call(method_name, seq, *args):
    """Call a MovieSceneSequenceExtensions method or hoisted ScriptMethod safely."""
    ext = getattr(unreal, "MovieSceneSequenceExtensions", None)
    if ext is not None and hasattr(ext, method_name):
        return getattr(ext, method_name)(seq, *args)
    if hasattr(seq, method_name):
        return getattr(seq, method_name)(*args)
    raise AttributeError(f"Neither MovieSceneSequenceExtensions nor LevelSequence exposes {method_name}")


def _binding_call(method_name, binding, *args):
    ext = getattr(unreal, "MovieSceneBindingExtensions", None)
    if ext is not None and hasattr(ext, method_name):
        return getattr(ext, method_name)(binding, *args)
    if hasattr(binding, method_name):
        return getattr(binding, method_name)(*args)
    raise AttributeError(f"MovieSceneBindingExtensions lacks {method_name}")


def _track_call(method_name, track, *args):
    ext = getattr(unreal, "MovieSceneTrackExtensions", None)
    if ext is not None and hasattr(ext, method_name):
        return getattr(ext, method_name)(track, *args)
    if hasattr(track, method_name):
        return getattr(track, method_name)(*args)
    raise AttributeError(f"MovieSceneTrackExtensions lacks {method_name}")


def _section_call(method_name, section, *args):
    ext = getattr(unreal, "MovieSceneSectionExtensions", None)
    if ext is not None and hasattr(ext, method_name):
        return getattr(ext, method_name)(section, *args)
    if hasattr(section, method_name):
        return getattr(section, method_name)(*args)
    raise AttributeError(f"MovieSceneSectionExtensions lacks {method_name}")


def _is_binding_valid(binding):
    if binding is None:
        return False
    ext = getattr(unreal, "MovieSceneBindingExtensions", None)
    if ext is not None and hasattr(ext, "is_valid"):
        return bool(ext.is_valid(binding))
    if hasattr(binding, "is_valid"):
        return bool(binding.is_valid())
    return True


def _load_or_create_sequence(spec, ctx):
    pkg_path = spec["package_path"]
    name = spec["name"]
    asset_lib = getattr(unreal, "EditorAssetLibrary", None)
    if asset_lib is not None and asset_lib.does_asset_exist(pkg_path):
        seq = asset_lib.load_asset(pkg_path)
        if seq is not None:
            return seq, False

    if hasattr(unreal, "AssetToolsHelpers") and hasattr(unreal, "LevelSequenceFactoryNew"):
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        seq = tools.create_asset(name, DEST_FOLDER, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
        if seq is not None:
            return seq, True

    ls_lib = getattr(unreal, "LevelSequenceEditorBlueprintLibrary", None)
    if ls_lib is not None and hasattr(ls_lib, "create_level_sequence"):
        seq = ls_lib.create_level_sequence(DEST_FOLDER, name)
        if seq is not None:
            return seq, True

    ctx.error(f"failed to create LevelSequence at {pkg_path}")
    return None, False


def _clear_sequence_contents(seq, ctx):
    """Remove existing root tracks and bindings for idempotent rebuilds."""
    try:
        for track in list(_seq_call("get_tracks", seq) or []):
            _seq_call("remove_track", seq, track)
    except Exception as exc:
        ctx.warn(f"could not clear root tracks on {seq.get_name()}: {exc}")

    try:
        for binding in list(_seq_call("get_bindings", seq) or []):
            _binding_call("remove", binding)
    except Exception as exc:
        ctx.warn(f"could not clear bindings on {seq.get_name()}: {exc}")


def _create_camera_binding(seq, ctx):
    """Create a CineCameraActor binding safely in -nullrhi without triggering editor-open errors."""
    cam_cls = getattr(unreal, "CineCameraActor", None)
    ls_lib = getattr(unreal, "LevelSequenceEditorBlueprintLibrary", None)
    ls_sub = None
    if hasattr(unreal, "get_editor_subsystem") and hasattr(unreal, "LevelSequenceEditorSubsystem"):
        try:
            ls_sub = unreal.get_editor_subsystem(unreal.LevelSequenceEditorSubsystem)
        except Exception:
            ls_sub = None

    # Probe 1: If LevelSequenceEditor toolkit opens cleanly even under -nullrhi, prefer non-deprecated spawnable.
    opened_here = False
    if cam_cls is not None and ls_lib is not None and ls_sub is not None and hasattr(ls_lib, "open_level_sequence"):
        try:
            if ls_lib.open_level_sequence(seq):
                opened_here = True
                focused = ls_lib.get_current_level_sequence() if hasattr(ls_lib, "get_current_level_sequence") else None
                if focused == seq and hasattr(ls_sub, "add_spawnable_from_class"):
                    binding = ls_sub.add_spawnable_from_class(seq, cam_cls)
                    if _is_binding_valid(binding):
                        return binding, "spawnable_editor", opened_here
        except Exception as exc:
            ctx.info(f"editor-open spawnable probe skipped for {seq.get_name()}: {exc}")

    # Probe 2: Direct MovieSceneSequenceExtensions.add_spawnable_from_class works headless without an open UI.
    ext = getattr(unreal, "MovieSceneSequenceExtensions", None)
    if cam_cls is not None and ext is not None and hasattr(ext, "add_spawnable_from_class"):
        try:
            binding = ext.add_spawnable_from_class(seq, cam_cls)
            if _is_binding_valid(binding):
                return binding, "spawnable_direct", opened_here
        except Exception as exc:
            ctx.info(f"direct add_spawnable_from_class skipped for {seq.get_name()}: {exc}")

    # Probe 3: Headless empty possessable binding (bound at runtime by UAshfallSequenceDirector fallback if needed).
    if ext is not None and hasattr(ext, "add_empty_binding"):
        binding = ext.add_empty_binding(seq, "CineCamera")
        if _is_binding_valid(binding):
            return binding, "empty_binding", opened_here

    raise RuntimeError(f"Unable to create camera binding on {seq.get_name()}")


def _write_transform_keyframes(transform_section, keyframes, ctx):
    """Write Location.X/Y/Z and Rotation.X/Y/Z keyframes using UE 5.9 numeric channels API (with legacy fallback)."""
    ext = getattr(unreal, "MovieSceneSectionExtensions", None)
    keys_written = 0

    if ext is not None and hasattr(ext, "get_numeric_channels") and hasattr(ext, "add_double_key"):
        channels = list(ext.get_numeric_channels(transform_section) or [])
        by_name = {str(ch.channel_name): ch for ch in channels}
        float_enum = getattr(getattr(unreal, "MovieSceneNumericChannelType", None), "FLOAT", None)
        for kf in keyframes:
            frame = unreal.FrameNumber(int(kf["frame"]))
            loc = kf["location"]
            pitch, yaw, roll = kf["rotation_pyr"]
            values = {
                "Location.X": float(loc[0]),
                "Location.Y": float(loc[1]),
                "Location.Z": float(loc[2]),
                "Rotation.X": float(roll),
                "Rotation.Y": float(pitch),
                "Rotation.Z": float(yaw),
            }
            for ch_name, val in values.items():
                ch = by_name.get(ch_name)
                if ch is None:
                    continue
                if float_enum is not None and getattr(ch, "channel_type", None) == float_enum and hasattr(ext, "add_float_key"):
                    ext.add_float_key(ch, frame, val)
                else:
                    ext.add_double_key(ch, frame, val)
                keys_written += 1
        if keys_written > 0:
            return keys_written

    # Legacy fallback (UMovieSceneScriptingChannel::add_key)
    try:
        channels = list(_section_call("get_all_channels", transform_section) or [])
    except Exception as exc:
        ctx.warn(f"transform channel enumeration failed: {exc}")
        return 0

    by_name = {str(ch.channel_name): ch for ch in channels}
    for kf in keyframes:
        frame = unreal.FrameNumber(int(kf["frame"]))
        loc = kf["location"]
        pitch, yaw, roll = kf["rotation_pyr"]
        values = {
            "Location.X": float(loc[0]),
            "Location.Y": float(loc[1]),
            "Location.Z": float(loc[2]),
            "Rotation.X": float(roll),
            "Rotation.Y": float(pitch),
            "Rotation.Z": float(yaw),
        }
        for ch_name, val in values.items():
            ch = by_name.get(ch_name)
            if ch is not None and hasattr(ch, "add_key"):
                ch.add_key(frame, val)
                keys_written += 1
    return keys_written


def _bind_camera_cut(cut_section, seq, binding, ctx):
    ext = getattr(unreal, "MovieSceneSectionExtensions", None)
    if ext is not None and hasattr(ext, "set_camera_cut_binding"):
        ext.set_camera_cut_binding(cut_section, binding)
        return True
    if hasattr(cut_section, "set_camera_binding_id"):
        try:
            bid = _seq_call("get_binding_id", seq, binding)
            cut_section.set_camera_binding_id(bid)
            return True
        except Exception as exc:
            ctx.warn(f"set_camera_binding_id fallback failed: {exc}")
    return False


def _audit_sequence(spec):
    pkg_path = spec["package_path"]
    asset_lib = getattr(unreal, "EditorAssetLibrary", None)
    exists = bool(asset_lib and asset_lib.does_asset_exist(pkg_path))
    if not exists:
        return {
            "beat": spec["beat"],
            "name": spec["name"],
            "package_path": pkg_path,
            "exists": False,
            "ok": False,
        }
    seq = asset_lib.load_asset(pkg_path)
    bindings = list(_seq_call("get_bindings", seq) or [])
    root_tracks = list(_seq_call("get_tracks", seq) or [])
    return {
        "beat": spec["beat"],
        "name": spec["name"],
        "package_path": pkg_path,
        "exists": True,
        "bindings": len(bindings),
        "root_tracks": len(root_tracks),
        "ok": seq is not None and len(bindings) >= 1 and len(root_tracks) >= 1,
    }


def _author_sequence(spec, ctx):
    problems = validate_beat_spec(spec)
    if problems:
        raise ValueError(f"Invalid beat spec {spec.get('name')}: {problems}")

    seq, created = _load_or_create_sequence(spec, ctx)
    if seq is None:
        return {"beat": spec["beat"], "name": spec["name"], "package_path": spec["package_path"], "ok": False}

    fps = int(spec["fps"])
    duration = float(spec["duration_seconds"])
    end_frame = total_frames_for_spec(spec)

    _clear_sequence_contents(seq, ctx)

    _seq_call("set_display_rate", seq, unreal.FrameRate(numerator=fps, denominator=1))
    if hasattr(getattr(unreal, "MovieSceneSequenceExtensions", None), "set_playback_range"):
        _seq_call("set_playback_range", seq, 0, end_frame)
    else:
        _seq_call("set_playback_start", seq, 0)
        _seq_call("set_playback_end", seq, end_frame)

    for fn_name in ("set_view_range", "set_work_range"):
        try:
            _seq_call(fn_name, seq, 0.0, duration)
        except Exception:
            pass

    binding, binding_mode, opened_here = _create_camera_binding(seq, ctx)

    keyframes = build_keyframes_for_spec(spec)
    keys_written = 0
    if hasattr(unreal, "MovieScene3DTransformTrack"):
        xform_track = _binding_call("add_track", binding, unreal.MovieScene3DTransformTrack)
        if xform_track is not None:
            xform_section = _track_call("add_section", xform_track)
            if xform_section is not None:
                _section_call("set_range", xform_section, 0, end_frame)
                keys_written = _write_transform_keyframes(xform_section, keyframes, ctx)

    camera_cut_bound = False
    if hasattr(unreal, "MovieSceneCameraCutTrack"):
        cut_track = _seq_call("add_track", seq, unreal.MovieSceneCameraCutTrack)
        if cut_track is not None:
            cut_section = _track_call("add_section", cut_track)
            if cut_section is not None:
                _section_call("set_range", cut_section, 0, end_frame)
                camera_cut_bound = _bind_camera_cut(cut_section, seq, binding, ctx)

    if opened_here:
        ls_lib = getattr(unreal, "LevelSequenceEditorBlueprintLibrary", None)
        if ls_lib is not None and hasattr(ls_lib, "close_level_sequence"):
            try:
                ls_lib.close_level_sequence()
            except Exception:
                pass

    saved = False
    asset_lib = getattr(unreal, "EditorAssetLibrary", None)
    if asset_lib is not None and hasattr(asset_lib, "save_loaded_asset"):
        saved = bool(asset_lib.save_loaded_asset(seq, False))
        if not saved:
            ctx.error(f"save_loaded_asset returned False for {spec['package_path']}")

    return {
        "beat": spec["beat"],
        "name": spec["name"],
        "package_path": spec["package_path"],
        "created": created,
        "duration_seconds": duration,
        "fps": fps,
        "total_frames": end_frame,
        "binding_mode": binding_mode,
        "keys_written": keys_written,
        "camera_cut_bound": camera_cut_bound,
        "saved": saved,
        "ok": bool(saved and keys_written > 0 and camera_cut_bound),
    }


def run(ctx, opts, scene=None):
    """Entry point called by ashfall.run_pass."""
    if unreal is None:
        raise RuntimeError("ashfall.sequencer_setup.run must run inside Unreal Editor Python")

    audit_only = os.environ.get("ASHFALL_SEQUENCER_AUDIT_ONLY", "").strip() in ("1", "true", "TRUE", "yes")
    probes = _probe_capabilities(unreal)
    ctx.info(f"sequencer_setup starting (audit_only={audit_only}) probes={probes}")

    asset_lib = getattr(unreal, "EditorAssetLibrary", None)
    if not audit_only and asset_lib is not None and hasattr(asset_lib, "make_directory"):
        try:
            asset_lib.make_directory(DEST_FOLDER)
        except Exception as exc:
            ctx.warn(f"make_directory({DEST_FOLDER}) warning: {exc}")

    entries = []
    for spec in BEAT_SPECS:
        try:
            entry = _audit_sequence(spec) if audit_only else _author_sequence(spec, ctx)
            entries.append(entry)
        except Exception as exc:
            ctx.error(f"sequencer_setup failed for {spec.get('name')}", exc)
            entries.append({
                "beat": spec.get("beat"),
                "name": spec.get("name"),
                "package_path": spec.get("package_path"),
                "ok": False,
                "error": str(exc),
            })

    report = build_report(entries, audit_only=audit_only, probes=probes)
    ctx.write_json("sequencer-setup-report.json", report)
    ctx.info(f"sequencer_setup complete: {report['ok_count']}/{report['total_beats']} sequences ok")
    return report
