"""Step `verify`: L_Ward against the place manifest and scene.json.

Failures (non-zero exit through run_pass): level counts differ from what `place` recorded; assets that in-scope
renderers, decals or materials need are missing (unless --allow-missing); instances outside
units.WORLD_BOUNDS_*; a slice camera missing. Everything else is reported. verify-report.json in the run dir.
"""
import json

import unreal

from . import paths, scene as S, ue, units

CLS = {"landmarks": "/Script/Ashfall.AshfallLandmark", "npcs": "/Script/Ashfall.AshfallNpc",
       "dayCycle": "/Script/Ashfall.AshfallDayCycle", "colliderSet": "/Script/Ashfall.AshfallColliderSet"}


def _inside(p):
    return all(units.WORLD_BOUNDS_MIN_CM[i] <= p[i] <= units.WORLD_BOUNDS_MAX_CM[i] for i in range(3))


def level_counts(ctx):
    counts = {k: 0 for k in ("instances", "ismComponents", "containers", "lights", "decals", "cameras", "landmarks",
                             "npcs", "reflectionProbes", "audioSources", "meshColliders", "primitiveColliders",
                             "playerStart", "dayCycle")}
    outside, camera_names = [], set()
    classes = {k: ue.load_project_class(v) for k, v in CLS.items()}
    for a in ue.imported_actors():
        if a.actor_has_tag("ashfall.container"):
            counts["containers"] += 1
            for comp in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
                n = comp.get_instance_count()
                counts["ismComponents"] += 1
                counts["instances"] += n
                for i in range(n):
                    ret = comp.get_instance_transform(i, True)
                    t = ret[1] if isinstance(ret, tuple) else ret
                    loc = t.translation
                    p = (float(loc.x), float(loc.y), float(loc.z))
                    if not _inside(p):
                        outside.append({"component": comp.get_name(), "index": i, "location": p})
        elif a.actor_has_tag("collider.mesh"):
            counts["meshColliders"] += 1
        elif isinstance(a, unreal.Light):
            counts["lights"] += 1
        elif isinstance(a, unreal.DecalActor):
            counts["decals"] += 1
        elif isinstance(a, unreal.CameraActor):
            counts["cameras"] += 1
            camera_names.add(str(a.get_actor_label()))
        elif isinstance(a, unreal.ReflectionCapture):
            counts["reflectionProbes"] += 1
        elif isinstance(a, unreal.AmbientSound):
            counts["audioSources"] += 1
        elif isinstance(a, unreal.PlayerStart):
            counts["playerStart"] += 1
        elif classes["landmarks"] and isinstance(a, classes["landmarks"]):
            counts["landmarks"] += 1
        elif classes["npcs"] and isinstance(a, classes["npcs"]):
            counts["npcs"] += 1
        elif classes["dayCycle"] and isinstance(a, classes["dayCycle"]):
            counts["dayCycle"] += 1
        elif classes["colliderSet"] and isinstance(a, classes["colliderSet"]):
            for prop in ("boxes", "capsules", "spheres"):
                counts["primitiveColliders"] += len(a.get_editor_property(prop))
    return counts, outside, camera_names


def missing_assets(scene, only_slice):
    renderers = S.static_renderers(scene, only_slice)
    meshes = {r["mesh"] for r in renderers}
    mats = {m for r in renderers for m in r.get("materials") or [] if m} | {d["material"] for d in scene["decals"]}
    mat_idx = S.index(scene, "materials")
    tex_idx = S.index(scene, "textures")
    texs = set()
    for mk in mats:
        pbr = (mat_idx.get(mk) or {}).get("pbr") or {}
        texs |= {pbr[s] for s in ("baseColorTex", "normalTex", "metallicTex", "roughnessTex", "occlusionTex",
                                  "emissiveTex") if pbr.get(s)}
    mesh_idx = S.index(scene, "meshes")
    out = {"meshes": sorted(k for k in meshes if mesh_idx.get(k, {}).get("file") and not ue.exists(paths.mesh_path(k))),
           "emptySourceMeshes": sorted(k for k in meshes if not mesh_idx.get(k, {}).get("file")),
           "materials": sorted(k for k in mats if not ue.exists(paths.material_instance_path(k))),
           "textures": sorted(k for k in texs if not ue.exists(paths.texture_path(k))
                              and not S.texture_skip_reason(tex_idx.get(k, {"file": None}))),
           "unsupportedTextures": sorted(k for k in texs if S.texture_skip_reason(tex_idx.get(k, {"file": None}))),
           "masters": sorted(m for m in S.ALL_MASTERS if not ue.exists(paths.master_path(m)))}
    if not ue.exists(paths.MPC):
        out["masters"].append("MPC_Ward")
    return out


def run(ctx, opts, scene=None):
    scene = scene or S.load_valid(opts.scene)[0]
    manifest_file = paths.IMPORT_STATE / "place-manifest.json"
    manifest = json.loads(manifest_file.read_text()) if manifest_file.exists() else None
    only_slice = manifest["onlySlice"] if manifest else opts.only_slice
    ue.open_or_create_level(paths.MAP_WARD)
    counts, outside, camera_names = level_counts(ctx)
    failures = []
    if manifest is None:
        failures.append("no place manifest (run the place step first)")
    else:
        for k, n in manifest["placed"].items():
            if k in counts and counts[k] != n:
                failures.append("%s: level has %d, place recorded %d" % (k, counts[k], n))
    scene_expect = {"instances": len(S.static_renderers(scene, only_slice)),
                    "lights": len(scene["lights"]), "decals": len(scene["decals"]), "cameras": len(scene["cameras"]),
                    "landmarks": len(scene["landmarks"]), "npcs": len(scene["npcs"]),
                    "reflectionProbes": len(scene["reflectionProbes"])}
    shortfall = {k: n - counts.get(k, 0) for k, n in scene_expect.items() if counts.get(k, 0) != n}
    missing = missing_assets(scene, only_slice)
    blocking = {k: v for k, v in missing.items() if v and k not in ("unsupportedTextures", "emptySourceMeshes")}
    if blocking and not opts.allow_missing:
        failures.append("missing assets: %s" % {k: len(v) for k, v in blocking.items()})
    if outside:
        failures.append("%d instances outside world bounds" % len(outside))
    missing_cams = sorted(set(scene.get("sliceCameras") or []) - camera_names)
    if missing_cams:
        failures.append("slice cameras missing: %s" % missing_cams)
    report = {"ok": not failures, "failures": failures, "levelCounts": counts, "sceneExpected": scene_expect,
              "shortfallVsScene": shortfall, "skippedByPlace": (manifest or {}).get("skipped"),
              "missingAssets": missing, "outsideWorldBounds": outside[:200], "outsideCount": len(outside),
              "onlySlice": only_slice}
    ctx.write_json("verify-report.json", report)
    for f in failures:
        ctx.error("verify: %s" % f)
    ctx.info("verify %s: %s" % ("PASS" if not failures else "FAIL", counts))
    return {"ok": not failures, "counts": counts}
