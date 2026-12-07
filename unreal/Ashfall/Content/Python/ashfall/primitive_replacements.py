"""Step `primitive-replacements`: replace standalone Unity primitive placeholder objects
(SM_builtin_cube / SM_builtin_cylinder) in L_Ward.umap with 28 distinct fal/Rodin v2.5 PBR assets.

Reads:
  unreal/Ashfall/SourceArt/RodinPrimitives/placement_manifest.json
  unreal/Ashfall/SourceArt/RodinPrimitives/raw/<asset_id>.glb
  (optional) unreal/Ashfall/Content/Python/ashfall/primitive_replacements_config.json

Idempotent:
  - Destroys existing actors tagged `ashfall.rodin_primitives` before re-spawning.
  - Surgically removes only ISM instances matching `source_pieces` world locations (within 20 cm)
    on container / batch ISM actors, leaving architectural terraces, streets, and wall patches untouched.
  - Updates dynamic `AAshfallCargoCrate` actors (`Crate 0..2`) to use `SM_karaveen_provision_crate`.
  - Saves `SM_rusted_padlock` at `/Game/Ashfall/Ported/RodinPrimitives/rusted_padlock/SM_rusted_padlock`
    for `AAshfallLockedSalvageCache` in C++.
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

if __package__ in (None, ""):
    _PY_ROOT = Path(__file__).resolve().parents[1]
    if str(_PY_ROOT) not in sys.path:
        sys.path.insert(0, str(_PY_ROOT))

from ashfall import convert, paths  # noqa: E402

try:
    import unreal  # noqa: E402
    from ashfall import import_meshes, import_textures, scene as S, ue  # noqa: E402
except ImportError:  # plain python3 unit tests
    unreal = None
    import_meshes = None
    import_textures = None
    S = None
    ue = None


TAG = "ashfall.rodin_primitives"
FOLDER = "Ashfall/RodinPrimitives"
DEST_ROOT = paths.PORTED + "/RodinPrimitives"
MASTER_PATH = paths.master_path("M_WardStandard_TwoSided")
MANIFEST_PATH = paths.REPO / "unreal" / "Ashfall" / "SourceArt" / "RodinPrimitives" / "placement_manifest.json"
RAW_DIR = paths.REPO / "unreal" / "Ashfall" / "SourceArt" / "RodinPrimitives" / "raw"
CONFIG_PATH = Path(__file__).with_name("primitive_replacements_config.json")

NO_COLLISION_SMALL_ASSETS = {
    "field_data_slate",
    "scavenger_field_notebook",
    "cairn_marked_stone_plaque",
    "telemetry_report_receiver",
    "freight_cargo_pallet",
    "loading_rail_section",
}


# ---------------------------------------------------------------------------
# Engine-free helpers (tested by Tools/tests/test_primitive_replacements.py)
# ---------------------------------------------------------------------------

def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_config(path: Path = CONFIG_PATH) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def extract_glb_texture_roles(glb_path: Path) -> dict[str, tuple[str, bytes]]:
    """Extract embedded PBR images from a GLB keyed by role ('color', 'normal', 'data', 'occlusion', 'emissive').

    Resolves indices through gltf['materials'][0] first, then falls back to image names.
    """
    b = Path(glb_path).read_bytes()
    if len(b) < 20 or b[:4] != b"glTF":
        raise ValueError(f"Not a valid GLB file: {glb_path}")
    jl = struct.unpack("<I", b[12:16])[0]
    js = json.loads(b[20:20 + jl])
    bin_chunk = b[20 + jl + 8:]

    images = js.get("images", [])
    textures = js.get("textures", [])
    buffer_views = js.get("bufferViews", [])

    def read_img(img_idx: int) -> tuple[str, bytes]:
        img = images[img_idx]
        bv = buffer_views[img["bufferView"]]
        offset = int(bv.get("byteOffset", 0))
        length = int(bv["byteLength"])
        mime = img.get("mimeType", "image/png")
        ext = "png" if "png" in mime else "jpg"
        return ext, bin_chunk[offset:offset + length]

    def img_idx_from_tex(tex_ref) -> int | None:
        if not isinstance(tex_ref, dict) or "index" not in tex_ref:
            return None
        ti = int(tex_ref["index"])
        if 0 <= ti < len(textures) and "source" in textures[ti]:
            return int(textures[ti]["source"])
        return None

    out: dict[str, tuple[str, bytes]] = {}
    used_indices: set[int] = set()
    mats = js.get("materials", [])
    if mats:
        mat0 = mats[0]
        pbr = mat0.get("pbrMetallicRoughness") or {}
        role_refs = (
            ("color", pbr.get("baseColorTexture")),
            ("data", pbr.get("metallicRoughnessTexture")),
            ("normal", mat0.get("normalTexture")),
            ("occlusion", mat0.get("occlusionTexture")),
            ("emissive", mat0.get("emissiveTexture")),
        )
        for role, ref in role_refs:
            idx = img_idx_from_tex(ref)
            if idx is not None and 0 <= idx < len(images):
                if role == "occlusion" and "data" in out and idx in used_indices:
                    continue  # packed ORM shares the data map
                out[role] = read_img(idx)
                used_indices.add(idx)

    # Fallback by image name for any missing role
    name_map = {
        "texture_diffuse": "color",
        "basecolor": "color",
        "albedo": "color",
        "texture_normal": "normal",
        "normal": "normal",
        "texture_metallic-texture_roughness": "data",
        "metallicroughness": "data",
    }
    for idx, img in enumerate(images):
        if idx in used_indices:
            continue
        nm = (img.get("name") or "").lower().strip()
        for key, role in name_map.items():
            if key in nm and role not in out:
                out[role] = read_img(idx)
                used_indices.add(idx)
                break
    return out


def compute_uniform_scale(
    mesh_size_cm: tuple[float, float, float],
    target_size_m: tuple[float, float, float],
    fit_mode: str,
    max_footprint_ratio: float = 1.85,
) -> tuple[float, bool]:
    """Compute uniform Unreal scale from imported mesh local size (cm) and target Unity size (W, H, D in m).

    Returns `(scale, was_clamped)`.
    """
    mx = max(float(mesh_size_cm[0]), 1e-3)
    my = max(float(mesh_size_cm[1]), 1e-3)
    mz = max(float(mesh_size_cm[2]), 1e-3)
    tw_cm = max(float(target_size_m[0]) * 100.0, 1.0)
    th_cm = max(float(target_size_m[1]) * 100.0, 0.5)
    td_cm = max(float(target_size_m[2]) * 100.0, 1.0)

    clamped = False
    if fit_mode == "max_xy":
        s = max(tw_cm, td_cm) / max(mx, my)
    else:
        s = th_cm / mz
        if max(tw_cm, td_cm) >= 35.0:
            max_allowed_xy = max(tw_cm, td_cm) * max_footprint_ratio
            actual_max_xy = max(mx * s, my * s)
            if actual_max_xy > max_allowed_xy:
                s = max_allowed_xy / max(mx, my)
                clamped = True
    return round(float(s), 6), clamped


def compute_grounded_z(actor_z: float, bounds_origin_z: float, bounds_extent_z: float, target_min_z: float) -> float:
    """Shift actor Z so its world AABB bottom lands cleanly at target_min_z."""
    cur_min_z = float(bounds_origin_z) - float(bounds_extent_z)
    return float(actor_z) + (float(target_min_z) - cur_min_z)


def quat_mul(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    return convert.quat_mul(a, b)


def apply_yaw_offset_quat(ue_quat: tuple[float, float, float, float], yaw_offset_deg: float) -> tuple[float, float, float, float]:
    """Pre-apply a Z-axis yaw offset (in Unreal degrees) in the actor's local frame."""
    if abs(float(yaw_offset_deg)) < 1e-6:
        return tuple(float(x) for x in ue_quat)
    h = math.radians(float(yaw_offset_deg)) * 0.5
    q_off = (0.0, 0.0, math.sin(h), math.cos(h))
    return convert.quat_normalize(convert.quat_mul(tuple(float(x) for x in ue_quat), q_off))


def find_matching_instance_indices(
    instance_locations: list[tuple[float, float, float]],
    target_locations: list[tuple[float, float, float]],
    tolerance_cm: float = 20.0,
) -> list[int]:
    """Match each target location to at most one nearest ISM instance within tolerance_cm.

    Returns matched instance indices sorted descending so `remove_instance(idx)` is index-safe.
    """
    r2 = float(tolerance_cm) * float(tolerance_cm)
    matched: set[int] = set()
    for tx, ty, tz in target_locations:
        best_idx = None
        best_d2 = r2 + 1.0
        for idx, (ix, iy, iz) in enumerate(instance_locations):
            if idx in matched:
                continue
            dx = ix - tx
            dy = iy - ty
            dz = iz - tz
            d2 = dx * dx + dy * dy + dz * dz
            if d2 <= r2 and d2 < best_d2:
                best_d2 = d2
                best_idx = idx
        if best_idx is not None:
            matched.add(best_idx)
    return sorted(matched, reverse=True)


# ---------------------------------------------------------------------------
# Unreal Editor implementation
# ---------------------------------------------------------------------------

def _import_asset_textures(ctx, asset_id: str, glb_path: Path, force: bool) -> dict[str, object]:
    role_data = extract_glb_texture_roles(glb_path)
    tmp_dir = paths.REPO / "port" / "export" / "textures" / "rodin_primitives"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for role, (ext, payload) in role_data.items():
        tmp_file = tmp_dir / f"{asset_id}_{role}.{ext}"
        if not tmp_file.exists() or tmp_file.stat().st_size != len(payload):
            tmp_file.write_bytes(payload)
        suffix = {
            "color": "BaseColor",
            "normal": "Normal",
            "data": "MetalRough",
            "occlusion": "Occlusion",
            "emissive": "Emissive",
        }[role]
        dest = f"{DEST_ROOT}/{asset_id}/T_{asset_id}_{suffix}"
        tex_role = "color" if role in ("color", "emissive") else ("normal" if role == "normal" else "data")
        if force or not ue.exists(dest) or not paths.is_newer_than(dest, tmp_file):
            tex = import_textures.import_texture(tmp_file, dest, S.texture_settings({}, {tex_role}), ctx)
        else:
            tex = ue.load(dest)
        out[role] = tex
    return out


def _build_asset_material(asset_id: str, tex: dict[str, object], master) -> object:
    lib = ue.mel()
    mi_path = f"{DEST_ROOT}/{asset_id}/MI_{asset_id}"
    mi = ue.create_asset(mi_path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    lib.set_material_instance_parent(mi, master)
    lib.clear_all_material_instance_parameters(mi)

    lib.set_material_instance_vector_parameter_value(mi, unreal.Name("BaseColor"), unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    lib.set_material_instance_vector_parameter_value(mi, unreal.Name("UVTransform"), unreal.LinearColor(1.0, 1.0, 0.0, 0.0))
    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("NormalScale"), 1.0)
    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("Metallic"), 1.0)
    lib.set_material_instance_vector_parameter_value(mi, unreal.Name("MetallicChannel"), unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("Roughness"), 1.0)
    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("RoughnessIsSmoothness"), 0.0)
    lib.set_material_instance_vector_parameter_value(mi, unreal.Name("RoughnessChannel"), unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("OcclusionStrength"), 1.0 if ("occlusion" in tex or "data" in tex) else 0.0)
    lib.set_material_instance_vector_parameter_value(mi, unreal.Name("OcclusionChannel"), unreal.LinearColor(1.0, 0.0, 0.0, 0.0))
    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("UseLampStrength"), 0.0)
    lib.set_material_instance_scalar_parameter_value(mi, unreal.Name("EmissiveScale"), 1.0 if "emissive" in tex else 0.0)
    lib.set_material_instance_vector_parameter_value(mi, unreal.Name("EmissiveColor"), unreal.LinearColor(1.0, 1.0, 1.0, 1.0) if "emissive" in tex else unreal.LinearColor(0.0, 0.0, 0.0, 1.0))

    if tex.get("color") is not None:
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("BaseColorTex"), tex["color"])
    if tex.get("normal") is not None:
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("NormalTex"), tex["normal"])
    if tex.get("data") is not None:
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("MetallicTex"), tex["data"])
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("RoughnessTex"), tex["data"])
    if tex.get("occlusion") is not None:
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("OcclusionTex"), tex["occlusion"])
    elif tex.get("data") is not None:
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("OcclusionTex"), tex["data"])
    if tex.get("emissive") is not None:
        lib.set_material_instance_texture_parameter_value(mi, unreal.Name("EmissiveTex"), tex["emissive"])

    lib.update_material_instance(mi)
    ue.save(mi)
    return mi


def _import_asset_mesh(asset_id: str, glb_path: Path, mi, force: bool, enable_complex_collision: bool) -> object:
    sm_path = f"{DEST_ROOT}/{asset_id}/SM_{asset_id}"
    if force or not ue.exists(sm_path) or not paths.is_newer_than(sm_path, glb_path):
        sm = import_meshes.import_static_mesh(glb_path, sm_path, build_nanite=True)
    else:
        sm = ue.load(sm_path)
    if sm is None:
        raise RuntimeError(f"Failed to load/import StaticMesh {sm_path}")
    for j in range(ue.static_mesh_slot_count(sm)):
        sm.set_material(j, mi)
    ns = sm.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    if enable_complex_collision:
        ns.set_editor_property("fallback_target", ue.enum_value("NaniteFallbackTarget", "PERCENT_TRIANGLES"))
        ns.set_editor_property("fallback_percent_triangles", 1.0)
        sm.set_editor_property("nanite_settings", ns)
        ue.static_mesh_editor().set_collision_complexity(sm, ue.enum_value("CollisionTraceFlag", "CTF_USE_COMPLEX_AS_SIMPLE"))
    else:
        sm.set_editor_property("nanite_settings", ns)
    ue.save(sm)
    return sm


def _is_original_ism_actor(actor) -> bool:
    tags = {str(t) for t in actor.tags}
    if TAG in tags or "replacements" in tags or any(t.startswith("collider") for t in tags):
        return False
    if "ashfall.container" in tags:
        return True
    lbl = str(actor.get_actor_label() or "")
    nm = str(actor.get_name() or "")
    return lbl.startswith("Ashfall_ISM_Batch_") or nm.startswith("Ashfall_ISM_Batch_")


def _remove_source_primitive_instances(manifest: dict) -> dict:
    by_pkg: dict[str, list[tuple[float, float, float]]] = {}
    for pl in manifest["placements"]:
        for sp in pl["source_pieces"]:
            loc = sp["ue_world_location"]
            by_pkg.setdefault(sp["mesh_pkg"], []).append((float(loc[0]), float(loc[1]), float(loc[2])))

    removed_by_pkg: dict[str, int] = {}
    scanned_isms = 0
    for actor in list(ue.all_actors()):
        if not _is_original_ism_actor(actor):
            continue
        for comp in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
            sm = comp.get_editor_property("static_mesh")
            if sm is None:
                continue
            pkg = paths.object_path_to_package(sm.get_path_name())
            targets = by_pkg.get(pkg)
            if not targets:
                continue
            scanned_isms += 1
            count = comp.get_instance_count()
            locs = []
            for i in range(count):
                t = comp.get_instance_transform(i, True)
                locs.append((float(t.translation.x), float(t.translation.y), float(t.translation.z)))
            to_remove = find_matching_instance_indices(locs, targets, tolerance_cm=22.0)
            for idx in to_remove:
                comp.remove_instance(idx)
            if to_remove:
                comp.modify()
                removed_by_pkg[pkg] = removed_by_pkg.get(pkg, 0) + len(to_remove)
    return {
        "expectedByPkg": {k: len(v) for k, v in by_pkg.items()},
        "removedByPkg": removed_by_pkg,
        "totalRemoved": sum(removed_by_pkg.values()),
        "scannedIsms": scanned_isms,
    }


def _replace_cargo_crates(sm_crate, mi_crate, cfg: dict) -> dict:
    crate_cls = ue.load_project_class("/Script/Ashfall.AshfallCargoCrate")
    if crate_cls is None or sm_crate is None:
        return {"updated": 0, "reason": "class_or_mesh_missing"}
    box = sm_crate.get_bounding_box()
    mesh_size = (
        float(box.max.x - box.min.x),
        float(box.max.y - box.min.y),
        float(box.max.z - box.min.z),
    )
    scale_val, _ = compute_uniform_scale(mesh_size, (0.51, 0.49, 0.46), "height")
    yaw_off = float((cfg.get("karaveen_provision_crate") or {}).get("yawOffset", 0.0))
    rel_rot = apply_yaw_offset_quat((0.0, 0.0, 0.0, 1.0), yaw_off)

    # Local Z shift so mesh bounding box bottom sits at local_min_z (matching original parts bottom)
    mesh_min_z_scaled = float(box.min.z) * scale_val
    mesh_cx_scaled = ((float(box.min.x) + float(box.max.x)) * 0.5) * scale_val
    mesh_cy_scaled = ((float(box.min.y) + float(box.max.y)) * 0.5) * scale_val

    updated = 0
    for actor in list(ue.all_actors()):
        if not isinstance(actor, crate_cls):
            continue
        local_min_z = 0.0

        part = unreal.AshfallVehiclePart()
        part.set_editor_property("mesh", sm_crate)
        if mi_crate is not None:
            part.set_editor_property("materials", [mi_crate])
        rel_loc = (-mesh_cx_scaled, -mesh_cy_scaled, local_min_z - mesh_min_z_scaled)
        part.set_editor_property("relative", ue.make_transform(rel_loc, rel_rot, (scale_val, scale_val, scale_val)))
        actor.set_editor_property("parts", [part])
        if hasattr(actor, "rerun_construction_scripts"):
            actor.rerun_construction_scripts()
        actor.modify()
        updated += 1
    return {"updated": updated, "scale": scale_val}


def _audit_remaining_primitives() -> list[dict]:
    remaining = []
    for actor in list(ue.all_actors()):
        tags = [str(t) for t in actor.tags]
        if TAG in tags:
            continue
        for cls_type, kind in ((unreal.InstancedStaticMeshComponent, "ISM"), (unreal.StaticMeshComponent, "SMC")):
            for comp in actor.get_components_by_class(cls_type):
                if kind == "SMC" and isinstance(comp, unreal.InstancedStaticMeshComponent):
                    continue
                sm = comp.get_editor_property("static_mesh")
                if sm is None:
                    continue
                pkg = paths.object_path_to_package(sm.get_path_name())
                if "SM_builtin_" in pkg or pkg.startswith("/Engine/BasicShapes/"):
                    cnt = comp.get_instance_count() if kind == "ISM" else 1
                    if cnt > 0:
                        remaining.append({
                            "actor": actor.get_actor_label(),
                            "component": comp.get_name(),
                            "kind": kind,
                            "mesh": pkg,
                            "count": cnt,
                            "visible": bool(comp.get_editor_property("visible")),
                        })
    return remaining


def run(ctx, opts, scene=None):
    del scene
    if unreal is None:
        raise RuntimeError("primitive_replacements.run requires Unreal Editor Python")
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Missing manifest: {MANIFEST_PATH} (run extract_primitive_manifest.py)")

    manifest = load_manifest(MANIFEST_PATH)
    cfg = load_config(CONFIG_PATH)
    master = ue.load(MASTER_PATH)
    if master is None:
        raise RuntimeError(f"Master material missing: {MASTER_PATH}")

    ue.open_or_create_level(paths.MAP_WARD)
    victims = [a for a in ue.all_actors() if a.actor_has_tag(TAG)]
    if victims:
        ue.actors().destroy_actors(victims)
        ctx.info(f"primitive-replacements: destroyed {len(victims)} previous actors")

    # Determine which assets need complex collision on their StaticMesh
    needs_col_by_asset: dict[str, bool] = {}
    for pl in manifest["placements"]:
        aid = pl["asset_id"]
        if not pl["has_existing_collider"] and aid not in NO_COLLISION_SMALL_ASSETS:
            needs_col_by_asset[aid] = True
        else:
            needs_col_by_asset.setdefault(aid, False)

    assets_report = {}
    meshes_by_id = {}
    mis_by_id = {}

    for aid in manifest["asset_ids"]:
        glb = RAW_DIR / f"{aid}.glb"
        if not glb.exists():
            raise FileNotFoundError(f"Missing Rodin GLB for {aid}: {glb}")
        tex = _import_asset_textures(ctx, aid, glb, opts.force)
        mi = _build_asset_material(aid, tex, master)
        sm = _import_asset_mesh(aid, glb, mi, opts.force, enable_complex_collision=needs_col_by_asset.get(aid, False))
        box = sm.get_bounding_box()
        mesh_size = (
            round(float(box.max.x - box.min.x), 2),
            round(float(box.max.y - box.min.y), 2),
            round(float(box.max.z - box.min.z), 2),
        )
        meshes_by_id[aid] = sm
        mis_by_id[aid] = mi
        assets_report[aid] = {
            "mesh": paths.object_path_to_package(sm.get_path_name()),
            "meshSizeCm": list(mesh_size),
            "textures": sorted(tex.keys()),
            "slots": ue.static_mesh_slot_count(sm),
            "complexCollision": needs_col_by_asset.get(aid, False),
        }
        ctx.info(f"primitive-replacements: imported {aid} sizeCm={mesh_size} textures={sorted(tex.keys())}")

    removal_report = _remove_source_primitive_instances(manifest)
    ctx.info(f"primitive-replacements: removed {removal_report['totalRemoved']} source primitive ISM instances")

    placed_report = []
    for pl in manifest["placements"]:
        aid = pl["asset_id"]
        iid = pl["instance_id"]
        sm = meshes_by_id[aid]
        box = sm.get_bounding_box()
        mesh_size = (
            float(box.max.x - box.min.x),
            float(box.max.y - box.min.y),
            float(box.max.z - box.min.z),
        )
        acfg = cfg.get(aid) or {}
        scale_val, was_clamped = compute_uniform_scale(mesh_size, tuple(pl["unity_size_m"]), pl["fit_mode"])
        scale_val *= float(acfg.get("scaleMultiplier", 1.0))

        rot_quat = apply_yaw_offset_quat(tuple(pl["ue_rotation_quat"]), float(acfg.get("yawOffset", 0.0)))
        target_bc = tuple(float(v) for v in pl["ue_bottom_center"])

        act = ue.spawn(
            unreal.StaticMeshActor,
            f"REPL_Prim_{iid}",
            tags=(TAG, f"rodin_prim.{aid}", f"rodin_inst.{iid}"),
            folder=FOLDER,
        )
        ue.set_actor_transform(act, target_bc, rot_quat, (scale_val, scale_val, scale_val))
        smc = act.get_editor_property("static_mesh_component")
        smc.set_static_mesh(sm)
        smc.set_mobility(ue.enum_value("ComponentMobility", "STATIC"))
        smc.set_cast_shadow(True)

        use_rep_col = (not pl["has_existing_collider"]) and (aid not in NO_COLLISION_SMALL_ASSETS)
        if use_rep_col:
            smc.set_collision_profile_name(unreal.Name("BlockAll"))
            smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "QUERY_AND_PHYSICS"))
        else:
            smc.set_collision_enabled(ue.enum_value("CollisionEnabled", "NO_COLLISION"))
            smc.set_collision_profile_name(unreal.Name("NoCollision"))

        # Snap bottom of world AABB flush to target_bc[2]
        orig, ext = act.get_actor_bounds(False)
        cur_loc = act.get_actor_location()
        snapped_z = compute_grounded_z(cur_loc.z, orig.z, ext.z, target_bc[2])
        act.set_actor_location(unreal.Vector(cur_loc.x, cur_loc.y, snapped_z), False, True)
        act.modify()

        placed_report.append({
            "instanceId": iid,
            "assetId": aid,
            "scale": round(scale_val, 5),
            "clamped": was_clamped,
            "collision": "BlockAll" if use_rep_col else "NoCollision",
            "locationCm": [round(float(cur_loc.x), 1), round(float(cur_loc.y), 1), round(float(snapped_z), 1)],
        })

    cargo_report = _replace_cargo_crates(
        meshes_by_id.get("karaveen_provision_crate"),
        mis_by_id.get("karaveen_provision_crate"),
        cfg,
    )
    residual_primitives = _audit_remaining_primitives()

    ue.save_level()

    report = {
        "assetCount": len(assets_report),
        "staticPlacedCount": len(placed_report),
        "cargoCrates": cargo_report,
        "sourceRemoval": removal_report,
        "assets": assets_report,
        "placements": placed_report,
        "residualPrimitivesCount": len(residual_primitives),
        "residualPrimitives": residual_primitives,
    }
    ctx.write_json("primitive-replacements-report.json", report)
    ctx.info(
        "primitive-replacements: imported %d assets, placed %d actors, updated %d cargo crates, residual primitive comps=%d"
        % (len(assets_report), len(placed_report), cargo_report.get("updated", 0), len(residual_primitives))
    )
    return report
