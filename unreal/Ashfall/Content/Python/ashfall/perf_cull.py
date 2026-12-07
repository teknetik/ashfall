"""Step `perf-cull`: Light & small-prop draw-distance culling on L_Ward.umap (Wave 4 Point 4).

Invoked by run_pass.py via:
  run(ctx, opts, scene=None)

Supports ASHFALL_PERF_AUDIT_ONLY=1 to inspect L_Ward.umap without modifying or saving the level.
"""
import math
import os
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths  # noqa: E402
from ashfall.editor_helpers import actor_tags as _actor_tags  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 syntax/unit check
    unreal = None
    ue = None


# Interior / studio light label prefixes (closed/covered booths, shops, shelters, benches)
INTERIOR_LIGHT_PREFIXES = (
    "LIGHT Basic General/",
    "LIGHT Salvage shop interior/",
    "LIGHT Repairs armoury interior/",
    "LIGHT Field Supply interior/",
    "LIGHT Ward home/",
    "LIGHT East repair court/",
    "LIGHT Steady Hands bench light/",
    "LIGHT Seed court/Potting",
    "LIGHT Seed Court/Potting",
    "LIGHT Outer Berms/West Gate outpost/Practical lights/Post interior",
    "LIGHT Character preview/",
)

# Major avenue / landmark / hero lights that remain visible across a district
MAJOR_LIGHT_KEYWORDS = (
    "avenue",
    "gate",
    "sign",
    "beacon",
    "tower",
    "landmark",
    "central",
    "plaza",
    "square",
    "flood",
    "highmast",
    "searchlight",
    "derrick",
    "relay",
)

# Light draw-distance tiers (Unreal cm): (MaxDrawDistance, MaxDistanceFadeRange, MaxAttenuationRadius)
TIER_INTERIOR = (2400.0, 600.0, 900.0)
TIER_MINOR_STREET = (5500.0, 1200.0, 1200.0)
TIER_MAJOR_LANDMARK = (8500.0, 1500.0, 1500.0)

# Small-prop culling thresholds (bounds max full extent in cm)
SMALL_PROP_MAX_BOUNDS_CM = 120.0
TINY_PROP_MAX_BOUNDS_CM = 55.0
TINY_SHADOW_OFF_CM = 40.0
TINY_PROP_CULL_CM = 6000.0
SMALL_PROP_CULL_CM = 8500.0

# Never cull hero landmarks, signs, lamp fixtures, vehicles, colliders, or interactive gameplay props.
# Buildings/roads/terrain/walls/towers are >= 120 cm anyway; keeping this list focused ensures
# < 120 cm clutter inside district/building containers is still culled cleanly.
PROTECTED_MESH_KEYWORDS = (
    "landmark",
    "collider",
    "col ",
    "sign",
    "lamp",
    "lantern",
    "fixture",
    "vehicle",
    "mule",
    "hauler",
    "door",
    "bench",
    "salvage",
    "terminal",
    "relay",
)


def classify_light(label, tags, cast_shadows=False):
    """Return (tier_name, max_draw_distance_cm, fade_range_cm, max_atten_cm) for a local light."""
    lbl = label or ""
    lbl_low = lbl.lower()
    tag_lows = [str(t).lower() for t in (tags or ())]

    if lbl.startswith(INTERIOR_LIGHT_PREFIXES) or any("interior" in t or "look2.room" in t for t in tag_lows):
        return "interior", TIER_INTERIOR[0], TIER_INTERIOR[1], TIER_INTERIOR[2]

    if any(k in lbl_low for k in MAJOR_LIGHT_KEYWORDS):
        return "major_landmark", TIER_MAJOR_LANDMARK[0], TIER_MAJOR_LANDMARK[1], TIER_MAJOR_LANDMARK[2]

    return "minor_street", TIER_MINOR_STREET[0], TIER_MINOR_STREET[1], TIER_MINOR_STREET[2]


def classify_prop_cull_distance(bounds_extent_cm, label="", mesh_name="", tags=(), is_collider=False, hidden_in_game=False):
    """Return DesiredMaxDrawDistance (cm) for a small static prop, or None if it should remain unculled."""
    if is_collider or hidden_in_game:
        return None
    if bounds_extent_cm <= 0.0 or bounds_extent_cm >= SMALL_PROP_MAX_BOUNDS_CM:
        return None
    haystack = " ".join([label or "", mesh_name or ""] + [str(t) for t in (tags or ())]).lower()
    if any(k in haystack for k in PROTECTED_MESH_KEYWORDS):
        return None
    if bounds_extent_cm < TINY_PROP_MAX_BOUNDS_CM:
        return TINY_PROP_CULL_CM
    return SMALL_PROP_CULL_CM


def _local_light_components(actor):
    # Use LocalLightComponent once per actor to avoid PointLight/SpotLight inheritance duplicates.
    return list(actor.get_components_by_class(unreal.LocalLightComponent) or [])


def _is_static_prop_actor(actor):
    """Only plain Actor ISM containers and StaticMeshActors are eligible for small-prop culling."""
    if isinstance(actor, unreal.StaticMeshActor):
        return True
    return actor.get_class().get_name() == "Actor"


def _component_max_extent_cm(comp, sm):
    bounds = sm.get_bounds()
    ext = bounds.box_extent
    if isinstance(comp, unreal.InstancedStaticMeshComponent):
        n_inst = int(comp.get_instance_count())
        if n_inst > 0:
            sx, sy, sz = 0.0, 0.0, 0.0
            for idx in range(n_inst):
                it = comp.get_instance_transform(idx, True)
                sx = max(sx, abs(float(it.scale3d.x)))
                sy = max(sy, abs(float(it.scale3d.y)))
                sz = max(sz, abs(float(it.scale3d.z)))
            return 2.0 * max(float(ext.x) * sx, float(ext.y) * sy, float(ext.z) * sz)
    wt = comp.get_world_transform() if hasattr(comp, "get_world_transform") else None
    scale = wt.scale3d if wt is not None else unreal.Vector(1.0, 1.0, 1.0)
    return 2.0 * max(
        abs(float(ext.x) * float(scale.x)),
        abs(float(ext.y) * float(scale.y)),
        abs(float(ext.z) * float(scale.z)),
    )


def _camera_locations():
    cams = {}
    for a in ue.all_actors():
        if isinstance(a, unreal.CameraActor):
            lbl = str(a.get_actor_label())
            if lbl in ("cam_gate", "cam_avenue", "cam_hill", "cam_bv_long_gate", "cam_bv_scrapper_waystation", "cam_nextlevel_reaper_den"):
                loc = a.get_actor_location()
                cams[lbl] = [round(float(loc.x), 1), round(float(loc.y), 1), round(float(loc.z), 1)]
    return cams


def audit_level(ctx):
    """Collect a read-only inventory of lights, static meshes, ISMs, and key cameras in L_Ward."""
    actors = ue.all_actors()
    cams = _camera_locations()
    hill = cams.get("cam_hill")

    light_types = Counter()
    tier_counts = Counter()
    shadow_lights = []
    oversized_atten = []

    for a in actors:
        lbl = str(a.get_actor_label())
        tags = _actor_tags(a)
        for comp in _local_light_components(a):
            cname = type(comp).__name__
            light_types[cname] += 1
            cast_sh = bool(comp.get_editor_property("cast_shadows"))
            atten = float(comp.get_editor_property("attenuation_radius"))
            mdd = float(comp.get_editor_property("max_draw_distance"))
            loc = comp.get_world_transform().translation if hasattr(comp, "get_world_transform") else a.get_actor_location()
            dist_hill = round(math.dist((loc.x, loc.y, loc.z), hill), 1) if hill is not None else None
            tier, _, _, max_atten = classify_light(lbl, tags, cast_sh)
            tier_counts[tier] += 1
            if cast_sh:
                shadow_lights.append({
                    "label": lbl,
                    "class": cname,
                    "tier": tier,
                    "attenuation_cm": round(atten, 1),
                    "max_draw_distance": round(mdd, 1),
                    "dist_cam_hill_cm": dist_hill,
                })
            if atten > max_atten:
                oversized_atten.append({"label": lbl, "attenuation_cm": round(atten, 1), "cap_cm": max_atten, "tier": tier})

    smc_total = 0
    ism_total = 0
    ism_instances_total = 0
    size_buckets = Counter()

    for a in actors:
        if bool(a.get_editor_property("hidden")):
            continue
        for comp in (a.get_components_by_class(unreal.StaticMeshComponent) or []):
            if bool(comp.get_editor_property("hidden_in_game")):
                continue
            sm = comp.get_editor_property("static_mesh")
            if sm is None:
                continue
            is_ism = isinstance(comp, unreal.InstancedStaticMeshComponent)
            n_inst = int(comp.get_instance_count()) if is_ism else 1
            if is_ism:
                ism_total += 1
                ism_instances_total += n_inst
            else:
                smc_total += 1
            full_max = _component_max_extent_cm(comp, sm)
            if full_max < TINY_PROP_MAX_BOUNDS_CM:
                size_buckets["<55cm"] += n_inst
            elif full_max < SMALL_PROP_MAX_BOUNDS_CM:
                size_buckets["55-120cm"] += n_inst
            elif full_max < 300.0:
                size_buckets["120-300cm"] += n_inst
            else:
                size_buckets[">=300cm"] += n_inst

    report = {
        "total_actors": len(actors),
        "cameras": cams,
        "local_lights_total": sum(light_types.values()),
        "light_types": dict(light_types),
        "light_tiers": dict(tier_counts),
        "shadow_casting_lights": shadow_lights,
        "oversized_attenuation": oversized_atten,
        "visible_static_mesh_components": smc_total,
        "visible_ism_components": ism_total,
        "visible_ism_instances": ism_instances_total,
        "mesh_size_buckets_instances": dict(size_buckets),
    }
    ctx.write_json("perf-cull-audit.json", report)
    ctx.info(
        "perf-cull audit: actors=%d local_lights=%d shadow=%d tiers=%s smc=%d ism=%d (%d inst) buckets=%s"
        % (
            len(actors),
            sum(light_types.values()),
            len(shadow_lights),
            dict(tier_counts),
            smc_total,
            ism_total,
            ism_instances_total,
            dict(size_buckets),
        )
    )
    return report


def apply_culling(ctx):
    """Apply light & small-prop draw-distance culling on L_Ward.umap."""
    actors = ue.all_actors()

    light_stats = Counter()
    shadows_disabled = 0
    atten_tuned = 0
    shadow_kept = []

    for a in actors:
        lbl = str(a.get_actor_label())
        tags = _actor_tags(a)
        comps = _local_light_components(a)
        if not comps:
            continue
        for comp in comps:
            cast_sh = bool(comp.get_editor_property("cast_shadows"))
            tier, mdd, fade, max_atten = classify_light(lbl, tags, cast_sh)
            comp.set_max_draw_distance(float(mdd))
            comp.set_max_distance_fade_range(float(fade))
            light_stats[tier] += 1

            # Ensure minor local lights & preview studio lights keep CastShadows = False
            if cast_sh and tier != "major_landmark":
                comp.set_cast_shadows(False)
                shadows_disabled += 1
            elif cast_sh:
                shadow_kept.append(lbl)

            # Tune oversized attenuation radii
            atten = float(comp.get_editor_property("attenuation_radius"))
            if atten > max_atten:
                comp.set_attenuation_radius(float(max_atten))
                atten_tuned += 1

            a.modify()

    prop_stats = Counter()
    prop_instances = Counter()
    prop_shadows_off = 0
    protected_skipped = 0

    for a in actors:
        if not _is_static_prop_actor(a):
            continue
        if bool(a.get_editor_property("hidden")):
            continue
        lbl = str(a.get_actor_label())
        tags = _actor_tags(a)
        is_collider = a.actor_has_tag("collider.mesh") or lbl.startswith("COL ")
        for comp in (a.get_components_by_class(unreal.StaticMeshComponent) or []):
            hidden_in_game = bool(comp.get_editor_property("hidden_in_game"))
            sm = comp.get_editor_property("static_mesh")
            if sm is None:
                continue
            full_max = _component_max_extent_cm(comp, sm)
            cull_dist = classify_prop_cull_distance(
                full_max,
                label=lbl,
                mesh_name=str(sm.get_name()),
                tags=tags,
                is_collider=is_collider,
                hidden_in_game=hidden_in_game,
            )
            if cull_dist is None:
                if not is_collider and not hidden_in_game and full_max < SMALL_PROP_MAX_BOUNDS_CM:
                    protected_skipped += 1
                continue

            comp.set_cull_distance(float(cull_dist))
            if full_max < TINY_SHADOW_OFF_CM and bool(comp.get_editor_property("cast_shadow")):
                comp.set_cast_shadow(False)
                prop_shadows_off += 1
            if isinstance(comp, unreal.InstancedStaticMeshComponent):
                n_inst = int(comp.get_instance_count())
                comp.set_cull_distances(int(cull_dist * 0.85), int(cull_dist))
                prop_stats["ism_%d" % int(cull_dist)] += 1
                prop_instances["ism_%d" % int(cull_dist)] += n_inst
            else:
                prop_stats["smc_%d" % int(cull_dist)] += 1
                prop_instances["smc_%d" % int(cull_dist)] += 1
            a.modify()

    result = {
        "lights_configured": dict(light_stats),
        "lights_total": sum(light_stats.values()),
        "minor_shadows_disabled": shadows_disabled,
        "shadow_lights_kept": shadow_kept,
        "attenuation_tuned": atten_tuned,
        "props_culled_components": dict(prop_stats),
        "props_culled_instances": dict(prop_instances),
        "props_culled_total_instances": sum(prop_instances.values()),
        "tiny_prop_shadows_disabled": prop_shadows_off,
        "small_protected_skipped": protected_skipped,
    }
    ctx.info(
        "perf-cull applied: lights=%d (%s) shadows_disabled=%d shadow_kept=%d atten_tuned=%d props=%d instances (%s) protected_skipped=%d"
        % (
            result["lights_total"],
            result["lights_configured"],
            shadows_disabled,
            len(shadow_kept),
            atten_tuned,
            result["props_culled_total_instances"],
            result["props_culled_instances"],
            protected_skipped,
        )
    )
    return result


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("perf_cull.run requires Unreal Editor Python environment")

    ue.open_or_create_level(paths.MAP_WARD)
    audit = audit_level(ctx)
    if os.environ.get("ASHFALL_PERF_AUDIT_ONLY") == "1":
        ctx.info("perf-cull: ASHFALL_PERF_AUDIT_ONLY=1; exiting without modifying L_Ward.umap")
        return audit

    applied = apply_culling(ctx)
    ue.save_level()
    ue.gc()
    report = {"audit": audit, "applied": applied}
    ctx.write_json("perf-cull-report.json", report)
    return report
