"""Step `world-optimize`: District tagging & non-destructive ISM consolidation on L_Ward.umap.

Supports ASHFALL_WORLD_OPT_AUDIT_ONLY=1 to inspect L_Ward.umap without modifying or saving.
"""
import math
import os
import sys
from collections import Counter, defaultdict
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
except ImportError:
    unreal = None
    ue = None


ISM_CONSOLIDATION_CELL_CM = 4800.0  # 48 m spatial buckets keep bounds VSM-friendly

EXCLUDED_LABEL_KEYWORDS = (
    "collider",
    "col ",
    "col_",
    "door",
    "bench",
    "salvage",
    "burn",
    "vehicle",
    "mule",
    "hauler",
    "terminal",
    "relay",
    "sign",
    "lamp",
    "lantern",
    "fixture",
    "circuit",
    "interact",
    "nav",
    "trigger",
    "zone",
    "spawn",
    "npc",
    "person",
    "droid",
    "pip",
    "waypoint",
    "cairn",
    "slate",
    "cache",
    "warden",
    "freight",
    "lattice",
    "home",
    "locker",
    "bunk",
    "counter",
)

EXCLUDED_TAG_PREFIXES = (
    "collider.",
    "interact.",
    "look2.",
    "nav.",
    "combat.",
    "bench.",
    "vehicle.",
    "ashfall.protected",
)


def classify_district(label: str, tags, x_cm: float, y_cm: float) -> str:
    """Classify a level actor into one of Ashfall's 6 World Partition districts."""
    hay = ((label or "") + " " + " ".join(str(t) for t in (tags or ()))).lower()
    if any(k in hay for k in ("berms", "outpost", "bloomworks", "cinderline", "reaper", "waystation", "west gate", "long gate")):
        return "OuterBerms"
    if any(k in hay for k in ("freight", "depot", "yard", "loading", "haul")):
        return "Freight"
    if any(k in hay for k in ("works", "armoury", "repair", "smithy", "forge", "brann", "torr")):
        return "Works"
    if any(k in hay for k in ("grower", "seed", "cistern", "pump", "garden", "hydro")):
        return "Growers"
    if any(k in hay for k in ("karaveen", "market", "bazaar", "avenue")):
        return "Karaveen"
    # Spatial fallback: West of West Gate (~X < -5500 cm in Unreal or outside inner city radius > 11000 cm)
    if abs(x_cm) > 10500.0 or abs(y_cm) > 10500.0:
        return "OuterBerms"
    return "Core"


def is_actor_eligible_for_ism_merge(label: str, class_name: str, tags, hidden: bool) -> bool:
    """Only plain static container Actors / StaticMeshActors without gameplay/protected markers can merge ISMs."""
    if hidden:
        return False
    if class_name not in ("Actor", "StaticMeshActor"):
        return False
    lbl_low = (label or "").lower()
    if lbl_low.startswith("ashfall_ism_batch_") or lbl_low.startswith("col ") or lbl_low.startswith("col_"):
        return False
    if any(k in lbl_low for k in EXCLUDED_LABEL_KEYWORDS):
        return False
    for t in (tags or ()):
        tl = str(t).lower()
        if any(tl.startswith(p) for p in EXCLUDED_TAG_PREFIXES):
            return False
        if any(k in tl for k in ("collider", "interact", "vehicle", "bench", "salvage", "burn", "door")):
            return False
    return True


def is_ism_safe_for_vsm_merge(is_nanite: bool, cast_shadow: bool) -> bool:
    """Shadow-casting non-Nanite ISMs must keep tight bounds to avoid VSM Non-Nanite Marking overflow."""
    return bool(is_nanite) or not bool(cast_shadow)


def _is_static_mesh_nanite(sm) -> bool:
    try:
        ns = sm.get_editor_property("nanite_settings")
        return bool(ns.get_editor_property("enabled"))
    except Exception:
        return False


def make_ism_batch_key(
    district: str,
    x_cm: float,
    y_cm: float,
    mesh_path: str,
    mat_paths: tuple,
    cast_shadow: bool,
    affect_df: bool,
    coll_enabled: str,
    coll_profile: str,
    start_cull: float,
    end_cull: float,
    lighting_channels: tuple,
):
    cx = int(math.floor(x_cm / ISM_CONSOLIDATION_CELL_CM))
    cy = int(math.floor(y_cm / ISM_CONSOLIDATION_CELL_CM))
    return (
        district,
        cx,
        cy,
        mesh_path,
        tuple(mat_paths),
        bool(cast_shadow),
        bool(affect_df),
        str(coll_enabled),
        str(coll_profile),
        round(float(start_cull), 1),
        round(float(end_cull), 1),
        tuple(bool(c) for c in lighting_channels),
    )


def _count_total_ism_instances(actors) -> tuple[int, int]:
    comp_count = 0
    inst_count = 0
    for a in actors:
        for comp in (a.get_components_by_class(unreal.InstancedStaticMeshComponent) or []):
            comp_count += 1
            inst_count += int(comp.get_instance_count())
    return comp_count, inst_count


def _lighting_channels_tuple(comp) -> tuple[bool, bool, bool]:
    try:
        lc = comp.get_editor_property("lighting_channels")
        return (
            bool(lc.get_editor_property("channel0")),
            bool(lc.get_editor_property("channel1")),
            bool(lc.get_editor_property("channel2")),
        )
    except Exception:
        return (True, False, False)


def _set_lighting_channels(comp, ch_tuple):
    try:
        lc = unreal.LightingChannels()
        lc.set_editor_property("channel0", bool(ch_tuple[0]))
        lc.set_editor_property("channel1", bool(ch_tuple[1]))
        lc.set_editor_property("channel2", bool(ch_tuple[2]))
        comp.set_editor_property("lighting_channels", lc)
    except Exception:
        pass


def _remove_ism_components(actor, comps):
    comp_set = set(comps)
    for c in comps:
        try:
            c.clear_instances()
        except Exception:
            pass
    try:
        sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        raw = sds.k2_gather_subobject_data_for_instance(actor)
        handles = list(raw[0] if isinstance(raw, tuple) else raw)
        actor_h = None
        comp_handles = []
        for h in handles:
            d = ue.first_value(lib.get_data(h))
            if lib.is_actor(d):
                actor_h = h
            if lib.get_object(d, False) in comp_set:
                comp_handles.append(h)
        if actor_h is not None and comp_handles:
            deleted = int(sds.k2_delete_subobjects_from_instance(actor_h, comp_handles))
            if deleted == len(comp_handles):
                return
    except Exception:
        pass
    for c in comps:
        c.destroy_component(c)


def audit_level(ctx):
    actors = ue.all_actors()
    ism_comps, ism_insts = _count_total_ism_instances(actors)
    district_counts = Counter()
    eligible_isms = 0
    for a in actors:
        lbl = str(a.get_actor_label())
        tags = _actor_tags(a)
        loc = a.get_actor_location()
        dist = classify_district(lbl, tags, float(loc.x), float(loc.y))
        district_counts[dist] += 1
        cname = a.get_class().get_name()
        if is_actor_eligible_for_ism_merge(lbl, cname, tags, bool(a.get_editor_property("hidden"))):
            for comp in (a.get_components_by_class(unreal.InstancedStaticMeshComponent) or []):
                sm = comp.get_editor_property("static_mesh")
                if not bool(comp.get_editor_property("hidden_in_game")) and sm is not None and int(comp.get_instance_count()) > 0:
                    if is_ism_safe_for_vsm_merge(_is_static_mesh_nanite(sm), bool(comp.get_editor_property("cast_shadow"))):
                        eligible_isms += 1
    report = {
        "total_actors": len(actors),
        "ism_components": ism_comps,
        "ism_instances": ism_insts,
        "eligible_ism_components": eligible_isms,
        "district_actor_counts": dict(district_counts),
    }
    ctx.write_json("world-optimize-audit.json", report)
    ctx.info("world-optimize audit: actors=%d ism=%d (%d inst) eligible=%d districts=%s" % (
        len(actors), ism_comps, ism_insts, eligible_isms, dict(district_counts)
    ))
    return report


def apply_optimization(ctx):
    actors = ue.all_actors()
    before_comps, before_insts = _count_total_ism_instances(actors)

    # 1. Additive district tagging (World Partition Data Layer preparation)
    tagged_actors = 0
    for a in actors:
        cname = a.get_class().get_name()
        if cname not in ("Actor", "StaticMeshActor", "PointLight", "SpotLight", "RectLight", "DecalActor"):
            continue
        tags = _actor_tags(a)
        if any(t.startswith("Ashfall.District.") for t in tags):
            continue
        lbl = str(a.get_actor_label())
        loc = a.get_actor_location()
        dist = classify_district(lbl, tags, float(loc.x), float(loc.y))
        tags.append(f"Ashfall.District.{dist}")
        a.set_editor_property("tags", [unreal.Name(t) for t in tags])
        a.modify()
        tagged_actors += 1

    # 2. Group compatible static ISMs into 192m spatial buckets
    buckets = defaultdict(list)
    for a in actors:
        lbl = str(a.get_actor_label())
        cname = a.get_class().get_name()
        tags = _actor_tags(a)
        if not is_actor_eligible_for_ism_merge(lbl, cname, tags, bool(a.get_editor_property("hidden"))):
            continue
        attached = list(a.get_attached_actors() or []) if hasattr(a, "get_attached_actors") else []
        if attached:
            continue
        loc = a.get_actor_location()
        for comp in (a.get_components_by_class(unreal.InstancedStaticMeshComponent) or []):
            if bool(comp.get_editor_property("hidden_in_game")):
                continue
            sm = comp.get_editor_property("static_mesh")
            if sm is None:
                continue
            n_inst = int(comp.get_instance_count())
            if n_inst <= 0:
                continue
            cast_shadow = bool(comp.get_editor_property("cast_shadow"))
            if not is_ism_safe_for_vsm_merge(_is_static_mesh_nanite(sm), cast_shadow):
                continue
            # Ported ISM containers sit at (0,0,0), so bin by mean world-space instance position.
            sum_x, sum_y = 0.0, 0.0
            for idx in range(n_inst):
                it = comp.get_instance_transform(idx, True).translation
                sum_x += float(it.x)
                sum_y += float(it.y)
            cx_cm = sum_x / float(n_inst)
            cy_cm = sum_y / float(n_inst)
            dist = classify_district(lbl, tags, cx_cm, cy_cm)
            mats = []
            num_mats = int(comp.get_num_materials())
            for mi in range(num_mats):
                m = comp.get_material(mi)
                mats.append(str(m.get_path_name()) if m else "")
            start_cull = float(comp.get_editor_property("instance_start_cull_distance"))
            end_cull = float(comp.get_editor_property("instance_end_cull_distance"))
            key = make_ism_batch_key(
                dist,
                cx_cm,
                cy_cm,
                str(sm.get_path_name()),
                tuple(mats),
                cast_shadow,
                bool(comp.get_editor_property("affect_distance_field_lighting")),
                str(comp.get_collision_enabled()),
                str(comp.get_collision_profile_name()),
                start_cull,
                end_cull,
                _lighting_channels_tuple(comp),
            )
            buckets[key].append((a, comp, sm, mats))

    actor_subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    district_batches = {}
    groups_merged = 0
    comps_merged = 0
    insts_moved = 0
    actors_deleted = 0
    dirty_source_actors = defaultdict(list)

    def _get_batch_adder(dist_name):
        if dist_name in district_batches:
            return district_batches[dist_name]
        batch_actor = ue.spawn(
            unreal.Actor,
            f"Ashfall_ISM_Batch_{dist_name}",
            tags=(f"Ashfall.District.{dist_name}", "Ashfall.ISMBatch"),
            folder="Ashfall/ISMBatches",
        )
        adder = ue.ComponentAdder(batch_actor)
        root_comp = batch_actor.get_editor_property("root_component")
        if root_comp is not None:
            root_comp.set_mobility(unreal.ComponentMobility.STATIC)
        district_batches[dist_name] = (batch_actor, adder)
        return batch_actor, adder

    for key, entries in buckets.items():
        if len(entries) < 2:
            continue
        dist, cx, cy, mesh_path, mat_paths, cast_shadow, affect_df, coll_enabled_s, coll_profile_s, start_cull, end_cull, light_ch = key
        _, first_comp, sm, _ = entries[0]

        all_transforms = []
        for _, comp, _, _ in entries:
            n_inst = int(comp.get_instance_count())
            for idx in range(n_inst):
                all_transforms.append(comp.get_instance_transform(idx, True))

        if not all_transforms:
            continue

        batch_actor, adder = _get_batch_adder(dist)
        new_ism = adder.add(unreal.InstancedStaticMeshComponent, f"ISM_Batch_{groups_merged:04d}_{sm.get_name()}")
        new_ism.set_static_mesh(sm)
        for mi, mp in enumerate(mat_paths):
            if mp:
                mat_obj = unreal.load_object(None, mp)
                if mat_obj is not None:
                    new_ism.set_material(mi, mat_obj)
        new_ism.set_mobility(unreal.ComponentMobility.STATIC)
        new_ism.set_cast_shadow(bool(cast_shadow))
        new_ism.set_editor_property("affect_distance_field_lighting", bool(affect_df))
        ue.try_set(new_ism, "can_ever_affect_navigation", False, ctx)
        new_ism.set_collision_profile_name(first_comp.get_collision_profile_name())
        new_ism.set_collision_enabled(first_comp.get_collision_enabled())
        if end_cull > 0.0:
            new_ism.set_cull_distances(int(start_cull), int(end_cull))
            new_ism.set_cull_distance(float(end_cull))
        _set_lighting_channels(new_ism, light_ch)

        new_ism.add_instances(all_transforms, False, True)

        if int(new_ism.get_instance_count()) != len(all_transforms):
            raise RuntimeError(f"ISM batch count mismatch for {mesh_path}: {new_ism.get_instance_count()} != {len(all_transforms)}")

        batch_actor.modify()
        groups_merged += 1
        insts_moved += len(all_transforms)
        for src_actor, src_comp, _, _ in entries:
            dirty_source_actors[src_actor].append(src_comp)
            comps_merged += 1

    for src_actor, victim_comps in dirty_source_actors.items():
        _remove_ism_components(src_actor, victim_comps)
        src_actor.modify()

    # Remove source actors left completely empty (only DefaultSceneRoot or zero scene/mesh components)
    for src_actor in dirty_source_actors.keys():
        rem_meshes = list(src_actor.get_components_by_class(unreal.MeshComponent) or [])
        rem_lights = list(src_actor.get_components_by_class(unreal.LightComponentBase) or [])
        rem_other = list(src_actor.get_components_by_class(unreal.PrimitiveComponent) or [])
        if not rem_meshes and not rem_lights and not rem_other:
            actor_subsys.destroy_actor(src_actor)
            actors_deleted += 1

    after_actors = ue.all_actors()
    after_comps, after_insts = _count_total_ism_instances(after_actors)
    if after_insts != before_insts:
        raise RuntimeError(f"CRITICAL ISM instance count mismatch: before={before_insts} after={after_insts}")

    result = {
        "tagged_actors": tagged_actors,
        "ism_groups_merged": groups_merged,
        "ism_components_merged": comps_merged,
        "ism_instances_moved": insts_moved,
        "empty_actors_deleted": actors_deleted,
        "ism_components_before": before_comps,
        "ism_components_after": after_comps,
        "ism_instances_before": before_insts,
        "ism_instances_after": after_insts,
        "total_actors_after": len(after_actors),
    }
    ctx.info(
        "world-optimize applied: tagged=%d groups=%d isms %d->%d (-%d) instances=%d==%d deleted_empty=%d"
        % (
            tagged_actors,
            groups_merged,
            before_comps,
            after_comps,
            before_comps - after_comps,
            before_insts,
            after_insts,
            actors_deleted,
        )
    )
    return result


def run(ctx, opts, scene=None):
    if unreal is None:
        raise RuntimeError("world_optimize.run requires Unreal Editor Python environment")

    ue.open_or_create_level(paths.MAP_WARD)
    audit = audit_level(ctx)
    if os.environ.get("ASHFALL_WORLD_OPT_AUDIT_ONLY") == "1":
        ctx.info("world-optimize: ASHFALL_WORLD_OPT_AUDIT_ONLY=1; exiting without modifying L_Ward.umap")
        return audit

    applied = apply_optimization(ctx)
    ue.save_level()
    ue.gc()
    report = {"audit": audit, "applied": applied}
    ctx.write_json("world-optimize-report.json", report)
    return report
