"""Step `textures`: scene.json textures[] -> /Game/Ashfall/Ported/Textures/T_<key>, plus the generated defaults.

sRGB / normal-map / compression come from scene.texture_settings (table flags corrected by how materials use the
texture). Unity and glTF normal maps are +Y (OpenGL); Unreal expects -Y, so normal maps get flip_green_channel.
"""
import unreal

from . import look, paths, pngdefaults, scene as S, ue, units

_COMPRESSION = {
    "default": ("TC_DEFAULT",),
    "normal": ("TC_NORMALMAP",),
    "masks": ("TC_MASKS",),
}
_LOD_GROUP = {
    "default": ("TEXTUREGROUP_WORLD",),
    "normal": ("TEXTUREGROUP_WORLD_NORMAL_MAP",),
    "masks": ("TEXTUREGROUP_WORLD_SPECULAR", "TEXTUREGROUP_WORLD"),
}


def apply_settings(tex, settings, ctx):
    comp = settings["compression"]
    tex.set_editor_property("srgb", bool(settings["srgb"]))
    tex.set_editor_property("compression_settings", ue.enum_value("TextureCompressionSettings", *_COMPRESSION[comp]))
    ue.try_set(tex, "flip_green_channel", bool(settings.get("flip_green")), ctx)
    try:
        tex.set_editor_property("lod_group", ue.enum_value("TextureGroup", *_LOD_GROUP[comp]))
    except AttributeError as e:
        ctx.warn("lod_group: %s" % e)


def import_texture(src, dest, settings, ctx):
    objs = ue.import_file(src, dest)
    tex = next((o for o in objs if isinstance(o, unreal.Texture)), None)
    if tex is None:
        raise RuntimeError("no Texture produced from %s" % src)
    if paths.object_path_to_package(tex.get_path_name()) != dest:
        raise RuntimeError("texture landed at %s, expected %s" % (tex.get_path_name(), dest))
    apply_settings(tex, settings, ctx)
    ue.save(tex)
    return tex


def ensure_defaults(ctx, force=False):
    """Import the generated solid-colour defaults (needed by the masters). Returns {name: package path}."""
    files = pngdefaults.write_defaults(paths.STATE / "defaults")
    out = {}
    for name, (png, settings) in files.items():
        dest = "%s/%s" % (paths.DEFAULT_TEXTURES, name)
        if force or not ue.exists(dest) or not paths.is_newer_than(dest, png):
            import_texture(png, dest, dict(settings, role="default"), ctx)
        out[name] = dest
    return out


def wanted_texture_keys(scene, only_slice):
    if not only_slice:
        return [t["key"] for t in scene["textures"]]
    used_mats = set(S.used_material_keys(scene, True))
    keys = []
    for m in scene["materials"]:
        if m["key"] in used_mats:
            pbr = m.get("pbr") or {}
            keys += [pbr.get(s) for s in ("baseColorTex", "normalTex", "metallicTex", "roughnessTex", "occlusionTex",
                                          "emissiveTex") if pbr.get(s)]
            keys += list(look.raw_texture_keys(m))   # look masters and decals (raw Unity slots)
    keys += [l["cookie"] for l in scene["lights"] if l.get("cookie")]
    return list(dict.fromkeys(keys))


def run(ctx, opts, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    ensure_defaults(ctx, opts.force)
    roles = S.texture_roles(scene)
    textures = S.index(scene, "textures")
    keys = [k for k in wanted_texture_keys(scene, opts.only_slice) if k in textures]
    if opts.limit:
        keys = keys[:opts.limit]
    report = {}
    counts = {"imported": 0, "skipped": 0, "failed": 0, "conflicts": 0, "unsupported": 0}
    for i, key in enumerate(keys):
        rec = textures[key]
        dest = paths.texture_path(key)
        settings = S.texture_settings(rec, roles.get(key))
        entry = report.setdefault(key, {"dest": dest, "settings": settings})
        if settings["conflict"]:
            counts["conflicts"] += 1
            ctx.warn("texture %s used as %s; imported as %s" % (key, sorted(roles.get(key, ())), settings["role"]))
        why = S.texture_skip_reason(rec)
        if why:
            entry.update(status="unsupported", error=why)
            counts["unsupported"] += 1
            ctx.warn("TEXTURE SKIPPED %s: %s" % (key, why))
            continue
        src = paths.repo_file(rec["file"])
        if not src.exists():
            entry.update(status="failed", error="source missing: %s" % src)
            counts["failed"] += 1
            ctx.error("texture %s source missing: %s" % (key, src))
            continue
        if not opts.force and ue.exists(dest) and paths.is_newer_than(dest, src):
            entry["status"] = "skipped"
            counts["skipped"] += 1
            continue
        try:
            ue.unload([import_texture(src, dest, settings, ctx)])
            entry["status"] = "imported"
            counts["imported"] += 1
        except Exception as e:
            entry.update(status="failed", error=str(e))
            counts["failed"] += 1
            ctx.error("texture %s import failed" % key, e)
        if (i + 1) % units.MESH_BATCH_SIZE == 0:
            ue.gc()
            ctx.write_json("textures-report.json", {"counts": counts, "textures": report})
    ue.gc()
    # World port: Berms ground layer arrays, cut into one texture per layer (ground.py).
    from . import ground
    for key, arr, i, role in ([] if opts.limit else ground.derived_textures(scene)):
        dest = paths.texture_path(key)
        settings = S.texture_settings({}, {role})
        entry = report.setdefault(key, {"dest": dest, "settings": settings, "derivedFrom": arr["key"], "layer": i})
        try:
            src = ground.split_layer(arr, i)
            if not opts.force and ue.exists(dest) and paths.is_newer_than(dest, src):
                entry["status"] = "skipped"
                counts["skipped"] += 1
                continue
            ue.unload([import_texture(src, dest, settings, ctx)])
            entry["status"] = "imported"
            counts["imported"] += 1
        except Exception as e:
            entry.update(status="failed", error=str(e))
            counts["failed"] += 1
            ctx.error("derived texture %s failed" % key, e)
    ue.gc()
    ctx.write_json("textures-report.json", {"counts": counts, "textures": report})
    ctx.info("textures: %s" % counts)
    return {"counts": counts}
