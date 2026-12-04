"""Step `benches`: the assembly benches -> L_Ward (owner: benches agent). Run after `place` (and `people`).

Input: port/export/benches/benches.json (Content/Python/ashfall/bench_unity_export.py, read from the Unity prefabs) and
port/export/scene.json. For each bench prefab instance it spawns one AAshfallAssemblyBench at the bench root (actor at the
origin; the bench solves part poses in Unity space and converts them, see AshfallAssemblyBench.cpp), and under it one
SceneComponent per AssemblyPart tagged "bench.part:<id>" holding that part's meshes (Movable, no collision), so the parts
can move at run time. Renderers of the bench roots that belong to no part (the fabrication table, the room around Torr's
benches) are placed as static components on a "Bench dressing" actor, and the `place` step's ISM containers of those roots
are removed so nothing is drawn twice.

Idempotent: actors tagged `ashfall.benches` are removed first. Copies benches.json to Content/Ashfall/Data/Json/benches/.
Report: counts of parts, meshes placed, meshes missing from the import (inactive in the Unity scene, so not exported).
"""
import json
import shutil

import unreal

from . import convert, paths, ue

CLS_BENCH = "/Script/Ashfall.AshfallAssemblyBench"
BENCHES_JSON = paths.EXPORT / "benches" / "benches.json"
DEST = paths.DATA_JSON_DEST / "benches"
TAG = "ashfall.benches"
ROOTS = ("Steady Hands bench", "Brann bench jobs", "Torr bench jobs", "Fabrication bench", "Repairs armoury interior")
OWNER = {"Steady Hands bench": "npc_brann", "Brann bench jobs": "npc_brann", "Fabrication bench": "npc_brann",
         "Torr bench jobs": "npc_torr", "Repairs armoury interior": "npc_torr"}


def _mat(m16):
    return convert.mat4_from_row_major(m16)


def _mul(a, b):
    return tuple(tuple(sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)) for r in range(4))


def _flat(m):
    return [m[r][c] for r in range(4) for c in range(4)]


def _ue_transform(m16):
    d = convert.unity_matrix_to_ue(m16)
    return ue.make_transform(d["location"], d["rotation"], d["scale"]), d


def _owner_part(parts_by_path, rpath):
    """The part whose object path is the longest prefix of a renderer's path."""
    best = None
    for ppath, pid in parts_by_path.items():
        if (rpath == ppath or rpath.startswith(ppath + "/")) and (best is None or len(ppath) > len(best[0])):
            best = (ppath, pid)
    return best[1] if best else None


EXTRA_ROOT = "/Game/Ashfall/Ported/Benches/Meshes"


def _extra_path(key):
    return paths.mesh_path(key, root=EXTRA_ROOT)


def import_extra_meshes(ctx, doc, counts):
    """Part meshes inactive in the Unity scene, exported by bench_unity_export.py from their source GLB or mesh asset."""
    from . import import_meshes
    for key, rec in (doc.get("extraMeshes") or {}).items():
        if ue.load(paths.mesh_path(key)) is not None:
            continue   # the world import has it after all
        dest = _extra_path(key)
        src = str(paths.repo_file(rec["file"]))
        if ue.load(dest) is not None and not paths.is_newer_than(dest, src):
            continue
        try:
            sm = import_meshes.import_static_mesh(src, dest, False)
            ue.save(sm)
            counts["extraImported"] += 1
        except Exception as e:  # noqa: BLE001
            ctx.warn("benches: extra mesh %s (%s): %s" % (key, rec.get("mesh"), e))


def _set_mesh(ctx, comp, mesh_key, mat_keys, counts):
    sm = (ue.load(paths.mesh_path(mesh_key)) or ue.load(_extra_path(mesh_key))) if mesh_key else None
    if sm is None:
        counts["meshMissing"] += 1
        return False
    comp.set_static_mesh(sm)
    comp.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
    comp.set_collision_profile_name(unreal.Name("NoCollision"))
    for i, mk in enumerate(mat_keys or []):
        mi = ue.load(paths.material_instance_path(mk)) if mk else None
        if mi is not None:
            comp.set_material(ue.static_mesh_slot_index(sm, i, "submesh_%d"), mi)
    counts["meshes"] += 1
    return True


def run(ctx, opts, scene=None):
    if not BENCHES_JSON.exists():
        ctx.error("benches.json not found: %s (run python3 unreal/Ashfall/Content/Python/ashfall/bench_unity_export.py)" % BENCHES_JSON)
        return {"counts": {"failed": 1}}
    doc = json.loads(BENCHES_JSON.read_text(encoding="utf-8"))
    DEST.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BENCHES_JSON, DEST / "benches.json")
    tutor = BENCHES_JSON.parent / "bench_tutor_lines.json"
    if tutor.exists():
        shutil.copyfile(tutor, DEST / "bench_tutor_lines.json")
    if scene is None:
        scene = json.loads(paths.SCENE_JSON.read_text(encoding="utf-8"))
    ue.open_or_create_level(paths.MAP_WARD)
    cls = ue.load_project_class(CLS_BENCH)
    if cls is None:
        ctx.error("AshfallAssemblyBench class missing (build the module first)")
        return {"counts": {"failed": 1}}
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    containers = [a for a in ue.all_actors() if a.actor_has_tag("ashfall.container") and any(a.actor_has_tag(r) for r in ROOTS)]
    if victims or containers:
        ue.actors().destroy_actors(victims + containers)
    ctx.info("benches: removed %d earlier bench actors and %d place-step containers" % (len(victims), len(containers)))

    counts = {"benches": 0, "parts": 0, "meshes": 0, "meshMissing": 0, "dressing": 0, "noRoot": 0, "extraImported": 0}
    import_extra_meshes(ctx, doc, counts)
    covered = set()
    for b in doc["benches"]:
        if not b.get("rootWorldMatrix"):
            counts["noRoot"] += 1
            ctx.warn("benches: %s has no root matrix (not in scene.json); skipped" % b["instancePath"])
            continue
        root = _mat(b["rootWorldMatrix"])
        a = ue.spawn(cls, "Bench %s" % b["instancePath"], tags=[TAG, b["instancePath"]], folder="Ashfall/Benches")
        a.set_editor_property("instance_path", b["instancePath"])
        a.set_editor_property("owner_npc", unreal.Name(OWNER.get(b["instancePath"].split("/")[0], "")))
        t, _ = _ue_transform(b["rootWorldMatrix"])
        a.set_actor_location(t.translation, False, False)   # interaction point; parts are placed in world space
        adder = ue.ComponentAdder(a)
        parts_by_path = {p["path"]: p["id"] for p in b["parts"]}
        part_comp = {}
        for p in b["parts"]:
            h, comp = adder._add(adder.parent, unreal.SceneComponent, "Part_%s" % p["id"].replace(".", "_").replace("/", "_"))
            comp.set_mobility(ue.enum_value("ComponentMobility", "MOVABLE"))
            comp.set_editor_property("component_tags", [unreal.Name("bench.part:" + p["id"])])
            pt, _ = _ue_transform(_flat(_mul(root, _mat(p["matrix"]))))
            comp.set_world_transform(pt, False, False)
            part_comp[p["id"]] = (h, comp)
            counts["parts"] += 1
        for r in b["renderers"]:
            pid = _owner_part(parts_by_path, r["path"])
            world16 = _flat(_mul(root, _mat(r["matrix"])))
            parent = part_comp[pid][0] if pid else adder.parent
            _, comp = adder._add(parent, unreal.StaticMeshComponent, "M_%d" % len(covered))
            comp.set_mobility(ue.enum_value("ComponentMobility", "MOVABLE"))
            if not _set_mesh(ctx, comp, r["mesh"], r["materials"], counts):
                continue
            wt, _ = _ue_transform(world16)
            comp.set_world_transform(wt, False, False)
            # the object path, so the bench can drive clip-animated mechanisms (vise jaw, latches) at run time
            comp.set_editor_property("component_tags", [unreal.Name("bench.path:" + r["path"])])
            if not r.get("activeInPrefab", True) or not r.get("enabled", True):
                comp.set_visibility(False, False)
            covered.add(b["instancePath"] + "/" + r["path"].lstrip("/"))
        counts["benches"] += 1

    # everything else under the bench roots (tables, room shells): static dressing, as the place step drew it
    dressing = None
    for r in scene.get("renderers", []):
        if r.get("root") not in ROOTS or r["path"] in covered or r.get("dynamicParent"):
            continue
        if dressing is None:
            dressing = ue.spawn(unreal.Actor, "Bench dressing", tags=[TAG], folder="Ashfall/Benches")
            dadder = ue.ComponentAdder(dressing)
        comp = dadder.add(unreal.StaticMeshComponent, "D_%d" % counts["dressing"])
        if not _set_mesh(ctx, comp, r["mesh"], r["materials"], counts):
            continue
        wt, _ = _ue_transform(r["matrix"])
        comp.set_world_transform(wt, False, False)
        counts["dressing"] += 1
    ue.save_level()
    ctx.info("benches: %s" % counts)
    return {"counts": counts}
