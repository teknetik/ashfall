"""Step `replacements` (contract 5, 2 Dec 2026): Rodin replacement props from art/rodin_upgrades_20261201.

Run after every `place` (place destroys and re-creates the imported actors and ISM components):
  1. import each prop GLB's geometry (Nanite) to /Game/Ashfall/Ported/Replacements/<id>/SM_<id>, its three embedded
     maps (copied out of the GLB, not re-encoded) to T_<id>_<map>, and one instance MI_<id> of M_WardStandard_TwoSided
     (glTF metallic-roughness: roughness G, metallic B; normal map green flipped as for every ported normal map);
  2. spawn one StaticMeshActor per original instance at the planned Unity-space transform (replacements_plan:
     original bottom-centre and yaw, ONE uniform scale from the original's height), tagged `replacement.<id>`;
  3. for an asset that is ON in replacements.json, hide the original ISM components of its source meshes; for an asset
     that is OFF, leave the originals and keep the replacement actors hidden in game (installed, switchable).
  4. for every asset, a review camera `cam_repl_<id>` at player height looking at the first instance.
The original assets are never changed. Switch an asset by editing replacements.json and re-running this step (after
`place` if originals were hidden before).
"""
import math

import unreal

from . import convert, import_meshes, import_textures, paths, replacements_plan as P, scene as S, ue

ROOT = paths.PORTED + "/Replacements"
FOLDER = "Ashfall/Replacements"
MAP_ROLE = {"texture_diffuse": "color", "texture_normal": "normal", "texture_metallic-texture_roughness": "data"}
MASTER = "M_WardStandard_TwoSided"


def _textures(ctx, a, force):
    out = {}
    tmp = paths.REPO / "port" / "export" / "textures" / "replacements"
    tmp.mkdir(parents=True, exist_ok=True)
    for name, mime, data in P.glb_images(a["glb"]):
        role = MAP_ROLE.get(name)
        if role is None:
            ctx.warn("replacement %s: unexpected image %s" % (a["id"], name)); continue
        f = tmp / ("%s_%s.%s" % (a["id"], name.replace("-", "_"), "png" if "png" in mime else "jpg"))
        if not f.exists() or f.stat().st_size != len(data):
            f.write_bytes(data)
        dest = "%s/%s/T_%s_%s" % (ROOT, a["id"], a["id"], {"color": "BaseColor", "normal": "Normal", "data": "MetalRough"}[role])
        if force or not ue.exists(dest) or not paths.is_newer_than(dest, f):
            import_textures.import_texture(f, dest, S.texture_settings({}, {role}), ctx)
        out[role] = ue.load(dest)
    return out


def _material(ctx, a, tex):
    lib = ue.mel()
    path = "%s/%s/MI_%s" % (ROOT, a["id"], a["id"])
    mi = ue.create_asset(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    lib.set_material_instance_parent(mi, ue.load(paths.master_path(MASTER)))
    lib.clear_all_material_instance_parameters(mi)
    rec = {"pbr": {"metallic": 1.0, "roughness": 1.0, "metallicChannel": "B", "roughnessChannel": "G"}}
    params = S.material_parameters(rec)
    for k, v in params["scalars"].items():
        lib.set_material_instance_scalar_parameter_value(mi, unreal.Name(k), float(v))
    for k, v in params["vectors"].items():
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name(k), unreal.LinearColor(*v))
    for param, role in (("BaseColorTex", "color"), ("NormalTex", "normal"), ("MetallicTex", "data"), ("RoughnessTex", "data")):
        if tex.get(role) is not None:
            lib.set_material_instance_texture_parameter_value(mi, unreal.Name(param), tex[role])
    lib.update_material_instance(mi)
    ue.save(mi)
    return mi


def _mesh(ctx, a, force):
    dest = "%s/%s/SM_%s" % (ROOT, a["id"], a["id"])
    if force or not ue.exists(dest) or not paths.is_newer_than(dest, a["glb"]):
        sm = import_meshes.import_static_mesh(a["glb"], dest, True)
        ue.save(sm)
    return ue.load(dest)


def _review_camera(a):
    """Player-height camera 1.6 m up, looking at the first instance from its +Z side (Unity), distance from its size."""
    p = a["instances"][0]["plan"]
    m = p["matrix"]; f = p["fit"]["replacementM"]
    size = max(f)
    bc = (m[3], m[7], m[11])
    yaw = math.radians(p["yaw"])
    d = max(3.0, size * 1.6)
    # in front of the replacement's local +Z (Unity forward), raised to 1.6 m or a third of its height
    fwd = (math.sin(yaw), math.cos(yaw))
    eye = (bc[0] + fwd[0] * d, bc[1] + max(1.6, f[1] * 0.45), bc[2] + fwd[1] * d)
    target = (bc[0], bc[1] + f[1] * 0.45, bc[2])
    return eye, target


def _swap_collision(ctx, scene, a, sm):
    """For an asset switched to its own collision: drop the original's primitive colliders (those under the original
    renderer's parent object) from the AAshfallColliderSet and give the replacement actors complex-as-simple
    collision from a full-precision Nanite fallback, so collision follows what is visible (e.g. the relay's open
    lattice tower instead of the old solid 7 x 9 x 8 m box)."""
    parents = {"/".join(str(i["path"]).split("/")[:-1]) for i in a["instances"]}
    drop = []
    for c in scene["colliders"]:
        if c.get("isTrigger") or c["type"] not in ("box", "capsule", "sphere"):
            continue
        if any(str(c["path"]) == p or str(c["path"]).startswith(p + "/") for p in parents):
            drop.append(c)
    sets = [x for x in ue.all_actors() if x.actor_has_tag("colliders")]
    removed = 0
    for c in drop:
        if c["type"] == "box":
            loc = convert.box_collider(c["matrix"], c.get("center") or (0, 0, 0), c.get("size") or (1, 1, 1))["location"]
        else:
            loc = convert.sphere_collider(c["matrix"], c.get("center") or (0, 0, 0), c.get("radius", .5))["location"]
        for st in sets:
            for field in ("boxes", "capsules", "spheres"):
                arr = list(st.get_editor_property(field))
                keep = [e for e in arr if (e.get_editor_property("transform").translation - ue.vec(loc)).length() > 1.0]
                if len(keep) != len(arr):
                    removed += len(arr) - len(keep)
                    st.set_editor_property(field, keep)
            st.rebuild_colliders()
    ns = sm.get_editor_property("nanite_settings")
    ns.set_editor_property("fallback_target", ue.enum_value("NaniteFallbackTarget", "PERCENT_TRIANGLES"))
    ns.set_editor_property("fallback_percent_triangles", 1.0)
    sm.set_editor_property("nanite_settings", ns)
    ue.static_mesh_editor().set_collision_complexity(sm, ue.enum_value("CollisionTraceFlag", "CTF_USE_COMPLEX_AS_SIMPLE"))
    ue.save(sm)
    return {"originalPrimitiveColliders": len(drop), "removedFromSet": removed, "replacementCollision": "complex-as-simple"}


def run(ctx, opts, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    plans = P.plan(scene)
    ue.open_or_create_level(paths.MAP_WARD)
    removed = [x for x in ue.imported_actors("replacements")]
    if removed:
        ue.actors().destroy_actors(removed)
    report = {}
    master = ue.load(paths.master_path(MASTER))
    if master is None:
        raise RuntimeError("%s missing (materials step)" % MASTER)
    isms = []
    for a in ue.all_actors():
        if a.actor_has_tag("ashfall.container"):
            isms += [c for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent)]
    for a in plans:
        on = bool(a["config"].get("on", False))
        entry = report.setdefault(a["id"], {"on": on, "instances": len(a["instances"]), "fitsAll": a["fitsAll"],
                                            "fit": [i["plan"]["fit"] for i in a["instances"]][:3],
                                            "note": a["config"].get("note")})
        if not a["instances"]:
            entry["error"] = "no placed instances of the source asset"; continue
        try:
            tex = _textures(ctx, a, opts.force)
            mi = _material(ctx, a, tex)
            sm = _mesh(ctx, a, opts.force)
            for j in range(ue.static_mesh_slot_count(sm)):
                sm.set_material(j, mi)
            ue.save(sm)
        except Exception as e:
            entry["error"] = str(e); ctx.error("replacement %s import failed" % a["id"], e); continue
        for n, inst in enumerate(a["instances"]):
            t = convert.unity_matrix_to_ue(inst["plan"]["matrix"])
            act = ue.spawn(unreal.StaticMeshActor, "REPL %s #%d" % (a["id"], n),
                           tags=("replacements", "replacement." + a["id"], S.unity_name(inst["path"])), folder=FOLDER)
            ue.set_actor_transform(act, t["location"], t["rotation"], t["scale"])
            smc = act.get_editor_property("static_mesh_component")
            smc.set_static_mesh(sm)
            smc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
            if on and a["config"].get("collision") == "replacement":
                smc.set_collision_profile_name(unreal.Name("BlockAll"))
                smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
            else:
                smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
                smc.set_collision_profile_name(unreal.Name("NoCollision"))
            act.set_actor_hidden_in_game(not on)
            smc.set_visibility(on)
        if on and a["config"].get("collision") == "replacement":
            entry["collision"] = _swap_collision(ctx, scene, a, sm)
        hidden = 0
        keys = {paths.mesh_path(k) for k in a["sourceMeshKeys"]}
        for c in isms:
            m = c.get_editor_property("static_mesh")
            if m is not None and paths.object_path_to_package(m.get_path_name()) in keys:
                c.set_visibility(not on)
                c.set_hidden_in_game(on)
                if on:
                    hidden += 1
        entry["originalComponentsHidden"] = hidden
        eye, target = _review_camera(a)
        cam = ue.spawn(unreal.CameraActor, "cam_repl_" + a["id"], tags=("replacements", "cam_repl_" + a["id"]), folder=FOLDER)
        cam.set_actor_label("cam_repl_" + a["id"])
        loc = convert.unity_point_to_ue(eye); tgt = convert.unity_point_to_ue(target)
        rot = unreal.MathLibrary.find_look_at_rotation(ue.vec(loc), ue.vec(tgt))
        cam.set_actor_location_and_rotation(ue.vec(loc), rot, False, True)
        ue.component(cam, unreal.CameraComponent).set_field_of_view(60.0)
        ctx.info("replacement %s: %d instances, on=%s, originals hidden %d, fit %s" % (
            a["id"], len(a["instances"]), on, hidden, a["instances"][0]["plan"]["fit"]))
    ue.save_level()
    ctx.write_json("replacements-report.json", report)
    return report
