"""Step `combat-assets`: combat models, clips, props, FX materials and audio (owner: combat assets).

Inputs (built by port/tools/combat/: build_droids.py, build_fx_weapons.py, build_audio.py):
  port/export/combat/droid-visuals.json + droids/<id>.glb   -> /Game/Ashfall/Ported/Combat/Droids/<id>/SK_<id>, SKEL_<id>,
                                                                PHYS_<id>, A_<id>_<role> (glTF materials/textures in _import/)
  port/export/combat/weapons.json + weapons/*.glb           -> /Game/Ashfall/Ported/Combat/Weapons/SM_ScrapPistol, SM_FieldRifle
  port/export/combat/props/*.glb                            -> /Game/Ashfall/Ported/Combat/Props/SM_<name>
  port/export/combat/audio.json (clips{})                   -> SoundWaves at the contract audio path
  FX masters (made here, trivial graphs)                    -> /Game/Ashfall/Ported/Combat/FX/M_CombatFX_Additive, _Translucent
  droid-visuals.json, weapons.json, fx.json, audio.json     -> Content/Ashfall/Data/Json/Combat/ (droids.json / world.json there
                                                                belong to the combat lead and are not touched)
Idempotent: an asset newer than its source file is skipped (--force re-imports). Interchange glTF import, as the
characters step does it (no FBX).
"""
import json
import shutil

import unreal

from . import import_characters, interchange, paths, ue

COMBAT = paths.PORTED + "/Combat"
DROIDS = COMBAT + "/Droids"
WEAPONS = COMBAT + "/Weapons"
PROPS = COMBAT + "/Props"
FX = COMBAT + "/FX"
SRC = paths.EXPORT / "combat"
JSON_DEST = paths.DATA_JSON_DEST / "Combat"
JSON_FILES = ("droid-visuals.json", "weapons.json", "fx.json", "audio.json")
PROP_NAMES = ("RangeTargetPlate", "RangeTargetStand", "SalvageCache")


def _name(s):
    return paths._NAME_BAD.sub("_", s)


def _save_folder(folder):
    n = 0
    for p in ue.list_assets(folder):
        a = ue.load(paths.object_path_to_package(p))
        if a is not None and ue.save(a):
            n += 1
    return n


# ---------------------------------------------------------------------------------------------------- droids
def import_droid(did, rec, ctx, force):
    cid = _name(did)
    folder = "%s/%s" % (DROIDS, cid)
    sk_path = "%s/SK_%s" % (folder, cid)
    src = paths.repo_file(rec["glb"])
    if not src.exists():
        raise RuntimeError("droid GLB missing: %s (run port/tools/combat/build_droids.py)" % src)
    roles = list((rec.get("clips") or {}).keys())
    if not force and ue.exists(sk_path) and paths.is_newer_than(sk_path, src) and \
            all(ue.exists("%s/A_%s_%s" % (folder, cid, r)) for r in roles):
        return {"status": "skipped", "mesh": sk_path}
    for p in ue.list_assets(folder):
        ue.delete(paths.object_path_to_package(p))
    staging = folder + "/_import"
    objs = interchange.import_file(src, staging, None, interchange.configure_skeletal)
    if not [o for o in objs if isinstance(o, unreal.SkeletalMesh)]:
        objs = [ue.load(paths.object_path_to_package(p)) for p in ue.list_assets(staging)]
    meshes = [o for o in objs if isinstance(o, unreal.SkeletalMesh)]
    if len(meshes) != 1:
        raise RuntimeError("expected one SkeletalMesh, got %d" % len(meshes))
    anims = [o for o in objs if isinstance(o, unreal.AnimSequence)]
    renames = [(meshes[0], sk_path)]
    for o in objs:
        if isinstance(o, unreal.Skeleton):
            renames.append((o, "%s/SKEL_%s" % (folder, cid)))
        elif isinstance(o, unreal.PhysicsAsset):
            renames.append((o, "%s/PHYS_%s" % (folder, cid)))
    clips, missing = {}, []
    for role in roles:
        a = import_characters._match_clip(anims, role)
        if a is None:
            missing.append(role)
            continue
        dest = "%s/A_%s_%s" % (folder, cid, _name(role))
        renames.append((a, dest))
        clips[role] = dest
    done = set()
    for obj, dest in renames:
        sp = paths.object_path_to_package(obj.get_path_name())
        if sp in done or sp == dest:
            continue
        if not ue.rename(sp, dest):
            raise RuntimeError("rename %s -> %s failed" % (sp, dest))
        done.add(sp)
    sk = ue.load(sk_path)
    ue.save(sk)
    staged = _save_folder(staging)
    for dest in clips.values():
        ue.save(ue.load(dest))
    for extra in ("SKEL", "PHYS"):
        a = ue.load("%s/%s_%s" % (folder, extra, cid))
        if a is not None:
            ue.save(a)
    bounds = sk.get_imported_bounds()
    skel = sk.get_editor_property("skeleton")
    # AnimPose.h (UE 5.9): UAnimPoseExtensions::GetReferencePose(USkeleton*, FAnimPose&), GetBoneNames, GetBonePose(Pose, Bone, Space)
    pose = unreal.AnimPoseExtensions.get_reference_pose(skel)
    bones = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)]
    sockets_cs = {}
    eye = ((rec.get("sockets") or {}).get("eye") or {}).get("bone")
    for b in [eye, "socket_weakpoint", "Muzzle", "Head", "head"]:
        if b and b in bones and b not in sockets_cs:
            t = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation
            sockets_cs[b] = [round(float(t.x), 2), round(float(t.y), 2), round(float(t.z), 2)]
    want = rec.get("boneNames") or []
    missing_bones = [b for b in want if bones and b not in bones]
    lengths = {}
    for role, dest in clips.items():
        a = ue.load(dest)
        try:
            lengths[role] = round(float(a.get_play_length()), 4)
        except Exception:  # noqa: BLE001
            lengths[role] = None
    slots = []
    try:
        slots = [str(m.get_editor_property("material_slot_name")) for m in sk.get_editor_property("materials")]
    except Exception:  # noqa: BLE001
        pass
    if missing:
        ctx.warn("droid %s: clips not found after import: %s" % (did, missing))
    if missing_bones:
        ctx.warn("droid %s: bones from droid-visuals.json not in the skeleton: %s" % (did, missing_bones))
    return {"status": "imported", "mesh": sk_path, "clips": clips, "missingClips": missing, "stagedSaved": staged,
            "boundsExtentCm": [float(bounds.box_extent.x), float(bounds.box_extent.y), float(bounds.box_extent.z)],
            "boundsOriginCm": [float(bounds.origin.x), float(bounds.origin.y), float(bounds.origin.z)],
            "boneCount": len(bones), "missingBones": missing_bones, "refPoseComponentSpaceCm": sockets_cs, "clipSeconds": lengths,
            "expectedClipSeconds": {r: (rec["clips"][r] or {}).get("seconds") for r in clips}, "materialSlots": slots,
            "unusedAnimations": [a.get_name() for a in anims if paths.object_path_to_package(a.get_path_name()) not in set(clips.values())]}


# ---------------------------------------------------------------------------------------------------- static meshes
def configure_static_with_materials(generic):
    interchange.configure_static(generic, False)
    mat = generic.get_editor_property("material_pipeline")
    mat.set_editor_property("import_materials", True)
    tex = mat.get_editor_property("texture_pipeline")
    if tex is not None:
        tex.set_editor_property("import_textures", True)


def import_static(src, folder, name, force):
    dest = "%s/%s" % (folder, name)
    if not src.exists():
        raise RuntimeError("missing %s" % src)
    staging = "%s/_%s" % (folder, name)
    if not force and ue.exists(dest) and paths.is_newer_than(dest, src):
        return {"status": "skipped", "mesh": dest}
    ue.delete(dest)
    for p in ue.list_assets(staging):
        ue.delete(paths.object_path_to_package(p))
    objs = interchange.import_file(src, staging, None, configure_static_with_materials)
    sms = [o for o in objs if isinstance(o, unreal.StaticMesh)]
    if not sms:
        sms = [a for a in (ue.load(paths.object_path_to_package(p)) for p in ue.list_assets(staging)) if isinstance(a, unreal.StaticMesh)]
    if len(sms) != 1:
        raise RuntimeError("%s: expected one StaticMesh, got %d" % (src.name, len(sms)))
    sp = paths.object_path_to_package(sms[0].get_path_name())
    if sp != dest and not ue.rename(sp, dest):
        raise RuntimeError("rename %s -> %s failed" % (sp, dest))
    sm = ue.load(dest)
    ue.save(sm)
    staged = _save_folder(staging)
    b = sm.get_bounds()
    slots = []
    try:
        slots = [str(m.get_editor_property("material_slot_name")) for m in sm.get_editor_property("static_materials")]
    except Exception:  # noqa: BLE001
        pass
    return {"status": "imported", "mesh": dest, "stagedSaved": staged, "materialSlots": slots,
            "boxExtentCm": [float(b.box_extent.x), float(b.box_extent.y), float(b.box_extent.z)]}


# ---------------------------------------------------------------------------------------------------- FX masters
def _fx_master(name, additive):
    """Unlit, two-sided: Emissive = Color.rgb * Intensity; translucent variant: Opacity = Color.a * Opacity."""
    path = "%s/%s" % (FX, name)
    if ue.exists(path):
        return {"status": "exists", "material": path}
    mel = unreal.MaterialEditingLibrary
    m = ue.create_asset(path, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE if additive else unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    col = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(1.0, 0.3, 0.05, 1.0))
    inten = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 250)
    inten.set_editor_property("parameter_name", "Intensity")
    inten.set_editor_property("default_value", 1.0)
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -350, 0)
    mel.connect_material_expressions(col, "", mul, "A")
    mel.connect_material_expressions(inten, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if not additive:
        op = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 400)
        op.set_editor_property("parameter_name", "Opacity")
        op.set_editor_property("default_value", 1.0)
        mul2 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -350, 300)
        mel.connect_material_expressions(col, "A", mul2, "A")
        mel.connect_material_expressions(op, "", mul2, "B")
        mel.connect_material_property(mul2, "", unreal.MaterialProperty.MP_OPACITY)
    try:
        mel.recompile_material(m)
    except Exception:  # noqa: BLE001  (-nullrhi: no renderer; the material compiles when first loaded with an RHI)
        pass
    ue.save(m)
    return {"status": "created", "material": path, "vectorParams": ["Color"], "scalarParams": ["Intensity"] + ([] if additive else ["Opacity"])}


# ---------------------------------------------------------------------------------------------------- audio
def import_audio(doc, ctx, force, limit):
    counts = {"imported": 0, "skipped": 0, "failed": 0}
    report = {}
    items = sorted(doc.get("clips", {}).items())
    if limit:
        items = items[:limit]
    for unity_path, c in items:
        dest = c["unreal"]
        src = paths.unity_asset_to_repo_file(unity_path)
        if not src.exists():
            counts["failed"] += 1
            report[dest] = "missing source %s" % src
            ctx.error("audio source missing: %s" % src)
            continue
        if not force and ue.exists(dest) and paths.is_newer_than(dest, src):
            counts["skipped"] += 1
            continue
        try:
            objs = ue.import_file(src, dest)
            wave = next((o for o in objs if isinstance(o, unreal.SoundWave)), None)
            if wave is None:
                raise RuntimeError("no SoundWave produced")
            ue.save(wave)
            counts["imported"] += 1
            report[dest] = "imported"
        except Exception as e:  # noqa: BLE001
            counts["failed"] += 1
            report[dest] = str(e)
            ctx.error("audio %s failed" % dest, e)
    ue.gc()
    return counts, report


# ---------------------------------------------------------------------------------------------------- step
def copy_json(ctx):
    JSON_DEST.mkdir(parents=True, exist_ok=True)
    copied = []
    for name in JSON_FILES:
        f = SRC / name
        if not f.exists():
            ctx.error("combat-assets: %s missing (run the port/tools/combat builders)" % f)
            continue
        target = JSON_DEST / name
        if not target.exists() or target.read_bytes() != f.read_bytes():
            shutil.copyfile(f, target)
        copied.append(name)
    return copied


def run(ctx, opts, scene=None):
    vis_path = SRC / "droid-visuals.json"
    if not vis_path.exists():
        ctx.error("droid-visuals.json not found: %s" % vis_path)
        return {"counts": {"failed": 1}}
    copied = copy_json(ctx)
    vis = json.loads(vis_path.read_text(encoding="utf-8"))["droids"]
    report = {"json": copied, "droids": {}, "statics": {}, "fx": {}, "audio": {}}
    counts = {"droids": {"imported": 0, "skipped": 0, "failed": 0}, "statics": {"imported": 0, "skipped": 0, "failed": 0}}
    ids = list(vis)
    if opts.limit:
        ids = ids[:opts.limit]
    for did in ids:
        try:
            r = import_droid(did, vis[did], ctx, opts.force)
            report["droids"][did] = r
            counts["droids"][r["status"]] += 1
            ctx.info("droid %s: %s" % (did, r["status"]))
        except Exception as e:  # noqa: BLE001
            report["droids"][did] = {"status": "failed", "error": str(e)}
            counts["droids"]["failed"] += 1
            ctx.error("droid %s failed" % did, e)
        ue.gc()
    statics = [(SRC / "weapons" / "ScrapPistol.glb", WEAPONS, "SM_ScrapPistol"),
               (SRC / "weapons" / "FieldRifle.glb", WEAPONS, "SM_FieldRifle")]
    statics += [(SRC / "props" / (n + ".glb"), PROPS, "SM_" + n) for n in PROP_NAMES]
    for src, folder, name in statics:
        try:
            r = import_static(src, folder, name, opts.force)
            report["statics"][name] = r
            counts["statics"][r["status"]] += 1
        except Exception as e:  # noqa: BLE001
            report["statics"][name] = {"status": "failed", "error": str(e)}
            counts["statics"]["failed"] += 1
            ctx.error("static %s failed" % name, e)
        ue.gc()
    for name, additive in (("M_CombatFX_Additive", True), ("M_CombatFX_Translucent", False)):
        try:
            report["fx"][name] = _fx_master(name, additive)
        except Exception as e:  # noqa: BLE001
            report["fx"][name] = {"status": "failed", "error": str(e)}
            ctx.error("fx master %s failed" % name, e)
    audio_doc = json.loads((SRC / "audio.json").read_text(encoding="utf-8")) if (SRC / "audio.json").exists() else {}
    ac, ar = import_audio(audio_doc, ctx, opts.force, 0)
    counts["audio"] = ac
    report["audio"] = ar
    # verification: every asset the JSON promises exists now
    missing = []
    for did in ids:
        rec = vis[did]
        for p in [rec["unreal"]["skeletalMesh"]] + list(rec["unreal"]["animations"].values()):
            if not ue.exists(p):
                missing.append(p)
    for src, folder, name in statics:
        if not ue.exists("%s/%s" % (folder, name)):
            missing.append("%s/%s" % (folder, name))
    for c in audio_doc.get("clips", {}).values():
        if not ue.exists(c["unreal"]):
            missing.append(c["unreal"])
    report["missingAfterImport"] = missing
    if missing:
        ctx.error("combat-assets: %d promised assets missing after import, e.g. %s" % (len(missing), missing[:5]))
    ctx.write_json("combat-assets-report.json", {"counts": counts, **report})
    ctx.info("combat-assets: %s, %d missing" % (counts, len(missing)))
    return {"counts": counts, "missing": len(missing)}
