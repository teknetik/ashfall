#!/usr/bin/env python3
"""Extract PBR textures, inspect orientation, auto-rig, skin, animate, and export Rodin Ward robots.

Usage:
  1. Extract raw Rodin PBR textures & inspect GLBs:
       python3 unreal/Ashfall/Tools/rig_ward_robots_rodin.py --phase extract
  2. Render raw Front (-Y) and Right-Side (-X) previews to verify facing & roller dome seam:
       blender --background --python-exit-code 1 --python unreal/Ashfall/Tools/rig_ward_robots_rodin.py -- --phase preview-raw
  3. Rig, skin, bake idle/walk/run/talk animations, render posed previews, and export GLBs:
       blender --background --python-exit-code 1 --python unreal/Ashfall/Tools/rig_ward_robots_rodin.py -- --phase rig
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
PROJ_DIR = HERE.parents[1]
BOTS_DIR = PROJ_DIR / "SourceArt" / "Characters" / "WardBots"
RAW_DIR = BOTS_DIR / "raw"
TEX_DIR = BOTS_DIR / "Textures"
PREVIEWS_DIR = BOTS_DIR / "previews"
MANIFEST_PATH = TEX_DIR / "manifest.json"

ROBOT_CONFIGS = {
    "ward_bot_roller": {
        "kind": "roller",
        "height_m": 1.08,
        "yaw_fix_deg": 0.0,
        "roller_dome_frac": 0.67,
    },
    "ward_bot_steward": {
        "kind": "biped",
        "height_m": 1.74,
        "yaw_fix_deg": 0.0,
    },
    "ward_bot_loader": {
        "kind": "biped",
        "height_m": 1.96,
        "yaw_fix_deg": 0.0,
    },
}


# ---------------------------------------------------------------------------
# Phase 1: Pure-Python GLB PBR texture extraction (no tonemapping!)
# ---------------------------------------------------------------------------

def _read_glb(glb_path: Path) -> tuple[dict, bytes]:
    raw = glb_path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        raise RuntimeError(f"Not a valid GLB: {glb_path}")
    off = 12
    js = None
    bin_blob = b""
    while off + 8 <= len(raw):
        clen, ctype = struct.unpack("<II", raw[off:off + 8])
        cdata = raw[off + 8:off + 8 + clen]
        off += 8 + clen
        if ctype == 0x4E4F534A:  # JSON
            js = json.loads(cdata.decode("utf-8"))
        elif ctype == 0x004E4942:  # BIN
            bin_blob = cdata
    if js is None:
        raise RuntimeError(f"Missing JSON chunk in {glb_path}")
    return js, bin_blob


def _read_image_bytes(js: dict, bin_blob: bytes, img_index: int) -> tuple[bytes, str]:
    img = js["images"][img_index]
    if "bufferView" in img:
        bv = js["bufferViews"][img["bufferView"]]
        byte_off = int(bv.get("byteOffset", 0))
        byte_len = int(bv["byteLength"])
        data = bin_blob[byte_off:byte_off + byte_len]
    elif "uri" in img and img["uri"].startswith("data:"):
        _, b64 = img["uri"].split(",", 1)
        data = base64.b64decode(b64)
    else:
        raise RuntimeError(f"Unsupported GLB image storage for index {img_index}")

    if data[:8] == b"\x89PNG\r\n\x1a\n":
        ext = "png"
    elif data[:3] == b"\xff\xd8\xff":
        ext = "jpg"
    elif "jpeg" in (img.get("mimeType") or "").lower():
        ext = "jpg"
    else:
        ext = "png"
    return data, ext


def extract_all_textures(only: set[str] | None = None) -> dict:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict = {}
    if MANIFEST_PATH.exists():
        try:
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}

    for cid in ROBOT_CONFIGS:
        if only and cid not in only:
            continue
        raw_glb = RAW_DIR / f"{cid}.glb"
        if not raw_glb.exists():
            raise RuntimeError(f"Raw Rodin GLB missing: {raw_glb}")

        js, bin_blob = _read_glb(raw_glb)
        mats = js.get("materials") or []
        textures = js.get("textures") or []
        images = js.get("images") or []
        if not mats or not images:
            raise RuntimeError(f"{raw_glb} has no materials/images")

        # Remove any stale files for this cid before extracting
        for old in TEX_DIR.glob(f"T_{cid}_*"):
            old.unlink(missing_ok=True)

        mat = mats[0]
        pbr = mat.get("pbrMetallicRoughness", {})
        role_map = {}

        def _tex_img_idx(tex_ref: dict | None) -> int | None:
            if not isinstance(tex_ref, dict) or "index" not in tex_ref:
                return None
            return int(textures[int(tex_ref["index"])]["source"])

        idx_bc = _tex_img_idx(pbr.get("baseColorTexture"))
        idx_nm = _tex_img_idx(mat.get("normalTexture"))
        idx_mr = _tex_img_idx(pbr.get("metallicRoughnessTexture"))
        idx_occ = _tex_img_idx(mat.get("occlusionTexture"))
        idx_em = _tex_img_idx(mat.get("emissiveTexture"))

        slots = [
            ("BaseColor", idx_bc),
            ("Normal", idx_nm),
            ("MetalRough", idx_mr),
        ]
        if idx_em is not None:
            slots.append(("Emissive", idx_em))

        for role, idx in slots:
            if idx is None:
                continue
            data, ext = _read_image_bytes(js, bin_blob, idx)
            out_path = TEX_DIR / f"T_{cid}_{role}.{ext}"
            out_path.write_bytes(data)
            role_map[role] = out_path.name

        if "BaseColor" not in role_map or "Normal" not in role_map or "MetalRough" not in role_map:
            raise RuntimeError(f"{cid}: incomplete Rodin PBR maps extracted: {role_map}")

        has_ao = idx_occ is not None
        manifest[cid] = {
            "files": role_map,
            "has_ao": has_ao,
            "has_emissive": "Emissive" in role_map,
            "metallic_factor": float(pbr.get("metallicFactor", 1.0)),
            "roughness_factor": float(pbr.get("roughnessFactor", 1.0)),
            "source_glb": raw_glb.name,
        }
        print(f"[extract] {cid}: {role_map} (has_ao={has_ao}, has_emissive={'Emissive' in role_map})")

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


# ---------------------------------------------------------------------------
# Blender helpers (imported lazily when running inside Blender)
# ---------------------------------------------------------------------------

def _blender_run(phase: str, only: set[str] | None):
    import bpy  # type: ignore
    import bmesh  # type: ignore
    from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore

    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    FPS = 30

    def clear_scene():
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)
        for coll in (
            bpy.data.meshes,
            bpy.data.armatures,
            bpy.data.actions,
            bpy.data.materials,
            bpy.data.images,
            bpy.data.cameras,
            bpy.data.lights,
        ):
            for item in list(coll):
                coll.remove(item, do_unlink=True)

    def import_and_normalize_mesh(cid: str, cfg: dict):
        raw_glb = RAW_DIR / f"{cid}.glb"
        clear_scene()
        bpy.ops.import_scene.gltf(filepath=str(raw_glb))

        meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
        if not meshes:
            raise RuntimeError(f"{cid}: no meshes imported from {raw_glb}")

        # Remove non-mesh objects (empties, rigs) so transforms are flat world-space
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        if len(meshes) > 1:
            bpy.ops.object.join()
        mesh_obj = bpy.context.view_layer.objects.active
        mesh_obj.name = f"{cid}_Mesh"
        mesh_obj.data.name = f"{cid}_MeshData"

        for obj in list(bpy.context.scene.objects):
            if obj != mesh_obj:
                bpy.data.objects.remove(obj, do_unlink=True)

        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        yaw_deg = float(cfg.get("yaw_fix_deg", 0.0))
        if abs(yaw_deg) > 1e-4:
            mesh_obj.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

        # Clean degenerate triangles & exact duplicate vertices without damaging UV seams
        me = mesh_obj.data
        verts = me.vertices
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        raw_h = max(zs) - min(zs)
        if raw_h <= 1e-4:
            raise RuntimeError(f"{cid}: degenerate mesh height {raw_h}")

        scale = float(cfg["height_m"]) / raw_h
        mid_x = 0.5 * (min(xs) + max(xs))
        mid_y = 0.5 * (min(ys) + max(ys))
        min_z = min(zs)
        for v in verts:
            v.co.x = (v.co.x - mid_x) * scale
            v.co.y = (v.co.y - mid_y) * scale
            v.co.z = (v.co.z - min_z) * scale
        me.update()

        # Assign one clean material slot carrying the extracted PBR maps
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        files = manifest[cid]["files"]
        mat = bpy.data.materials.new(name=f"WardBot_{cid}")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

        bc_img = bpy.data.images.load(str(TEX_DIR / files["BaseColor"]))
        bc_node = nt.nodes.new("ShaderNodeTexImage")
        bc_node.image = bc_img
        nt.links.new(bc_node.outputs["Color"], bsdf.inputs["Base Color"])

        mr_img = bpy.data.images.load(str(TEX_DIR / files["MetalRough"]))
        mr_img.colorspace_settings.name = "Non-Color"
        mr_node = nt.nodes.new("ShaderNodeTexImage")
        mr_node.image = mr_img
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(mr_node.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        nm_img = bpy.data.images.load(str(TEX_DIR / files["Normal"]))
        nm_img.colorspace_settings.name = "Non-Color"
        nm_node = nt.nodes.new("ShaderNodeTexImage")
        nm_node.image = nm_img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nm_node.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        me.materials.clear()
        me.materials.append(mat)
        for p in me.polygons:
            p.material_index = 0
        return mesh_obj

    def setup_studio_render():
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = 640
        scene.render.resolution_y = 640
        scene.render.image_settings.file_format = "PNG"
        world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs[0].default_value = (0.36, 0.38, 0.40, 1.0)
            bg.inputs[1].default_value = 1.2

        def _add_sun(name: str, rot_deg: tuple[float, float, float], energy: float):
            ld = bpy.data.lights.new(name, "SUN")
            ld.energy = energy
            lo = bpy.data.objects.new(name, ld)
            scene.collection.objects.link(lo)
            lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

        _add_sun("KeySun", (55.0, 10.0, -35.0), 3.0)
        _add_sun("FillSun", (60.0, -10.0, 145.0), 1.6)
        cam_d = bpy.data.cameras.new("PreviewCam")
        cam_o = bpy.data.objects.new("PreviewCam", cam_d)
        scene.collection.objects.link(cam_o)
        scene.camera = cam_o
        return cam_o

    def render_view(cam_o, center_z: float, ortho_scale: float, direction: str, out_png: Path):
        if direction == "front":
            # Looking from -Y toward +Y (Front view)
            cam_o.location = (0.0, -4.0, center_z)
            cam_o.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        elif direction == "side":
            # Looking from -X toward +X (Right side view: front=-Y is to the RIGHT of frame)
            cam_o.location = (-4.0, 0.0, center_z)
            cam_o.rotation_euler = (math.radians(90.0), 0.0, math.radians(-90.0))
        elif direction == "threeq":
            cam_o.location = (2.1, -3.2, center_z + 0.18)
            dir_v = Vector((0.0, 0.0, center_z)) - cam_o.location
            cam_o.rotation_euler = dir_v.to_track_quat("-Z", "Y").to_euler()
        cam_o.data.type = "ORTHO" if direction != "threeq" else "PERSP"
        cam_o.data.ortho_scale = ortho_scale
        bpy.context.scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)

    # ---- Phase A: preview raw normalized Rodin geometry ----
    if phase == "preview-raw":
        for cid, cfg in ROBOT_CONFIGS.items():
            if only and cid not in only:
                continue
            mesh_obj = import_and_normalize_mesh(cid, cfg)
            cam_o = setup_studio_render()
            h = float(cfg["height_m"])
            render_view(cam_o, h * 0.5, h * 1.25, "front", PREVIEWS_DIR / f"{cid}_raw_front.png")
            render_view(cam_o, h * 0.5, h * 1.25, "side", PREVIEWS_DIR / f"{cid}_raw_side.png")
            xs = [v.co.x for v in mesh_obj.data.vertices]
            ys = [v.co.y for v in mesh_obj.data.vertices]
            zs = [v.co.z for v in mesh_obj.data.vertices]
            print(
                f"[preview-raw] {cid}: verts={len(mesh_obj.data.vertices)} "
                f"X=[{min(xs):.3f},{max(xs):.3f}] Y=[{min(ys):.3f},{max(ys):.3f}] Z=[{min(zs):.3f},{max(zs):.3f}]"
            )
        return

    # ---- Armature & animation helpers for Phase B ----
    def create_armature_bones(arm_name: str, bone_defs: list[tuple[str, str | None, tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]]):
        arm_d = bpy.data.armatures.new(arm_name)
        arm_o = bpy.data.objects.new(arm_name, arm_d)
        bpy.context.scene.collection.objects.link(arm_o)
        bpy.context.view_layer.objects.active = arm_o
        bpy.ops.object.mode_set(mode="EDIT")
        ebs = {}
        for bname, parent, head, tail, roll_vec in bone_defs:
            eb = arm_d.edit_bones.new(bname)
            eb.head = Vector(head)
            eb.tail = Vector(tail)
            eb.use_deform = True
            eb.align_roll(Vector(roll_vec))
            if parent:
                eb.parent = ebs[parent]
                eb.use_connect = False
            ebs[bname] = eb
        bpy.ops.object.mode_set(mode="OBJECT")
        return arm_o

    def arm_delta_euler(pbone, axis_arm: tuple[float, float, float], angle_rad: float) -> tuple[float, float, float]:
        """Convert an Armature-space axis-angle delta into pose-bone local Euler XYZ."""
        m_rest = pbone.bone.matrix_local.to_3x3()
        rot_arm = Matrix.Rotation(angle_rad, 3, Vector(axis_arm))
        rot_local = m_rest.inverted() @ rot_arm @ m_rest
        return tuple(rot_local.to_euler("XYZ"))

    def compose_arm_rotations(pbone, steps: list[tuple[tuple[float, float, float], float]]) -> tuple[float, float, float]:
        """Compose a sequence of (armature_axis, angle_rad) rotations in order (applied first to last)."""
        m_rest = pbone.bone.matrix_local.to_3x3()
        m_arm = Matrix.Identity(3)
        for axis_arm, ang in steps:
            if abs(ang) > 1e-6:
                m_arm = Matrix.Rotation(ang, 3, Vector(axis_arm)) @ m_arm
        rot_local = m_rest.inverted() @ m_arm @ m_rest
        return tuple(rot_local.to_euler("XYZ"))

    def reset_pose(arm_o):
        for pb in arm_o.pose.bones:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.location = (0.0, 0.0, 0.0)

    def bake_clip(arm_o, name: str, num_frames: int, pose_fn):
        bpy.context.view_layer.objects.active = arm_o
        bpy.ops.object.mode_set(mode="POSE")
        if not arm_o.animation_data:
            arm_o.animation_data_create()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm_o.animation_data.action = act
        slot = act.slots.new(id_type="OBJECT", name=arm_o.name)
        arm_o.animation_data.action_slot = slot

        for f in range(1, num_frames + 1):
            t = (f - 1) / float(num_frames)
            reset_pose(arm_o)
            pose_fn(t, arm_o.pose.bones)
            for pb in arm_o.pose.bones:
                pb.keyframe_insert("rotation_euler", frame=f)
                if pb.name == "Hips":
                    pb.keyframe_insert("location", frame=f)
        bpy.ops.object.mode_set(mode="OBJECT")

    # ---- Roller rigging (clean height split at dome seam, dummy arm chain) ----
    def rig_roller(mesh_obj, cfg: dict):
        verts = mesh_obj.data.vertices
        h = float(cfg["height_m"])
        dome_z = h * float(cfg.get("roller_dome_frac", 0.62))

        bone_defs = [
            ("Hips", None, (0.0, 0.0, h * 0.25), (0.0, 0.0, h * 0.35), (0.0, -1.0, 0.0)),
            ("Spine", "Hips", (0.0, 0.0, h * 0.35), (0.0, 0.0, dome_z * 0.90), (0.0, -1.0, 0.0)),
            ("Spine2", "Spine", (0.0, 0.0, dome_z * 0.90), (0.0, 0.0, dome_z * 0.99), (0.0, -1.0, 0.0)),
            ("Neck", "Spine2", (0.0, 0.0, dome_z * 0.99), (0.0, 0.0, dome_z + 0.03), (0.0, -1.0, 0.0)),
            ("Head", "Neck", (0.0, 0.0, dome_z + 0.03), (0.0, 0.0, h * 0.96), (0.0, -1.0, 0.0)),
            # Tucked dummy unweighted arm chain so FAshfallArmRig::Bind succeeds cleanly
            ("LeftShoulder", "Spine2", (0.05, 0.0, dome_z * 0.86), (0.14, 0.0, dome_z * 0.84), (0.0, -1.0, 0.0)),
            ("LeftArm", "LeftShoulder", (0.14, 0.0, dome_z * 0.84), (0.16, 0.0, dome_z * 0.68), (0.0, -1.0, 0.0)),
            ("LeftForeArm", "LeftArm", (0.16, 0.0, dome_z * 0.68), (0.16, 0.0, dome_z * 0.52), (0.0, -1.0, 0.0)),
            ("LeftHand", "LeftForeArm", (0.16, 0.0, dome_z * 0.52), (0.16, 0.0, dome_z * 0.44), (0.0, -1.0, 0.0)),
            ("RightShoulder", "Spine2", (-0.05, 0.0, dome_z * 0.86), (-0.14, 0.0, dome_z * 0.84), (0.0, -1.0, 0.0)),
            ("RightArm", "RightShoulder", (-0.14, 0.0, dome_z * 0.84), (-0.16, 0.0, dome_z * 0.68), (0.0, -1.0, 0.0)),
            ("RightForeArm", "RightArm", (-0.16, 0.0, dome_z * 0.68), (-0.16, 0.0, dome_z * 0.52), (0.0, -1.0, 0.0)),
            ("RightHand", "RightForeArm", (-0.16, 0.0, dome_z * 0.52), (-0.16, 0.0, dome_z * 0.44), (0.0, -1.0, 0.0)),
        ]
        arm_o = create_armature_bones("Armature", bone_defs)

        mesh_obj.parent = arm_o
        mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_o
        for bname, *_ in bone_defs:
            mesh_obj.vertex_groups.new(name=bname)
        vg_spine = mesh_obj.vertex_groups["Spine"]
        vg_head = mesh_obj.vertex_groups["Head"]
        seam_band = 0.008
        for v in verts:
            z = v.co.z
            if z >= dome_z + seam_band:
                vg_head.add([v.index], 1.0, "REPLACE")
            elif z <= dome_z - seam_band:
                vg_spine.add([v.index], 1.0, "REPLACE")
            else:
                alpha = (z - (dome_z - seam_band)) / (2.0 * seam_band)
                vg_head.add([v.index], alpha, "REPLACE")
                vg_spine.add([v.index], 1.0 - alpha, "REPLACE")

        def pose_idle(t, pb):
            w = 2.0 * math.pi * t
            pb["Head"].rotation_euler = compose_arm_rotations(pb["Head"], [
                ((0, 0, 1), 0.32 * math.sin(w)),
                ((1, 0, 0), 0.045 * math.sin(2.0 * w)),
            ])
            pb["Spine"].rotation_euler = arm_delta_euler(pb["Spine"], (1, 0, 0), 0.012 * math.sin(w))

        def pose_walk(t, pb):
            w = 2.0 * math.pi * t
            pb["Hips"].location = (0.0, 0.0, 0.008 * math.sin(2.0 * w))
            pb["Spine"].rotation_euler = compose_arm_rotations(pb["Spine"], [
                ((1, 0, 0), 0.055 + 0.015 * math.sin(2.0 * w)),
                ((0, 1, 0), 0.022 * math.sin(w)),
            ])
            pb["Head"].rotation_euler = compose_arm_rotations(pb["Head"], [
                ((0, 0, 1), 0.22 * math.sin(w)),
                ((1, 0, 0), -0.03),
            ])

        def pose_run(t, pb):
            w = 2.0 * math.pi * t
            pb["Hips"].location = (0.0, 0.0, 0.014 * math.sin(2.0 * w))
            pb["Spine"].rotation_euler = compose_arm_rotations(pb["Spine"], [
                ((1, 0, 0), 0.11 + 0.025 * math.sin(2.0 * w)),
                ((0, 1, 0), 0.032 * math.sin(w)),
            ])
            pb["Head"].rotation_euler = compose_arm_rotations(pb["Head"], [
                ((0, 0, 1), 0.16 * math.sin(w)),
                ((1, 0, 0), -0.055),
            ])

        def pose_talk(t, pb):
            w = 2.0 * math.pi * t
            pb["Spine"].rotation_euler = compose_arm_rotations(pb["Spine"], [
                ((0, 1, 0), 0.055 * math.sin(2.0 * w)),
                ((1, 0, 0), 0.04 * math.sin(3.0 * w)),
            ])
            pb["Head"].rotation_euler = compose_arm_rotations(pb["Head"], [
                ((0, 0, 1), 0.36 * math.sin(2.0 * w)),
                ((1, 0, 0), 0.09 * math.sin(4.0 * w)),
            ])

        bake_clip(arm_o, "idle", 90, pose_idle)
        bake_clip(arm_o, "walk", 32, pose_walk)
        bake_clip(arm_o, "run", 22, pose_run)
        bake_clip(arm_o, "talk", 60, pose_talk)
        return arm_o, None

    # ---- Biped rigging (auto-fit joints to actual Rodin A-pose mesh!) ----
    def _mean_pos(coords, default):
        if len(coords) < 6:
            return default
        n = float(len(coords))
        return (
            sum(c[0] for c in coords) / n,
            sum(c[1] for c in coords) / n,
            sum(c[2] for c in coords) / n,
        )

    def _largest_x_gap(pts_slice: list[tuple[float, float, float]], min_gap: float = 0.015) -> tuple[float, float] | None:
        xs = sorted(abs(p[0]) for p in pts_slice)
        if len(xs) < 10:
            return None
        best = None
        for i in range(len(xs) - 1):
            g = xs[i + 1] - xs[i]
            if g > min_gap and (best is None or g > best[0]):
                best = (g, xs[i], xs[i + 1])
        return (best[1], best[2]) if best else None

    def analyze_biped_landmarks(mesh_obj, h: float):
        pts = [(v.co.x, v.co.y, v.co.z) for v in mesh_obj.data.vertices]
        hip_z = h * 0.51

        # Scan 4%-height slices from 0.32h to 0.72h to map the exact air gap separating arms from torso/thighs
        # Choose the outermost significant gap (> 0.013m) outside min_inner_x so inner groin gaps don't confuse us.
        split_profile: list[tuple[float, float, float, float]] = []  # (z, mid_x, gap_lo, gap_hi)
        for pct in range(24, 74, 2):
            zf = pct / 100.0
            z = zf * h
            band = [p for p in pts if (zf - 0.012) * h <= p[2] <= (zf + 0.012) * h]
            xs = sorted(abs(p[0]) for p in band)
            if len(xs) < 12:
                continue
            min_inner = (0.105 * h) if zf < 0.52 else (0.055 * h)
            min_gap = 0.025 if zf < 0.36 else 0.012
            best = None
            for i in range(len(xs) - 1):
                g = xs[i + 1] - xs[i]
                if g >= min_gap and xs[i] >= min_inner and xs[i + 1] >= min_inner * 1.10:
                    # Prefer largest gap; in leg band prefer outer thigh-to-arm gap over tiny thigh-groove gaps
                    score = g + (0.04 if xs[i] > 0.16 * h and zf < 0.52 else 0.0)
                    if best is None or score > best[0]:
                        best = (score, xs[i], xs[i + 1])
            if best is not None:
                lo, hi = best[1], best[2]
                # Stay close to body/thigh outer edge (10% in lower thigh/hand zone, 25% torso) so inward thumbs stay in Arm zone
                frac = 0.10 if zf < 0.50 else 0.25
                mid = lo + frac * (hi - lo)
                split_profile.append((z, mid, lo, hi))

        # Drop single-slice interior-hand outliers where lo jumped outward past both neighbors
        if len(split_profile) >= 3:
            cleaned = [split_profile[0]]
            for i in range(1, len(split_profile) - 1):
                z, mid, lo, hi = split_profile[i]
                nb = 0.5 * (split_profile[i - 1][1] + split_profile[i + 1][1])
                if mid <= nb + 0.025:
                    cleaned.append((z, mid, lo, hi))
            cleaned.append(split_profile[-1])
            split_profile = cleaned

        if not split_profile:
            split_profile = [(0.58 * h, 0.19 * h, 0.16 * h, 0.22 * h)]

        arm_floor_z = max(0.24 * h, split_profile[0][0] - 0.02 * h)

        def _split_at_z(z: float) -> float:
            if z <= split_profile[0][0]:
                return split_profile[0][1]
            if z >= split_profile[-1][0]:
                return split_profile[-1][1]
            for i in range(len(split_profile) - 1):
                z0, m0, _, _ = split_profile[i]
                z1, m1, _, _ = split_profile[i + 1]
                if z0 <= z <= z1:
                    u = (z - z0) / max(1e-5, z1 - z0)
                    return m0 * (1.0 - u) + m1 * u
            return split_profile[-1][1]

        elbow_band = [p for p in pts if 0.60 * h <= p[2] <= 0.66 * h]
        thigh_band = [p for p in pts if 0.36 * h <= p[2] <= 0.44 * h]
        wrist_band = [p for p in pts if 0.46 * h <= p[2] <= 0.52 * h]
        ankle_band = [p for p in pts if 0.04 * h <= p[2] <= 0.11 * h]

        el_split = _split_at_z(0.63 * h)
        torso_hw = next((lo for z, _, lo, _ in split_profile if z >= 0.60 * h), el_split * 0.82)
        thigh_split = _split_at_z(0.40 * h)
        wrist_split = _split_at_z(0.49 * h)

        left_thigh = [p for p in thigh_band if 0.02 < p[0] < thigh_split]
        right_thigh = [p for p in thigh_band if -thigh_split < p[0] < -0.02]
        left_ankle = [p for p in ankle_band if 0.02 < p[0]]
        right_ankle = [p for p in ankle_band if p[0] < -0.02]

        l_hip_x = _mean_pos(left_thigh, (h * 0.08, 0.0, hip_z))[0]
        r_hip_x = _mean_pos(right_thigh, (-h * 0.08, 0.0, hip_z))[0]
        hip_x = 0.5 * (abs(l_hip_x) + abs(r_hip_x))
        l_ank_x = _mean_pos(left_ankle, (hip_x, 0.0, h * 0.04))[0]
        r_ank_x = _mean_pos(right_ankle, (-hip_x, 0.0, h * 0.04))[0]
        ank_x = 0.5 * (abs(l_ank_x) + abs(r_ank_x))
        l_ank_y = _mean_pos(left_ankle, (ank_x, 0.0, h * 0.04))[1]
        r_ank_y = _mean_pos(right_ankle, (-ank_x, 0.0, h * 0.04))[1]

        def _fit_arm(sign: float):
            el_pts = [p for p in elbow_band if p[0] * sign > el_split]
            wr_pts = [p for p in wrist_band if p[0] * sign > wrist_split]
            el = _mean_pos(el_pts, (sign * (el_split + h * 0.06), 0.0, h * 0.63))
            wr = _mean_pos(wr_pts, (el[0] + sign * 0.02 * h, el[1], h * 0.49))
            sh_band = [p for p in pts if 0.74 * h <= p[2] <= 0.79 * h and p[0] * sign > max(torso_hw * 0.90, el[0] * sign * 0.65)]
            sh_mean = _mean_pos(sh_band, (sign * (torso_hw + (abs(el[0]) - torso_hw) * 0.5), el[1], h * 0.765))
            sh = (sign * min(abs(el[0]) * 0.88, max(torso_hw * 1.05, abs(sh_mean[0]) * 0.86)), sh_mean[1], h * 0.765)
            return sh, el, wr

        l_sh, l_el, l_wr = _fit_arm(1.0)
        r_sh, r_el, r_wr = _fit_arm(-1.0)

        sh_x = 0.5 * (abs(l_sh[0]) + abs(r_sh[0]))
        sh_y = 0.5 * (l_sh[1] + r_sh[1])
        sh_z = 0.5 * (l_sh[2] + r_sh[2])
        el_x = 0.5 * (abs(l_el[0]) + abs(r_el[0]))
        el_y = 0.5 * (l_el[1] + r_el[1])
        el_z = 0.5 * (l_el[2] + r_el[2])
        wr_x = 0.5 * (abs(l_wr[0]) + abs(r_wr[0]))
        wr_y = 0.5 * (l_wr[1] + r_wr[1])
        wr_z = 0.5 * (l_wr[2] + r_wr[2])

        l_arm_dir = Vector((wr_x - sh_x, wr_y - sh_y, wr_z - sh_z)).normalized()
        abduction_rad = math.atan2(l_arm_dir.x, max(1e-4, -l_arm_dir.z))
        # Gentle adduction only if wide (> 0.28 rad), leaving clean clearance outside thighs
        arm_lower_rad = max(0.0, min(0.75, abduction_rad - 0.28))

        ankle_z = 0.06
        knee_z = h * 0.28
        neck_z = h * 0.84
        head_z = h * 0.89
        lm = {
            "hip_x": round(hip_x, 4), "hip_z": round(hip_z, 4),
            "ank_x": round(ank_x, 4), "ank_y": round(0.5 * (l_ank_y + r_ank_y), 4),
            "ankle_z": ankle_z, "knee_z": round(knee_z, 4),
            "neck_z": round(neck_z, 4), "head_z": round(head_z, 4),
            "l_sh": (sh_x, sh_y, sh_z), "r_sh": (-sh_x, sh_y, sh_z),
            "l_el": (el_x, el_y, el_z), "r_el": (-el_x, el_y, el_z),
            "l_wr": (wr_x, wr_y, wr_z), "r_wr": (-wr_x, wr_y, wr_z),
            "abduction_rad": round(abduction_rad, 3),
            "arm_lower_rad": round(arm_lower_rad, 3),
            "torso_hw": round(torso_hw, 4),
            "arm_floor_z": round(arm_floor_z, 4),
            "split_profile": [(round(z, 4), round(m, 4), round(lo, 4), round(hi, 4)) for z, m, lo, hi in split_profile],
        }
        print(
            f"  landmarks: hip_x={lm['hip_x']} ank_x={lm['ank_x']} arm_floor={lm['arm_floor_z']} "
            f"sh_x={sh_x:.3f} el_x={el_x:.3f} wr_x={wr_x:.3f} abd={lm['abduction_rad']} lower={lm['arm_lower_rad']} "
            f"splits={[(round(z/h,2), round(m,3)) for z, m, _, _ in split_profile]}"
        )
        return lm

    def _smoothstep(edge0: float, edge1: float, x: float) -> float:
        if edge1 <= edge0:
            return 1.0 if x >= edge1 else 0.0
        t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
        return t * t * (3.0 - 2.0 * t)

    def _proj_arm_param(p: tuple[float, float, float], sh: tuple[float, float, float], el: tuple[float, float, float], wr: tuple[float, float, float]) -> float:
        """Project vertex onto 2-segment polyline sh->el ([0,1]) and el->wr ([1,2]); beyond wrist > 2."""
        pv = Vector(p)
        v_sh = Vector(sh)
        v_el = Vector(el)
        v_wr = Vector(wr)
        d_se = v_el - v_sh
        d_ew = v_wr - v_el
        l2_se = max(1e-6, d_se.length_squared)
        l2_ew = max(1e-6, d_ew.length_squared)
        t_se = max(0.0, min(1.0, (pv - v_sh).dot(d_se) / l2_se))
        t_ew_raw = (pv - v_el).dot(d_ew) / l2_ew
        t_ew = max(0.0, t_ew_raw)
        c_se = v_sh + d_se * t_se
        c_ew = v_el + d_ew * min(1.0, t_ew)
        if t_ew_raw > 0.85 or (pv - c_ew).length_squared < (pv - c_se).length_squared:
            return 1.0 + t_ew
        return t_se

    def skin_biped_anatomical(mesh_obj, arm_o, lm: dict, h: float, spine1_z: float, spine2_z: float):
        """Assign clean, gap-respecting anatomical vertex weights with zero cross-airgap bleeding."""
        mesh_obj.parent = arm_o
        mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_o
        vgs = {}
        for b in arm_o.data.bones:
            vgs[b.name] = mesh_obj.vertex_groups.get(b.name) or mesh_obj.vertex_groups.new(name=b.name)

        split_profile = lm["split_profile"]
        arm_floor_z = float(lm["arm_floor_z"])
        torso_hw = float(lm["torso_hw"])
        hip_x = float(lm["hip_x"])
        hip_z = float(lm["hip_z"])
        knee_z = float(lm["knee_z"])
        ank_z = float(lm["ankle_z"])
        neck_z = float(lm["neck_z"])
        head_z = float(lm["head_z"])
        sh_z = float(lm["l_sh"][2])
        sh_x = float(lm["l_sh"][0])

        def _arm_split_x(z: float) -> float:
            if z <= split_profile[0][0]:
                return split_profile[0][1]
            if z >= split_profile[-1][0]:
                base = split_profile[-1][1]
                if z > sh_z + 0.02 * h:
                    return max(base, torso_hw * 1.12)
                return base
            for i in range(len(split_profile) - 1):
                z0, m0, _, _ = split_profile[i]
                z1, m1, _, _ = split_profile[i + 1]
                if z0 <= z <= z1:
                    u = (z - z0) / max(1e-5, z1 - z0)
                    return m0 * (1.0 - u) + m1 * u
            return split_profile[-1][1]

        for v in mesh_obj.data.vertices:
            x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
            ax = abs(x)
            split_x = _arm_split_x(z)
            weights: dict[str, float] = {}

            # 1. Arm zone (strictly above arm_floor_z and outside the measured torso/thigh air gap)
            if ax > split_x and arm_floor_z <= z <= 0.87 * h:
                side = "Left" if x > 0.0 else "Right"
                sh = lm["l_sh"] if side == "Left" else lm["r_sh"]
                el = lm["l_el"] if side == "Left" else lm["r_el"]
                wr = lm["l_wr"] if side == "Left" else lm["r_wr"]
                t = _proj_arm_param((x, y, z), sh, el, wr)
                if t <= 0.18:
                    inner_u = _smoothstep(split_x, min(sh_x + 0.03 * h, split_x + 0.06 * h), ax)
                    w_arm = 0.45 + 0.55 * inner_u
                    weights[f"{side}Arm"] = w_arm
                    weights[f"{side}Shoulder"] = 0.5 * (1.0 - w_arm)
                    weights["Spine2"] = 0.5 * (1.0 - w_arm)
                elif t <= 0.88:
                    weights[f"{side}Arm"] = 1.0
                elif t < 1.12:
                    u = _smoothstep(0.88, 1.12, t)
                    weights[f"{side}Arm"] = 1.0 - u
                    weights[f"{side}ForeArm"] = u
                elif t <= 1.88:
                    weights[f"{side}ForeArm"] = 1.0
                elif t < 2.04:
                    u = _smoothstep(1.88, 2.04, t)
                    weights[f"{side}ForeArm"] = 1.0 - u
                    weights[f"{side}Hand"] = u
                else:
                    weights[f"{side}Hand"] = 1.0

            # 2. Head / Neck zone
            elif z >= neck_z - 0.015 * h:
                if z >= head_z - 0.01 * h:
                    weights["Head"] = 1.0
                else:
                    u = _smoothstep(neck_z - 0.015 * h, head_z - 0.01 * h, z)
                    if u < 0.45:
                        k = u / 0.45
                        weights["Spine2"] = 1.0 - k
                        weights["Neck"] = k
                    else:
                        k = (u - 0.45) / 0.55
                        weights["Neck"] = 1.0 - k
                        weights["Head"] = k

            # 3. Leg / Pelvis lower zone (NO ax <= split_x guard so feet & calves NEVER fall into Hips!)
            elif z < hip_z + 0.02 * h:
                side = "Left" if x >= 0.0 else "Right"
                if z <= ank_z + 0.025:
                    weights[f"{side}Foot"] = 1.0
                elif z <= ank_z + 0.065:
                    u = _smoothstep(ank_z + 0.025, ank_z + 0.065, z)
                    weights[f"{side}Foot"] = 1.0 - u
                    weights[f"{side}Leg"] = u
                elif z <= knee_z - 0.035:
                    weights[f"{side}Leg"] = 1.0
                elif z < knee_z + 0.035:
                    u = _smoothstep(knee_z - 0.035, knee_z + 0.035, z)
                    weights[f"{side}Leg"] = 1.0 - u
                    weights[f"{side}UpLeg"] = u
                elif z <= hip_z - 0.055:
                    weights[f"{side}UpLeg"] = 1.0
                else:
                    u_z = _smoothstep(hip_z - 0.055, hip_z + 0.02 * h, z)
                    u_pelvis = max(u_z, 1.0 - _smoothstep(hip_x * 0.35, hip_x * 0.72, ax))
                    weights[f"{side}UpLeg"] = 1.0 - u_pelvis
                    weights["Hips"] = u_pelvis

            # 4. Torso zone (remaining center chest/abdomen/shoulder-collar vertices)
            else:
                if z < spine1_z - 0.04:
                    weights["Hips"] = 1.0
                elif z < spine1_z + 0.04:
                    u = _smoothstep(spine1_z - 0.04, spine1_z + 0.04, z)
                    weights["Hips"] = 1.0 - u
                    weights["Spine"] = u
                elif z < spine2_z - 0.04:
                    weights["Spine"] = 1.0
                elif z < spine2_z + 0.04:
                    u = _smoothstep(spine2_z - 0.04, spine2_z + 0.04, z)
                    weights["Spine"] = 1.0 - u
                    weights["Spine2"] = u
                else:
                    weights["Spine2"] = 1.0

            wsum = sum(weights.values())
            if wsum <= 1e-6:
                weights = {"Spine": 1.0}
                wsum = 1.0
            for bname, w in sorted(weights.items(), key=lambda kv: -kv[1])[:4]:
                if w > 1e-5 and bname in vgs:
                    vgs[bname].add([v.index], w / wsum, "REPLACE")

        bpy.context.view_layer.objects.active = mesh_obj
        bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        print(f"  anatomical skinning complete: {len(mesh_obj.data.vertices)} vertices cleanly zoned")

    def rig_biped(mesh_obj, cfg: dict):
        h = float(cfg["height_m"])
        lm = analyze_biped_landmarks(mesh_obj, h)
        hx = lm["hip_x"]
        ax = lm["ank_x"]
        ay = lm["ank_y"]
        hip_z = lm["hip_z"]
        knee_z = lm["knee_z"]
        ank_z = lm["ankle_z"]
        sh_z = lm["l_sh"][2]
        spine1_z = hip_z + (sh_z - hip_z) * 0.36
        spine2_z = hip_z + (sh_z - hip_z) * 0.72
        clav_x = min(hx * 0.55, lm["l_sh"][0] * 0.38)

        l_sh, l_el, l_wr = lm["l_sh"], lm["l_el"], lm["l_wr"]
        r_sh, r_el, r_wr = lm["r_sh"], lm["r_el"], lm["r_wr"]
        l_hand_end = (l_wr[0] + (l_wr[0] - l_el[0]) * 0.35, l_wr[1], l_wr[2] + (l_wr[2] - l_el[2]) * 0.35)
        r_hand_end = (r_wr[0] + (r_wr[0] - r_el[0]) * 0.35, r_wr[1], r_wr[2] + (r_wr[2] - r_el[2]) * 0.35)

        bone_defs = [
            ("Hips", None, (0.0, 0.0, hip_z), (0.0, 0.0, spine1_z), (0.0, -1.0, 0.0)),
            ("Spine", "Hips", (0.0, 0.0, spine1_z), (0.0, 0.0, spine2_z), (0.0, -1.0, 0.0)),
            ("Spine2", "Spine", (0.0, 0.0, spine2_z), (0.0, 0.0, lm["neck_z"]), (0.0, -1.0, 0.0)),
            ("Neck", "Spine2", (0.0, 0.0, lm["neck_z"]), (0.0, 0.0, lm["head_z"]), (0.0, -1.0, 0.0)),
            ("Head", "Neck", (0.0, 0.0, lm["head_z"]), (0.0, 0.0, h * 0.99), (0.0, -1.0, 0.0)),

            ("LeftShoulder", "Spine2", (clav_x, 0.0, sh_z * 0.98), l_sh, (0.0, -1.0, 0.0)),
            ("LeftArm", "LeftShoulder", l_sh, l_el, (0.0, -1.0, 0.0)),
            ("LeftForeArm", "LeftArm", l_el, l_wr, (0.0, -1.0, 0.0)),
            ("LeftHand", "LeftForeArm", l_wr, l_hand_end, (0.0, -1.0, 0.0)),

            ("RightShoulder", "Spine2", (-clav_x, 0.0, sh_z * 0.98), r_sh, (0.0, -1.0, 0.0)),
            ("RightArm", "RightShoulder", r_sh, r_el, (0.0, -1.0, 0.0)),
            ("RightForeArm", "RightArm", r_el, r_wr, (0.0, -1.0, 0.0)),
            ("RightHand", "RightForeArm", r_wr, r_hand_end, (0.0, -1.0, 0.0)),

            ("LeftUpLeg", "Hips", (hx, 0.0, hip_z), (0.5 * (hx + ax), 0.0, knee_z), (0.0, -1.0, 0.0)),
            ("LeftLeg", "LeftUpLeg", (0.5 * (hx + ax), 0.0, knee_z), (ax, ay, ank_z), (0.0, -1.0, 0.0)),
            ("LeftFoot", "LeftLeg", (ax, ay, ank_z), (ax, ay - 0.11, 0.04), (0.0, 0.0, 1.0)),
            ("LeftToeBase", "LeftFoot", (ax, ay - 0.11, 0.04), (ax, ay - 0.18, 0.03), (0.0, 0.0, 1.0)),

            ("RightUpLeg", "Hips", (-hx, 0.0, hip_z), (-0.5 * (hx + ax), 0.0, knee_z), (0.0, -1.0, 0.0)),
            ("RightLeg", "RightUpLeg", (-0.5 * (hx + ax), 0.0, knee_z), (-ax, ay, ank_z), (0.0, -1.0, 0.0)),
            ("RightFoot", "RightLeg", (-ax, ay, ank_z), (-ax, ay - 0.11, 0.04), (0.0, 0.0, 1.0)),
            ("RightToeBase", "RightFoot", (-ax, ay - 0.11, 0.04), (-ax, ay - 0.18, 0.03), (0.0, 0.0, 1.0)),
        ]
        arm_o = create_armature_bones("Armature", bone_defs)
        skin_biped_anatomical(mesh_obj, arm_o, lm, h, spine1_z, spine2_z)

        lower = lm["arm_lower_rad"]
        is_heavy = (h > 1.85)
        stride_amp = 0.34 if is_heavy else 0.42
        arm_swing = 0.26 if is_heavy else 0.34

        def set_arms_and_legs(pb, l_swing, r_swing, l_leg, r_leg, l_knee, r_knee, l_el_bend=0.16, r_el_bend=0.16, bob=0.0):
            pb["Hips"].location = (0.0, 0.0, bob)
            # Lower A-pose arms cleanly down to sides (+Y adduction for Left, -Y for Right), plus forward/back swing (-X swings arm forward!)
            pb["LeftArm"].rotation_euler = compose_arm_rotations(pb["LeftArm"], [
                ((0, 1, 0), lower),
                ((1, 0, 0), -l_swing),
            ])
            pb["RightArm"].rotation_euler = compose_arm_rotations(pb["RightArm"], [
                ((0, 1, 0), -lower),
                ((1, 0, 0), -r_swing),
            ])
            pb["LeftForeArm"].rotation_euler = arm_delta_euler(pb["LeftForeArm"], (1, 0, 0), -l_el_bend)
            pb["RightForeArm"].rotation_euler = arm_delta_euler(pb["RightForeArm"], (1, 0, 0), -r_el_bend)

            # Legs (-X swings leg forward toward -Y; +X bends knee backward toward +Y)
            pb["LeftUpLeg"].rotation_euler = arm_delta_euler(pb["LeftUpLeg"], (1, 0, 0), -l_leg)
            pb["RightUpLeg"].rotation_euler = arm_delta_euler(pb["RightUpLeg"], (1, 0, 0), -r_leg)
            pb["LeftLeg"].rotation_euler = arm_delta_euler(pb["LeftLeg"], (1, 0, 0), l_knee)
            pb["RightLeg"].rotation_euler = arm_delta_euler(pb["RightLeg"], (1, 0, 0), r_knee)

        def pose_idle(t, pb):
            w = 2.0 * math.pi * t
            bob = 0.005 * math.sin(w)
            set_arms_and_legs(pb, 0.04 * math.sin(w), -0.04 * math.sin(w), 0.0, 0.0, 0.03, 0.03, 0.16, 0.16, bob)
            pb["Spine"].rotation_euler = arm_delta_euler(pb["Spine"], (1, 0, 0), 0.02 + 0.015 * math.sin(w))
            pb["Head"].rotation_euler = compose_arm_rotations(pb["Head"], [
                ((0, 0, 1), 0.14 * math.sin(w)),
                ((1, 0, 0), 0.04 * math.sin(2.0 * w)),
            ])

        def pose_walk(t, pb):
            w = 2.0 * math.pi * t
            s = math.sin(w)
            bob = -0.020 * abs(math.sin(w))
            l_leg = stride_amp * s
            r_leg = -stride_amp * s
            l_knee = max(0.0, -math.cos(w)) * 0.55 + max(0.0, s) * 0.10
            r_knee = max(0.0, math.cos(w)) * 0.55 + max(0.0, -s) * 0.10
            set_arms_and_legs(pb, -arm_swing * s, arm_swing * s, l_leg, r_leg, l_knee, r_knee, 0.24, 0.24, bob)
            pb["Hips"].rotation_euler = arm_delta_euler(pb["Hips"], (0, 0, 1), 0.07 * s)
            pb["Spine"].rotation_euler = compose_arm_rotations(pb["Spine"], [
                ((0, 0, 1), -0.06 * s),
                ((1, 0, 0), 0.045),
            ])
            pb["LeftFoot"].rotation_euler = arm_delta_euler(pb["LeftFoot"], (1, 0, 0), -0.18 * math.cos(w))
            pb["RightFoot"].rotation_euler = arm_delta_euler(pb["RightFoot"], (1, 0, 0), 0.18 * math.cos(w))
            pb["Head"].rotation_euler = arm_delta_euler(pb["Head"], (0, 0, 1), 0.06 * math.sin(w))

        def pose_run(t, pb):
            w = 2.0 * math.pi * t
            s = math.sin(w)
            bob = 0.025 * math.cos(2.0 * w) - 0.02
            l_leg = (stride_amp * 1.45) * s
            r_leg = -(stride_amp * 1.45) * s
            l_knee = max(0.0, -math.cos(w)) * 0.85 + 0.14
            r_knee = max(0.0, math.cos(w)) * 0.85 + 0.14
            set_arms_and_legs(pb, -(arm_swing * 1.45) * s + 0.15, (arm_swing * 1.45) * s + 0.15, l_leg, r_leg, l_knee, r_knee, 0.65, 0.65, bob)
            pb["Hips"].rotation_euler = arm_delta_euler(pb["Hips"], (0, 0, 1), 0.10 * s)
            pb["Spine"].rotation_euler = compose_arm_rotations(pb["Spine"], [
                ((0, 0, 1), -0.09 * s),
                ((1, 0, 0), 0.13),
            ])
            pb["Head"].rotation_euler = arm_delta_euler(pb["Head"], (1, 0, 0), -0.08)

        def pose_talk(t, pb):
            w = 2.0 * math.pi * t
            bob = 0.006 * math.sin(2.0 * w)
            set_arms_and_legs(
                pb,
                0.18 + 0.14 * math.sin(w),
                0.14 + 0.12 * math.cos(w),
                0.0, 0.0, 0.04, 0.04,
                0.48 + 0.18 * math.sin(2.0 * w),
                0.42 + 0.15 * math.cos(2.0 * w),
                bob,
            )
            pb["Spine"].rotation_euler = arm_delta_euler(pb["Spine"], (0, 0, 1), 0.06 * math.sin(w))
            pb["Head"].rotation_euler = compose_arm_rotations(pb["Head"], [
                ((0, 0, 1), 0.12 * math.sin(w)),
                ((1, 0, 0), 0.08 * math.sin(2.0 * w)),
            ])

        bake_clip(arm_o, "idle", 90, pose_idle)
        bake_clip(arm_o, "walk", 32, pose_walk)
        bake_clip(arm_o, "run", 22, pose_run)
        bake_clip(arm_o, "talk", 60, pose_talk)
        return arm_o, lm

    def verify_exported_glb(glb_path: Path, expected_h: float):
        js, _ = _read_glb(glb_path)
        anims = sorted(a.get("name", "") for a in js.get("animations", []))
        skins = js.get("skins", [])
        if len(skins) != 1:
            raise RuntimeError(f"{glb_path.name}: expected 1 skin, got {len(skins)}")
        if anims != ["idle", "run", "talk", "walk"]:
            raise RuntimeError(f"{glb_path.name}: unexpected animations {anims}")
        lo_y, hi_y = 1e30, -1e30
        for mesh in js.get("meshes", []):
            for prim in mesh.get("primitives", []):
                pos = prim.get("attributes", {}).get("POSITION")
                if pos is not None:
                    acc = js["accessors"][pos]
                    lo_y = min(lo_y, float(acc["min"][1]))
                    hi_y = max(hi_y, float(acc["max"][1]))
        if abs(lo_y) > 0.03 or abs((hi_y - lo_y) - expected_h) > 0.05:
            raise RuntimeError(f"{glb_path.name}: unexpected glTF Y bounds [{lo_y:.3f}, {hi_y:.3f}] vs {expected_h}")
        print(f"  [verified] {glb_path.name}: skins=1, anims={anims}, gltf_Y=[{lo_y:.3f}, {hi_y:.3f}]m")

    if phase == "rig":
        for cid, cfg in ROBOT_CONFIGS.items():
            if only and cid not in only:
                continue
            print(f"=== Rigging & Exporting {cid} ===")
            mesh_obj = import_and_normalize_mesh(cid, cfg)
            if cfg["kind"] == "roller":
                arm_o, _ = rig_roller(mesh_obj, cfg)
            else:
                arm_o, _ = rig_biped(mesh_obj, cfg)

            cam_o = setup_studio_render()
            h = float(cfg["height_m"])

            # Render posed previews at mid-idle and mid-walk stride for Visual Gate 3
            bpy.context.view_layer.objects.active = arm_o
            arm_o.animation_data.action = bpy.data.actions["idle"]
            arm_o.animation_data.action_slot = arm_o.animation_data.action.slots[0]
            bpy.context.scene.frame_set(15)
            bpy.context.view_layer.update()
            render_view(cam_o, h * 0.5, h * 1.25, "front", PREVIEWS_DIR / f"{cid}_posed_idle.png")

            arm_o.animation_data.action = bpy.data.actions["walk"]
            arm_o.animation_data.action_slot = arm_o.animation_data.action.slots[0]
            bpy.context.scene.frame_set(9)
            bpy.context.view_layer.update()
            render_view(cam_o, h * 0.5, h * 1.25, "threeq", PREVIEWS_DIR / f"{cid}_posed_walk.png")

            # Cleanly reset before exporting so rest pose is clean
            reset_pose(arm_o)
            bpy.context.view_layer.update()

            # Remove preview camera & lights before GLB export
            for o in list(bpy.context.scene.objects):
                if o.type in ("CAMERA", "LIGHT"):
                    bpy.data.objects.remove(o, do_unlink=True)

            out_glb = BOTS_DIR / f"{cid}.glb"
            bpy.ops.export_scene.gltf(
                filepath=str(out_glb),
                export_format="GLB",
                export_yup=True,
                export_apply=False,
                export_skins=True,
                export_animations=True,
                export_animation_mode="ACTIONS",
                export_force_sampling=True,
                export_rest_position_armature=True,
                export_def_bones=False,
                export_materials="EXPORT",
            )
            verify_exported_glb(out_glb, h)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("extract", "preview-raw", "rig"), required=True)
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args(argv)

    only = set(args.only) if args.only else None
    if only:
        unknown = only - set(ROBOT_CONFIGS.keys())
        if unknown:
            raise SystemExit(f"Unknown robot IDs: {sorted(unknown)}")

    if args.phase == "extract":
        extract_all_textures(only)
        return

    if not MANIFEST_PATH.exists():
        extract_all_textures(only)
    _blender_run(args.phase, only)


if __name__ == "__main__":
    main()
