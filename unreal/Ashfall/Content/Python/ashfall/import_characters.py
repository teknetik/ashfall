"""Step `characters`: port/export/characters/characters.json -> /Game/Ashfall/Ported/Characters/<id>/
SK_<id> (skeletal mesh), A_<id>_<role> (animations), SKEL_<id> / PHYS_<id> (skeleton, physics asset).

Each character imports into <folder>/_import through Interchange (skeletal mesh + animations, its own glTF
materials and textures), then the importer renames what it needs. Re-running deletes and re-imports a character
whose SK_ asset is older than its GLB (or with --force); characters are small, so this keeps renames simple.
"""
import json

import unreal

from . import interchange, paths, ue, units


def load_characters():
    data = json.loads(paths.CHARACTERS_JSON.read_text(encoding="utf-8"))
    chars = data.get("characters", data) if isinstance(data, dict) else data
    if not isinstance(chars, list):
        raise ValueError("characters.json: expected a list or {characters: [...]}")
    for c in chars:
        for k in ("id", "file", "clips"):
            if k not in c:
                raise ValueError("characters.json entry %s missing %s" % (c.get("id"), k))
    return chars


def _match_clip(anims, clip):
    clip_l = clip.lower()
    exact = [a for a in anims if a.get_name().lower() == clip_l]
    if exact:
        return exact[0]
    ends = [a for a in anims if a.get_name().lower().endswith(clip_l)]
    if ends:
        return sorted(ends, key=lambda a: len(a.get_name()))[0]
    contains = [a for a in anims if clip_l in a.get_name().lower()]
    return sorted(contains, key=lambda a: len(a.get_name()))[0] if contains else None


def import_character(ch, ctx, force):
    cid = ch["id"]
    folder = paths.character_folder(cid)
    sk_path = paths.character_mesh_path(cid)
    src = paths.repo_file(ch["file"])
    if not src.exists():
        raise RuntimeError("character GLB missing: %s" % src)
    if not force and ue.exists(sk_path) and paths.is_newer_than(sk_path, src):
        return {"status": "skipped"}
    for p in ue.list_assets(folder):
        ue.delete(paths.object_path_to_package(p))
    staging = folder + "/_import"
    objs = interchange.import_file(src, staging, None, interchange.configure_skeletal)
    skel_meshes = [o for o in objs if isinstance(o, unreal.SkeletalMesh)]
    if not skel_meshes:
        objs = [ue.load(paths.object_path_to_package(p)) for p in ue.list_assets(staging)]
        skel_meshes = [o for o in objs if isinstance(o, unreal.SkeletalMesh)]
    if len(skel_meshes) != 1:
        raise RuntimeError("expected one SkeletalMesh, got %d" % len(skel_meshes))
    anims = [o for o in objs if isinstance(o, unreal.AnimSequence)]
    renames = [(skel_meshes[0], sk_path)]
    for o in objs:
        if isinstance(o, unreal.Skeleton):
            renames.append((o, "%s/SKEL_%s" % (folder, paths.asset_name("", cid)[1:])))
        elif isinstance(o, unreal.PhysicsAsset):
            renames.append((o, "%s/PHYS_%s" % (folder, paths.asset_name("", cid)[1:])))
    clips, missing = {}, []
    for role, clip in (ch.get("clips") or {}).items():
        a = _match_clip(anims, clip)
        if a is None:
            missing.append("%s (%s)" % (role, clip))
            continue
        dest = paths.character_anim_path(cid, role)
        renames.append((a, dest))
        clips[role] = dest
    done = set()
    for obj, dest in renames:
        src_pkg = paths.object_path_to_package(obj.get_path_name())
        if src_pkg in done or src_pkg == dest:
            continue
        if not ue.rename(src_pkg, dest):
            raise RuntimeError("rename %s -> %s failed" % (src_pkg, dest))
        done.add(src_pkg)
    sk = ue.load(sk_path)
    ue.save(sk)
    # Look pass (1 Dec 2026): the glTF materials and textures Interchange made stay in _import; they were never saved,
    # so the characters rendered with the default material (grey player, pale Mira). Save everything left there.
    staged = 0
    for p in ue.list_assets(staging):
        a = ue.load(paths.object_path_to_package(p))
        if a is not None and ue.save(a):
            staged += 1
    for dest in clips.values():
        ue.save(ue.load(dest))
    bounds = sk.get_imported_bounds()
    height_cm = 2.0 * float(bounds.box_extent.z)
    if missing:
        ctx.warn("character %s: clips not found in the GLB: %s" % (cid, missing))
    return {"status": "imported", "mesh": sk_path, "clips": clips, "missingClips": missing, "stagedSaved": staged,
            "modelHeightCm": height_cm,
            "heightInGameM": float(ch.get("heightInGame") or units.CHARACTER_DEFAULT_HEIGHT_M),
            "unusedAnimations": [a.get_name() for a in anims if paths.object_path_to_package(a.get_path_name())
                                 not in set(clips.values())]}


def build_lods(cid, ctx):
    """Rodin 2.5 replacements are 150,080 triangles (background residents): add reduced LODs with the engine's
    mesh reduction (SkeletalMeshEditorSubsystem.RegenerateLOD; editor-only, needs no GPU). Returns the triangle count
    of each LOD."""
    sk = ue.load(paths.character_mesh_path(cid))
    if sk is None:
        return {"status": "no mesh"}
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    if sub.get_lod_count(sk) >= 2:
        return {"status": "already has %d LODs" % sub.get_lod_count(sk), "lodVerts": [sub.get_num_verts(sk, i) for i in range(sub.get_lod_count(sk))]}
    ok = sub.regenerate_lod(sk, 4, True, False)
    counts = []
    try:
        n = sub.get_lod_count(sk)
        for i in range(n):
            counts.append(sub.get_num_verts(sk, i))
    except Exception as e:  # noqa: BLE001
        counts = ["n/a: %s" % e]
    ue.save(sk)
    return {"status": "lods" if ok else "regenerate_lod returned false", "lodVerts": counts}


def run(ctx, opts, scene=None):
    if not paths.CHARACTERS_JSON.exists():
        ctx.error("characters.json not found: %s" % paths.CHARACTERS_JSON)
        return {"counts": {"failed": 1}}
    chars = load_characters()
    if opts.limit:
        chars = chars[:opts.limit]
    report, counts = {}, {"imported": 0, "skipped": 0, "failed": 0}
    for ch in chars:
        try:
            r = import_character(ch, ctx, opts.force)
            if ch["id"].startswith("rodin_"):
                r["lods"] = build_lods(ch["id"], ctx)
                ctx.info("character %s LODs: %s" % (ch["id"], r["lods"]))
            report[ch["id"]] = r
            counts[r["status"]] += 1
        except Exception as e:
            report[ch["id"]] = {"status": "failed", "error": str(e)}
            counts["failed"] += 1
            ctx.error("character %s failed" % ch.get("id"), e)
        ue.gc()
    ctx.write_json("characters-report.json", {"counts": counts, "characters": report})
    ctx.info("characters: %s" % counts)
    return {"counts": counts}
