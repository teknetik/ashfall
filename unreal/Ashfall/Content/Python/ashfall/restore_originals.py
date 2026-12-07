"""Step `restore-originals`: restore original level meshes/ISMs when replacements are toggled OFF in replacements.json.

Background:
  `replacements.py` previously hid original InstancedStaticMeshComponents when an asset was ON,
  without unhiding them if `replacements.json` later switched that asset to `on: false`.
  Subsequent optimization passes (`perf-cull`, `world-optimize`) may also have baked static
  meshes into `Ashfall_ISM_Batch_*` components whose hidden state persisted in `L_Ward.umap`.

This step inspects `replacements.json`, identifies all `on: false` replacement assets (including
`district_gate` arches `SM_4d2c0ea45293a92d5a365a98e0a32b54_5461320835613783329`), unhides any
matching hidden original ISM/StaticMesh components while leaving `shadowsOnly` interior meshes
(`cast_hidden_shadow == True`), `REPL *` actors, and `on: true` replacements untouched.
"""
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import paths, replacements_plan as P  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import ue  # noqa: E402
except ImportError:  # plain python3 unit tests
    unreal = None
    ue = None


# Known source static mesh package paths for OFF replacements that may have no REPL actors or
# whose source ISMs span a wide area (e.g. East Gate wall/arch assembly).
EXPLICIT_MESH_PACKAGES = {
    "district_gate": (
        paths.mesh_path("4d2c0ea45293a92d5a365a98e0a32b54_5461320835613783329"),
    ),
}

PROXIMITY_RADIUS_CM = 450.0


def split_replacement_states(config):
    """Return `(off_ids, on_ids)` lists from parsed replacements.json dict."""
    off_ids = sorted(k for k, v in config.items() if isinstance(v, dict) and not bool(v.get("on", False)))
    on_ids = sorted(k for k, v in config.items() if isinstance(v, dict) and bool(v.get("on", False)))
    return off_ids, on_ids


def filter_off_ids_for_hero_overrides(off_ids, has_hero_lattice_gate):
    """Do not restore legacy Meshy Ring Gate when Blender hero Lattice Gate is placed."""
    if not has_hero_lattice_gate:
        return list(off_ids)
    return [oid for oid in off_ids if oid != "ring_gate"]


def parse_replacement_tag(tags):
    """Extract replacement asset id from actor tags (`replacement.<id>`), or None."""
    for tag in tags or ():
        s = str(tag)
        if s.startswith("replacement."):
            return s[len("replacement."):]
    return None


def is_hidden_original_candidate(visible, hidden_in_game, cast_hidden_shadow):
    """True only for hidden replacement-suppressed geometry, never `shadowsOnly` interior geometry."""
    return (not bool(visible)) and bool(hidden_in_game) and (not bool(cast_hidden_shadow))


def matches_off_replacement(
    mesh_package,
    instance_xy_list,
    off_ids,
    off_anchor_xy,
    on_anchor_xy,
    off_explicit_meshes,
    on_explicit_meshes,
    radius_cm=PROXIMITY_RADIUS_CM,
):
    """Decide whether a hidden original component belongs to an `on: false` replacement."""
    if mesh_package and mesh_package in on_explicit_meshes:
        return None
    if mesh_package:
        for oid in off_ids:
            if mesh_package in off_explicit_meshes.get(oid, ()):
                return oid

    r2 = float(radius_cm) * float(radius_cm)
    best_off = None
    best_off_d2 = r2 + 1.0
    nearest_on_d2 = r2 + 1.0

    for px, py in instance_xy_list:
        for ax, ay in on_anchor_xy:
            dx = px - ax
            dy = py - ay
            d2 = dx * dx + dy * dy
            if d2 < nearest_on_d2:
                nearest_on_d2 = d2
        for oid in off_ids:
            for ax, ay in off_anchor_xy.get(oid, ()):
                dx = px - ax
                dy = py - ay
                d2 = dx * dx + dy * dy
                if d2 <= r2 and d2 < best_off_d2:
                    best_off_d2 = d2
                    best_off = oid

    if best_off is not None and best_off_d2 <= nearest_on_d2:
        return best_off
    return None


def is_original_level_actor_meta(tags, name, label):
    """Return True only for container/batch ISM actors (never replacements or colliders)."""
    tag_set = {str(t) for t in (tags or ())}
    if "replacements" in tag_set or any(t.startswith("collider") for t in tag_set):
        return False
    if "ashfall.container" in tag_set:
        return True
    name_s = str(name or "")
    label_s = str(label or "")
    return name_s.startswith("Ashfall_ISM_Batch_") or label_s.startswith("Ashfall_ISM_Batch_")


def _is_original_level_actor(actor):
    return is_original_level_actor_meta(actor.tags, actor.get_name(), actor.get_actor_label())


def _component_mesh_package(comp):
    sm = comp.get_editor_property("static_mesh")
    if sm is None:
        return ""
    return paths.object_path_to_package(sm.get_path_name())


def _component_xy_points(comp, actor):
    if isinstance(comp, unreal.InstancedStaticMeshComponent):
        count = comp.get_instance_count()
        pts = []
        for idx in range(count):
            t = comp.get_instance_transform(idx, True)
            pts.append((float(t.translation.x), float(t.translation.y)))
        if pts:
            return pts
    loc = actor.get_actor_location()
    return [(float(loc.x), float(loc.y))]


def _collect_anchor_xy(actors, off_ids, on_ids):
    off_set = set(off_ids)
    on_set = set(on_ids)
    off_anchors = {oid: [] for oid in off_ids}
    on_anchors = []
    for act in actors:
        tags = [str(t) for t in act.tags]
        if "replacements" not in tags:
            continue
        rid = parse_replacement_tag(tags)
        if not rid:
            continue
        loc = act.get_actor_location()
        pt = (float(loc.x), float(loc.y))
        if rid in off_set:
            off_anchors[rid].append(pt)
        elif rid in on_set:
            on_anchors.append(pt)
    return off_anchors, on_anchors


def _collect_mesh_sets(off_ids):
    off_meshes = {oid: set(EXPLICIT_MESH_PACKAGES.get(oid, ())) for oid in off_ids}
    return off_meshes, set()


def run(ctx, opts, scene=None):
    del opts, scene
    if unreal is None:
        raise RuntimeError("restore_originals.run requires Unreal Editor Python")

    ue.open_or_create_level(paths.MAP_WARD)
    cfg = P.load_config()
    off_ids, on_ids = split_replacement_states(cfg)
    actors = list(ue.all_actors())
    has_hero_lattice = any(a.actor_has_tag("ashfall.lattice_gate") for a in actors)
    off_ids = filter_off_ids_for_hero_overrides(off_ids, has_hero_lattice)
    off_anchors, on_anchors = _collect_anchor_xy(actors, off_ids, on_ids)
    off_meshes, on_meshes = _collect_mesh_sets(off_ids)

    restored_by_id = {oid: 0 for oid in off_ids}
    restored_components = []
    unmatched_hidden_isms = []
    scanned_components = 0

    for act in actors:
        if not _is_original_level_actor(act):
            continue
        for comp in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
            scanned_components += 1
            visible = comp.get_editor_property("visible")
            hidden_in_game = comp.get_editor_property("hidden_in_game")
            cast_hidden_shadow = comp.get_editor_property("cast_hidden_shadow")
            if not is_hidden_original_candidate(visible, hidden_in_game, cast_hidden_shadow):
                continue
            pkg = _component_mesh_package(comp)
            pts = _component_xy_points(comp, act)
            matched = matches_off_replacement(
                pkg,
                pts,
                off_ids,
                off_anchors,
                on_anchors,
                off_meshes,
                on_meshes,
            )
            inst_count = comp.get_instance_count()
            if matched is None:
                unmatched_hidden_isms.append({
                    "actorLabel": act.get_actor_label(),
                    "meshPackage": pkg,
                    "instanceCount": inst_count,
                    "firstXY": [round(pts[0][0], 1), round(pts[0][1], 1)] if pts else None,
                })
                continue
            comp.set_visibility(True)
            comp.set_hidden_in_game(False)
            restored_by_id[matched] = restored_by_id.get(matched, 0) + 1
            restored_components.append({
                "matchedId": matched,
                "actor": act.get_name(),
                "actorLabel": act.get_actor_label(),
                "component": comp.get_name(),
                "meshPackage": pkg,
                "instanceCount": inst_count,
            })

    ue.save_level()
    report = {
        "offIds": off_ids,
        "onIds": on_ids,
        "scannedComponents": scanned_components,
        "restoredTotal": len(restored_components),
        "restoredById": restored_by_id,
        "restoredComponents": restored_components,
        "unmatchedHiddenIsms": unmatched_hidden_isms,
    }
    ctx.write_json("restore-originals-report.json", report)
    ctx.info("restore-originals: restored %d components across %s" % (len(restored_components), restored_by_id))
    return report
