"""Step `look` (1 Dec 2026): apply the look-pass tuning to L_Ward without re-placing the scene.

- AAshfallDayCycle: the Unity-to-Unreal factors (look.DAY_CYCLE_TUNING) and atmosphere/fog component settings.
- One unbound PostProcessVolume tagged `ashfall.imported` + `ashfall.look` (exposure method and tone).
- Decals: per-decal instances for Unity atlas cells and angle fade (look.decal_variant) and the DecalColor that
  carries the projection axis and fade factor (look.decal_color).
place_scene calls apply_all() after placing, so a full re-import keeps the same result.
"""
import unreal

from . import look, paths, scene as S, ue

LOOK_TAG = "ashfall.look"
DECAL_VARIANTS = paths.MATERIALS + "/Decals"


def _set(obj, name, value, ctx):
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], str):
        value = ue.enum_value(*value)
    elif isinstance(value, tuple) and len(value) == 4 and name.startswith("color_"):
        value = unreal.Vector4(*[float(x) for x in value])
    return ue.try_set(obj, name, value, ctx)


def day_cycle_actor():
    for a in ue.all_actors():
        if a.get_class().get_name() == "AshfallDayCycle":
            return a
    return None


def apply_day_cycle(ctx):
    a = day_cycle_actor()
    if a is None:
        ctx.warn("look: no AshfallDayCycle in L_Ward; tuning not applied")
        return None
    applied = {}
    for k, v in look.DAY_CYCLE_TUNING.items():
        prop = "".join("_" + c.lower() if c.isupper() else c for c in k).lstrip("_")
        if _set(a, prop, float(v), ctx):
            applied[k] = v
    atmo = a.get_editor_property("sky_atmosphere")
    for k, v in look.ATMOSPHERE.items():
        if isinstance(v, (list, tuple)) and len(v) in (3, 4):
            v = unreal.LinearColor(*(list(v) + [1.0])[:4])
        _set(atmo, k, v, ctx)
    moon = a.get_editor_property("moon")
    for k, v in look.MOON.items():
        if isinstance(v, (list, tuple)) and len(v) == 4:
            v = unreal.LinearColor(*v)
        _set(moon, k, v, ctx)
    fog = a.get_editor_property("height_fog")
    for k, v in look.HEIGHT_FOG.items():
        if isinstance(v, (list, tuple)) and len(v) in (3, 4):
            v = unreal.LinearColor(*(list(v) + [1.0])[:4])
        _set(fog, k, v, ctx)
    ctx.info("look: day cycle tuning %s" % applied)
    return a


def ensure_post_process(ctx):
    vol = None
    for a in ue.all_actors():
        if isinstance(a, unreal.PostProcessVolume) and a.actor_has_tag(LOOK_TAG):
            vol = a
            break
    if vol is None:
        vol = ue.spawn(unreal.PostProcessVolume, "Ashfall look post process", tags=(LOOK_TAG,), folder="Ashfall/Game")
    vol.set_editor_property("unbound", True)
    vol.set_editor_property("priority", 1.0)
    settings = vol.get_editor_property("settings")
    for k, v in look.POST_PROCESS.items():
        if _set(settings, k, v, ctx):
            ue.try_set(settings, "override_" + k, True, ctx)
    vol.set_editor_property("settings", settings)
    return vol


def _variant_mi(base_key, variant, vectors, cache, ctx):
    path = "%s/%s_%s" % (DECAL_VARIANTS, paths.asset_name("MI", base_key), variant)
    if path in cache:
        return cache[path]
    parent = ue.load(paths.material_instance_path(base_key))
    if parent is None:
        cache[path] = None
        return None
    mi = ue.create_asset(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    lib = ue.mel()
    lib.set_material_instance_parent(mi, parent)
    for k, v in vectors.items():
        lib.set_material_instance_vector_parameter_value(mi, unreal.Name(k), unreal.LinearColor(*[float(x) for x in v]))
    lib.update_material_instance(mi)
    ue.save(mi)
    cache[path] = mi
    return mi


def apply_decals(ctx, scene):
    by_path = {}
    for d in scene.get("decals", []):
        by_path[d["path"]] = d
    cache, counts = {}, {"decals": 0, "variants": 0, "missing": 0}
    for a in ue.all_actors():
        if not isinstance(a, unreal.DecalActor) or not a.actor_has_tag(ue.IMPORTED_TAG):
            continue
        label = str(a.get_actor_label())
        d = by_path.get(label[len("DECAL "):]) if label.startswith("DECAL ") else None
        if d is None:
            counts["missing"] += 1
            continue
        comp = ue.component(a, unreal.DecalComponent)
        variant, vectors = look.decal_variant(d)
        if variant:
            mi = _variant_mi(d["material"], variant, vectors, cache, ctx)
            if mi is not None:
                comp.set_decal_material(mi)
                counts["variants"] += 1
        f = comp.get_forward_vector()
        comp.set_decal_color(unreal.LinearColor(*look.decal_color(d, (f.x, f.y, f.z))))
        counts["decals"] += 1
    ctx.info("look: decals %s, %d variant instances" % (counts, len([v for v in cache.values() if v])))
    return counts


def apply_nanite(ctx, scene):
    """Bring existing slice meshes in line with scene.nanite_decision (look pass rules: no Nanite with translucent
    materials, Nanite for large opaque low-poly surfaces). Only meshes whose setting differs are touched."""
    mats = S.index(scene, "materials")
    usage = S.mesh_material_usage(scene)
    meshes = S.index(scene, "meshes")
    stats = S.mesh_instance_stats(scene)
    changed = []
    for key in sorted(stats):
        rec = meshes.get(key)
        if not rec or not rec.get("file"):
            continue
        want, why = S.nanite_decision(rec, [mats[m] for m in usage.get(key, ()) if m in mats], stats.get(key))
        sm = ue.load(paths.mesh_path(key))
        if sm is None:
            continue
        ns = sm.get_editor_property("nanite_settings")
        if bool(ns.get_editor_property("enabled")) == bool(want):
            continue
        ns.set_editor_property("enabled", bool(want))
        sm.set_editor_property("nanite_settings", ns)
        ue.save(sm)
        changed.append((key, want, why))
    ctx.info("look: Nanite changed on %d meshes (%d on, %d off)" % (
        len(changed), sum(1 for c in changed if c[1]), sum(1 for c in changed if not c[1])))
    ctx.write_json("nanite-changes.json", changed)
    return changed


def apply_all(ctx, scene):
    apply_day_cycle(ctx)
    ensure_post_process(ctx)
    return apply_decals(ctx, scene)


def run(ctx, opts, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    apply_nanite(ctx, scene)
    ue.open_or_create_level(paths.MAP_WARD)
    counts = apply_all(ctx, scene)
    ue.save_level()
    return {"decals": counts}
