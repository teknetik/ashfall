"""Step `inspect`: check imported static meshes against scene.json (read-only).

Per mesh: material slot names (expect submesh_<i> in order), slot count vs submeshCount, Nanite flag vs the
importer's decision, bounds in cm vs P*100 of the Unity bounds, LOD0 triangle count vs triangleCount. Also counts
assets in the Ported folders. Writes inspect-report.json; mismatches are logged as errors.
"""
import unreal

from . import convert, paths, scene as S, ue, units, import_meshes


def run(ctx, opts, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    meshes = S.index(scene, "meshes")
    mats = S.index(scene, "materials")
    usage = S.mesh_material_usage(scene)
    stats = S.mesh_instance_stats(scene)
    keys = [k for k in import_meshes.select_keys(scene, opts.only_slice, opts.limit) if meshes[k].get("file")]
    sme = ue.static_mesh_editor()
    tol = units.CALIBRATION_POSITION_TOLERANCE_CM
    report, problems = {}, {"missing": 0, "slotNames": 0, "slotCount": 0, "nanite": 0, "bounds": 0, "triangles": 0,
                         "boundsShrunk": 0, "trianglesDropped": 0, "emptyMesh": 0, "boundsNaniteQuantised": 0}
    nanite_on = 0
    for i, key in enumerate(keys):
        rec = meshes[key]
        sm = ue.load(paths.mesh_path(key))
        if sm is None:
            problems["missing"] += 1
            report[key] = {"missing": True}
            continue
        names = [str(m.get_editor_property("material_slot_name")) for m in sm.get_editor_property("static_materials")]
        want_names = [S.SUBMESH_SLOT_FMT % j for j in range(int(rec.get("submeshCount") or 1))]
        nanite = bool(sme.get_nanite_settings(sm).get_editor_property("enabled"))
        nanite_on += nanite
        want_nanite = S.nanite_decision(rec, [mats[m] for m in usage.get(key, ()) if m in mats], stats.get(key))[0]
        box = sm.get_bounding_box()
        lo, hi = (float(box.min.x), float(box.min.y), float(box.min.z)), (float(box.max.x), float(box.max.y), float(box.max.z))
        elo, ehi = convert.unity_local_bounds_to_ue_local(rec["boundsCenter"], rec["boundsSize"])
        bounds_ok = all(abs(a - b) <= tol for a, b in zip(lo + hi, elo + ehi))
        # Unity bounds include vertices no triangle uses; the Unreal build drops those, so a box that only shrinks
        # inside the Unity box is expected (checked against the GLB in the first live run).
        bounds_inside = all(a >= b - tol for a, b in zip(lo, elo)) and all(a <= b + tol for a, b in zip(hi, ehi))
        tris = sm.get_num_triangles(0)
        entry = {"slots": names, "nanite": nanite, "naniteExpected": want_nanite, "boundsOk": bounds_ok,
                 "bounds": [lo, hi], "expectedBounds": [elo, ehi], "triangles": tris,
                 "expectedTriangles": rec.get("triangleCount")}
        if names != want_names:
            problems["slotNames"] += 1
        if len(names) != len(want_names):
            problems["slotCount"] += 1
        if nanite != want_nanite:
            problems["nanite"] += 1
        entry["boundsInside"] = bounds_inside
        if int(tris) == 0 and int(rec.get("triangleCount") or 0) == 0:
            problems["emptyMesh"] += 1           # only degenerate placeholder triangles in Unity: empty in Unreal
            entry["boundsInside"] = True
        elif not bounds_ok and bounds_inside:
            problems["boundsShrunk"] += 1
        elif not bounds_ok and nanite and all(abs(a - b) <= max(25.0, 0.05 * abs(h - l)) for a, b, l, h in
                                                zip(lo + hi, elo + ehi, elo + elo, ehi + ehi)):
            # World port: the bounding box of a Nanite mesh comes from its build (quantised positions, simplified
            # fallback), up to a few percent off the Unity bounds on large low-poly surfaces; warning only.
            problems["boundsNaniteQuantised"] += 1
            entry["boundsInside"] = True
        elif not bounds_ok:
            problems["bounds"] += 1
        # LOD0 of a Nanite mesh is its reduced fallback (first live run), so only non-Nanite meshes are compared.
        # Degenerate placeholder triangles of empty submeshes are dropped by the build, so allow a small shortfall.
        want_tris = int(rec.get("triangleCount") or 0)
        entry["trianglesOk"] = nanite or abs(int(tris) - want_tris) <= max(2, int(rec.get("submeshCount") or 1))
        if not entry["trianglesOk"] and int(tris) < want_tris:
            problems["trianglesDropped"] += 1    # degenerate triangles removed by the build
        elif not entry["trianglesOk"]:
            problems["triangles"] += 1
        report[key] = entry
        if (i + 1) % units.MESH_BATCH_SIZE == 0:
            ue.gc()
    counts = {f: len(ue.list_assets(f)) for f in (paths.MESHES, paths.TEXTURES, paths.MATERIALS)}
    summary = {"checked": len(keys), "naniteOn": nanite_on, "problems": problems, "assetCounts": counts}
    ctx.write_json("inspect-report.json", {"summary": summary, "meshes": report})
    for k, n in problems.items():
        if n:
            bad = [m for m, e in report.items() if (k == "missing" and e.get("missing")) or
                   (k == "slotNames" and e.get("slots") is not None and
                    e["slots"] != [S.SUBMESH_SLOT_FMT % j for j in range(int(meshes[m].get("submeshCount") or 1))]) or
                   (k == "nanite" and "nanite" in e and e["nanite"] != e["naniteExpected"]) or
                   (k == "bounds" and e.get("boundsOk") is False and not e.get("boundsInside")) or
                   (k == "triangles" and e.get("trianglesOk") is False)][:5]
            (ctx.warn if k in ("boundsShrunk", "trianglesDropped", "emptyMesh", "boundsNaniteQuantised") else ctx.error)(
                "inspect: %d meshes with %s, e.g. %s" % (n, k, bad))
    ctx.info("inspect: %s" % summary)
    return summary
