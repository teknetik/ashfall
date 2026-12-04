"""Step `combat`: the Outer Berms combat places -> L_Ward (owner: combat runtime). Run after `place` (which removes every
`ashfall.imported` actor, these included).

Input: port/export/combat/world.json (port/tools/combat/export_combat.py; Unity space). One actor per record:
AAshfallDroidEncounter per encounter, AAshfallSalvageNode per salvage node, AAshfallWardenWaystation, AAshfallRangeTarget,
AAshfallRangeResetStation, plus the primer's AAshfallArmsLocker (BermsTutorial.locker; the "Warden arms locker" prefab
instance, whose transform the exporter does not resolve: Unity (-72.3, -1.5367, -4.36), yaw 180, from the scene YAML).
Each actor gets its Unity path in `unity_path`; the C++ reads every other field from world.json at BeginPlay.
Actor convention (C++ AshfallCombatData::ActorRotationForUnityYaw): actor +X looks along the Unity object's +Z.

Idempotent: actors tagged `ashfall.combat` are removed first. Tags: ashfall.imported, ashfall.combat, combat.<kind>.<index>,
the Unity object name. Copies world.json to Content/Ashfall/Data/Json/Combat/ when the export is newer.
Report: counts per kind vs world.json.
"""
import json
import math
import shutil

import unreal

from . import convert, paths, ue

TAG = "ashfall.combat"
WORLD_JSON = paths.EXPORT / "combat" / "world.json"
DEST = paths.DATA_JSON_DEST / "Combat"
CLASSES = {
    "encounter": "/Script/Ashfall.AshfallDroidEncounter",
    "salvage": "/Script/Ashfall.AshfallSalvageNode",
    "waystation": "/Script/Ashfall.AshfallWardenWaystation",
    "plate": "/Script/Ashfall.AshfallRangeTarget",
    "rangereset": "/Script/Ashfall.AshfallRangeResetStation",
    "locker": "/Script/Ashfall.AshfallArmsLocker",
}
ARRAYS = (("encounters", "encounter"), ("salvageNodes", "salvage"), ("waystations", "waystation"),
          ("rangeTargets", "plate"), ("rangeResetStations", "rangereset"))
LOCKER = {"path": "Outer Berms/Warden post/West Gate checkpoint/Warden arms locker",
          "position": [-72.3, -1.5367203, -4.36], "rotation": [0.0, 1.0, 0.0, 0.0]}


def unity_yaw(q):
    """Unity yaw (degrees) of a Unity quaternion's forward (+Z)."""
    f = convert.quat_rotate(tuple(q), (0.0, 0.0, 1.0))
    return math.degrees(math.atan2(f[0], f[2]))


def actor_yaw(unity_yaw_deg):
    """Unreal actor yaw whose +X looks along the Unity yaw (P maps Unity (x, y, z) to Unreal (-x, z, y))."""
    r = math.radians(unity_yaw_deg)
    fx, fz = math.sin(r), math.cos(r)
    return math.degrees(math.atan2(fz, -fx))


def yaw_quat(yaw_deg):
    h = math.radians(yaw_deg) * 0.5
    return (0.0, 0.0, math.sin(h), math.cos(h))


def load_world(ctx):
    src = WORLD_JSON if WORLD_JSON.exists() else DEST / "world.json"
    if not src.exists():
        return None
    DEST.mkdir(parents=True, exist_ok=True)
    if src == WORLD_JSON and (not (DEST / "world.json").exists() or (DEST / "world.json").stat().st_mtime < src.stat().st_mtime):
        shutil.copyfile(src, DEST / "world.json")
        ctx.info("combat: copied world.json to %s" % DEST)
    return json.loads(src.read_text(encoding="utf-8"))


def run(ctx, opts, scene=None):
    doc = load_world(ctx)
    if doc is None:
        ctx.error("combat world.json not found (run port/tools/combat/export_combat.py)")
        return {"counts": {"failed": 1}}
    ue.open_or_create_level(paths.MAP_WARD)
    classes = {k: ue.load_project_class(v) for k, v in CLASSES.items()}
    missing = [k for k, c in classes.items() if c is None]
    if missing:
        ctx.error("combat classes missing (build the module first): %s" % ", ".join(missing))
        return {"counts": {"failed": 1}}
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)
    ctx.info("combat: removed %d earlier combat actors" % len(victims))

    counts = {"expected": {}, "placed": {}, "skippedInactive": 0}

    def place(kind, index, rec):
        name = rec["path"].split("/")[-1]
        a = ue.spawn(classes[kind], "Combat %s %d %s" % (kind, index, name),
                     tags=[TAG, "combat.%s.%d" % (kind, index), name], folder="Ashfall/Combat")
        loc = convert.unity_point_to_ue(rec["position"])
        ue.set_actor_transform(a, loc, yaw_quat(actor_yaw(unity_yaw(rec.get("rotation", [0, 0, 0, 1])))))
        a.set_editor_property("unity_path", rec["path"])
        counts["placed"][kind] = counts["placed"].get(kind, 0) + 1
        return a

    for array, kind in ARRAYS:
        recs = doc.get(array, [])
        counts["expected"][kind] = len(recs)
        for i, rec in enumerate(recs):
            if not rec.get("active", True):
                counts["skippedInactive"] += 1
                continue
            place(kind, i, rec)
    counts["expected"]["locker"] = 1
    place("locker", 0, LOCKER)
    ue.save_level()
    ok = all(counts["placed"].get(k, 0) == n for k, n in counts["expected"].items())
    ctx.info("combat: %s" % counts)
    if not ok:
        ctx.warn("combat: placed counts differ from world.json (inactive records are skipped)")
    return {"counts": counts}
