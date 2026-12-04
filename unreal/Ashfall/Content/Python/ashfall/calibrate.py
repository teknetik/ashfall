"""Step `calibrate`: import port/export/calibration, place it in a throwaway level and compare what Unreal reports
against the exporter's `calibration` block (Unity world values, converted with convert.py). One report settles the
basis change and the three facing offsets (convert.FACING_OFFSETS) before any bulk import.

Each item in calibration-report.json (run dir and import-state/) has ok / expected / actual:
  meshLocalBounds        imported StaticMesh bounds vs P*100 applied to the Unity mesh bounds (glTF axis mapping)
  matrixAgreement        the exported renderer matrix maps markerCornerLocal to markerCornerWorld (exporter check)
  markerCornerWorld      the placed actor's transform applied to the converted local marker corner
  boxCornerWorld0/1      the same for both box corners
  cameraForward/Up       camera actor forward/up vs the converted cameraForwardWorld / Unity up
  spotForward            light component forward vs the converted spotForwardWorld
  decalForward           decal component X (projection axis) vs the converted decalForwardWorld; the projection sign
                         is only visible in a render
The step fails (non-zero exit) when any item fails or the calibration block is missing.
"""
import json

import unreal

from . import convert, import_meshes, paths, scene as S, ue, units

BOX_CORNERS_LOCAL = ((-0.5, -1.0, -1.5), (0.5, 1.0, 1.5))   # exporter: 1 x 2 x 3 m box centred on its pivot


def _v(u):
    return (float(u.x), float(u.y), float(u.z))


def _pos_item(expected, actual):
    err = convert.norm(convert.sub(actual, expected))
    return {"ok": err <= units.CALIBRATION_POSITION_TOLERANCE_CM, "expected": expected, "actual": actual,
            "errorCm": err}


def _dir_item(expected, actual):
    d = convert.dot(actual, expected) / max(convert.norm(actual) * convert.norm(expected), 1e-12)
    return {"ok": 1.0 - d <= units.CALIBRATION_DIRECTION_TOLERANCE, "expected": expected, "actual": actual, "dot": d}


def _world_transform(actor):
    try:
        return actor.get_actor_transform()
    except AttributeError:
        return actor.get_root_component().get_world_transform()


def run(ctx, opts, scene=None):
    cal, warnings = S.load_valid(paths.CALIBRATION_JSON)
    for w in warnings:
        ctx.warn("calibration scene: %s" % w)
    block = cal.get("calibration")
    items = {}
    report = {"facingOffsets": {k: list(v) for k, v in convert.FACING_OFFSETS.items()}, "items": items}
    if not block:
        ctx.error("calibration scene.json has no `calibration` block")
    meshes = S.index(cal, "meshes")
    tol = units.CALIBRATION_POSITION_TOLERANCE_CM
    imported = {}
    for key, rec in meshes.items():
        if not rec.get("file"):
            ctx.error("calibration mesh %s has no file: %s" % (key, rec.get("error")))
            continue
        imported[key] = import_meshes.import_static_mesh(paths.repo_file(rec["file"]),
                                                         paths.mesh_path(key, paths.CALIBRATION_MESHES), False)
    ue.open_or_create_level(paths.MAP_CALIBRATION)
    ue.remove_imported_actors()

    for r in S.static_renderers(cal):
        rec, sm = meshes[r["mesh"]], imported.get(r["mesh"])
        if sm is None:
            continue
        box = sm.get_bounding_box()
        actual = (_v(box.min), _v(box.max))
        exp = convert.unity_local_bounds_to_ue_local(rec["boundsCenter"], rec["boundsSize"])
        items["meshLocalBounds"] = {"ok": all(abs(a - e) <= tol for pa, pe in zip(actual, exp) for a, e in zip(pa, pe)),
                                    "expected": exp, "actual": actual,
                                    "slots": ue.static_mesh_slot_count(sm), "submeshCount": rec.get("submeshCount")}
        t = convert.unity_matrix_to_ue(r["matrix"])
        a = ue.spawn(unreal.StaticMeshActor, "CAL %s" % r["path"], tags=S.actor_tags(r["path"]), folder="Calibration")
        ue.set_actor_transform(a, t["location"], t["rotation"], t["scale"])
        smc = a.get_editor_property("static_mesh_component")
        smc.set_static_mesh(sm)
        wt = _world_transform(a)

        def placed(local_unity):
            return _v(wt.transform_location(ue.vec(convert.unity_point_to_ue(local_unity))))

        if block:
            local = tuple(block["markerCornerLocal"])
            expected = convert.unity_point_to_ue(block["markerCornerWorld"])
            items["matrixAgreement"] = _pos_item(expected, convert.unity_world_point_to_ue(r["matrix"], local))
            items["markerCornerWorld"] = _pos_item(expected, placed(local))
            for i, (corner_local, corner_world) in enumerate(zip(BOX_CORNERS_LOCAL, block.get("boxCornersWorld") or [])):
                items["boxCornerWorld%d" % i] = _pos_item(convert.unity_point_to_ue(corner_world), placed(corner_local))

    for c in cal["cameras"]:
        q = convert.unity_rotation_to_ue_facing(c["rotation"], "camera")
        a = ue.spawn(unreal.CameraActor, c["name"], tags=(c["name"],), folder="Calibration")
        ue.set_actor_transform(a, convert.unity_point_to_ue(c["position"]), q)
        if block:
            items["cameraForward"] = _dir_item(convert.unity_dir_to_ue(block["cameraForwardWorld"]),
                                               _v(a.get_actor_forward_vector()))
        items["cameraUp"] = _dir_item(convert.unity_dir_to_ue(convert.quat_rotate(c["rotation"], (0, 1, 0))),
                                      _v(a.get_actor_up_vector()))

    actor_cls = {"spot": unreal.SpotLight, "point": unreal.PointLight, "directional": unreal.DirectionalLight}
    for l in cal["lights"]:
        a = ue.spawn(actor_cls[l["type"]], "CAL light %s" % l["path"], tags=S.actor_tags(l["path"]), folder="Calibration")
        ue.set_actor_transform(a, convert.unity_point_to_ue(l["position"]),
                               convert.unity_rotation_to_ue_facing(l["rotation"], "light"))
        if block and l["type"] == "spot":
            items["spotForward"] = _dir_item(convert.unity_dir_to_ue(block["spotForwardWorld"]),
                                             _v(ue.component(a, unreal.LightComponent).get_forward_vector()))

    for d in cal["decals"]:
        loc, q, half = convert.decal_placement(d["position"], d["rotation"], d["size"], d.get("pivot") or (0, 0, 0))
        a = ue.spawn(unreal.DecalActor, "CAL decal", tags=S.actor_tags(d["path"]), folder="Calibration")
        ue.set_actor_transform(a, loc, q)
        comp = ue.component(a, unreal.DecalComponent)
        comp.set_editor_property("decal_size", ue.vec(half))
        decal_master = ue.load(paths.master_path("M_WardDecal"))
        if decal_master is not None:
            comp.set_decal_material(decal_master)
        if block:
            item = _dir_item(convert.unity_dir_to_ue(block["decalForwardWorld"]), _v(comp.get_forward_vector()))
            item["halfExtentCm"] = half
            item["note"] = ("UDecalComponent projects along its X axis; confirm the sign in a render (texture on the "
                            "far face -> FACING_OFFSETS['decal'] becomes a -90 yaw)")
            items["decalForward"] = item

    ue.save_level()
    expected_items = ["meshLocalBounds", "matrixAgreement", "markerCornerWorld", "boxCornerWorld0", "boxCornerWorld1",
                      "cameraForward", "cameraUp", "spotForward", "decalForward"]
    failed = [k for k in expected_items if not items.get(k, {}).get("ok")]
    report.update(ok=not failed and bool(block), failed=failed,
                  summary={k: ("PASS" if items.get(k, {}).get("ok") else "FAIL" if k in items else "MISSING")
                           for k in expected_items})
    ctx.write_json("calibration-report.json", report)
    paths.IMPORT_STATE.mkdir(parents=True, exist_ok=True)
    (paths.IMPORT_STATE / "calibration-report.json").write_text(json.dumps(report, indent=2, sort_keys=True,
                                                                           default=list))
    for k, v in report["summary"].items():
        (ctx.info if v == "PASS" else ctx.error)("calibration %s: %s" % (k, v))
    return {"ok": report["ok"], "summary": report["summary"]}
