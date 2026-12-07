"""Step `vehicles` (owner: vehicles-and-companion): the drivable Yard Mule and Road Hauler, the freight crates and posts,
the Mule workshop/journey posts, and Pip with his rescue posts, from port/export/vehicles/ (export_vehicles.py,
export_pip.py) into L_Ward.

Idempotent and meant to run after `place` and `people`: it destroys its own earlier actors (tag `ashfall.vehicles`),
removes the static copies `place` made of the same renderers (ISM instances matched by mesh and transform) and their
primitive colliders (matched by location), then spawns AAshfallVehicle / AAshfallCargoCrate / AAshfallVehiclePost /
AAshfallVehicleDirector / AAshfallPip / AAshfallPipPost. Pip's parts import to /Game/Ashfall/Ported/Pip/.
"""
import json
import shutil

import unreal

from . import convert, paths, ue

TAG = "ashfall.vehicles"
SRC = paths.EXPORT / "vehicles" / "vehicles.json"
PIP = paths.EXPORT / "vehicles" / "pip" / "joints.json"
PIP_FOLDER = "/Game/Ashfall/Ported/Pip"
FOLDER = "Ashfall/Vehicles"
POST_KINDS = {"Dispatch": 0, "Loading": 1, "Receiver": 2, "Cancel": 3, "MuleRepair": 4, "MuleMotor": 5, "MuleRecovery": 6,
              "HaulerRepair": 7, "HaulerMotor": 8, "HaulerRecovery": 9, "Upgrade": 10, "DepartureBoard": 11, "HaulerServiceBay": 12}
PIP_POSTS = {"Tray": 0, "BrushRack": 1, "SpindleRack": 2, "Shop": 3}


def _pt(p):
    return convert.unity_point_to_ue(p)


def _q(q):
    return convert.unity_quat_to_ue(q)


def _tf(loc, rot=(0, 0, 0, 1), scale=(1, 1, 1)):
    return ue.make_transform(loc, rot, scale)


def _local_tf(point):
    """A point record's localPosition/localRotation (Unity, vehicle frame) -> Unreal local FTransform."""
    return _tf(_pt(point["localPosition"]), _q(point["localRotation"]))


def _world_tf(point):
    return _tf(_pt(point["position"]), _q(point["rotation"]))


def _matrix_tf(m16):
    t = convert.unity_matrix_to_ue(m16)
    return _tf(t["location"], t["rotation"], tuple(abs(s) for s in t["scale"]))


def _half(h):
    return unreal.Vector(abs(h[0]) * 100.0, abs(h[2]) * 100.0, abs(h[1]) * 100.0)


def _enum(enum_cls, value):
    e = getattr(unreal, enum_cls, None)
    if e is None:
        return value
    for name in dir(e):
        v = getattr(e, name)
        if isinstance(v, e) and int(v.value) == value:
            return v
    return value



def _find_saved(folder, name):
    """A static mesh called name anywhere under folder (Interchange nests glTF parts in sub-folders)."""
    for path in unreal.EditorAssetLibrary.list_assets(folder, True, False):
        if path.rsplit("/", 1)[-1].split(".")[0] == name:
            obj = unreal.EditorAssetLibrary.load_asset(path)
            if isinstance(obj, unreal.StaticMesh):
                return obj
    return None

class Step:
    def __init__(self, ctx, scene):
        self.ctx = ctx
        self.scene = scene
        self.counts = {"vehicles": 0, "parts": 0, "missingMeshes": 0, "crates": 0, "posts": 0, "instancesRemoved": 0,
                       "collidersRemoved": 0, "pipParts": 0}

    # ---- assets
    def mesh(self, key):
        sm = ue.load(paths.mesh_path(key))
        if sm is None:
            self.counts["missingMeshes"] += 1
        return sm

    def part(self, rec, pivot=None):
        p = unreal.AshfallVehiclePart()
        sm = self.mesh(rec["mesh"])
        if sm is None:
            return None
        p.set_editor_property("mesh", sm)
        mats = [ue.load(paths.material_instance_path(k)) if k else None for k in rec.get("materials", [])]
        p.set_editor_property("materials", [m for m in mats if m is not None] if all(m is not None for m in mats) else [])
        p.set_editor_property("pivot", unreal.Name(pivot or "None"))
        p.set_editor_property("relative", _matrix_tf(rec["localMatrix"]))
        p.set_editor_property("cast_shadows", rec.get("castShadows", "on") != "off")
        self.counts["parts"] += 1
        return p

    # ---- removing the static copies
    def remove_static_copies(self, records):
        """records: renderer dicts (mesh key + Unity world matrix) to remove from `place`'s ISM components."""
        wanted = {}
        for r in records:
            t = convert.unity_matrix_to_ue(r["matrix"])
            wanted.setdefault(paths.mesh_path(r["mesh"]), []).append(t["location"])
        removed = 0
        for a in ue.all_actors():
            if not a.actor_has_tag("ashfall.container"):
                continue
            for comp in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
                sm = comp.get_editor_property("static_mesh")
                if sm is None:
                    continue
                locs = wanted.get(sm.get_path_name().split(".")[0])
                if not locs:
                    continue
                drop = []
                for i in range(comp.get_instance_count()):
                    tr = comp.get_instance_transform(i, True)
                    l = tr.translation
                    if any(abs(l.x - x) < 1.0 and abs(l.y - y) < 1.0 and abs(l.z - z) < 1.0 for x, y, z in locs):
                        drop.append(i)
                for i in sorted(drop, reverse=True):
                    comp.remove_instance(i)
                removed += len(drop)
        self.counts["instancesRemoved"] += removed

    def remove_colliders(self, prefixes):
        cols = [c for c in self.scene.get("colliders", []) if c["type"] == "box" and any(c["path"].startswith(p) for p in prefixes)]
        locs = [convert.box_collider(c["matrix"], c["center"], c["size"])["location"] for c in cols]
        for a in ue.all_actors():
            if not a.actor_has_tag("colliders"):
                continue
            boxes = list(a.get_editor_property("boxes"))
            keep = []
            for b in boxes:
                l = b.get_editor_property("transform").translation
                if any(abs(l.x - x) < 1.0 and abs(l.y - y) < 1.0 and abs(l.z - z) < 1.0 for x, y, z in locs):
                    self.counts["collidersRemoved"] += 1
                else:
                    keep.append(b)
            if len(keep) != len(boxes):
                a.set_editor_property("boxes", keep)
                a.rebuild_colliders()

    # ---- vehicles
    def vehicle(self, cls, v):
        frame_pos = _pt(v["position"])
        frame_rot = _q(v["rotation"])
        boxes = v.get("bodyBoxes") or []
        body = max(boxes, key=lambda b: b["halfSize"][0] * b["halfSize"][1] * b["halfSize"][2]) if boxes else \
            {"centre": v["bodyQueryCentre"], "halfSize": v["bodyQueryHalfSize"]}
        centre = _pt(body["centre"])
        a = ue.spawn(cls, "Vehicle %s" % v["vehicleId"], tags=(TAG, "vehicle." + v["vehicleId"], v["path"].rsplit("/", 1)[-1]), folder=FOLDER)
        # The actor sits at the chassis box centre (AAshfallVehicle::ChassisCentre).
        world_centre = convert.add(frame_pos, convert.quat_rotate(frame_rot, centre))
        ue.set_actor_transform(a, world_centre, frame_rot)
        sp = a.set_editor_property
        sp("vehicle_id", v["vehicleId"])
        sp("display_name", v["displayName"] or v["vehicleId"])
        for k, prop in (("baseMass", "base_mass"), ("motorTorque", "motor_torque"), ("brakeTorque", "brake_torque"),
                        ("maxForwardSpeed", "max_forward_speed"), ("maxReverseSpeed", "max_reverse_speed"), ("maxSteerAngle", "max_steer_angle"),
                        ("steeringWheelDegrees", "steering_wheel_degrees"), ("steerRate", "steer_rate"), ("antiRoll", "anti_roll"),
                        ("axleReference", "axle_reference"), ("halfTrack", "half_track"), ("maxExitSpeed", "max_exit_speed"),
                        ("entryRange", "entry_range"), ("baseRangeMetres", "base_range_metres"), ("upgradedRangeMetres", "upgraded_range_metres"),
                        ("cellRangeMetres", "cell_range_metres"), ("upgradedForwardSpeed", "upgraded_forward_speed")):
            val = float(v[k])
            if v["vehicleId"] == "yard_mule":
                val = max(val, {"motorTorque": 1093.75, "maxForwardSpeed": 7.5, "maxReverseSpeed": 3.75, "upgradedForwardSpeed": 11.25}.get(k, val))
            sp(prop, val)
        sp("driving_camera_boom", float(v["drivingCameraBoom"]) * 100.0)
        sp("allow_rear_dismount", bool(v["allowRearDismount"]))
        for k, prop in (("savedEnvelopeCentre", "saved_envelope_centre"), ("savedEnvelopeSize", "saved_envelope_size"),
                        ("journeyEnvelopeCentre", "journey_envelope_centre"), ("journeyEnvelopeSize", "journey_envelope_size")):
            if v.get(k):
                sp(prop, ue.vec(v[k]))
        sp("chassis_centre", ue.vec(centre))
        sp("chassis_half_size", _half(body["halfSize"]))
        sp("centre_of_mass", ue.vec(_pt(v["centreOfMass"])))
        pts = v["points"]
        if "seatHip" in pts:
            sp("seat_hip", _local_tf(pts["seatHip"]))
        if "leftHandTarget" in pts and "rightHandTarget" in pts:
            sp("has_hand_targets", True)
            sp("left_hand_target", ue.vec(_pt(pts["leftHandTarget"]["localPosition"])))
            sp("right_hand_target", ue.vec(_pt(pts["rightHandTarget"]["localPosition"])))
        entry = v.get("entry") or pts.get("entryStep")
        if entry and entry.get("localPosition"):
            sp("entry_point", ue.vec(_pt(entry["localPosition"])))
        for k, prop, fb in (("leftExit", "left_exit", "fallbackLeftExit"), ("rightExit", "right_exit", "fallbackRightExit")):
            sp(prop, ue.vec(_pt(pts[k]["localPosition"] if k in pts else v[fb])))
        sp("rear_exit", ue.vec(_pt(v["fallbackRearExit"])))
        if "cameraTarget" in pts:
            focus = list(pts["cameraTarget"]["localPosition"])
        else:
            focus = [0, 0, 0]
        focus[1] += float(v["drivingCameraFocusHeight"])
        sp("camera_focus", ue.vec(_pt(focus)))
        if "depot" in pts:
            d = pts["depot"]
            sp("has_depot", True)
            # Depot yaw only (C# DepotRotation).
            q = d["rotation"]
            fx = 2 * (q[0] * q[2] + q[3] * q[1]); fz = 1 - 2 * (q[0] * q[0] + q[1] * q[1])
            import math
            yaw = math.atan2(fx, fz)
            uq = (0.0, math.sin(yaw / 2), 0.0, math.cos(yaw / 2))
            sp("depot", _tf(_pt(d["position"]), _q(uq)))
        sp("steering_axis", ue.vec(convert.unity_dir_to_ue(v["steeringVehicleAxis"])))
        probes = [ue.vec(_pt((x, v["underbodyProbeY"], z))) for x in v["underbodyXs"] for z in v["underbodyZs"]]
        sp("underbody_probes", probes)
        mech = v.get("mechanisms") or {}
        if mech.get("doorSweepHalfSize"):
            sp("left_door_sweep", ue.vec(_pt(mech["leftDoorSweepCentre"])))
            sp("right_door_sweep", ue.vec(_pt(mech["rightDoorSweepCentre"])))
            sp("door_sweep_half_size", _half([x for x in mech["doorSweepHalfSize"]]))
        # Pivots
        pivots = []
        for name, pv in v["pivots"].items():
            p = unreal.AshfallVehiclePivot()
            p.set_editor_property("name", unreal.Name(name))
            p.set_editor_property("rest", _local_tf(pv))
            if name.startswith("hinge_"):
                h = mech[name[len("hinge_"):]]
                p.set_editor_property("hinge_axis", ue.vec(convert.unity_dir_to_ue(h["localAxis"])))
                p.set_editor_property("open_degrees", float(h["openDegrees"]))
            pivots.append(p)
        sp("pivots", pivots)
        if "steering" in v["pivots"]:
            sp("steering_pivot", unreal.Name("steering"))
        # Wheels
        wheels = []
        for w in v["wheels"]:
            ww = unreal.AshfallVehicleWheel()
            c = w["collider"]
            ww.set_editor_property("local", ue.vec(_pt(c["localPosition"])))
            ww.set_editor_property("radius", float(w["radius"]) * 100.0)
            ww.set_editor_property("suspension_distance", float(w["suspensionDistance"]) * 100.0)
            ww.set_editor_property("spring", float(w["spring"]))
            ww.set_editor_property("damper", float(w["damper"]))
            ww.set_editor_property("target_position", float(w["targetPosition"]))
            ww.set_editor_property("forward_grip", float(w["forwardFriction"]["extremumValue"]) * float(w["forwardFriction"]["stiffness"]))
            ww.set_editor_property("side_grip", float(w["sidewaysFriction"]["extremumValue"]) * float(w["sidewaysFriction"]["stiffness"]))
            i = w["index"]
            if "wheel_%d" % i in v["pivots"]:
                ww.set_editor_property("wheel_pivot", unreal.Name("wheel_%d" % i))
            if "upright_%d" % i in v["pivots"]:
                ww.set_editor_property("upright_pivot", unreal.Name("upright_%d" % i))
            wheels.append(ww)
        sp("wheels", wheels)
        parts = [self.part(r, r.get("pivot")) for r in v["parts"]]
        sp("parts", [p for p in parts if p is not None])
        lamps = []
        for l in v.get("lights", []):
            lp = unreal.AshfallVehicleLamp()
            q = convert.facing_rotation(_q(l["localRotation"]), "light")
            lp.set_editor_property("local", _tf(_pt(l["localPosition"]), q))
            lp.set_editor_property("headlight", l["kind"] == "headlight")
            lp.set_editor_property("attenuation_radius", float(l.get("range", 10)) * 100.0)
            lp.set_editor_property("outer_cone_angle", float(l.get("spotAngle", 60)) * 0.5)
            col = l.get("color") or [1, 1, 1]
            lp.set_editor_property("color", unreal.LinearColor(col[0], col[1], col[2], 1.0))
            lamps.append(lp)
        sp("lamps", lamps)
        susp = []
        for e in v.get("suspension", []):
            ss = unreal.AshfallVehicleSuspension()
            ss.set_editor_property("wheel", int(e["wheel"]))
            ss.set_editor_property("lower_arms", [unreal.Name(a["pivot"]) for a in e["arms"] if a["kind"] == "lower"])
            ss.set_editor_property("upper_arms", [unreal.Name(a["pivot"]) for a in e["arms"] if a["kind"] == "upper"])
            for k, prop in (("shock_body", "shock_body"), ("shock_rod", "shock_rod"), ("coil", "coil"), ("shock_foot_mount", "foot")):
                if e["shock"].get(k):
                    ss.set_editor_property(prop, unreal.Name(e["shock"][k]))
            susp.append(ss)
        sp("suspension", susp)
        if mech.get("servicePost"):
            # C# RoadHaulerMechanisms.ToggleService clearance box (-1.65, 3.0, .4) half (.55, .68, .85), Unity local.
            sp("service_bay_centre", ue.vec(_pt((-1.65, 3.0, .4))))
            sp("service_bay_half_size", _half((.55, .68, .85)))
        audio = (v.get("motorAudio") or {}).get("clip")
        if audio:
            snd = ue.load(paths.audio_asset_path(audio))
            if snd is not None:
                sp("motor_sound", snd)
        self.counts["vehicles"] += 1
        return a

    def post(self, cls, director, kind, rec, index=0, label=None):
        if not rec:
            return None
        a = ue.spawn(cls, "Post %s %s" % (label or kind, index), tags=(TAG, "post." + kind), folder=FOLDER)
        ue.set_actor_transform(a, _pt(rec["position"]), (0, 0, 0, 1))
        a.set_editor_property("kind", _enum("AshfallPostKind", POST_KINDS[kind]))
        a.set_editor_property("index", index)
        a.set_editor_property("range", float(rec.get("range", 2.5)) * 100.0)
        a.set_editor_property("director", director)
        self.counts["posts"] += 1
        return a

    def run(self, data):
        ue.open_or_create_level(paths.MAP_WARD)
        classes = {n: ue.load_project_class("/Script/Ashfall." + n) for n in
                   ("AshfallVehicle", "AshfallVehicleDirector", "AshfallVehiclePost", "AshfallCargoCrate", "AshfallPip", "AshfallPipPost")}
        missing = [n for n, c in classes.items() if c is None]
        if missing:
            self.ctx.error("classes missing (build the module first): %s" % missing)
            return
        old = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
        if old:
            ue.actors().destroy_actors(old)
        # Static copies of everything that becomes dynamic.
        dyn_paths = [v["path"] + "/" for v in data["vehicles"]] + [c["path"] + "/" for c in (data.get("mission") or {}).get("crates", [])]
        self.remove_static_copies([r for r in self.scene["renderers"] if any(r["path"].startswith(p) for p in dyn_paths)])
        self.remove_colliders(dyn_paths)

        vehicles = {v["vehicleId"]: self.vehicle(classes["AshfallVehicle"], v) for v in data["vehicles"]}
        d = ue.spawn(classes["AshfallVehicleDirector"], "Vehicle director", tags=(TAG,), folder=FOLDER)
        d.set_editor_property("mule", vehicles.get("yard_mule"))
        d.set_editor_property("hauler", next((a for k, a in vehicles.items() if k != "yard_mule"), None))
        m = data.get("mission") or {}
        if m:
            d.set_editor_property("source_slots", [_world_tf(p) for p in m["sourceSlots"] if p])
            d.set_editor_property("cargo_sockets_local", [_local_tf(p) for p in m["cargoSockets"] if p])
            d.set_editor_property("receiver_slots", [_world_tf(p) for p in m["receiverSlots"] if p])
            if m.get("receiverBay"):
                d.set_editor_property("receiver_bay", ue.vec(_pt(m["receiverBay"]["position"])))
            for k, prop in (("receiverBayRadius", "receiver_bay_radius"), ("cargoHandlingRange", "cargo_handling_range"),
                            ("maxHandlingSpeed", "max_handling_speed"), ("carryMassKg", "carry_mass_kg")):
                d.set_editor_property(prop, float(m[k]))
            d.set_editor_property("reward_credits", int(m["rewardCredits"]))
            d.set_editor_property("destination_name", m["destinationName"])
            voice = (m.get("voice") or {}).get("lines", [])
            d.set_editor_property("voice_keys", [l["key"] for l in voice])
            d.set_editor_property("voice_texts", [l["text"] for l in voice])
            d.set_editor_property("voice_sounds", [ue.load(paths.audio_asset_path(l["clip"])) if l.get("clip") else None for l in voice])
            crates = []
            for c in m["crates"]:
                a = ue.spawn(classes["AshfallCargoCrate"], "Crate %d" % c["index"], tags=(TAG, "crate.%d" % c["index"]), folder=FOLDER)
                ue.set_actor_transform(a, _pt(c["transform"]["position"]), _q(c["transform"]["rotation"]))
                a.set_editor_property("index", c["index"])
                a.set_editor_property("director", d)
                a.set_editor_property("range", float((c.get("interaction") or {}).get("range", 2.1)) * 100.0)
                if c.get("collider"):
                    a.set_editor_property("collision_half_size", _half([s / 2 for s in c["collider"]["size"]]))
                a.set_editor_property("parts", [p for p in (self.part(r) for r in c["parts"]) if p is not None])
                crates.append(a)
                self.counts["crates"] += 1
            d.set_editor_property("crates", crates)
        posts = []
        P = classes["AshfallVehiclePost"]
        for kind, key in (("Dispatch", "dispatch"), ("Loading", "loadingPoint"), ("Receiver", "receiver"), ("Cancel", "cancelPost")):
            posts.append(self.post(P, d, kind, m.get(key)))
        svc = data.get("services") or {}
        for kind, key in (("MuleRepair", "repairPost"), ("MuleMotor", "motorPost"), ("MuleRecovery", "recoveryPost")):
            posts.append(self.post(P, d, kind, (svc.get("mule") or {}).get(key)))
        for kind, key in (("HaulerRepair", "repair"), ("HaulerMotor", "motor"), ("HaulerRecovery", "recovery")):
            posts.append(self.post(P, d, kind, (svc.get("hauler") or {}).get(key)))
        hauler_v = next((v for v in data["vehicles"] if v["vehicleId"] != "yard_mule"), None)
        if hauler_v and (hauler_v.get("mechanisms") or {}).get("servicePost") and kind == "HaulerRecovery":
            posts.append(self.post(P, d, "HaulerServiceBay", hauler_v["mechanisms"]["servicePost"]))
        j = data.get("journey") or {}
        rows = []
        for i, u in enumerate(j.get("upgrades", [])):
            rows.append("|".join(str(x).replace("|", "/") for x in (u["id"], u["title"], u["recipe"], u["part"], u["donor"], u["brief"], u["reward"], u["kind"], u["fittingCredits"])))
            posts.append(self.post(P, d, "Upgrade", u.get("post"), i))
        d.set_editor_property("upgrade_rows", rows)
        posts.append(self.post(P, d, "DepartureBoard", j.get("departureBoard")))
        d.set_editor_property("posts", [p for p in posts if p is not None])
        self.pip(classes, d, data.get("rescue"))
        ue.save_level()

    def pip(self, classes, director, r):
        if not r or not PIP.exists():
            self.ctx.warn("vehicles: no rescue/pip export; Pip not placed")
            return
        doc = json.loads(PIP.read_text())
        a = ue.spawn(classes["AshfallPip"], "Pip", tags=(TAG, "pip"), folder=FOLDER)
        ue.set_actor_transform(a, _pt(r["fieldSeat"]["position"]), _q(r["fieldSeat"]["rotation"]))
        joints = []
        for jn in doc["joints"]:
            pj = unreal.AshfallPipJoint()
            pj.set_editor_property("name", unreal.Name(jn["name"]))
            pj.set_editor_property("parent", unreal.Name(jn["parent"] or "None"))
            pj.set_editor_property("rest", _tf(_pt(jn["translation"]), _q(jn["rotation"]), jn["scale"]))
            joints.append(pj)
        a.set_editor_property("joints", joints)
        parts = []
        for p in doc["parts"]:
            dest = "%s/SM_Pip_%s" % (PIP_FOLDER, p["joint"])
            sm = _find_saved(PIP_FOLDER, "SM_Pip_" + p["joint"])
            if sm is None:
                objs = ue.import_file(paths.repo_file(p["file"]), dest)
                sm = next((o for o in objs if isinstance(o, unreal.StaticMesh)), None) or ue.load(dest)
            if sm is None:
                self.ctx.warn("vehicles: Pip part %s did not import" % p["joint"])
                continue
            vp = unreal.AshfallVehiclePart()
            vp.set_editor_property("mesh", sm)
            vp.set_editor_property("pivot", unreal.Name(p["joint"]))
            vp.set_editor_property("relative", _tf((0, 0, 0)))
            parts.append(vp)
            self.counts["pipParts"] += 1
        a.set_editor_property("parts", parts)
        strut = _find_saved(PIP_FOLDER, "SM_PipLegStrut")
        if strut is None:
            objs = ue.import_file(paths.repo_file(doc["strut"]), PIP_FOLDER + "/SM_PipLegStrut")
            strut = next((o for o in objs if isinstance(o, unreal.StaticMesh)), None)
        if strut is not None:
            a.set_editor_property("strut_mesh", strut)
        # Interchange writes glTF parts to <dest>/part_X/StaticMeshes/... and import_file does not save: save them all
        # before the level, or the map references packages that never reach disk (pip1, 2 Dec: Pip invisible).
        if not unreal.EditorAssetLibrary.save_directory(PIP_FOLDER, False, True):
            self.ctx.warn("vehicles: saving %s reported a failure" % PIP_FOLDER)
        for k, prop in (("fieldSeat", "field_seat"), ("fieldBay", "field_bay"), ("shopSeat", "shop_seat"), ("shopBay", "shop_bay")):
            if r.get(k):
                a.set_editor_property(prop, _world_tf(r[k]))
        if r.get("legacyFieldSeat") and r.get("legacyFieldBay"):
            a.set_editor_property("has_legacy_seats", True)
            a.set_editor_property("legacy_field_seat", _world_tf(r["legacyFieldSeat"]))
            a.set_editor_property("legacy_field_bay", _world_tf(r["legacyFieldBay"]))
        if r.get("westRoadCentre"):
            a.set_editor_property("west_road_centre", ue.vec(r["westRoadCentre"]))
            a.set_editor_property("west_road_size", ue.vec(r["westRoadSize"]))
        a.set_editor_property("hearing_range", float(r["hearingRange"]))
        a.set_editor_property("parking_range", float(r["parkingRange"]))
        a.set_editor_property("strut_travel", float(r.get("strutTravel", .16)))
        for k, prop in (("distressCall", "distress_call"), ("firstAnswer", "first_answer"), ("fieldAnswer", "field_answer"),
                        ("linkRequest", "link_request"), ("linkedAnswer", "linked_answer"), ("waitingAnswer", "waiting_answer")):
            a.set_editor_property(prop, r.get(k) or "")
        if r.get("call"):
            snd = ue.load(paths.audio_asset_path(r["call"]))
            if snd is not None:
                a.set_editor_property("call", snd)
        a.set_editor_property("director", director)
        for kind, key in (("Tray", "tray"), ("BrushRack", "brushRack"), ("SpindleRack", "spindleRack"), ("Shop", "shop")):
            rec = r.get(key)
            if not rec:
                continue
            pp = ue.spawn(classes["AshfallPipPost"], "Pip post %s" % kind, tags=(TAG, "pip.post." + kind), folder=FOLDER)
            ue.set_actor_transform(pp, _pt(rec["position"]), (0, 0, 0, 1))
            pp.set_editor_property("kind", _enum("AshfallPipPostKind", PIP_POSTS[kind]))
            pp.set_editor_property("range", float(rec.get("range", 2.5)) * 100.0)
            pp.set_editor_property("pip", a)


def copy_data(ctx):
    dest = paths.DATA_JSON_DEST / "Pip"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(paths.REPO / "unity/AthenHill/Assets/AthenHill/Resources/PipVoice/lines.json", dest / "lines.json")
    vdest = paths.DATA_JSON_DEST / "Vehicles"
    vdest.mkdir(parents=True, exist_ok=True)
    route = paths.EXPORT / "vehicles" / "growers_route.json"
    if route.exists():
        shutil.copyfile(route, vdest / "growers_route.json")
    ctx.info("vehicles: copied Pip lines.json and the Growers route to %s, %s" % (dest, vdest))


def run(ctx, opts, scene=None):
    if not SRC.exists():
        ctx.error("vehicles.json not found: %s (run port/tools/vehicles/export_vehicles.py)" % SRC)
        return {"counts": {"failed": 1}}
    copy_data(ctx)
    if scene is None:
        scene = json.loads(paths.SCENE_JSON.read_text())
    step = Step(ctx, scene)
    step.run(json.loads(SRC.read_text()))
    ctx.write_json("vehicles-report.json", {"counts": step.counts})
    ctx.info("vehicles: %s" % step.counts)
    return {"counts": step.counts}
