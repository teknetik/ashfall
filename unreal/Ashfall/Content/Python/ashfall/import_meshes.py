"""Step `meshes`: port/export/meshes/<key>.glb -> /Game/Ashfall/Ported/Meshes/SM_<key> via Interchange.

Batches of units.MESH_BATCH_SIZE with save + garbage collection between batches; resumable (an asset that
exists and is newer than its GLB is skipped unless --force); no collision; Nanite per scene.nanite_decision;
one report entry per mesh (meshes-report.json).
"""
import unreal

from . import interchange, paths, scene as S, ue, units


def select_keys(scene, only_slice, limit):
    meshes = S.index(scene, "meshes")
    if only_slice:
        keys = list(dict.fromkeys(S.slice_mesh_keys(scene) + S.collider_mesh_keys(scene, only_slice=True)))
    else:
        keys = list(meshes)
    keys = [k for k in keys if k in meshes]
    return keys[:limit] if limit else keys


def import_static_mesh(src, dest_path, build_nanite):
    folder, name = dest_path.rsplit("/", 1)
    objs = interchange.import_file(src, folder, name, lambda g: interchange.configure_static(g, build_nanite))
    meshes = [o for o in objs if isinstance(o, unreal.StaticMesh)]
    if not meshes:  # ImportAsset's object list came back empty in the first live run: find the asset instead
        loaded = ue.load(dest_path)
        if loaded is None:
            for p in ue.list_assets(folder):
                if paths.object_path_to_package(p).rsplit("/", 1)[-1] == name:
                    loaded = ue.load(paths.object_path_to_package(p))
                    break
        meshes = [loaded] if isinstance(loaded, unreal.StaticMesh) else []
    if not meshes:
        raise RuntimeError("no StaticMesh produced (imported: %s)" % [o.get_path_name() for o in objs])
    sm = meshes[0]
    if paths.object_path_to_package(sm.get_path_name()) != dest_path:
        if ue.exists(dest_path):
            ue.delete(dest_path)
        ue.rename(paths.object_path_to_package(sm.get_path_name()), dest_path)
        sm = ue.load(dest_path)
    for extra in meshes[1:]:  # a geometry-only GLB has one node; anything else is reported, not kept
        ue.delete(paths.object_path_to_package(extra.get_path_name()))
    return sm


def run(ctx, opts, dest_root=paths.MESHES, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    meshes = S.index(scene, "meshes")
    mats = S.index(scene, "materials")
    usage = S.mesh_material_usage(scene)
    stats = S.mesh_instance_stats(scene)
    keys = select_keys(scene, opts.only_slice, opts.limit)
    batch_size = opts.batch_size or units.MESH_BATCH_SIZE
    ctx.info("%d meshes selected (only_slice=%s, limit=%s, batch=%d)" % (len(keys), opts.only_slice, opts.limit,
                                                                         batch_size))
    report, batch = {}, []
    counts = {"imported": 0, "skipped": 0, "failed": 0, "noFile": 0}

    def flush():
        if batch:
            ue.save_many(batch)
            ue.unload(batch)
            del batch[:]
        ue.gc()
        ctx.write_json("meshes-report.json", {"counts": counts, "meshes": report})

    for i, key in enumerate(keys):
        rec = meshes[key]
        dest = paths.mesh_path(key, dest_root)
        entry = report.setdefault(key, {"dest": dest, "name": rec.get("name")})
        if not rec.get("file"):
            entry.update(status="no-file", error=rec.get("error"))
            counts["noFile"] += 1
            ctx.warn("mesh %s has no GLB: %s" % (key, rec.get("error")))
            continue
        src = paths.repo_file(rec["file"])
        if not src.exists():
            entry.update(status="failed", error="source missing: %s" % src)
            counts["failed"] += 1
            ctx.error("mesh %s source missing: %s" % (key, src))
            continue
        if not opts.force and ue.exists(dest) and paths.is_newer_than(dest, src):
            entry["status"] = "skipped"
            counts["skipped"] += 1
            continue
        nanite, why = S.nanite_decision(rec, [mats[m] for m in usage.get(key, ()) if m in mats], stats.get(key))
        entry.update(nanite=nanite, naniteReason=why)
        try:
            sm = import_static_mesh(src, dest, nanite)
            slots = ue.static_mesh_slot_count(sm)
            entry.update(status="imported", slots=slots)
            if slots < int(rec.get("submeshCount") or 1):
                entry["slotWarning"] = "mesh has %d material slots for %d submeshes" % (slots, rec.get("submeshCount"))
                ctx.warn("mesh %s: %s" % (key, entry["slotWarning"]))
            batch.append(sm)
            counts["imported"] += 1
        except Exception as e:
            entry.update(status="failed", error=str(e))
            counts["failed"] += 1
            ctx.error("mesh %s import failed" % key, e)
        if len(batch) >= batch_size or (i + 1) % batch_size == 0:
            ctx.info("batch done at %d/%d %s" % (i + 1, len(keys), counts))
            flush()
    flush()
    ctx.info("meshes: %s" % counts)
    return {"counts": counts}
