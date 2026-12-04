"""Step `interact`: the world interactions -> L_Ward (owner: interact area, port/NOTES-interact.md). Run after `place`
(which removes every `ashfall.imported` actor, these included). Re-runnable: actors tagged `ashfall.interact.placed`
are removed first.

Input: port/export/interact/interact.json (port/tools/interact/export_interact.py; Unity space). One actor each:
AAshfallLatticeJack at GameSession.latticePoint, AAshfallLatticeTerminal per LatticeTerminal, AAshfallHomeLocker,
AAshfallHomeBunk, AAshfallHomeDoor (at the locked prompt) and AAshfallCameraConfineZone. The C++ reads the door's leaf,
the zone box and the tuning from interact.json at BeginPlay; this step sets what identifies each actor (Unity path,
prompt, reach, terminal id and wake point, zone transform). Without this step the game spawns the same actors at
BeginPlay (UAshfallInteractSubsystem), so the step is for the editor view and for packaged levels.
Copies interact.json to Content/Ashfall/Data/Json/Interact/ when the export is newer.
"""
import json
import math
import shutil

import unreal

from . import convert, paths, ue

TAG = "ashfall.interact.placed"
SRC = paths.EXPORT / "interact" / "interact.json"
DEST = paths.DATA_JSON_DEST / "Interact"
CLASSES = {
    "jack": "/Script/Ashfall.AshfallLatticeJack",
    "terminal": "/Script/Ashfall.AshfallLatticeTerminal",
    "locker": "/Script/Ashfall.AshfallHomeLocker",
    "bunk": "/Script/Ashfall.AshfallHomeBunk",
    "door": "/Script/Ashfall.AshfallHomeDoor",
    "zone": "/Script/Ashfall.AshfallCameraConfineZone",
}


def unity_yaw(q):
    f = convert.quat_rotate(tuple(q), (0.0, 0.0, 1.0))
    return math.degrees(math.atan2(f[0], f[2]))


def actor_yaw(unity_yaw_deg):
    r = math.radians(unity_yaw_deg)
    return math.degrees(math.atan2(math.cos(r), -math.sin(r)))


def yaw_quat(yaw_deg):
    h = math.radians(yaw_deg) * 0.5
    return (0.0, 0.0, math.sin(h), math.cos(h))


def load(ctx):
    src = SRC if SRC.exists() else DEST / "interact.json"
    if not src.exists():
        return None
    DEST.mkdir(parents=True, exist_ok=True)
    if src == SRC and (not (DEST / "interact.json").exists() or (DEST / "interact.json").stat().st_mtime < src.stat().st_mtime):
        shutil.copyfile(src, DEST / "interact.json")
        ctx.info("interact: copied interact.json to %s" % DEST)
    return json.loads(src.read_text(encoding="utf-8"))


def plan(doc):
    """(kind, label, pose, props) records from interact.json; pure (unit-tested without the editor)."""
    out = []
    sess = doc.get("session") or {}
    if sess.get("latticePoint"):
        out.append(("jack", "Lattice Jack", sess["latticePoint"], {"unity_path": sess["latticePoint"].get("path", ""),
                                                                   "range_metres": float(sess.get("latticeRange", 3.15))}))
    for t in doc.get("terminals", []):
        f = t.get("fields", {})
        wake = t.get("wakePoint") or t["transform"]
        out.append(("terminal", "Lattice Terminal %s" % f.get("terminalId", ""), t["transform"], {
            "unity_path": t["path"], "terminal_id": f.get("terminalId", "berms_mid"), "display_name": f.get("displayName", ""),
            "required_key_id": f.get("requiredKeyId", "berms_relay_key"), "consume_key_on_unlock": bool(f.get("consumeKeyOnUnlock", 0)),
            "wake_unity": wake["position"], "wake_yaw": float(wake.get("yaw", 0.0))}))
    home = (doc.get("home") or {})
    for h in home.get("homes", []):
        for kind, key in (("locker", "locker"), ("bunk", "bunk")):
            p = h.get(key)
            if p:
                f = p.get("fields", {})
                out.append((kind, "Home %s" % kind, p, {"unity_path": "Ward home/" + p.get("path", ""), "prompt": f.get("prompt", ""),
                                                        "range_metres": float(f.get("range", 1.6))}))
    for d in home.get("doors", []):
        lp = d.get("lockedPrompt") or d["transform"]
        f = lp.get("fields", {})
        out.append(("door", "Home door", lp, {"unity_path": d["path"], "prompt": f.get("prompt", "E · Locked door"),
                                              "range_metres": float(f.get("range", 2.0))}))
    for z in home.get("confineZones", []):
        out.append(("zone", "Home camera zone", z["transform"], {"origin_unity": z["transform"]["position"],
                                                                 "rotation_unity": z["transform"]["rotation"],
                                                                 "center_unity": z["center"], "size_unity": z["size"],
                                                                 "chest_height": float(z.get("chestHeight", 1.1))}))
    return out


def _value(v):
    if isinstance(v, list) and len(v) == 3:
        return unreal.Vector(*[float(x) for x in v])
    if isinstance(v, list) and len(v) == 4:
        return unreal.Quat(*[float(x) for x in v])
    return v


def run(ctx, opts, scene=None):
    doc = load(ctx)
    if doc is None:
        ctx.error("interact.json not found (run port/tools/interact/export_interact.py)")
        return {"counts": {"failed": 1}}
    ue.open_or_create_level(paths.MAP_WARD)
    classes = {k: ue.load_project_class(v) for k, v in CLASSES.items()}
    missing = [k for k, c in classes.items() if c is None]
    if missing:
        ctx.error("interact classes missing (build the module first): %s" % ", ".join(missing))
        return {"counts": {"failed": 1}}
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)
    counts = {"removed": len(victims), "placed": {}}
    for kind, label, pose, props in plan(doc):
        a = ue.spawn(classes[kind], "Interact %s" % label, tags=[TAG, "ashfall.imported", "interact.%s" % kind], folder="Ashfall/Interact")
        loc = convert.unity_point_to_ue(pose["position"])
        ue.set_actor_transform(a, loc, yaw_quat(actor_yaw(unity_yaw(pose.get("rotation", [0, 0, 0, 1])))))
        for k, v in props.items():
            try:
                a.set_editor_property(k, _value(v))
            except Exception as e:  # noqa: BLE001 - a renamed property must not stop the pass
                ctx.warn("interact: %s.%s: %s" % (kind, k, e))
        counts["placed"][kind] = counts["placed"].get(kind, 0) + 1
    ue.save_level()
    ctx.info("interact: %s" % counts)
    return {"counts": counts}
