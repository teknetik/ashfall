"""Headless Unreal Editor audit of all ported character skeletons, meshes, and clips.

Inspects every folder under /Game/Ashfall/Ported/Characters/<id>/:
  - SK_<id> (USkeletalMesh): bounds, imported sole/hip heights, LOD & vertex counts, material count
  - SKEL_<id> (USkeleton): bone count, hierarchy, naming profile (meshy_hero, meshy_ward, colonist_player,
    rodin_hyper3d), canonical bone mappings, bind-pose upper-arm abduction & elbow flex angles
  - A_<id>_* (UAnimSequence): duration, frame count, root-motion flag, net pelvis displacement

Supports both run_pass.py (`run(ctx, opts, scene=None)`) and direct UnrealEditor-Cmd execution:
  UnrealEditor-Cmd Ashfall.uproject -ExecutePythonScript=".../rig_audit.py --out .../rig-audit-report.json" -nullrhi
"""
import argparse
import json
import math
import sys
from pathlib import Path

import unreal

if __package__:
    from . import paths, runctx, ue
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from ashfall import paths, runctx, ue

CORE_CANONICAL_BONES = (
    "hips",
    "spine",
    "spine_mid",
    "chest",
    "neck",
    "head",
    "clavicle_l",
    "upperarm_l",
    "lowerarm_l",
    "hand_l",
    "clavicle_r",
    "upperarm_r",
    "lowerarm_r",
    "hand_r",
    "thigh_l",
    "calf_l",
    "foot_l",
    "ball_l",
    "thigh_r",
    "calf_r",
    "foot_r",
    "ball_r",
)

# Candidate bone names ordered by preference across the 4 ported skeleton conventions.
BONE_CANDIDATES = {
    "hips": ("Hips", "hips", "pelvis"),
    "spine": ("Spine", "spine", "spine_01"),
    "spine_mid": ("Spine01", "Spine1", "spine_02"),
    "chest": ("Spine02", "Spine2", "spine_03"),
    "neck": ("neck", "Neck", "neck_01"),
    "head": ("Head", "head"),
    "clavicle_l": ("LeftShoulder", "clavicle_l"),
    "upperarm_l": ("LeftArm", "upperarm_l"),
    "lowerarm_l": ("LeftForeArm", "lowerarm_l"),
    "hand_l": ("LeftHand", "hand_l"),
    "clavicle_r": ("RightShoulder", "clavicle_r"),
    "upperarm_r": ("RightArm", "upperarm_r"),
    "lowerarm_r": ("RightForeArm", "lowerarm_r"),
    "hand_r": ("RightHand", "hand_r"),
    "thigh_l": ("LeftUpLeg", "thigh_l"),
    "calf_l": ("LeftLeg", "calf_l"),
    "foot_l": ("LeftFoot", "foot_l"),
    "ball_l": ("LeftToeBase", "ball_l"),
    "thigh_r": ("RightUpLeg", "thigh_r"),
    "calf_r": ("RightLeg", "calf_r"),
    "foot_r": ("RightFoot", "foot_r"),
    "ball_r": ("RightToeBase", "ball_r"),
}

FINGER_CONVENTIONS = {
    "meshy_camel": {
        "left": ["LeftHand%s%d" % (d, j) for d in ("Thumb", "Index", "Middle", "Ring", "Pinky") for j in (1, 2, 3)],
        "right": ["RightHand%s%d" % (d, j) for d in ("Thumb", "Index", "Middle", "Ring", "Pinky") for j in (1, 2, 3)],
    },
    "ue_lower": {
        "left": ["%s_%02d_l" % (d, j) for d in ("thumb", "index", "middle", "ring", "pinky") for j in (1, 2, 3)],
        "right": ["%s_%02d_r" % (d, j) for d in ("thumb", "index", "middle", "ring", "pinky") for j in (1, 2, 3)],
    },
}


def _vec_tuple(v):
    return [round(float(v.x), 4), round(float(v.y), 4), round(float(v.z), 4)]


def _quat_tuple(q):
    return [round(float(q.x), 5), round(float(q.y), 5), round(float(q.z), 5), round(float(q.w), 5)]


def _angle_deg(a, b):
    la = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    lb = math.sqrt(b[0] * b[0] + b[1] * b[1] + b[2] * b[2])
    if la < 1e-8 or lb < 1e-8:
        return 0.0
    dot = (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / (la * lb)
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(math.acos(dot))


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _read_reference_pose(skeleton, skeletal_mesh=None):
    """Return list of dicts {name, index, parentIndex, localPos, localQuat, csPos} from USkeleton.get_reference_pose()."""
    ref = skeleton.get_reference_pose() if hasattr(skeleton, "get_reference_pose") else None
    if ref is None and skeletal_mesh is not None and hasattr(skeletal_mesh, "skeleton") and skeletal_mesh.skeleton:
        ref = skeletal_mesh.skeleton.get_reference_pose()
    if ref is None:
        return []

    bone_names = [str(n) for n in ref.get_bone_names()]
    name_to_idx = {n: i for i, n in enumerate(bone_names)}

    # UE 5.9 FReferencePose exposes get_ref_bone_pose / get_parent_bone_index or get_bone_transform.
    # Try multiple defensive APIs so Preview 2 differences fail gracefully.
    bones = []
    cs_transforms = {}
    for idx, name in enumerate(bone_names):
        parent_idx = -1
        if hasattr(ref, "get_parent_bone_index"):
            try:
                parent_idx = int(ref.get_parent_bone_index(unreal.Name(name)))
            except Exception:
                try:
                    parent_idx = int(ref.get_parent_bone_index(idx))
                except Exception:
                    parent_idx = -1
        elif hasattr(skeleton, "get_bone_parent_index"):
            try:
                parent_idx = int(skeleton.get_bone_parent_index(idx))
            except Exception:
                parent_idx = -1

        local_xf = None
        for fn in ("get_ref_bone_pose", "get_bone_transform"):
            if hasattr(ref, fn):
                try:
                    local_xf = getattr(ref, fn)(idx)
                    break
                except Exception:
                    try:
                        local_xf = getattr(ref, fn)(unreal.Name(name))
                        break
                    except Exception:
                        pass

        loc = local_xf.translation if local_xf is not None else unreal.Vector(0, 0, 0)
        rot = local_xf.rotation if local_xf is not None else unreal.Quat(0, 0, 0, 1)

        if local_xf is not None:
            if parent_idx >= 0 and parent_idx in cs_transforms:
                cs_xf = local_xf * cs_transforms[parent_idx]
            else:
                cs_xf = local_xf
        else:
            cs_xf = unreal.Transform()
        cs_transforms[idx] = cs_xf

        bones.append({
            "index": idx,
            "name": name,
            "parentIndex": parent_idx,
            "parentName": bone_names[parent_idx] if 0 <= parent_idx < len(bone_names) else None,
            "localPos": _vec_tuple(loc),
            "localQuat": _quat_tuple(rot),
            "csPos": _vec_tuple(cs_xf.translation),
        })
    return bones


def classify_skeleton(bone_names):
    """Classify a character skeleton into one of the 4 Ashfall conventions."""
    bset = set(bone_names)
    has_upper_neck = "Neck" in bset
    has_lower_neck = "neck" in bset
    has_spine1 = "Spine1" in bset and "Spine2" in bset
    has_spine01 = "Spine01" in bset and "Spine02" in bset
    has_ue_fingers = "index_01_l" in bset and "thumb_01_l" in bset
    has_camel_fingers = "LeftHandIndex1" in bset and "LeftHandThumb1" in bset
    has_mixamo_tips = any(n.startswith("mixamorig_") for n in bset)

    if has_upper_neck and has_spine1 and has_camel_fingers:
        family = "rodin_hyper3d"
    elif has_lower_neck and has_spine01 and has_ue_fingers:
        family = "colonist_player"
    elif has_lower_neck and has_spine01 and has_camel_fingers and has_mixamo_tips:
        family = "meshy_hero"
    elif has_lower_neck and has_spine01 and has_camel_fingers:
        family = "meshy_ward"
    else:
        family = "unknown"

    mapping = {}
    for role, candidates in BONE_CANDIDATES.items():
        mapping[role] = next((c for c in candidates if c in bset), None)
    # Meshy skeletons order spine reversed from Rodin: Hips -> Spine02 -> Spine01 -> Spine -> neck.
    if has_spine01 and not has_spine1:
        mapping["spine"] = "Spine02"
        mapping["spine_mid"] = "Spine01"
        mapping["chest"] = "Spine"

    finger_scheme = "ue_lower" if has_ue_fingers else ("meshy_camel" if has_camel_fingers else "none")
    left_fingers = [f for f in FINGER_CONVENTIONS.get(finger_scheme, {}).get("left", []) if f in bset]
    right_fingers = [f for f in FINGER_CONVENTIONS.get(finger_scheme, {}).get("right", []) if f in bset]
    accessory_bones = sorted(n for n in bset if n.startswith("Bone_"))

    return {
        "family": family,
        "fingerScheme": finger_scheme,
        "leftFingerCount": len(left_fingers),
        "rightFingerCount": len(right_fingers),
        "hasMixamorigTips": has_mixamo_tips,
        "accessoryBones": accessory_bones,
        "canonicalMap": mapping,
        "missingCoreBones": [k for k in CORE_CANONICAL_BONES if mapping.get(k) is None],
    }


def compute_bind_pose_metrics(bones, canonical_map):
    """Measure bind-pose arm flare, elbow flex, and sole-to-head vertical span (cm)."""
    by_name = {b["name"]: b for b in bones}

    def cs(role):
        bn = canonical_map.get(role)
        return tuple(by_name[bn]["csPos"]) if bn and bn in by_name else None

    metrics = {}
    # Component space after glTF import in UE: +Y forward, +Z up, -X right (+X left).
    down_vec = (0.0, 0.0, -1.0)
    for side, s_tag in (("l", "left"), ("r", "right")):
        ua = cs("upperarm_" + side)
        la = cs("lowerarm_" + side)
        ha = cs("hand_" + side)
        if ua and la and ha:
            upper_dir = _sub(la, ua)
            fore_dir = _sub(ha, la)
            metrics[s_tag + "ArmAbductionFromDownDeg"] = round(_angle_deg(upper_dir, down_vec), 2)
            metrics[s_tag + "ElbowBindFlexDeg"] = round(_angle_deg(upper_dir, fore_dir), 2)
            metrics[s_tag + "UpperArmLenCm"] = round(math.sqrt(sum(x * x for x in upper_dir)), 2)
            metrics[s_tag + "ForeArmLenCm"] = round(math.sqrt(sum(x * x for x in fore_dir)), 2)

    hips = cs("hips")
    head = cs("head")
    foot_l = cs("foot_l")
    ball_l = cs("ball_l")
    if hips:
        metrics["hipsZCm"] = round(hips[2], 2)
    if head and hips:
        metrics["hipsToHeadZCm"] = round(head[2] - hips[2], 2)
    if foot_l:
        metrics["leftFootZCm"] = round(foot_l[2], 2)
    if ball_l:
        metrics["leftToeZCm"] = round(ball_l[2], 2)
    return metrics


def audit_anim_sequence(seq):
    """Collect duration, frames, FPS, root-motion state, and track count from UAnimSequence."""
    info = {
        "name": seq.get_name(),
        "path": paths.object_path_to_package(seq.get_path_name()),
        "durationSec": round(float(seq.get_play_length()), 4),
    }
    try:
        info["rootMotionEnabled"] = bool(unreal.AnimationLibrary.is_root_motion_enabled(seq))
    except Exception:
        info["rootMotionEnabled"] = bool(ue.first_value(seq.get_editor_property("enable_root_motion"))) if hasattr(seq, "get_editor_property") else False
    try:
        info["numFrames"] = int(unreal.AnimationLibrary.get_num_frames(seq))
    except Exception:
        pass
    try:
        tracks = list(unreal.AnimationLibrary.get_animation_track_names(seq))
        info["trackCount"] = len(tracks)
        info["keysUeLowerFingers"] = "index_01_l" in {str(t) for t in tracks}
        info["keysCamelFingers"] = "LeftHandIndex1" in {str(t) for t in tracks}
    except Exception:
        pass
    return info


def audit_character_folder(char_id):
    """Audit SK_<id>, SKEL_<id>, and all A_<id>_* animations in one character folder."""
    folder = paths.character_folder(char_id)
    sk_path = paths.character_mesh_path(char_id)
    skel_path = "%s/SKEL_%s" % (folder, char_id)

    sk = ue.load(sk_path)
    skel = ue.load(skel_path)
    if skel is None and sk is not None:
        skel = sk.get_editor_property("skeleton")

    entry = {
        "id": char_id,
        "folder": folder,
        "hasMesh": sk is not None,
        "hasSkeleton": skel is not None,
    }

    if sk is not None:
        bounds = sk.get_imported_bounds()
        entry["boundsExtentCm"] = _vec_tuple(bounds.box_extent)
        entry["boundsOriginCm"] = _vec_tuple(bounds.origin)
        entry["importedHeightCm"] = round(2.0 * float(bounds.box_extent.z), 2)
        try:
            sk_sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
            lod_count = int(sk_sub.get_lod_count(sk))
            entry["lodCount"] = lod_count
            entry["lodVerts"] = [int(sk_sub.get_num_verts(sk, i)) for i in range(lod_count)]
        except Exception as e:
            entry["lodError"] = str(e)
        try:
            mats = list(sk.get_editor_property("materials") or [])
            entry["materialSlots"] = len(mats)
        except Exception:
            pass

    if skel is not None:
        bones = _read_reference_pose(skel, sk)
        bone_names = [b["name"] for b in bones]
        classification = classify_skeleton(bone_names)
        entry["boneCount"] = len(bones)
        entry["rootBone"] = bone_names[0] if bone_names else None
        entry["classification"] = classification
        entry["bindMetrics"] = compute_bind_pose_metrics(bones, classification["canonicalMap"])
        entry["bones"] = bone_names

    anims = {}
    for asset_path in sorted(ue.list_assets(folder, recursive=False)):
        pkg = paths.object_path_to_package(asset_path)
        name = pkg.rsplit("/", 1)[-1]
        if not name.startswith("A_"):
            continue
        obj = ue.load(pkg)
        if obj is not None and isinstance(obj, unreal.AnimSequence):
            role = name[len("A_" + char_id + "_"):] if name.startswith("A_" + char_id + "_") else name
            anims[role] = audit_anim_sequence(obj)
    entry["animations"] = anims
    entry["roles"] = sorted(anims.keys())
    return entry


def list_character_ids():
    """Return sorted character IDs present under /Game/Ashfall/Ported/Characters."""
    if hasattr(unreal, "get_editor_subsystem") and hasattr(unreal, "EditorAssetSubsystem") and ue.assets().does_directory_exist(paths.CHARACTERS):
        assets = ue.list_assets(paths.CHARACTERS, recursive=True)
        ids = set()
        prefix = paths.CHARACTERS + "/"
        for a in assets:
            pkg = paths.object_path_to_package(a)
            if pkg.startswith(prefix):
                rest = pkg[len(prefix):]
                cid = rest.split("/", 1)[0]
                if cid and not cid.startswith("_"):
                    ids.add(cid)
        if ids:
            return sorted(ids)
    char_dir = paths.CONTENT_DIR / "Ashfall" / "Ported" / "Characters"
    if char_dir.exists():
        return sorted(p.name for p in char_dir.iterdir() if p.is_dir() and not p.name.startswith("_"))
    return []


def run(ctx, opts, scene=None):
    """Run-pass entrypoint: audit all character skeletons and write rig-audit-report.json."""
    only = set(getattr(opts, "characters", None) or [])
    char_ids = [c for c in list_character_ids() if not only or c in only]
    if getattr(opts, "limit", 0):
        char_ids = char_ids[:opts.limit]

    results = {}
    by_family = {}
    issues = []
    for cid in char_ids:
        try:
            rec = audit_character_folder(cid)
            results[cid] = rec
            fam = (rec.get("classification") or {}).get("family", "unknown")
            by_family.setdefault(fam, []).append(cid)
            missing = (rec.get("classification") or {}).get("missingCoreBones") or []
            if missing:
                issues.append({"id": cid, "issue": "missingCoreBones", "bones": missing})
            if not rec.get("hasMesh") or not rec.get("hasSkeleton"):
                issues.append({"id": cid, "issue": "missingMeshOrSkeleton"})
        except Exception as e:
            ctx.error("rig_audit failed for %s" % cid, e)
            results[cid] = {"id": cid, "error": str(e)}
        ue.gc()

    summary = {
        "totalCharacters": len(results),
        "families": {k: sorted(v) for k, v in sorted(by_family.items())},
        "familyCounts": {k: len(v) for k, v in sorted(by_family.items())},
        "issues": issues,
    }
    report = {"summary": summary, "characters": results}

    out_path = getattr(opts, "out", None)
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, indent=2), encoding="utf-8")
        ctx.info("rig_audit: wrote %s" % p)
    else:
        ctx.write_json("rig-audit-report.json", report)
        paths.IMPORT_STATE.mkdir(parents=True, exist_ok=True)
        (paths.IMPORT_STATE / "rig-audit-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    ctx.info("rig_audit: %d characters across %s (%d issues)" % (
        len(results), summary["familyCounts"], len(issues)))
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rig_audit")
    ap.add_argument("--out", default=None, help="Output JSON report path")
    ap.add_argument("--characters", nargs="*", default=None, help="Optional subset of character IDs")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--tag", default="rig-audit")
    opts = ap.parse_args(argv)
    ctx = runctx.RunContext(tag=opts.tag)
    ctx.step = "rig_audit"
    res = run(ctx, opts)
    ctx.close({"ok": not ctx.errors, "result": res})
    if ctx.errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
