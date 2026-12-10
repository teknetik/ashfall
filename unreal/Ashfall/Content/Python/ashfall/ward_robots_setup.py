"""Step `ward-robots`: import 3 loyal Ward robot types and place 6 ambient robot NPCs in L_Ward.

Engine-free helpers & specs live at the top of this module so unit tests can import and validate
them without Unreal Engine.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

try:
    import unreal  # type: ignore
    from . import convert, editor_helpers as EH, import_characters, interchange, paths, ue
except ImportError:  # plain python3 unit tests
    unreal = None
    convert = None
    EH = None
    import_characters = None
    interchange = None
    paths = None
    ue = None


TAG = "Ashfall.WardRobots"
PEOPLE_TAG = "ashfall.people"
FOLDER = "Ashfall/People/WardRobots"

HERE = Path(__file__).resolve()
PROJ_DIR = HERE.parents[3]
SRC_BOTS_DIR = PROJ_DIR / "SourceArt" / "Characters" / "WardBots"
SRC_TEX_DIR = SRC_BOTS_DIR / "Textures"
TEX_MANIFEST_PATH = SRC_TEX_DIR / "manifest.json"
PEOPLE_JSON_PATH = PROJ_DIR / "Content" / "Ashfall" / "Data" / "Json" / "People" / "people.json"
JSON_DIR = PROJ_DIR / "Content" / "Ashfall" / "Data" / "Json"

DEST_SHARED = "/Game/Ashfall/Ported/Characters/WardBots"
DEST_TEX = DEST_SHARED + "/Textures"
DEST_MAT = DEST_SHARED + "/Materials"
MASTER_PATH = "/Game/Ashfall/Materials/M_WardStandard"
BOT_MASTER_PATH = DEST_MAT + "/M_WardBotStandard"

LEGACY_PROCEDURAL_SLOTS = (
    "IvoryShell",
    "TealTrim",
    "OchreArmor",
    "DarkServo",
    "RubberTread",
    "OpticCyan",
    "BeaconAmber",
)

BOT_SPECS = {
    "ward_bot_roller": {
        "character": "ward_bot_roller",
        "glb": "ward_bot_roller.glb",
        "display_name": "Utility Roller",
        "bark_set": "barks_ward_bot_roller",
        "height_m": 1.08,
        "radius_m": 0.36,
        "speed_mps": 1.40,
        "run_speed_mps": 2.60,
        "voice_height_m": 0.98,
    },
    "ward_bot_steward": {
        "character": "ward_bot_steward",
        "glb": "ward_bot_steward.glb",
        "display_name": "Civic Steward",
        "bark_set": "barks_ward_bot_steward",
        "height_m": 1.74,
        "radius_m": 0.28,
        "speed_mps": 1.28,
        "run_speed_mps": 2.40,
        "voice_height_m": 1.60,
    },
    "ward_bot_loader": {
        "character": "ward_bot_loader",
        "glb": "ward_bot_loader.glb",
        "display_name": "Ward Loader",
        "bark_set": "barks_ward_bot_loader",
        "height_m": 1.96,
        "radius_m": 0.40,
        "speed_mps": 1.12,
        "run_speed_mps": 2.10,
        "voice_height_m": 1.80,
    },
}

BOT_INSTANCES = (
    {
        "id": "ward_bot_roller_01",
        "type": "ward_bot_roller",
        "homeZone": "Core",
        "identity": 2001,
        "position": [13.0, 0.0, 0.0],
        "yaw": 39.0,
    },
    {
        "id": "ward_bot_roller_02",
        "type": "ward_bot_roller",
        "homeZone": "Karaveen",
        "identity": 2002,
        "position": [54.0, 0.0, 12.0],
        "yaw": 321.0,
    },
    {
        "id": "ward_bot_steward_01",
        "type": "ward_bot_steward",
        "homeZone": "Core",
        "identity": 2003,
        "position": [13.0, 0.0, 20.5],
        "yaw": 271.0,
    },
    {
        "id": "ward_bot_steward_02",
        "type": "ward_bot_steward",
        "homeZone": "Growers",
        "identity": 2004,
        "position": [22.0, 0.0, 26.0],
        "yaw": 84.0,
    },
    {
        "id": "ward_bot_loader_01",
        "type": "ward_bot_loader",
        "homeZone": "Karaveen",
        "identity": 2005,
        "position": [43.0, 0.0, 0.0],
        "yaw": 208.0,
    },
    {
        "id": "ward_bot_loader_02",
        "type": "ward_bot_loader",
        "homeZone": "Repair court",
        "identity": 2006,
        "position": [42.5, 0.0, -51.0],
        "yaw": 104.0,
    },
)


def yaw_to_unity_quat(yaw_deg: float) -> list[float]:
    half = math.radians(yaw_deg) * 0.5
    return [0.0, round(math.sin(half), 7), 0.0, round(math.cos(half), 7)]


def build_people_entries() -> list[dict]:
    entries = []
    for inst in BOT_INSTANCES:
        spec = BOT_SPECS[inst["type"]]
        cid = spec["character"]
        pos = list(inst["position"])
        yaw = float(inst["yaw"])
        rot = yaw_to_unity_quat(yaw)
        entries.append({
            "id": inst["id"],
            "path": f"WardRobots/{inst['id']}",
            "actorPath": f"WardRobots/{inst['id']}",
            "model": f"unreal/Ashfall/SourceArt/Characters/WardBots/{spec['glb']}",
            "character": cid,
            "variant": "original",
            "position": pos,
            "rotation": rot,
            "yaw": yaw,
            "rootScale": 1.0,
            "visual": {
                "path": f"WardRobots/{inst['id']}/Visual",
                "position": pos,
                "rotation": rot,
                "lossyScale": [1.0, 1.0, 1.0],
                "localPosition": [0.0, 0.0, 0.0],
                "localRotation": [0.0, 0.0, 0.0, 1.0],
                "localScale": 1.0,
            },
            "animation": {
                "clips": {"idle": "idle", "walk": "walk", "run": "run", "talk": "talk"},
                "walkStrideSpeed": spec["speed_mps"],
                "runStrideSpeed": spec["run_speed_mps"],
                "blendSeconds": 0.15,
                "idleSpeedJitter": 0.05,
                "randomIdlePhase": True,
                "idlePhase": 0.0,
                "roles": {"idle": "idle", "walk": "walk", "run": "run", "talk": "talk"},
            },
            "kind": "resident",
            "routine": {
                "network": "PopulationTrialNetwork.json",
                "homeZone": inst["homeZone"],
                "identity": int(inst["identity"]),
                "child": False,
                "stayInHomeZone": False,
                "speed": spec["speed_mps"],
                "radius": spec["radius_m"],
                "height": spec["height_m"],
                "pauseSeconds": [8.0, 22.0],
            },
            "lookAt": {
                "focusRadius": 4.5,
                "maxYaw": 55.0,
                "maxPitch": 15.0,
                "restWeight": 0.7,
                "focusWeight": 0.9,
                "neckShare": 0.25,
                "settleSeconds": 0.45,
                "glanceYaw": 28.0,
                "glanceHold": 2.2,
                "activeDistance": 35.0,
                "glanceInterval": [8.0, 16.0],
            },
            "barker": {
                "set": spec["bark_set"],
                "greetRadius": 5.0,
                "rearmMargin": 3.0,
                "idleRadius": 8.0,
                "weaponRadius": 12.0,
                "passRadius": 3.5,
                "voiceHeight": spec["voice_height_m"],
                "voiceGain": 0.80,
                "spatialBlend": 0.85,
                "maxDistance": 18.0,
            },
        })
    return entries


def upsert_people_json(doc: dict) -> dict:
    """Idempotently replace/insert the 6 ward_bot_* entries while preserving all other people."""
    bot_entries = build_people_entries()
    bot_ids = {e["id"] for e in bot_entries}
    existing = [p for p in (doc.get("people") or []) if p.get("id") not in bot_ids]
    merged = existing + bot_entries
    doc["people"] = merged

    by_kind: dict[str, int] = {}
    for p in merged:
        k = p.get("kind") or "static"
        by_kind[k] = by_kind.get(k, 0) + 1
    counts = dict(doc.get("counts") or {})
    counts["people"] = len(merged)
    counts["byKind"] = by_kind
    doc["counts"] = counts
    return doc


# ---------------------------------------------------------------------------
# Unreal Editor execution
# ---------------------------------------------------------------------------

def _cleanup_legacy_procedural_assets(ctx) -> int:
    removed = 0
    for name in LEGACY_PROCEDURAL_SLOTS:
        candidates = [f"{DEST_MAT}/MI_WardBot_{name}"]
        for sfx in ("BaseColor", "Normal", "ORM", "Emissive"):
            candidates.append(f"{DEST_TEX}/T_WardBot_{name}_{sfx}")
        for pkg in candidates:
            if ue.exists(pkg) and ue.delete(pkg):
                removed += 1
    if removed:
        ctx.info(f"ward_robots_setup: removed {removed} legacy procedural assets")
    return removed


def _load_texture_manifest() -> dict:
    if not TEX_MANIFEST_PATH.exists():
        raise RuntimeError(f"Texture manifest missing: {TEX_MANIFEST_PATH} (run rig_ward_robots_rodin.py --phase extract)")
    return json.loads(TEX_MANIFEST_PATH.read_text(encoding="utf-8"))


def _import_textures(manifest: dict, ctx, force: bool) -> dict[str, dict[str, object]]:
    tex_map: dict[str, dict[str, object]] = {}
    for cid in BOT_SPECS:
        info = manifest.get(cid)
        if not info or not isinstance(info.get("files"), dict):
            raise RuntimeError(f"Texture manifest missing entry for {cid}")
        for role, fname in info["files"].items():
            src = SRC_TEX_DIR / fname
            if not src.exists():
                raise RuntimeError(f"Extracted Rodin texture missing: {src}")
            stem = src.stem
            dest = f"{DEST_TEX}/{stem}"
            is_norm = role.lower() == "normal"
            is_mr = role.lower() in ("metalrough", "orm")
            if force or not ue.exists(dest) or EH.asset_is_stale(dest, src, False, PROJ_DIR):
                objs = EH.import_asset(src, dest)
                tex = next((o for o in objs if isinstance(o, unreal.Texture2D)), ue.load(dest))
                if tex is not None:
                    tex.set_editor_property("srgb", not (is_norm or is_mr))
                    if is_norm:
                        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                        ue.try_set(tex, "flip_green_channel", True, ctx)
                    elif is_mr:
                        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                    EH.save_asset(tex)
            else:
                tex = ue.load(dest)
            if tex is not None:
                tex_map.setdefault(cid, {})[role] = tex
    ctx.info(f"ward_robots_setup: Rodin PBR textures ready ({len(tex_map)} robots)")
    return tex_map


def _build_material_instances(manifest: dict, tex_map: dict[str, dict[str, object]], ctx) -> dict[str, object]:
    src_master = ue.load(MASTER_PATH)
    if src_master is None:
        raise RuntimeError(f"Master material missing: {MASTER_PATH}")
    mel = ue.mel()
    bot_master = ue.load(BOT_MASTER_PATH)
    if bot_master is None:
        if not unreal.EditorAssetLibrary.duplicate_asset(MASTER_PATH, BOT_MASTER_PATH):
            raise RuntimeError(f"Failed duplicating {MASTER_PATH} -> {BOT_MASTER_PATH}")
        bot_master = ue.load(BOT_MASTER_PATH)
    if bot_master is None:
        raise RuntimeError(f"Failed loading {BOT_MASTER_PATH}")
    bot_master.set_editor_property("used_with_skeletal_mesh", True)
    try:
        mel.set_material_usage(bot_master, ue.enum_value("MaterialUsage", "MATUSAGE_SKELETAL_MESH"))
    except Exception:
        pass
    try:
        mel.recompile_material(bot_master)
    except Exception as exc:
        if "no renderer" not in str(exc):
            raise
        ctx.info("M_WardBotStandard saved uncompiled (-nullrhi)")
    EH.save_asset(bot_master)

    mis = {}
    for cid in BOT_SPECS:
        info = manifest.get(cid, {})
        tset = tex_map.get(cid, {})
        if "BaseColor" not in tset or "Normal" not in tset or "MetalRough" not in tset:
            raise RuntimeError(f"{cid}: missing BaseColor/Normal/MetalRough textures: {list(tset.keys())}")

        mi_path = f"{DEST_MAT}/MI_WardBot_{cid}"
        mi = ue.load(mi_path)
        if mi is None:
            mi = ue.create_asset(mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, bot_master)
        mel.clear_all_material_instance_parameters(mi)

        # Rodin v2.5 glTF PBR convention (Metallic=B, Roughness=G, OpenGL Normal with flipped green)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("BaseColor"), unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("UVTransform"), unreal.LinearColor(1.0, 1.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("NormalScale"), 1.0)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Metallic"), float(info.get("metallic_factor", 1.0)))
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("MetallicChannel"), unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("Roughness"), float(info.get("roughness_factor", 1.0)))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("RoughnessIsSmoothness"), 0.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("RoughnessChannel"), unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
        has_ao = bool(info.get("has_ao", False))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("OcclusionStrength"), 1.0 if has_ao else 0.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("OcclusionChannel"), unreal.LinearColor(1.0, 0.0, 0.0, 0.0))
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("UseLampStrength"), 0.0)
        has_em = bool(info.get("has_emissive", False)) and ("Emissive" in tset)
        mel.set_material_instance_scalar_parameter_value(mi, unreal.Name("EmissiveScale"), 2.0 if has_em else 0.0)
        mel.set_material_instance_vector_parameter_value(mi, unreal.Name("EmissiveColor"), unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

        mel.set_material_instance_texture_parameter_value(mi, unreal.Name("BaseColorTex"), tset["BaseColor"])
        mel.set_material_instance_texture_parameter_value(mi, unreal.Name("NormalTex"), tset["Normal"])
        mel.set_material_instance_texture_parameter_value(mi, unreal.Name("RoughnessTex"), tset["MetalRough"])
        mel.set_material_instance_texture_parameter_value(mi, unreal.Name("MetallicTex"), tset["MetalRough"])
        if has_ao:
            mel.set_material_instance_texture_parameter_value(mi, unreal.Name("OcclusionTex"), tset["MetalRough"])
        if has_em:
            mel.set_material_instance_texture_parameter_value(mi, unreal.Name("EmissiveTex"), tset["Emissive"])

        mel.update_material_instance(mi)
        EH.save_asset(mi)
        mis[cid] = mi
    return mis


def _import_robot_character(cid: str, src: Path, mis: dict[str, object], ctx, force: bool) -> dict:
    if not src.exists():
        raise RuntimeError(f"Robot GLB missing: {src}")
    folder = paths.character_folder(cid)
    sk_path = paths.character_mesh_path(cid)
    roles = ("idle", "walk", "run", "talk")

    needs_import = force or not ue.exists(sk_path) or not paths.is_newer_than(sk_path, src) or \
        any(not ue.exists(paths.character_anim_path(cid, r)) for r in roles)
    if needs_import:
        for p in ue.list_assets(folder):
            ue.delete(paths.object_path_to_package(p))
        staging = folder + "/_import"
        objs = interchange.import_file(src, staging, None, interchange.configure_skeletal)
        skel_meshes = [o for o in objs if isinstance(o, unreal.SkeletalMesh)]
        if not skel_meshes:
            objs = [ue.load(paths.object_path_to_package(p)) for p in ue.list_assets(staging)]
            skel_meshes = [o for o in objs if isinstance(o, unreal.SkeletalMesh)]
        if len(skel_meshes) != 1:
            raise RuntimeError(f"{cid}: expected 1 SkeletalMesh, got {len(skel_meshes)}")
        anims = [o for o in objs if isinstance(o, unreal.AnimSequence)]
        renames = [(skel_meshes[0], sk_path)]
        for o in objs:
            if isinstance(o, unreal.Skeleton):
                renames.append((o, f"{folder}/SKEL_{cid}"))
            elif isinstance(o, unreal.PhysicsAsset):
                renames.append((o, f"{folder}/PHYS_{cid}"))
        clips = {}
        missing = []
        for role in roles:
            a = import_characters._match_clip(anims, role)
            if a is None:
                missing.append(role)
                continue
            dest = paths.character_anim_path(cid, role)
            renames.append((a, dest))
            clips[role] = dest
        done = set()
        for obj, dest in renames:
            sp = paths.object_path_to_package(obj.get_path_name())
            if sp in done or sp == dest:
                continue
            if not ue.rename(sp, dest):
                raise RuntimeError(f"rename {sp} -> {dest} failed")
            done.add(sp)
        if missing:
            raise RuntimeError(f"{cid}: missing animation clips after import: {missing}")
        for p in ue.list_assets(staging):
            a = ue.load(paths.object_path_to_package(p))
            if a is not None:
                ue.save(a)
        for dest in clips.values():
            ue.save(ue.load(dest))
        for extra in ("SKEL", "PHYS"):
            a = ue.load(f"{folder}/{extra}_{cid}")
            if a is not None:
                ue.save(a)

    sk = ue.load(sk_path)
    if sk is None:
        raise RuntimeError(f"Failed to load imported SkeletalMesh {sk_path}")

    # Assign our custom skeletal-flagged MI_WardBot_<cid> to every material slot on SK_<cid>
    mi = mis[cid]
    skeletal_mats = list(sk.get_editor_property("materials"))
    assigned = 0
    for sm in skeletal_mats:
        sm.set_editor_property("material_interface", mi)
        assigned += 1
    sk.set_editor_property("materials", skeletal_mats)

    # Generate 4 LODs for 50K-tri Rodin skeletal meshes
    sk_sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    if sk_sub is not None and (needs_import or sk_sub.get_lod_count(sk) < 2):
        sk_sub.regenerate_lod(sk, 4, True, False)
    ue.save(sk)

    bounds = sk.get_imported_bounds()
    return {
        "mesh": sk_path,
        "assignedMaterials": assigned,
        "boundsExtentCm": [round(float(bounds.box_extent.x), 2), round(float(bounds.box_extent.y), 2), round(float(bounds.box_extent.z), 2)],
    }


def run(ctx, opts, scene=None):
    del scene
    if unreal is None:
        raise RuntimeError("ward_robots_setup.run requires Unreal Editor Python")

    force = bool(getattr(opts, "force", False))
    _cleanup_legacy_procedural_assets(ctx)
    manifest = _load_texture_manifest()
    tex_map = _import_textures(manifest, ctx, force)
    mis = _build_material_instances(manifest, tex_map, ctx)

    imported = {}
    for cid, spec in BOT_SPECS.items():
        imported[cid] = _import_robot_character(cid, SRC_BOTS_DIR / spec["glb"], mis, ctx, force)

    # Upsert 6 robot entries into runtime people.json
    if not PEOPLE_JSON_PATH.exists():
        raise RuntimeError(f"people.json missing at {PEOPLE_JSON_PATH}")
    doc = json.loads(PEOPLE_JSON_PATH.read_text(encoding="utf-8"))
    upsert_people_json(doc)
    PEOPLE_JSON_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ctx.info(f"ward_robots_setup: updated {PEOPLE_JSON_PATH} ({doc['counts']})")

    # Place / replace the 6 AAshfallPerson robot actors in L_Ward
    ue.open_or_create_level(paths.MAP_WARD)
    person_cls = ue.load_project_class("/Script/Ashfall.AshfallPerson")
    if person_cls is None:
        raise RuntimeError("AshfallPerson class missing (build AshfallEditor first)")

    bot_person_tags = {f"person.{inst['id']}" for inst in BOT_INSTANCES}
    victims = [
        a for a in ue.all_actors()
        if a.actor_has_tag(TAG) or any(a.actor_has_tag(t) for t in bot_person_tags)
    ]
    if victims:
        ue.actors().destroy_actors(victims)
    ctx.info(f"ward_robots_setup: removed {len(victims)} prior robot actors")

    yaw_m90 = convert.rotator_to_quat(0.0, -90.0, 0.0)
    placed = []
    for inst in BOT_INSTANCES:
        pid = inst["id"]
        spec = BOT_SPECS[inst["type"]]
        cid = spec["character"]
        radius_cm = max(18.0, float(spec["radius_m"]) * 100.0)
        half_height_cm = max(radius_cm, float(spec["height_m"]) * 50.0)

        a = ue.spawn(person_cls, f"Robot {pid}", tags=[TAG, PEOPLE_TAG, f"person.{pid}"], folder=FOLDER)
        a.set_editor_property("person_id", pid)
        a.set_editor_property("character_id", unreal.Name(cid))
        a.set_editor_property("variant", unreal.Name("original"))
        a.set_editor_property("head_height", max(85.0, float(spec["height_m"]) * 88.0))

        cap = a.get_editor_property("capsule_component")
        if cap is not None:
            cap.set_capsule_size(radius_cm, half_height_cm, True)

        feet_ue = convert.unity_point_to_ue(inst["position"])
        actor_loc = (feet_ue[0], feet_ue[1], feet_ue[2] + half_height_cm)
        actor_rot = convert.unity_rotation_to_ue_facing(yaw_to_unity_quat(inst["yaw"]), "camera")
        ue.set_actor_transform(a, actor_loc, actor_rot)

        comp = a.get_editor_property("mesh")
        sk = ue.load(paths.character_mesh_path(cid))
        if comp is not None and sk is not None:
            try:
                ue.call(comp, ("set_skeletal_mesh_asset", "set_skinned_asset_and_update"), sk)
            except AttributeError:
                comp.set_editor_property("skeletal_mesh_asset", sk)
            comp.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
            comp.set_relative_location(unreal.Vector(0.0, 0.0, -half_height_cm), False, False)
            comp.set_relative_rotation(ue.quat(yaw_m90).rotator(), False, False)

        for slot, prop in (("idle", "idle_animation"), ("walk", "walk_animation"), ("run", "run_animation"), ("talk", "talk_animation")):
            anim = ue.load(paths.character_anim_path(cid, slot))
            if anim is not None:
                a.set_editor_property(prop, anim)
        a.modify()
        placed.append(pid)

    ue.save_level()
    report = {"imported": imported, "placed": placed, "counts": doc["counts"]}
    ctx.write_json("ward-robots-report.json", report)
    ctx.info(f"ward_robots_setup complete: placed {len(placed)} robots")
    return report
