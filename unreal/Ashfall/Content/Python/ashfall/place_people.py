"""Step `people`: every person in port/export/characters/people.json -> L_Ward (owner: characters-and-life).

Idempotent and meant to run after `place` (which re-places NPC actors and deletes everything tagged
`ashfall.imported`): it removes earlier people actors (tag `ashfall.people`) and the `place` step's NPC actors (tag
`npc.<id>`), then spawns one AAshfallNpc per talking colonist and one AAshfallPerson for everyone else, at the Unity
root transform, with the visual's offset / rotation / scale on the Mesh component and the clips A_<character>_<role>.
It also copies people.json and the resident networks to Content/Ashfall/Data/Json/People/ (read at run time).
"""
import json
import shutil

import unreal

from . import convert, paths, ue

CLS_PERSON = "/Script/Ashfall.AshfallPerson"
CLS_NPC = "/Script/Ashfall.AshfallNpc"
PEOPLE_JSON = paths.EXPORT / "characters" / "people.json"
DEST = paths.DATA_JSON_DEST / "People"
TAG = "ashfall.people"
YAW_M90 = convert.rotator_to_quat(0.0, -90.0, 0.0)


def copy_data(ctx, doc):
    DEST.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PEOPLE_JSON, DEST / "people.json")
    n = 1
    for name, rel in (doc.get("networks") or {}).items():
        shutil.copyfile(paths.repo_file(rel), DEST / name)
        n += 1
    ctx.info("people: copied %d data files to %s" % (n, DEST))


def _anim(char_id, role):
    if not role:
        return None
    p = paths.character_anim_path(char_id, role)
    return ue.load(p)


def run(ctx, opts, scene=None):
    if not PEOPLE_JSON.exists():
        ctx.error("people.json not found: %s (run port/tools/characters/build_people.py)" % PEOPLE_JSON)
        return {"counts": {"failed": 1}}
    doc = json.loads(PEOPLE_JSON.read_text(encoding="utf-8"))
    copy_data(ctx, doc)
    ue.open_or_create_level(paths.MAP_WARD)
    person_cls = ue.load_project_class(CLS_PERSON)
    npc_cls = ue.load_project_class(CLS_NPC)
    if person_cls is None or npc_cls is None:
        ctx.error("AshfallPerson/AshfallNpc classes missing (build the module first)")
        return {"counts": {"failed": 1}}
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG) or any(str(t).startswith("npc.") for t in a.get_editor_property("tags"))]
    if victims:
        ue.actors().destroy_actors(victims)
    ctx.info("people: removed %d earlier people/NPC actors" % len(victims))

    counts = {"placed": 0, "npcs": 0, "noMesh": 0, "missingClips": 0}
    report = {}
    for p in doc["people"]:
        pid, char_id = p["id"], p["character"]
        npc = p.get("npc")
        is_npc = bool(npc and npc.get("id"))
        tags = [TAG, "person." + pid, p["path"].rsplit("/", 1)[-1], p["path"]]
        if is_npc:
            tags.append("npc." + (npc.get("sceneNpc") or npc["id"]))
        a = ue.spawn(npc_cls if is_npc else person_cls, ("NPC %s" if is_npc else "Person %s") % pid, tags=tags, folder="Ashfall/People")
        a.set_editor_property("person_id", pid)
        a.set_editor_property("character_id", unreal.Name(char_id))
        if is_npc:
            a.set_editor_property("npc_id", unreal.Name(npc["id"]))
            a.set_editor_property("visual_forward_yaw", 0.0)
            a.set_editor_property("counts_for_city_visit", bool(npc.get("countsForCityVisit", True)))
            a.set_editor_property("face_turn_rate", float(npc.get("faceTurnRate") or 6.0))
            a.set_editor_property("voice_gain", float(npc.get("voiceGain") or 0.8))
            counts["npcs"] += 1
        ue.set_actor_transform(a, convert.unity_point_to_ue(p["position"]), convert.unity_rotation_to_ue_facing(p["rotation"], "camera"))
        # mesh: Unity visual relative to the root -> actor local (actor = converted root rotation * yaw +90)
        v = p["visual"]
        loc = convert.quat_rotate(YAW_M90, convert.unity_point_to_ue(v["localPosition"]))
        rot = convert.quat_normalize(convert.quat_mul(YAW_M90, convert.unity_quat_to_ue(v["localRotation"])))
        scale = float(v["localScale"]) * float(p.get("rootScale") or 1.0)
        # A person whose Unity model was never ported (yard mechanic, resident 016) is placed with its replacement.
        # Everyone else is placed with the original model; the actor switches to `variant` at BeginPlay.
        a.set_editor_property("variant", unreal.Name(p.get("variant") or "original"))
        if p.get("originalAvailable") is False:
            rv = p["variants"][p["variant"]]
            loc, rot, scale = (0.0, 0.0, float(rv["liftCm"])), YAW_M90, float(rv["scale"])
        comp = a.get_editor_property("mesh")
        sk = ue.load(paths.character_mesh_path(char_id))
        r = {"character": char_id, "kind": p["kind"]}
        if sk is None:
            counts["noMesh"] += 1
            r["mesh"] = None
        else:
            try:
                ue.call(comp, ("set_skeletal_mesh_asset", "set_skinned_asset_and_update"), sk)
            except AttributeError:
                comp.set_editor_property("skeletal_mesh_asset", sk)
            comp.set_relative_scale3d(unreal.Vector(scale, scale, scale))
            comp.set_relative_location(unreal.Vector(*loc), False, False)
            comp.set_relative_rotation(ue.quat(rot).rotator(), False, False)
            r["mesh"] = sk.get_path_name()
        roles = p["animation"].get("roles") or {}
        missing = []
        for slot, prop in (("idle", "idle_animation"), ("walk", "walk_animation"), ("run", "run_animation"), ("talk", "talk_animation")):
            role = roles.get(slot)
            anim = _anim(char_id, role)
            if role and anim is None:
                missing.append(role)
            if anim is not None:
                a.set_editor_property(prop, anim)
        if missing:
            counts["missingClips"] += 1
            r["missingClips"] = missing
        report[pid] = r
        counts["placed"] += 1
    ue.save_level()
    ctx.write_json("people-report.json", {"counts": counts, "people": report})
    ctx.info("people: %s" % counts)
    return {"counts": counts}
