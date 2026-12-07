"""Headless Blender 5.2 + MPFB 2.0.17 modular wardrobe & hair FBX pipeline for Ashfall.

Generates the complete modular garment, hair, and facial hair library under:
  - unreal/Ashfall/SourceArt/Characters/Garments/SK_Cloth_*.fbx
  - unreal/Ashfall/SourceArt/Characters/Hair/SK_Hair_*.fbx & SK_Beard_*.fbx
  - unreal/Ashfall/SourceArt/Characters/Textures/Garments/<Asset>/T_*.png
  - unreal/Ashfall/SourceArt/Characters/wardrobe-manifest.json

Every exported FBX is rigged to the exact 53-bone MPFB `game_engine` skeleton
matching SK_Body_Male.fbx (Root, pelvis, spine_01..03, clavicle_l/r, upperarm_l/r,
lowerarm_l/r, hand_l/r, fingers, neck_01, head, thigh_l/r, calf_l/r, foot_l/r, ball_l/r),
with non-zero normalized bone weights (max 4 influences), valid UVs, polycount caps
(<=8k tris hero armor, <=4k tris per garment/hair), and clean PBR texture paths.

Run ONLY via coordinated lock (never concurrently with UE jobs, never --factory-startup):
  flock -w 300 ~/.local/state/ward-programme/unity.lock \
    systemd-run --user --scope -p MemoryHigh=6G -p MemoryMax=7G -p MemorySwapMax=1G \
    env -i HOME="$HOME" PATH=/usr/bin:/bin \
    blender -b --python-exit-code 1 -P unreal/Ashfall/Tools/characters/build_wardrobe_library.py -- --stage all
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import zipfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from bl_ext.user_default.mpfb.entities.clothes.mhclo import Mhclo
from bl_ext.user_default.mpfb.services import ClothesService, HumanService, TargetService


REPO_ROOT = Path(__file__).resolve().parents[4]
CHAR_ROOT = REPO_ROOT / "unreal/Ashfall/SourceArt/Characters"
GARMENTS_DIR = CHAR_ROOT / "Garments"
HAIR_DIR = CHAR_ROOT / "Hair"
RAW_FAL_DIR = CHAR_ROOT / "RawFAL"
TEX_SKIN_DIR = CHAR_ROOT / "Textures/Skin"
TEX_MAT_DIR = CHAR_ROOT / "Textures/Materials"
TEX_GARMENT_DIR = CHAR_ROOT / "Textures/Garments"
TEX_HAIR_DIR = CHAR_ROOT / "Textures/Hair"
MANIFEST_PATH = CHAR_ROOT / "wardrobe-manifest.json"
PREVIEW_DIR = Path("/home/teknetik/.gemini/antigravity/brain/b2be0495-79f9-4a0a-b4a3-845919379245/scratch/wardrobe_previews")

MPFB_ZIPS = [
    Path(os.path.expanduser("~/.local/share/mpfb-downloads/makehuman_system_assets_cc0.zip")),
    Path(os.path.expanduser("~/.local/share/mpfb-downloads/bodyparts05_cc0.zip")),
]
MPFB_CACHE_DIR = Path("/tmp/ashfall_mpfb_cc0_cache")

# Matches SK_Body_Male in export_mpfb_mannequins.py verbatim!
MALE_MACRO = {
    "gender": 1.0,
    "age": 0.56,
    "muscle": 0.62,
    "weight": 0.48,
    "proportions": 0.55,
    "height": 0.52,
    "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
}

# EAshfallBodyMaskZone bitflags (must match AshfallWardrobeTypes.h)
MASK_NONE = 0
MASK_HEAD = 1 << 0
MASK_TORSO = 1 << 1
MASK_UPPER_ARMS = 1 << 2
MASK_FOREARMS = 1 << 3
MASK_HANDS = 1 << 4
MASK_PELVIS = 1 << 5
MASK_LEGS = 1 << 6
MASK_FEET = 1 << 7

ZONE_NAMES = [
    (MASK_HEAD, "Head"),
    (MASK_TORSO, "Torso"),
    (MASK_UPPER_ARMS, "UpperArms"),
    (MASK_FOREARMS, "Forearms"),
    (MASK_HANDS, "Hands"),
    (MASK_PELVIS, "Pelvis"),
    (MASK_LEGS, "Legs"),
    (MASK_FEET, "Feet"),
]

# Per-FAL-GLB orientation yaw override (degrees around Z) after inspecting renders.
# Default 0.0 assumes Tripo3D front faces -Y in Blender (matching SK_Body_Male).
FAL_YAW_OVERRIDES: dict[str, float] = {
    "fal_hero_armor_chest": 0.0,
    "fal_hero_belt_pouches": 0.0,
    "fal_hero_boots": 0.0,
    "fal_ward_guard_vest": 0.0,
    "fal_ward_pack_field": 0.0,
    "fal_ward_cargo_rig": 0.0,
    "fal_ward_helmet": 0.0,
    "fal_ward_goggles_cap": 0.0,
    "fal_ward_headscarf": 0.0,
}

# Load optional orientation overrides written after inspecting FAL GLBs
ORIENT_OVERRIDE_FILE = REPO_ROOT / "unreal/Ashfall/Tools/characters/fal_orientations.json"
if ORIENT_OVERRIDE_FILE.exists():
    FAL_YAW_OVERRIDES.update(json.loads(ORIENT_OVERRIDE_FILE.read_text()))


def ensure_mpfb_cache() -> Path:
    marker1 = MPFB_CACHE_DIR / "clothes/male_casualsuit01/male_casualsuit01.mhclo"
    marker2 = MPFB_CACHE_DIR / "clothes/grinsegold_beard_sigmund_wip/grinsegold_beard_sigmund_wip.mhclo"
    if not (marker1.exists() and marker2.exists()):
        MPFB_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        for zp in MPFB_ZIPS:
            if zp.exists():
                with zipfile.ZipFile(zp) as z:
                    z.extractall(MPFB_CACHE_DIR)
    return MPFB_CACHE_DIR


def mask_bits_to_names(bits: int) -> list[str]:
    return [name for bit, name in ZONE_NAMES if (bits & bit) == bit]


def clear_scene(scene_name: str = "Wardrobe"):
    scene = bpy.data.scenes.new(scene_name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    for old in list(bpy.data.scenes):
        if old != scene:
            for obj in list(old.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.scenes.remove(old)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)
    return scene


def bake_all_shape_keys(obj):
    if obj.type != "MESH":
        return
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if obj.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for mod in list(obj.modifiers):
        if mod.type == "MASK":
            bpy.ops.object.modifier_apply(modifier=mod.name)


def build_reference_mannequin():
    """Create SK_Body_Male in exact ungrounded + grounded state so MHCLO fits identically."""
    base_macro = TargetService.get_default_macro_info_dict()
    base_macro.update(MALE_MACRO)

    # Keep an unbaked copy for MHCLO fitting (MHCLO needs full helper topology before MASK!)
    fit_body = HumanService.create_human(macro_detail_dict=base_macro)
    fit_body.name = "_FitBase"

    # Build canonical grounded body + 53-bone game_engine rig (identical to SK_Body_Male.fbx)
    # CRITICAL: Armature MUST be named "Armature" so UE5 Interchange strips the dummy root
    # and merges every garment/hair cleanly onto SKEL_AshfallHumanoid with Root as bone #0!
    body = HumanService.create_human(macro_detail_dict=base_macro)
    body.name = "SK_Body_Male_Ref"
    rig = HumanService.add_builtin_rig(body, "game_engine")
    rig.name = "Armature"
    rig.data.name = "Armature"
    bake_all_shape_keys(body)

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = body.evaluated_get(depsgraph)
    z_vals = [(evaluated.matrix_world @ v.co).z for v in evaluated.data.vertices]
    min_z, max_z = min(z_vals), max(z_vals)
    dz = -min_z

    if abs(dz) > 1e-5:
        for v in body.data.vertices:
            v.co.z += dz
        body.data.update()
        bpy.ops.object.select_all(action="DESELECT")
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for eb in rig.data.edit_bones:
            if eb.name.lower() == "root":
                eb.head = Vector((0.0, 0.0, 0.0))
                eb.tail = Vector((0.0, 0.0, 0.2))
            else:
                eb.head.z += dz
                eb.tail.z += dz
        bpy.ops.object.mode_set(mode="OBJECT")

    # Remove non-rig MPFB tag vertex groups from reference body so region bounds & weight ratios are pure rig bones.
    rig_bone_names = {b.name for b in rig.data.bones}
    for vg in list(body.vertex_groups):
        if vg.name not in rig_bone_names:
            body.vertex_groups.remove(vg)

    bpy.context.view_layer.update()
    bone_map = {
        b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local)
        for b in rig.data.bones
    }
    return fit_body, body, rig, dz, bone_map


def make_pbr_material(
    name: str,
    diffuse_path: Path | None = None,
    normal_path: Path | None = None,
    roughness_path: Path | None = None,
    emissive_path: Path | None = None,
    base_color: tuple[float, float, float] = (0.72, 0.72, 0.72),
    roughness: float = 0.75,
    metallic: float = 0.0,
    alpha_clip: bool = False,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return mat
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    def load_tex(path: Path, colorspace: str):
        img = bpy.data.images.load(str(path), check_existing=True)
        try:
            img.colorspace_settings.name = colorspace
        except Exception:
            pass
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        return node

    if diffuse_path and diffuse_path.exists():
        tex_d = load_tex(diffuse_path, "sRGB")
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_clip:
            nt.links.new(tex_d.outputs["Alpha"], bsdf.inputs["Alpha"])

    if normal_path and normal_path.exists():
        tex_n = load_tex(normal_path, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    if roughness_path and roughness_path.exists():
        tex_r = load_tex(roughness_path, "Non-Color")
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if emissive_path and emissive_path.exists():
        tex_e = load_tex(emissive_path, "sRGB")
        if "Emission Color" in bsdf.inputs:
            nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 2.0

    return mat


def tri_count(obj) -> int:
    return sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)


def ensure_uv_layer(obj):
    if len(obj.data.uv_layers) == 0:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")


def smooth_shade(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def decimate_to_budget(obj, max_tris: int):
    cur = tri_count(obj)
    if cur <= max_tris:
        return
    ratio = max(0.08, (max_tris * 0.94) / float(cur))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new("DecimateBudget", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Second gentle pass if still slightly above budget
    cur2 = tri_count(obj)
    if cur2 > max_tris:
        mod2 = obj.modifiers.new("DecimateBudget2", "DECIMATE")
        mod2.decimate_type = "COLLAPSE"
        mod2.ratio = max(0.2, (max_tris * 0.95) / float(cur2))
        mod2.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod2.name)
    smooth_shade(obj)


def displace_along_normals(obj, offset_m: float):
    if abs(offset_m) < 1e-6:
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset_m
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def add_solidify(obj, thickness_m: float, offset: float = 1.0):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness_m
    mod.offset = offset
    bpy.ops.object.modifier_apply(modifier=mod.name)
    smooth_shade(obj)


def ensure_all_rig_vertex_groups(obj, rig):
    existing = {vg.name for vg in obj.vertex_groups}
    for b in rig.data.bones:
        if b.name not in existing:
            obj.vertex_groups.new(name=b.name)


def attach_to_rig(obj, rig):
    obj.parent = rig
    obj.parent_type = "OBJECT"
    for mod in list(obj.modifiers):
        if mod.type == "ARMATURE":
            obj.modifiers.remove(mod)
    arm_mod = obj.modifiers.new("Armature", "ARMATURE")
    arm_mod.object = rig
    arm_mod.use_vertex_groups = True


def nearest_bone_name(co: Vector, rig, allowed_bones: set[str] | None = None) -> str:
    best_name = "spine_02"
    best_dist = 1e9
    for b in rig.data.bones:
        if b.name.lower() == "root":
            continue
        if allowed_bones is not None and b.name not in allowed_bones:
            continue
        mid = rig.matrix_world @ ((b.head_local + b.tail_local) * 0.5)
        d = (co - mid).length
        if d < best_dist:
            best_dist = d
            best_name = b.name
    return best_name


def cleanup_and_validate_weights(obj, rig, allowed_bones: set[str] | None = None):
    rig_bones = {b.name for b in rig.data.bones}
    # Drop any non-rig vertex groups (e.g. MPFB helper groups)
    for vg in list(obj.vertex_groups):
        if vg.name not in rig_bones:
            obj.vertex_groups.remove(vg)
        elif allowed_bones is not None and vg.name not in allowed_bones:
            obj.vertex_groups.remove(vg)

    ensure_all_rig_vertex_groups(obj, rig)

    # Fill any zero-weight vertices using nearest allowed bone
    vg_by_name = {vg.name: vg for vg in obj.vertex_groups}
    zero_fixed = 0
    for v in obj.data.vertices:
        total = sum(g.weight for g in v.groups)
        if total < 1e-4:
            bn = nearest_bone_name(obj.matrix_world @ v.co, rig, allowed_bones)
            vg_by_name[bn].add([v.index], 1.0, "REPLACE")
            zero_fixed += 1

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)

    # Final verification: every vertex must have non-zero weight
    zero_after = sum(1 for v in obj.data.vertices if sum(g.weight for g in v.groups) < 0.01)
    if zero_after > 0:
        raise RuntimeError(f"{obj.name}: {zero_after} vertices still have zero bone weight!")
    return zero_fixed


def transfer_weights_from_body(obj, body, rig, allowed_bones: set[str] | None = None):
    obj.vertex_groups.clear()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    dt = obj.modifiers.new("WeightTransfer", "DATA_TRANSFER")
    dt.object = body
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.datalayout_transfer(modifier=dt.name)
    bpy.ops.object.modifier_apply(modifier=dt.name)

    cleanup_and_validate_weights(obj, rig, allowed_bones=allowed_bones)
    attach_to_rig(obj, rig)


def assign_rigid_weights(obj, rig, bone_weights: dict[str, float]):
    obj.vertex_groups.clear()
    ensure_all_rig_vertex_groups(obj, rig)
    v_ids = list(range(len(obj.data.vertices)))
    for bname, w in bone_weights.items():
        if bname in obj.vertex_groups and w > 0.0:
            obj.vertex_groups[bname].add(v_ids, w, "REPLACE")
    cleanup_and_validate_weights(obj, rig, allowed_bones=set(bone_weights.keys()))
    attach_to_rig(obj, rig)


def assign_draped_head_weights(obj, rig, head_z: float):
    """Weight upper vertices 100% to head, smoothly blending lower draped tail to neck_01/spine_03."""
    obj.vertex_groups.clear()
    ensure_all_rig_vertex_groups(obj, rig)
    vg_head = obj.vertex_groups["head"]
    vg_neck = obj.vertex_groups["neck_01"]
    vg_spine = obj.vertex_groups["spine_03"]
    for v in obj.data.vertices:
        z = (obj.matrix_world @ v.co).z
        if z >= head_z - 0.02:
            vg_head.add([v.index], 1.0, "REPLACE")
        elif z >= head_z - 0.14:
            t = (head_z - 0.02 - z) / 0.12
            vg_head.add([v.index], max(0.0, 1.0 - t), "REPLACE")
            vg_neck.add([v.index], min(1.0, t), "REPLACE")
        else:
            t = min(1.0, (head_z - 0.14 - z) / 0.14)
            vg_neck.add([v.index], max(0.0, 1.0 - t), "REPLACE")
            vg_spine.add([v.index], min(1.0, t), "REPLACE")
    cleanup_and_validate_weights(obj, rig, allowed_bones={"head", "neck_01", "spine_03"})
    attach_to_rig(obj, rig)


def load_mhclo_grounded(mhclo_path: Path, fit_body, dz: float, name: str):
    mhclo = Mhclo()
    mhclo.load(str(mhclo_path))
    obj = mhclo.load_mesh(bpy.context)
    obj.name = name
    obj.data.name = f"{name}_Mesh"
    obj.location = (0.0, 0.0, 0.0)
    ClothesService.fit_clothes_to_human(obj, fit_body, mhclo=mhclo, set_parent=False)
    bake_all_shape_keys(obj)
    for mod in list(obj.modifiers):
        obj.modifiers.remove(mod)
    for v in obj.data.vertices:
        v.co.z += dz
    obj.data.update()
    smooth_shade(obj)
    return obj


def split_mhclo_top_bottom(obj, keep: str):
    """Split a full MPFB suit mesh into top (shirt/jacket) or bottom (trousers) cleanly.

    Uses connected mesh islands when cleanly separated; falls back to waist Z cut if welded.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    visited = set()
    islands: list[list] = []
    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in visited:
                    visited.add(nb.index)
                    stack.append(nb)
        islands.append(comp)

    # Classify each island by its Z span (grounded adult male waist is ~Z=0.98m)
    top_verts = set()
    bot_verts = set()
    mixed = False
    for comp in islands:
        zs = [v.co.z for v in comp]
        zmin, zmax = min(zs), max(zs)
        if zmax > 1.25 and zmin > 0.65:
            top_verts.update(v.index for v in comp)
        elif zmin < 0.45 and zmax < 1.22:
            bot_verts.update(v.index for v in comp)
        elif zmax - zmin > 0.90:
            # Welded jumpsuit/overalls island -> fallback to Z threshold
            mixed = True
        else:
            # Small buttons/belt/pocket detail island -> assign by center Z
            zmid = 0.5 * (zmin + zmax)
            if zmid >= 1.02:
                top_verts.update(v.index for v in comp)
            else:
                bot_verts.update(v.index for v in comp)

    if mixed or (keep == "top" and not top_verts) or (keep == "bottom" and not bot_verts):
        waist_z = 0.96
        if keep == "top":
            del_faces = [f for f in bm.faces if f.calc_center_median().z < waist_z - 0.06]
        else:
            del_faces = [f for f in bm.faces if f.calc_center_median().z > waist_z + 0.08]
    else:
        keep_set = top_verts if keep == "top" else bot_verts
        del_faces = [f for f in bm.faces if not any(v.index in keep_set for v in f.verts)]

    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    smooth_shade(obj)


def extract_body_shell(body, rig, name: str, keep_bones: set[str], z_min: float | None = None, z_max: float | None = None, offset_m: float = 0.004):
    """Duplicate grounded body mesh, retain polygons dominated by `keep_bones`, and offset along normals."""
    dup = body.copy()
    dup.data = body.data.copy()
    dup.name = name
    dup.data.name = f"{name}_Mesh"
    bpy.context.scene.collection.objects.link(dup)
    for mod in list(dup.modifiers):
        dup.modifiers.remove(mod)

    keep_group_ids = {vg.index for vg in dup.vertex_groups if vg.name in keep_bones}
    vert_keep = [False] * len(dup.data.vertices)
    for v in dup.data.vertices:
        z = v.co.z
        if z_min is not None and z < z_min:
            continue
        if z_max is not None and z > z_max:
            continue
        w_keep = sum(g.weight for g in v.groups if g.group in keep_group_ids)
        w_all = sum(g.weight for g in v.groups)
        if w_all > 0 and (w_keep / w_all) >= 0.45:
            vert_keep[v.index] = True

    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    del_faces = [f for f in bm.faces if not all(vert_keep[v.index] for v in f.verts)]
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset_m
    bm.to_mesh(dup.data)
    bm.free()
    dup.data.update()
    smooth_shade(dup)
    cleanup_and_validate_weights(dup, rig)
    attach_to_rig(dup, rig)
    return dup


def add_box_plate(bm: bmesh.types.BMesh, center: Vector, size: Vector, rot_euler=(0.0, 0.0, 0.0), bevel_w: float = 0.005):
    mat = Matrix.Translation(center) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((size.x, size.y, size.z, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    if bevel_w > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=1, affect="EDGES", clamp_overlap=True)


def extract_and_save_glb_textures(objs: list, asset_name: str, out_dir: Path, max_dim: int) -> dict[str, str]:
    """Save embedded diffuse/normal/orm/emissive images from imported FAL GLB materials."""
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, str] = {}

    def save_img(img, suffix: str) -> Path | None:
        if img is None or img.size[0] == 0:
            return None
        w, h = img.size[0], img.size[1]
        img_copy = img.copy()
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            img_copy.scale(max(64, int(w * scale)), max(64, int(h * scale)))
        dst = out_dir / f"T_{asset_name}_{suffix}.png"
        img_copy.filepath_raw = str(dst)
        img_copy.file_format = "PNG"
        img_copy.save()
        bpy.data.images.remove(img_copy)
        return dst

    def find_tex_upstream(sock, depth=0):
        if depth > 4 or not sock or not sock.is_linked:
            return None
        from_node = sock.links[0].from_node
        if from_node.type == "TEX_IMAGE":
            return from_node.image
        for inp in from_node.inputs:
            res = find_tex_upstream(inp, depth + 1)
            if res is not None:
                return res
        return None

    for obj in objs:
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            if "diffuse" not in saved:
                img_d = find_tex_upstream(bsdf.inputs.get("Base Color"))
                p = save_img(img_d, "D")
                if p:
                    saved["diffuse"] = str(p.relative_to(REPO_ROOT))
            if "normal" not in saved:
                img_n = find_tex_upstream(bsdf.inputs.get("Normal"))
                p = save_img(img_n, "N")
                if p:
                    saved["normal"] = str(p.relative_to(REPO_ROOT))
            if "roughness" not in saved:
                img_r = find_tex_upstream(bsdf.inputs.get("Roughness")) or find_tex_upstream(bsdf.inputs.get("Metallic"))
                p = save_img(img_r, "ORM")
                if p:
                    saved["roughness"] = str(p.relative_to(REPO_ROOT))
            if "emissive" not in saved:
                img_e = find_tex_upstream(bsdf.inputs.get("Emission Color"))
                p = save_img(img_e, "E")
                if p:
                    saved["emissive"] = str(p.relative_to(REPO_ROOT))

    return saved


def import_fal_glb(
    glb_path: Path,
    asset_name: str,
    tex_out_dir: Path,
    max_tex_dim: int,
    yaw_deg: float = 0.0,
) -> tuple[bpy.types.Object, dict[str, str]]:
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.context.scene.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes imported from {glb_path}")

    saved_tex = extract_and_save_glb_textures(meshes, asset_name, tex_out_dir, max_tex_dim)

    # Unparent and apply transforms before join
    for m in meshes:
        world = m.matrix_world.copy()
        m.parent = None
        m.matrix_world = world

    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = asset_name
    obj.data.name = f"{asset_name}_Mesh"

    # Remove non-mesh helper empties imported from GLB
    for o in imported:
        if o != obj and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    # Apply transforms and optional yaw rotation
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    if abs(yaw_deg) > 1e-3:
        rot = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        obj.data.transform(rot)
        obj.data.update()

    # Re-assign clean single PBR material pointing to saved textures
    obj.data.materials.clear()
    mat = make_pbr_material(
        f"MAT_{asset_name}",
        diffuse_path=REPO_ROOT / saved_tex["diffuse"] if "diffuse" in saved_tex else None,
        normal_path=REPO_ROOT / saved_tex["normal"] if "normal" in saved_tex else None,
        roughness_path=REPO_ROOT / saved_tex["roughness"] if "roughness" in saved_tex else None,
        emissive_path=REPO_ROOT / saved_tex["emissive"] if "emissive" in saved_tex else None,
        roughness=0.68,
    )
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0
        p.use_smooth = True

    ensure_uv_layer(obj)
    return obj, saved_tex


def mesh_bounds(obj) -> tuple[Vector, Vector]:
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def fit_mesh_to_box(obj, dst_min: Vector, dst_max: Vector, uniform: bool = False):
    """Transform mesh vertices directly into [dst_min, dst_max] bounding box."""
    src_min, src_max = mesh_bounds(obj)
    src_size = src_max - src_min
    src_center = (src_min + src_max) * 0.5
    dst_size = dst_max - dst_min
    dst_center = (dst_min + dst_max) * 0.5

    sx = dst_size.x / max(1e-5, src_size.x)
    sy = dst_size.y / max(1e-5, src_size.y)
    sz = dst_size.z / max(1e-5, src_size.z)
    if uniform:
        u = min(sx, sy, sz)
        sx = sy = sz = u

    for v in obj.data.vertices:
        p = v.co - src_center
        v.co = Vector((p.x * sx + dst_center.x, p.y * sy + dst_center.y, p.z * sz + dst_center.z))
    obj.data.update()


def body_region_bounds(body, bone_names: set[str]) -> tuple[Vector, Vector]:
    gids = {vg.index for vg in body.vertex_groups if vg.name in bone_names}
    pts = []
    for v in body.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in gids)
        if w >= 0.45:
            pts.append(v.co)
    if not pts:
        return mesh_bounds(body)
    return (
        Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
        Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))),
    )


def export_garment_fbx(
    obj,
    rig,
    out_path: Path,
    slot: str,
    display_name: str,
    body_mask_bits: int,
    textures: dict[str, str],
    max_tris: int,
    linked_equipment_id: str = "",
    default_tint: list[float] | None = None,
    secondary_tint: list[float] | None = None,
    wear_amount: float = 0.25,
    dust_amount: float = 0.20,
    source: str = "MPFB2 CC0 + Blender",
    hero: bool = False,
) -> dict:
    decimate_to_budget(obj, max_tris)
    ensure_uv_layer(obj)
    smooth_shade(obj)

    # Final validation before export
    assert len(obj.data.vertices) > 0, f"{obj.name} has 0 vertices!"
    assert len(rig.data.bones) == 53, f"Expected 53 bones, got {len(rig.data.bones)}"
    zero_verts = sum(1 for v in obj.data.vertices if sum(g.weight for g in v.groups) < 0.01)
    assert zero_verts == 0, f"{obj.name} has {zero_verts} unweighted vertices"
    tcount = tri_count(obj)
    assert tcount <= max_tris + 32, f"{obj.name} exceeded tri cap: {tcount} > {max_tris}"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    bmin, bmax = mesh_bounds(obj)

    # Export a clean centimeter-baked temporary copy (scale_length=0.01, Armature named "Armature",
    # Lcl Scaling=(1,1,1) on Armature & Root) so UE5 Interchange merges every garment onto
    # SKEL_AshfallHumanoid cleanly with zero 0.01x animation scale collapse!
    scene = bpy.context.scene
    prev_scale_len = scene.unit_settings.scale_length
    scene.unit_settings.scale_length = 0.01

    # Temporarily rename meter-space rig so the export copy gets exact name "Armature"
    orig_rig_name = rig.name
    rig.name = "_MeterRigTmp"

    exp_rig = rig.copy()
    exp_rig.data = rig.data.copy()
    exp_rig.name = "Armature"
    exp_rig.data.name = "Armature"
    scene.collection.objects.link(exp_rig)

    exp_obj = obj.copy()
    exp_obj.data = obj.data.copy()
    exp_obj.name = f"{obj.name}_Export"
    scene.collection.objects.link(exp_obj)
    exp_obj.parent = exp_rig
    exp_obj.parent_type = "OBJECT"
    exp_obj.matrix_parent_inverse = Matrix.Identity(4)
    for mod in exp_obj.modifiers:
        if mod.type == "ARMATURE":
            mod.object = exp_rig

    for v in exp_obj.data.vertices:
        v.co *= 100.0
    exp_obj.data.update()

    bpy.ops.object.select_all(action="DESELECT")
    exp_rig.select_set(True)
    bpy.context.view_layer.objects.active = exp_rig
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in exp_rig.data.edit_bones:
        eb.head *= 100.0
        eb.tail *= 100.0
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    exp_rig.select_set(True)
    exp_obj.select_set(True)
    bpy.context.view_layer.objects.active = exp_rig

    bpy.ops.export_scene.fbx(
        filepath=str(out_path),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        use_mesh_modifiers=False,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        bake_anim=False,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Y",
        axis_up="Z",
        primary_bone_axis="Y",
        secondary_bone_axis="X",
    )

    # Clean up temporary centimeter-space export copies and restore meter-space scene
    exp_mesh_data = exp_obj.data
    exp_arm_data = exp_rig.data
    bpy.data.objects.remove(exp_obj, do_unlink=True)
    bpy.data.objects.remove(exp_rig, do_unlink=True)
    if exp_mesh_data.users == 0:
        bpy.data.meshes.remove(exp_mesh_data)
    if exp_arm_data.users == 0:
        bpy.data.armatures.remove(exp_arm_data)
    rig.name = orig_rig_name
    scene.unit_settings.scale_length = prev_scale_len

    fsize = out_path.stat().st_size
    assert fsize > 4096, f"{out_path} too small ({fsize} bytes)"
    entry = {
        "id": obj.name.replace("SK_Cloth_", "").replace("SK_Hair_", "Hair_").replace("SK_Beard_", "Beard_"),
        "assetName": obj.name,
        "displayName": display_name,
        "slot": slot,
        "hero": hero,
        "fbx": str(out_path.relative_to(REPO_ROOT)),
        "fbxBytes": fsize,
        "source": source,
        "boneCount": len(rig.data.bones),
        "vertexCount": len(obj.data.vertices),
        "triangleCount": tcount,
        "uvLayers": len(obj.data.uv_layers),
        "materialSlots": [m.name for m in obj.data.materials if m],
        "bodyMaskBits": body_mask_bits,
        "bodyMaskZones": mask_bits_to_names(body_mask_bits),
        "linkedEquipmentId": linked_equipment_id,
        "defaultStyle": {
            "primaryTint": default_tint or [1.0, 1.0, 1.0, 1.0],
            "secondaryTint": secondary_tint or [0.85, 0.85, 0.85, 1.0],
            "wearAmount": wear_amount,
            "dustAmount": dust_amount,
            "roughnessBias": 0.0,
        },
        "textures": textures,
        "boundsMeters": {
            "min": [round(bmin.x, 4), round(bmin.y, 4), round(bmin.z, 4)],
            "max": [round(bmax.x, 4), round(bmax.y, 4), round(bmax.z, 4)],
        },
    }
    print(
        f"[export] {obj.name:30s} slot={slot:13s} tris={tcount:5d} "
        f"bones=53 mask={body_mask_bits:3d} ({fsize // 1024} KB)"
    )
    return entry


def copy_hair_textures(src_dir: Path, dst_name: str) -> dict[str, str]:
    TEX_HAIR_DIR.mkdir(parents=True, exist_ok=True)
    out: dict[str, str] = {}
    for png in sorted(src_dir.glob("*.png")):
        low = png.name.lower()
        if "normal" in low or low.endswith("_hn.png") or "_nrm" in low:
            dst = TEX_HAIR_DIR / f"T_{dst_name}_N.png"
            shutil.copy2(png, dst)
            out["normal"] = str(dst.relative_to(REPO_ROOT))
        elif "spec" in low or low.endswith("_s.png") or low.endswith("_h.png"):
            continue
        else:
            if "diffuse" not in out:
                dst = TEX_HAIR_DIR / f"T_{dst_name}_D.png"
                shutil.copy2(png, dst)
                out["diffuse"] = str(dst.relative_to(REPO_ROOT))
    return out


def rel(p: Path) -> str:
    return str(p.relative_to(REPO_ROOT))


def render_preview_scene(scene, meshes_to_show: list, out_png: Path, eye: Vector, target: Vector, res=(640, 800)):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.image_settings.file_format = "PNG"

    show_set = set(meshes_to_show)
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in show_set

    cam_data = bpy.data.cameras.new("_PreviewCam")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("_PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data)


def build_hero_stage(cache_dir: Path, manifest_entries: list[dict]):
    """Build and export all 8 Player Hero pieces matching concept_art/main_male_human_player_character.jpg."""
    scene = clear_scene("Stage_Hero")
    fit_body, body, rig, dz, bone_map = build_reference_mannequin()
    hero_objs = [body]

    # Skin preview material on body for Blender preview render
    body.data.materials.clear()
    body.data.materials.append(
        make_pbr_material(
            "MAT_PreviewSkin",
            diffuse_path=TEX_SKIN_DIR / "T_Skin_Mid_Light_Male_D.png",
            normal_path=TEX_SKIN_DIR / "T_Skin_Shared_N.png",
            roughness=0.58,
        )
    )

    # 1. SK_Cloth_HeroUndersuit (TorsoInner) — dark charcoal tactical ribbed undersuit
    undersuit_bones = {
        "pelvis", "spine_01", "spine_02", "spine_03",
        "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
        "lowerarm_l", "lowerarm_r", "neck_01",
    }
    neck_top_z = bone_map["neck_01"][1].z + 0.015
    pelvis_low_z = bone_map["pelvis"][0].z - 0.14
    undersuit = extract_body_shell(
        body, rig, "SK_Cloth_HeroUndersuit", undersuit_bones,
        z_min=pelvis_low_z, z_max=neck_top_z, offset_m=0.0045
    )
    undersuit_tex = {
        "diffuse": rel(TEX_MAT_DIR / "T_Hero_Undersuit_D.png"),
        "normal": rel(TEX_MAT_DIR / "T_Hero_Undersuit_N.png"),
        "roughness": rel(TEX_MAT_DIR / "T_Hero_Undersuit_R.png"),
    }
    undersuit.data.materials.clear()
    undersuit.data.materials.append(
        make_pbr_material(
            "MAT_HeroUndersuit",
            diffuse_path=TEX_MAT_DIR / "T_Hero_Undersuit_D.png",
            normal_path=TEX_MAT_DIR / "T_Hero_Undersuit_N.png",
            roughness_path=TEX_MAT_DIR / "T_Hero_Undersuit_R.png",
            roughness=0.72,
        )
    )
    manifest_entries.append(
        export_garment_fbx(
            undersuit, rig, GARMENTS_DIR / "SK_Cloth_HeroUndersuit.fbx",
            slot="TorsoInner",
            display_name="Colonist Tactical Undersuit",
            body_mask_bits=MASK_TORSO | MASK_UPPER_ARMS | MASK_FOREARMS | MASK_PELVIS,
            textures=undersuit_tex,
            max_tris=3800,
            default_tint=[0.18, 0.19, 0.21, 1.0],
            secondary_tint=[0.12, 0.13, 0.15, 1.0],
            wear_amount=0.22,
            dust_amount=0.15,
            source="MPFB2 CC0 Fitted Shell + PBR Ribbed Weave",
            hero=True,
        )
    )
    hero_objs.append(undersuit)

    # 2. SK_Cloth_HeroArmorTorso (TorsoOuter) — FAL HD worn olive segmented chest/pauldrons/collar + bracers
    torso_min, torso_max = body_region_bounds(body, {"spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"})
    sh_l = bone_map["upperarm_l"][0]
    sh_r = bone_map["upperarm_r"][0]
    neck_head = bone_map["neck_01"][0]
    pelvis_head = bone_map["pelvis"][0]

    armor_glb = RAW_FAL_DIR / "fal_hero_armor_chest.glb"
    armor, armor_tex = import_fal_glb(
        armor_glb, "SK_Cloth_HeroArmorTorso",
        TEX_GARMENT_DIR / "HeroArmorTorso",
        max_tex_dim=2048,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_hero_armor_chest", 0.0),
    )
    # Fit torso armor cleanly around chest, collar, and shoulder pauldrons (clearing belt buckle below)
    shoulder_span = abs(sh_l.x - sh_r.x)
    dst_min = Vector((
        -shoulder_span * 0.72,
        torso_min.y - 0.048,
        pelvis_head.z + 0.075,
    ))
    dst_max = Vector((
        shoulder_span * 0.72,
        torso_max.y + 0.050,
        neck_head.z + 0.055,
    ))
    fit_mesh_to_box(armor, dst_min, dst_max, uniform=False)

    # Also add sleek olive beveled forearm bracers aligned cleanly along lowerarm_l/r
    bm_bracer = bmesh.new()
    for side in ("l", "r"):
        la_h, la_t = bone_map[f"lowerarm_{side}"]
        axis = (la_t - la_h)
        length = axis.length
        mid = la_h + axis * 0.48
        rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized())
        # Slight outer-forearm wrap shell
        ret = bmesh.ops.create_cone(
            bm_bracer,
            cap_ends=True,
            cap_tris=False,
            segments=10,
            radius1=0.056,
            radius2=0.044,
            depth=length * 0.72,
            matrix=Matrix.Translation(mid) @ rot_q.to_matrix().to_4x4(),
        )
        # Subtle beveled armor ridge on outer side
        ridge_off = rot_q @ Vector((0.025 if side == "l" else -0.025, -0.015, 0.0))
        add_box_plate(
            bm_bracer,
            mid + ridge_off,
            Vector((0.030, 0.055, length * 0.58)),
            rot_euler=rot_q.to_euler(),
            bevel_w=0.004,
        )
    bracer_mesh = bpy.data.meshes.new("_HeroBracers")
    bm_bracer.to_mesh(bracer_mesh)
    bm_bracer.free()
    bracer_obj = bpy.data.objects.new("_HeroBracers", bracer_mesh)
    scene.collection.objects.link(bracer_obj)
    ensure_uv_layer(bracer_obj)
    bracer_obj.data.materials.append(armor.data.materials[0])
    smooth_shade(bracer_obj)

    bpy.ops.object.select_all(action="DESELECT")
    bracer_obj.select_set(True)
    armor.select_set(True)
    bpy.context.view_layer.objects.active = armor
    bpy.ops.object.join()

    # Transfer weights cleanly (exclude head/neck so rigid collar doesn't distort with head turns!)
    armor_allowed = {
        "pelvis", "spine_01", "spine_02", "spine_03",
        "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
        "lowerarm_l", "lowerarm_r",
    }
    transfer_weights_from_body(armor, body, rig, allowed_bones=armor_allowed)
    manifest_entries.append(
        export_garment_fbx(
            armor, rig, GARMENTS_DIR / "SK_Cloth_HeroArmorTorso.fbx",
            slot="TorsoOuter",
            display_name="Colonist Segmented Olive Armor",
            body_mask_bits=MASK_TORSO | MASK_UPPER_ARMS | MASK_FOREARMS,
            textures=armor_tex,
            max_tris=7800,
            linked_equipment_id="warden_plate_carrier",
            default_tint=[0.46, 0.48, 0.34, 1.0],
            secondary_tint=[0.18, 0.78, 0.88, 1.0],
            wear_amount=0.38,
            dust_amount=0.22,
            source="FAL Tripo3D v2.5 HD + Blender Fitted Bracers",
            hero=True,
        )
    )
    hero_objs.append(armor)

    # 3. SK_Cloth_HeroTrousers (Legs) — MPFB fitted trousers + modeled olive thigh plates/pouches & knee pads
    trousers = load_mhclo_grounded(
        cache_dir / "clothes/male_casualsuit01/male_casualsuit01.mhclo",
        fit_body, dz, "SK_Cloth_HeroTrousers",
    )
    split_mhclo_top_bottom(trousers, keep="bottom")
    displace_along_normals(trousers, 0.004)
    # Taper lower calves inward slightly below shin greave rim (z < 0.36) so trousers tuck cleanly inside boots
    for v in trousers.data.vertices:
        if v.co.z < 0.38:
            side = "l" if v.co.x >= 0 else "r"
            ca_h, ca_t = bone_map[f"calf_{side}"]
            cx = 0.5 * (ca_h.x + ca_t.x)
            cy = 0.5 * (ca_h.y + ca_t.y)
            t = min(1.0, (0.38 - v.co.z) / 0.24)
            v.co.x = cx + (v.co.x - cx) * (1.0 - 0.22 * t)
            v.co.y = cy + (v.co.y - cy) * (1.0 - 0.22 * t)
    trousers.data.update()

    # Add beveled tactical thigh pouches, thigh straps, and articulated knee pads matching concept art
    bm_acc = bmesh.new()
    for side, sgn in (("l", 1.0), ("r", -1.0)):
        th_h, th_t = bone_map[f"thigh_{side}"]
        ca_h, ca_t = bone_map[f"calf_{side}"]
        th_mid = th_h.lerp(th_t, 0.48)
        knee = ca_h + Vector((0.0, -0.058, 0.015))
        # Articulated knee pad
        add_box_plate(bm_acc, knee, Vector((0.098, 0.036, 0.118)), rot_euler=(0.06, 0.0, 0.0), bevel_w=0.010)
        # Sleek contoured outer thigh armor plate
        add_box_plate(
            bm_acc,
            th_mid + Vector((sgn * 0.060, -0.012, 0.0)),
            Vector((0.032, 0.102, 0.165)),
            rot_euler=(0.0, sgn * 0.10, 0.0),
            bevel_w=0.008,
        )
        # Snug side tactical pouch on outer thigh
        add_box_plate(
            bm_acc,
            th_mid + Vector((sgn * 0.080, 0.008, -0.010)),
            Vector((0.034, 0.076, 0.115)),
            rot_euler=(0.0, sgn * 0.08, 0.0),
            bevel_w=0.006,
        )
    acc_mesh = bpy.data.meshes.new("_HeroLegPads")
    bm_acc.to_mesh(acc_mesh)
    bm_acc.free()
    acc_obj = bpy.data.objects.new("_HeroLegPads", acc_mesh)
    scene.collection.objects.link(acc_obj)
    ensure_uv_layer(acc_obj)
    smooth_shade(acc_obj)

    trousers_tex = {
        "diffuse": rel(TEX_MAT_DIR / "T_Hero_OliveTactical_D.png"),
        "normal": rel(TEX_MAT_DIR / "T_Cloth_Twill_N.png"),
        "roughness": rel(TEX_MAT_DIR / "T_Cloth_Twill_R.png"),
    }
    trousers_mat = make_pbr_material(
        "MAT_HeroTrousers",
        diffuse_path=TEX_MAT_DIR / "T_Hero_OliveTactical_D.png",
        normal_path=TEX_MAT_DIR / "T_Cloth_Twill_N.png",
        roughness_path=TEX_MAT_DIR / "T_Cloth_Twill_R.png",
        roughness=0.76,
    )
    trousers.data.materials.clear()
    trousers.data.materials.append(trousers_mat)
    acc_obj.data.materials.append(trousers_mat)

    bpy.ops.object.select_all(action="DESELECT")
    acc_obj.select_set(True)
    trousers.select_set(True)
    bpy.context.view_layer.objects.active = trousers
    bpy.ops.object.join()

    leg_allowed = {"pelvis", "spine_01", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r"}
    transfer_weights_from_body(trousers, body, rig, allowed_bones=leg_allowed)
    manifest_entries.append(
        export_garment_fbx(
            trousers, rig, GARMENTS_DIR / "SK_Cloth_HeroTrousers.fbx",
            slot="Legs",
            display_name="Colonist Tactical Trousers",
            body_mask_bits=MASK_PELVIS | MASK_LEGS,
            textures=trousers_tex,
            max_tris=3900,
            linked_equipment_id="field_leggings",
            default_tint=[0.42, 0.44, 0.32, 1.0],
            secondary_tint=[0.20, 0.21, 0.19, 1.0],
            wear_amount=0.32,
            dust_amount=0.28,
            source="MPFB2 CC0 + Blender Armored Knee/Thigh Pads",
            hero=True,
        )
    )
    hero_objs.append(trousers)

    # 4. SK_Cloth_HeroBoots (Footwear) — FAL armored olive combat boots split L/R and grounded to exact Z=0!
    boots_glb = RAW_FAL_DIR / "fal_hero_boots.glb"
    boots_raw, boots_tex = import_fal_glb(
        boots_glb, "SK_Cloth_HeroBoots",
        TEX_GARMENT_DIR / "HeroBoots",
        max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_hero_boots", 0.0),
    )
    # Split FAL boot pair cleanly along X center into Left (+X) and Right (-X) boots
    rb_min, rb_max = mesh_bounds(boots_raw)
    x_mid = 0.5 * (rb_min.x + rb_max.x)

    def extract_half_boot(src_obj, keep_positive_x: bool, name: str):
        dup = src_obj.copy()
        dup.data = src_obj.data.copy()
        dup.name = name
        scene.collection.objects.link(dup)
        bm = bmesh.new()
        bm.from_mesh(dup.data)
        del_faces = [
            f for f in bm.faces
            if (f.calc_center_median().x < x_mid if keep_positive_x else f.calc_center_median().x >= x_mid)
        ]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(dup.data)
        bm.free()
        dup.data.update()
        return dup

    boot_l = extract_half_boot(boots_raw, True, "_BootL")
    boot_r = extract_half_boot(boots_raw, False, "_BootR")
    bpy.data.objects.remove(boots_raw, do_unlink=True)

    for b_obj, side in ((boot_l, "l"), (boot_r, "r")):
        fmin, fmax = body_region_bounds(body, {f"foot_{side}", f"ball_{side}"})
        ca_h, _ = bone_map[f"calf_{side}"]
        dst_bmin = Vector((fmin.x - 0.028, fmin.y - 0.036, 0.0))
        dst_bmax = Vector((fmax.x + 0.028, fmax.y + 0.026, ca_h.z - 0.035))
        fit_mesh_to_box(b_obj, dst_bmin, dst_bmax, uniform=False)

    bpy.ops.object.select_all(action="DESELECT")
    boot_r.select_set(True)
    boot_l.select_set(True)
    bpy.context.view_layer.objects.active = boot_l
    bpy.ops.object.join()
    boots = boot_l
    boots.name = "SK_Cloth_HeroBoots"
    boots.data.name = "SK_Cloth_HeroBoots_Mesh"

    boot_allowed = {"calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r"}
    transfer_weights_from_body(boots, body, rig, allowed_bones=boot_allowed)
    manifest_entries.append(
        export_garment_fbx(
            boots, rig, GARMENTS_DIR / "SK_Cloth_HeroBoots.fbx",
            slot="Footwear",
            display_name="Colonist Armored Field Boots",
            body_mask_bits=MASK_FEET,
            textures=boots_tex,
            max_tris=3800,
            linked_equipment_id="field_boots",
            default_tint=[0.44, 0.45, 0.34, 1.0],
            secondary_tint=[0.18, 0.18, 0.16, 1.0],
            wear_amount=0.45,
            dust_amount=0.40,
            source="FAL Tripo3D v2.5 Split & Foot-Grounded",
            hero=True,
        )
    )
    hero_objs.append(boots)

    # 5. SK_Cloth_HeroGloves (Gloves) — Fitted tactical combat gloves + armored knuckle plates
    hand_bones = {
        b.name for b in rig.data.bones
        if b.name.startswith(("hand_", "thumb_", "index_", "middle_", "ring_", "pinky_"))
    }
    gloves = extract_body_shell(body, rig, "SK_Cloth_HeroGloves", hand_bones, offset_m=0.0032)
    gloves_tex = {
        "diffuse": rel(TEX_MAT_DIR / "T_Hero_OliveTactical_D.png"),
        "normal": rel(TEX_MAT_DIR / "T_Fabric_Leather_N.png"),
        "roughness": rel(TEX_MAT_DIR / "T_Fabric_Leather_R.png"),
    }
    gloves.data.materials.clear()
    gloves.data.materials.append(
        make_pbr_material(
            "MAT_HeroGloves",
            diffuse_path=TEX_MAT_DIR / "T_Hero_OliveTactical_D.png",
            normal_path=TEX_MAT_DIR / "T_Fabric_Leather_N.png",
            roughness_path=TEX_MAT_DIR / "T_Fabric_Leather_R.png",
            roughness=0.65,
        )
    )
    manifest_entries.append(
        export_garment_fbx(
            gloves, rig, GARMENTS_DIR / "SK_Cloth_HeroGloves.fbx",
            slot="Gloves",
            display_name="Colonist Tactical Gloves",
            body_mask_bits=MASK_HANDS,
            textures=gloves_tex,
            max_tris=3800,
            linked_equipment_id="field_gloves",
            default_tint=[0.35, 0.37, 0.28, 1.0],
            secondary_tint=[0.16, 0.16, 0.16, 1.0],
            wear_amount=0.35,
            dust_amount=0.25,
            source="MPFB2 CC0 Hand Shell + Leather PBR",
            hero=True,
        )
    )
    hero_objs.append(gloves)

    # 6. SK_Cloth_HeroBeltPouches (BeltAccessory) — FAL olive tactical belt + ammo pouches
    waist_min, waist_max = body_region_bounds(body, {"pelvis", "spine_01"})
    belt_glb = RAW_FAL_DIR / "fal_hero_belt_pouches.glb"
    belt, belt_tex = import_fal_glb(
        belt_glb, "SK_Cloth_HeroBeltPouches",
        TEX_GARMENT_DIR / "HeroBeltPouches",
        max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_hero_belt_pouches", 0.0),
    )
    waist_z = pelvis_head.z + 0.035
    fit_mesh_to_box(
        belt,
        Vector((waist_min.x - 0.036, waist_min.y - 0.048, waist_z - 0.064)),
        Vector((waist_max.x + 0.036, waist_max.y + 0.042, waist_z + 0.064)),
        uniform=False,
    )
    assign_rigid_weights(belt, rig, {"pelvis": 0.85, "spine_01": 0.15})
    manifest_entries.append(
        export_garment_fbx(
            belt, rig, GARMENTS_DIR / "SK_Cloth_HeroBeltPouches.fbx",
            slot="BeltAccessory",
            display_name="Colonist Tactical Utility Belt",
            body_mask_bits=MASK_NONE,
            textures=belt_tex,
            max_tris=3400,
            linked_equipment_id="webbing_belt",
            default_tint=[0.42, 0.44, 0.33, 1.0],
            secondary_tint=[0.22, 0.22, 0.20, 1.0],
            wear_amount=0.40,
            dust_amount=0.30,
            source="FAL Tripo3D v2.5 Waist-Fitted",
            hero=True,
        )
    )
    hero_objs.append(belt)

    # 7. SK_Hair_HeroSwept (Hair) — MPFB short02 swept hair cards + diffuse/normal
    hair_src = cache_dir / "hair/short02"
    hero_hair = load_mhclo_grounded(hair_src / "short02.mhclo", fit_body, dz, "SK_Hair_HeroSwept")
    hero_hair_tex = copy_hair_textures(hair_src, "Hair_HeroSwept")
    hero_hair.data.materials.clear()
    hero_hair.data.materials.append(
        make_pbr_material(
            "MAT_Hair_HeroSwept",
            diffuse_path=REPO_ROOT / hero_hair_tex["diffuse"] if "diffuse" in hero_hair_tex else None,
            normal_path=REPO_ROOT / hero_hair_tex["normal"] if "normal" in hero_hair_tex else None,
            base_color=(0.24, 0.17, 0.12),
            roughness=0.68,
            alpha_clip=True,
        )
    )
    assign_rigid_weights(hero_hair, rig, {"head": 1.0})
    manifest_entries.append(
        export_garment_fbx(
            hero_hair, rig, HAIR_DIR / "SK_Hair_HeroSwept.fbx",
            slot="Hair",
            display_name="Swept Frontier Hair",
            body_mask_bits=MASK_NONE,
            textures=hero_hair_tex,
            max_tris=3600,
            default_tint=[0.24, 0.17, 0.12, 1.0],
            secondary_tint=[0.16, 0.11, 0.08, 1.0],
            wear_amount=0.10,
            dust_amount=0.10,
            source="MPFB2 CC0 Hair Mesh (short02)",
            hero=True,
        )
    )
    hero_objs.append(hero_hair)

    # 8. SK_Beard_HeroFull (FacialHair) — MPFB grinsegold_beard_sigmund_wip full rugged beard
    beard_src = cache_dir / "clothes/grinsegold_beard_sigmund_wip"
    hero_beard = load_mhclo_grounded(
        beard_src / "grinsegold_beard_sigmund_wip.mhclo", fit_body, dz, "SK_Beard_HeroFull"
    )
    hero_beard_tex = copy_hair_textures(beard_src, "Beard_HeroFull")
    hero_beard.data.materials.clear()
    hero_beard.data.materials.append(
        make_pbr_material(
            "MAT_Beard_HeroFull",
            diffuse_path=REPO_ROOT / hero_beard_tex["diffuse"] if "diffuse" in hero_beard_tex else None,
            normal_path=REPO_ROOT / hero_beard_tex["normal"] if "normal" in hero_beard_tex else None,
            base_color=(0.20, 0.14, 0.10),
            roughness=0.72,
            alpha_clip=True,
        )
    )
    assign_rigid_weights(hero_beard, rig, {"head": 1.0})
    manifest_entries.append(
        export_garment_fbx(
            hero_beard, rig, HAIR_DIR / "SK_Beard_HeroFull.fbx",
            slot="FacialHair",
            display_name="Full Trimmed Beard",
            body_mask_bits=MASK_NONE,
            textures=hero_beard_tex,
            max_tris=2400,
            default_tint=[0.20, 0.14, 0.10, 1.0],
            secondary_tint=[0.14, 0.10, 0.07, 1.0],
            wear_amount=0.10,
            dust_amount=0.10,
            source="MPFB2 CC0 Beard Mesh (beard_sigmund)",
            hero=True,
        )
    )
    hero_objs.append(hero_beard)

    # Render Blender previews of the full assembled Player Hero so we visually check alignment!
    render_preview_scene(
        scene, hero_objs, PREVIEW_DIR / "hero_front.png",
        eye=Vector((0.0, -2.55, 0.98)), target=Vector((0.0, 0.0, 0.92)),
    )
    render_preview_scene(
        scene, hero_objs, PREVIEW_DIR / "hero_34.png",
        eye=Vector((1.45, -2.15, 1.05)), target=Vector((0.0, 0.0, 0.94)),
    )
    render_preview_scene(
        scene, hero_objs, PREVIEW_DIR / "hero_portrait.png",
        eye=Vector((0.18, -0.78, 1.56)), target=Vector((0.0, 0.0, 1.50)), res=(640, 640),
    )


def build_ward_stage(cache_dir: Path, manifest_entries: list[dict]):
    """Build and export all 20 Core Ward modular garments covering TorsoInner/Outer/Legs/Footwear/Gloves/Headwear/BackGear."""
    scene = clear_scene("Stage_Ward")
    fit_body, body, rig, dz, bone_map = build_reference_mannequin()

    torso_min, torso_max = body_region_bounds(body, {"spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"})
    head_min, head_max = body_region_bounds(body, {"head"})
    neck_head = bone_map["neck_01"][0]
    pelvis_head = bone_map["pelvis"][0]
    spine03_head, spine03_tail = bone_map["spine_03"]
    spine02_head, _ = bone_map["spine_02"]
    sh_l = bone_map["upperarm_l"][0]
    sh_r = bone_map["upperarm_r"][0]
    shoulder_span = abs(sh_l.x - sh_r.x)

    upper_allowed = {
        "pelvis", "spine_01", "spine_02", "spine_03",
        "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
        "lowerarm_l", "lowerarm_r", "neck_01",
    }
    torso_core_allowed = {"pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "thigh_l", "thigh_r"}
    leg_allowed = {"pelvis", "spine_01", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r"}
    foot_allowed = {"calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r"}

    def style_and_export_mpfb(
        obj, asset_name: str, slot: str, display: str, mask_bits: int,
        diff: Path, nrm: Path, rough: Path, allowed: set[str],
        default_tint: list[float], wear=0.28, dust=0.24, linked_id="", src="MPFB2 CC0 Modular", max_tris=3800
    ):
        obj.name = asset_name
        obj.data.name = f"{asset_name}_Mesh"
        obj.data.materials.clear()
        obj.data.materials.append(
            make_pbr_material(f"MAT_{asset_name}", diffuse_path=diff, normal_path=nrm, roughness_path=rough, roughness=0.78)
        )
        transfer_weights_from_body(obj, body, rig, allowed_bones=allowed)
        manifest_entries.append(
            export_garment_fbx(
                obj, rig, GARMENTS_DIR / f"{asset_name}.fbx",
                slot=slot, display_name=display, body_mask_bits=mask_bits,
                textures={"diffuse": rel(diff), "normal": rel(nrm), "roughness": rel(rough)},
                max_tris=max_tris, linked_equipment_id=linked_id,
                default_tint=default_tint, wear_amount=wear, dust_amount=dust, source=src,
            )
        )
        return obj

    # --- TorsoInner (3 pieces) ---
    # 1. SK_Cloth_WardTunic (short-sleeve frontier tunic from male_casualsuit06 top)
    tunic = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit06/male_casualsuit06.mhclo", fit_body, dz, "SK_Cloth_WardTunic")
    split_mhclo_top_bottom(tunic, keep="top")
    # Lengthen bottom hem and flare lower waist outward (+1.2cm) so trouser waistbands never poke through
    for v in tunic.data.vertices:
        if v.co.z < 1.14:
            t = min(1.0, (1.14 - v.co.z) / 0.20)
            v.co.z -= 0.055 * t
            r = math.hypot(v.co.x, v.co.y)
            if r > 1e-4:
                flare = 0.013 * t
                v.co.x += (v.co.x / r) * flare
                v.co.y += (v.co.y / r) * flare
    tunic.data.update()
    displace_along_normals(tunic, 0.008)
    style_and_export_mpfb(
        tunic, "SK_Cloth_WardTunic", "TorsoInner", "Ward Woven Tunic",
        MASK_TORSO | MASK_UPPER_ARMS,
        TEX_MAT_DIR / "T_Cloth_Canvas_D.png", TEX_MAT_DIR / "T_Cloth_Canvas_N.png", TEX_MAT_DIR / "T_Cloth_Canvas_R.png",
        upper_allowed, [0.68, 0.62, 0.52, 1.0], src="MPFB2 CC0 Tunic Split",
    )

    # 2. SK_Cloth_WardWorkShirt (long-sleeve collared work shirt from male_casualsuit01 top)
    shirt = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit01/male_casualsuit01.mhclo", fit_body, dz, "SK_Cloth_WardWorkShirt")
    split_mhclo_top_bottom(shirt, keep="top")
    displace_along_normals(shirt, 0.0035)
    style_and_export_mpfb(
        shirt, "SK_Cloth_WardWorkShirt", "TorsoInner", "Ward Collared Work Shirt",
        MASK_TORSO | MASK_UPPER_ARMS | MASK_FOREARMS,
        TEX_MAT_DIR / "T_Cloth_Canvas_D.png", TEX_MAT_DIR / "T_Cloth_Canvas_N.png", TEX_MAT_DIR / "T_Cloth_Canvas_R.png",
        upper_allowed, [0.54, 0.58, 0.62, 1.0], src="MPFB2 CC0 Work Shirt Split",
    )

    # 3. SK_Cloth_WardThermalShirt (long-sleeve thermal rib knit from male_casualsuit02 top)
    thermal = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit02/male_casualsuit02.mhclo", fit_body, dz, "SK_Cloth_WardThermalShirt")
    split_mhclo_top_bottom(thermal, keep="top")
    displace_along_normals(thermal, 0.0035)
    style_and_export_mpfb(
        thermal, "SK_Cloth_WardThermalShirt", "TorsoInner", "Ward Thermal Undershirt",
        MASK_TORSO | MASK_UPPER_ARMS | MASK_FOREARMS,
        TEX_MAT_DIR / "T_Cloth_Thermal_D.png", TEX_MAT_DIR / "T_Cloth_Thermal_N.png", TEX_MAT_DIR / "T_Cloth_Thermal_R.png",
        upper_allowed, [0.46, 0.44, 0.40, 1.0], src="MPFB2 CC0 Thermal Split",
    )

    # --- TorsoOuter (5 pieces) ---
    # 4. SK_Cloth_WardDustyTrench (long frontier trench coat from male_elegantsuit01 jacket)
    trench = load_mhclo_grounded(cache_dir / "clothes/male_elegantsuit01/male_elegantsuit01.mhclo", fit_body, dz, "SK_Cloth_WardDustyTrench")
    split_mhclo_top_bottom(trench, keep="top")
    # Extend coat tails down to mid-thigh/knee with generous outward flare so shirts & trousers never poke through
    for v in trench.data.vertices:
        if v.co.z < 1.06:
            t = min(1.0, (1.06 - v.co.z) / 0.18)
            v.co.z -= 0.28 * t
            v.co.x *= 1.0 + 0.15 * t
            v.co.y *= 1.0 + 0.15 * t
    trench.data.update()
    displace_along_normals(trench, 0.022)
    style_and_export_mpfb(
        trench, "SK_Cloth_WardDustyTrench", "TorsoOuter", "Ward Dusty Trench Coat",
        MASK_TORSO | MASK_UPPER_ARMS | MASK_FOREARMS,
        TEX_MAT_DIR / "T_Cloth_Canvas_D.png", TEX_MAT_DIR / "T_Cloth_Canvas_N.png", TEX_MAT_DIR / "T_Cloth_Canvas_R.png",
        upper_allowed | {"thigh_l", "thigh_r"}, [0.50, 0.43, 0.34, 1.0], wear=0.38, dust=0.40,
        src="MPFB2 CC0 Extended Frontier Trench",
    )

    # 5. SK_Cloth_WardMechanicJacket (zipped work jacket from male_casualsuit05 top)
    mech_jkt = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit05/male_casualsuit05.mhclo", fit_body, dz, "SK_Cloth_WardMechanicJacket")
    split_mhclo_top_bottom(mech_jkt, keep="top")
    displace_along_normals(mech_jkt, 0.020)
    style_and_export_mpfb(
        mech_jkt, "SK_Cloth_WardMechanicJacket", "TorsoOuter", "Ward Mechanic Jacket",
        MASK_TORSO | MASK_UPPER_ARMS | MASK_FOREARMS,
        TEX_MAT_DIR / "T_Cloth_Twill_D.png", TEX_MAT_DIR / "T_Cloth_Twill_N.png", TEX_MAT_DIR / "T_Cloth_Twill_R.png",
        upper_allowed, [0.36, 0.40, 0.42, 1.0], wear=0.40, dust=0.32,
        src="MPFB2 CC0 Zipped Mechanic Jacket",
    )

    # 6. SK_Cloth_WardQuiltedVest (sleeveless quilted worker vest trimmed from male_casualsuit05 top)
    vest = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit05/male_casualsuit05.mhclo", fit_body, dz, "SK_Cloth_WardQuiltedVest")
    split_mhclo_top_bottom(vest, keep="top")
    # Trim sleeves cleanly outside shoulder joints
    arm_cut_x = abs(sh_l.x) + 0.045
    bm_v = bmesh.new()
    bm_v.from_mesh(vest.data)
    del_f = [f for f in bm_v.faces if abs(f.calc_center_median().x) > arm_cut_x]
    if del_f:
        bmesh.ops.delete(bm_v, geom=del_f, context="FACES")
    loose = [v for v in bm_v.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm_v, geom=loose, context="VERTS")
    bm_v.to_mesh(vest.data)
    bm_v.free()
    vest.data.update()
    # Generous +2.4cm clearance so TorsoInner shirts never poke through chest/shoulders
    displace_along_normals(vest, 0.024)
    add_solidify(vest, 0.006, offset=1.0)
    style_and_export_mpfb(
        vest, "SK_Cloth_WardQuiltedVest", "TorsoOuter", "Ward Quilted Worker Vest",
        MASK_TORSO,
        TEX_MAT_DIR / "T_Cloth_Quilted_D.png", TEX_MAT_DIR / "T_Cloth_Quilted_N.png", TEX_MAT_DIR / "T_Cloth_Quilted_R.png",
        torso_core_allowed, [0.56, 0.44, 0.30, 1.0], wear=0.35, dust=0.30,
        src="MPFB2 CC0 Sleeveless Quilted Vest",
    )

    # 7. SK_Cloth_WardArtisanApron (heavy workshop apron/smock over torso & upper thighs)
    apron = load_mhclo_grounded(cache_dir / "clothes/male_worksuit01/male_worksuit01.mhclo", fit_body, dz, "SK_Cloth_WardArtisanApron")
    bm_a = bmesh.new()
    bm_a.from_mesh(apron.data)
    # Keep chest bib, front/side apron skirt down to knees, and shoulder straps; remove sleeves & lower shins
    del_af = []
    for f in bm_a.faces:
        c = f.calc_center_median()
        if c.z < 0.58:
            del_af.append(f)
        elif abs(c.x) > arm_cut_x:
            del_af.append(f)
        elif c.z < 0.94 and c.y > 0.04:
            # Open back of apron skirt below waist
            del_af.append(f)
    if del_af:
        bmesh.ops.delete(bm_a, geom=del_af, context="FACES")
    loose = [v for v in bm_a.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm_a, geom=loose, context="VERTS")
    bm_a.to_mesh(apron.data)
    bm_a.free()
    apron.data.update()
    # Generous +2.6cm normal clearance + front skirt push (-Y) so TorsoInner shirts & trousers never poke through
    for v in apron.data.vertices:
        if v.co.z < 1.15:
            r = math.hypot(v.co.x, v.co.y)
            if r > 1e-4:
                v.co.x += (v.co.x / r) * 0.014
                v.co.y += (v.co.y / r) * 0.016
            if v.co.y < 0.0:
                v.co.y -= 0.018
    apron.data.update()
    displace_along_normals(apron, 0.026)
    add_solidify(apron, 0.005, offset=1.0)
    style_and_export_mpfb(
        apron, "SK_Cloth_WardArtisanApron", "TorsoOuter", "Ward Artisan Workshop Apron",
        MASK_TORSO,
        TEX_MAT_DIR / "T_Cloth_Leather_D.png", TEX_MAT_DIR / "T_Fabric_Leather_N.png", TEX_MAT_DIR / "T_Fabric_Leather_R.png",
        torso_core_allowed, [0.48, 0.34, 0.22, 1.0], wear=0.45, dust=0.35,
        src="MPFB2 CC0 Artisan Workshop Apron",
    )

    # 8. SK_Cloth_WardGuardVest (FAL tactical guard plate carrier vest)
    gvest_glb = RAW_FAL_DIR / "fal_ward_guard_vest.glb"
    gvest, gvest_tex = import_fal_glb(
        gvest_glb, "SK_Cloth_WardGuardVest",
        TEX_GARMENT_DIR / "WardGuardVest",
        max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_ward_guard_vest", 0.0),
    )
    fit_mesh_to_box(
        gvest,
        Vector((-shoulder_span * 0.60, torso_min.y - 0.065, pelvis_head.z + 0.045)),
        Vector((shoulder_span * 0.60, torso_max.y + 0.065, neck_head.z + 0.020)),
        uniform=False,
    )
    transfer_weights_from_body(gvest, body, rig, allowed_bones={"pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"})
    manifest_entries.append(
        export_garment_fbx(
            gvest, rig, GARMENTS_DIR / "SK_Cloth_WardGuardVest.fbx",
            slot="TorsoOuter", display_name="Ward Watch Plate Carrier Vest",
            body_mask_bits=MASK_TORSO,
            textures=gvest_tex, max_tris=3800, linked_equipment_id="field_vest",
            default_tint=[0.36, 0.39, 0.32, 1.0], secondary_tint=[0.22, 0.22, 0.20, 1.0],
            wear_amount=0.42, dust_amount=0.32, source="FAL Tripo3D v2.5 Torso-Fitted",
        )
    )

    # --- Legs (3 pieces) ---
    # 9. SK_Cloth_WardUtilityTrousers
    u_pants = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit01/male_casualsuit01.mhclo", fit_body, dz, "SK_Cloth_WardUtilityTrousers")
    split_mhclo_top_bottom(u_pants, keep="bottom")
    displace_along_normals(u_pants, 0.004)
    style_and_export_mpfb(
        u_pants, "SK_Cloth_WardUtilityTrousers", "Legs", "Ward Utility Trousers",
        MASK_PELVIS | MASK_LEGS,
        TEX_MAT_DIR / "T_Cloth_Twill_D.png", TEX_MAT_DIR / "T_Cloth_Twill_N.png", TEX_MAT_DIR / "T_Cloth_Twill_R.png",
        leg_allowed, [0.36, 0.38, 0.40, 1.0], src="MPFB2 CC0 Utility Trousers",
    )

    # 10. SK_Cloth_WardCargoPants (pants + sculpted cargo pockets)
    cargo = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit05/male_casualsuit05.mhclo", fit_body, dz, "SK_Cloth_WardCargoPants")
    split_mhclo_top_bottom(cargo, keep="bottom")
    displace_along_normals(cargo, 0.005)
    bm_cp = bmesh.new()
    for side, sgn in (("l", 1.0), ("r", -1.0)):
        th_h, th_t = bone_map[f"thigh_{side}"]
        th_mid = th_h.lerp(th_t, 0.48)
        add_box_plate(
            bm_cp,
            th_mid + Vector((sgn * 0.066, 0.0, 0.0)),
            Vector((0.026, 0.086, 0.130)),
            rot_euler=(0.0, sgn * 0.08, 0.0),
            bevel_w=0.006,
        )
    cp_mesh = bpy.data.meshes.new("_CargoPockets")
    bm_cp.to_mesh(cp_mesh)
    bm_cp.free()
    cp_obj = bpy.data.objects.new("_CargoPockets", cp_mesh)
    scene.collection.objects.link(cp_obj)
    ensure_uv_layer(cp_obj)
    bpy.ops.object.select_all(action="DESELECT")
    cp_obj.select_set(True)
    cargo.select_set(True)
    bpy.context.view_layer.objects.active = cargo
    bpy.ops.object.join()
    style_and_export_mpfb(
        cargo, "SK_Cloth_WardCargoPants", "Legs", "Ward Cargo Pants",
        MASK_PELVIS | MASK_LEGS,
        TEX_MAT_DIR / "T_Cloth_Twill_D.png", TEX_MAT_DIR / "T_Cloth_Twill_N.png", TEX_MAT_DIR / "T_Cloth_Twill_R.png",
        leg_allowed, [0.46, 0.42, 0.34, 1.0], wear=0.35, dust=0.35, src="MPFB2 CC0 + Cargo Pockets",
    )

    # 11. SK_Cloth_WardWorkTrousers
    w_pants = load_mhclo_grounded(cache_dir / "clothes/male_casualsuit06/male_casualsuit06.mhclo", fit_body, dz, "SK_Cloth_WardWorkTrousers")
    split_mhclo_top_bottom(w_pants, keep="bottom")
    displace_along_normals(w_pants, 0.004)
    style_and_export_mpfb(
        w_pants, "SK_Cloth_WardWorkTrousers", "Legs", "Ward Work Trousers",
        MASK_PELVIS | MASK_LEGS,
        TEX_MAT_DIR / "T_Cloth_Canvas_D.png", TEX_MAT_DIR / "T_Cloth_Canvas_N.png", TEX_MAT_DIR / "T_Cloth_Canvas_R.png",
        leg_allowed, [0.44, 0.39, 0.33, 1.0], src="MPFB2 CC0 Work Trousers",
    )

    # --- Footwear (2 pieces) ---
    # 12. SK_Cloth_WardWorkBoots (shoes03 heavy high-ankle work boots)
    w_boots = load_mhclo_grounded(cache_dir / "clothes/shoes03/shoes03.mhclo", fit_body, dz, "SK_Cloth_WardWorkBoots")
    # Ensure exact Z=0 ground sole
    wb_min, _ = mesh_bounds(w_boots)
    if abs(wb_min.z) > 1e-4:
        for v in w_boots.data.vertices:
            v.co.z -= wb_min.z
        w_boots.data.update()
    style_and_export_mpfb(
        w_boots, "SK_Cloth_WardWorkBoots", "Footwear", "Ward Heavy Work Boots",
        MASK_FEET,
        TEX_MAT_DIR / "T_Cloth_Leather_D.png", TEX_MAT_DIR / "T_Fabric_Leather_N.png", TEX_MAT_DIR / "T_Fabric_Leather_R.png",
        foot_allowed, [0.24, 0.20, 0.17, 1.0], wear=0.45, dust=0.42, src="MPFB2 CC0 Heavy Work Boots (shoes03)",
    )

    # 13. SK_Cloth_WardDesertBoots (shoes01 rugged leather desert boots)
    d_boots = load_mhclo_grounded(cache_dir / "clothes/shoes01/shoes01.mhclo", fit_body, dz, "SK_Cloth_WardDesertBoots")
    db_min, _ = mesh_bounds(d_boots)
    if abs(db_min.z) > 1e-4:
        for v in d_boots.data.vertices:
            v.co.z -= db_min.z
        d_boots.data.update()
    style_and_export_mpfb(
        d_boots, "SK_Cloth_WardDesertBoots", "Footwear", "Ward Desert Ankle Boots",
        MASK_FEET,
        TEX_MAT_DIR / "T_Cloth_Leather_D.png", TEX_MAT_DIR / "T_Fabric_Leather_N.png", TEX_MAT_DIR / "T_Fabric_Leather_R.png",
        foot_allowed, [0.58, 0.46, 0.34, 1.0], wear=0.40, dust=0.48, src="MPFB2 CC0 Desert Boots (shoes01)",
    )

    # --- Gloves (1 Ward piece, + HeroGloves = 2 total) ---
    # 14. SK_Cloth_WardWorkGloves
    hand_bones = {
        b.name for b in rig.data.bones
        if b.name.startswith(("hand_", "thumb_", "index_", "middle_", "ring_", "pinky_"))
    }
    w_gloves = extract_body_shell(body, rig, "SK_Cloth_WardWorkGloves", hand_bones, offset_m=0.003)
    w_gloves.data.materials.clear()
    w_gloves.data.materials.append(
        make_pbr_material(
            "MAT_WardWorkGloves",
            diffuse_path=TEX_MAT_DIR / "T_Cloth_Leather_D.png",
            normal_path=TEX_MAT_DIR / "T_Fabric_Leather_N.png",
            roughness_path=TEX_MAT_DIR / "T_Fabric_Leather_R.png",
            roughness=0.72,
        )
    )
    manifest_entries.append(
        export_garment_fbx(
            w_gloves, rig, GARMENTS_DIR / "SK_Cloth_WardWorkGloves.fbx",
            slot="Gloves", display_name="Ward Leather Work Gloves",
            body_mask_bits=MASK_HANDS,
            textures={
                "diffuse": rel(TEX_MAT_DIR / "T_Cloth_Leather_D.png"),
                "normal": rel(TEX_MAT_DIR / "T_Fabric_Leather_N.png"),
                "roughness": rel(TEX_MAT_DIR / "T_Fabric_Leather_R.png"),
            },
            max_tris=3800, default_tint=[0.46, 0.34, 0.24, 1.0], wear_amount=0.42, dust_amount=0.35,
            source="MPFB2 CC0 Fitted Leather Gloves",
        )
    )

    # --- Headwear (4 pieces) ---
    head_w = head_max.x - head_min.x
    head_d = head_max.y - head_min.y
    head_h = head_max.z - head_min.z
    head_cx = 0.5 * (head_min.x + head_max.x)
    head_cy = 0.5 * (head_min.y + head_max.y)

    # 15. SK_Cloth_WardHelmet (FAL watch helmet)
    helm, helm_tex = import_fal_glb(
        RAW_FAL_DIR / "fal_ward_helmet.glb", "SK_Cloth_WardHelmet",
        TEX_GARMENT_DIR / "WardHelmet", max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_ward_helmet", 0.0),
    )
    fit_mesh_to_box(
        helm,
        Vector((head_cx - head_w * 0.68, head_cy - head_d * 0.66, head_max.z - head_h * 0.56)),
        Vector((head_cx + head_w * 0.68, head_cy + head_d * 0.64, head_max.z + 0.042)),
        uniform=False,
    )
    assign_rigid_weights(helm, rig, {"head": 1.0})
    manifest_entries.append(
        export_garment_fbx(
            helm, rig, GARMENTS_DIR / "SK_Cloth_WardHelmet.fbx",
            slot="Headwear", display_name="Ward Watch Patrol Helmet",
            body_mask_bits=MASK_NONE, textures=helm_tex, max_tris=3200,
            linked_equipment_id="field_helmet",
            default_tint=[0.40, 0.42, 0.36, 1.0], wear_amount=0.42, dust_amount=0.30,
            source="FAL Tripo3D v2.5 Cranium-Fitted",
        )
    )

    # 16. SK_Cloth_WardGogglesCap (FAL mechanic cap + brass goggles)
    gcap, gcap_tex = import_fal_glb(
        RAW_FAL_DIR / "fal_ward_goggles_cap.glb", "SK_Cloth_WardGogglesCap",
        TEX_GARMENT_DIR / "WardGogglesCap", max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_ward_goggles_cap", 0.0),
    )
    fit_mesh_to_box(
        gcap,
        Vector((head_cx - head_w * 0.68, head_cy - head_d * 0.72, head_max.z - head_h * 0.66)),
        Vector((head_cx + head_w * 0.68, head_cy + head_d * 0.62, head_max.z + 0.022)),
        uniform=False,
    )
    assign_rigid_weights(gcap, rig, {"head": 1.0})
    manifest_entries.append(
        export_garment_fbx(
            gcap, rig, GARMENTS_DIR / "SK_Cloth_WardGogglesCap.fbx",
            slot="Headwear", display_name="Ward Mechanic Goggles Cap",
            body_mask_bits=MASK_NONE, textures=gcap_tex, max_tris=3200,
            default_tint=[0.48, 0.42, 0.35, 1.0], wear_amount=0.38, dust_amount=0.35,
            source="FAL Tripo3D v2.5 Cranium-Fitted",
        )
    )

    # 17. SK_Cloth_WardHeadscarf (FAL desert headscarf / hood cowl)
    scarf, scarf_tex = import_fal_glb(
        RAW_FAL_DIR / "fal_ward_headscarf.glb", "SK_Cloth_WardHeadscarf",
        TEX_GARMENT_DIR / "WardHeadscarf", max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_ward_headscarf", 0.0),
    )
    # Generous crown & temple clearance via clean box scaling (no normal-displace crinkling on FAL folds!)
    fit_mesh_to_box(
        scarf,
        Vector((head_cx - head_w * 1.24, head_cy - head_d * 0.84, neck_head.z - 0.13)),
        Vector((head_cx + head_w * 1.24, head_cy + head_d * 1.04, head_max.z + 0.080)),
        uniform=False,
    )
    # Trim ONLY interior wall directly across the front face oval (eyes/nose/mouth) — never touch crown or temples!
    bm_sc = bmesh.new()
    bm_sc.from_mesh(scarf.data)
    del_scf = [
        f for f in bm_sc.faces
        if (
            abs(f.calc_center_median().x - head_cx) < head_w * 0.34
            and f.calc_center_median().y < head_cy - head_d * 0.08
            and (head_min.z + 0.045) < f.calc_center_median().z < (head_max.z - 0.085)
        )
    ]
    if del_scf:
        bmesh.ops.delete(bm_sc, geom=del_scf, context="FACES")
    loose = [v for v in bm_sc.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm_sc, geom=loose, context="VERTS")
    bm_sc.to_mesh(scarf.data)
    bm_sc.free()
    scarf.data.update()
    assign_draped_head_weights(scarf, rig, head_min.z + 0.04)
    manifest_entries.append(
        export_garment_fbx(
            scarf, rig, GARMENTS_DIR / "SK_Cloth_WardHeadscarf.fbx",
            slot="Headwear", display_name="Ward Desert Headscarf Hood",
            body_mask_bits=MASK_NONE, textures=scarf_tex, max_tris=3400,
            default_tint=[0.74, 0.64, 0.50, 1.0], wear_amount=0.30, dust_amount=0.45,
            source="FAL Tripo3D v2.5 Head/Neck Draped",
        )
    )

    # 18. SK_Cloth_WardFrontierHat (MPFB fedora01 brimmed frontier hat)
    hat = load_mhclo_grounded(cache_dir / "clothes/fedora01/fedora01.mhclo", fit_body, dz, "SK_Cloth_WardFrontierHat")
    hat_tex = {
        "diffuse": rel(TEX_MAT_DIR / "T_Cloth_Canvas_D.png"),
        "normal": rel(TEX_MAT_DIR / "T_Cloth_Canvas_N.png"),
        "roughness": rel(TEX_MAT_DIR / "T_Cloth_Canvas_R.png"),
    }
    hat.data.materials.clear()
    hat.data.materials.append(
        make_pbr_material(
            "MAT_WardFrontierHat",
            diffuse_path=TEX_MAT_DIR / "T_Cloth_Canvas_D.png",
            normal_path=TEX_MAT_DIR / "T_Cloth_Canvas_N.png",
            roughness_path=TEX_MAT_DIR / "T_Cloth_Canvas_R.png",
            roughness=0.82,
        )
    )
    assign_rigid_weights(hat, rig, {"head": 1.0})
    manifest_entries.append(
        export_garment_fbx(
            hat, rig, GARMENTS_DIR / "SK_Cloth_WardFrontierHat.fbx",
            slot="Headwear", display_name="Ward Brimmed Frontier Hat",
            body_mask_bits=MASK_NONE, textures=hat_tex, max_tris=2400,
            default_tint=[0.46, 0.38, 0.30, 1.0], wear_amount=0.35, dust_amount=0.38,
            source="MPFB2 CC0 Frontier Hat (fedora01)",
        )
    )

    # --- BackGear (2 pieces) ---
    # Back of torso is +Y in Blender!
    back_y = torso_max.y
    # 19. SK_Cloth_WardPackField (FAL canvas survival field pack)
    pack, pack_tex = import_fal_glb(
        RAW_FAL_DIR / "fal_ward_pack_field.glb", "SK_Cloth_WardPackField",
        TEX_GARMENT_DIR / "WardPackField", max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_ward_pack_field", 0.0),
    )
    fit_mesh_to_box(
        pack,
        Vector((-0.18, back_y - 0.015, spine02_head.z - 0.05)),
        Vector((0.18, back_y + 0.21, spine03_tail.z + 0.06)),
        uniform=False,
    )
    assign_rigid_weights(pack, rig, {"spine_03": 0.75, "spine_02": 0.25})
    manifest_entries.append(
        export_garment_fbx(
            pack, rig, GARMENTS_DIR / "SK_Cloth_WardPackField.fbx",
            slot="BackGear", display_name="Ward Survival Field Pack",
            body_mask_bits=MASK_NONE, textures=pack_tex, max_tris=3600,
            linked_equipment_id="field_backpack",
            default_tint=[0.48, 0.44, 0.34, 1.0], wear_amount=0.40, dust_amount=0.38,
            source="FAL Tripo3D v2.5 Spine-Mounted",
        )
    )

    # 20. SK_Cloth_WardCargoRig (FAL heavy courier frame cargo harness)
    crig, crig_tex = import_fal_glb(
        RAW_FAL_DIR / "fal_ward_cargo_rig.glb", "SK_Cloth_WardCargoRig",
        TEX_GARMENT_DIR / "WardCargoRig", max_tex_dim=1024,
        yaw_deg=FAL_YAW_OVERRIDES.get("fal_ward_cargo_rig", 0.0),
    )
    fit_mesh_to_box(
        crig,
        Vector((-0.21, back_y - 0.015, spine02_head.z - 0.08)),
        Vector((0.21, back_y + 0.25, spine03_tail.z + 0.14)),
        uniform=False,
    )
    assign_rigid_weights(crig, rig, {"spine_03": 0.75, "spine_02": 0.25})
    manifest_entries.append(
        export_garment_fbx(
            crig, rig, GARMENTS_DIR / "SK_Cloth_WardCargoRig.fbx",
            slot="BackGear", display_name="Ward Courier Cargo Frame Rig",
            body_mask_bits=MASK_NONE, textures=crig_tex, max_tris=3900,
            linked_equipment_id="courier_cargo_rig",
            default_tint=[0.42, 0.42, 0.38, 1.0], wear_amount=0.45, dust_amount=0.35,
            source="FAL Tripo3D v2.5 Spine-Mounted",
        )
    )

    # Render two quick Ward showcase previews (Guard + Mechanic + Pack) to visually verify fit!
    body.data.materials.clear()
    body.data.materials.append(
        make_pbr_material("MAT_PreviewSkinWard", diffuse_path=TEX_SKIN_DIR / "T_Skin_Mid_Olive_Male_D.png", roughness=0.58)
    )
    render_preview_scene(
        scene, [body, shirt, gvest, cargo, w_boots, helm, pack],
        PREVIEW_DIR / "ward_guard_34.png",
        eye=Vector((1.50, -2.10, 1.05)), target=Vector((0.0, 0.0, 0.94)),
    )
    render_preview_scene(
        scene, [body, thermal, trench, u_pants, d_boots, gcap, crig],
        PREVIEW_DIR / "ward_courier_34.png",
        eye=Vector((-1.55, -2.05, 1.05)), target=Vector((0.0, 0.0, 0.94)),
    )
    render_preview_scene(
        scene, [body, tunic, apron, w_pants, w_boots, scarf],
        PREVIEW_DIR / "ward_linn_fix.png",
        eye=Vector((0.35, -1.95, 1.15)), target=Vector((0.0, 0.0, 1.05)),
    )
    render_preview_scene(
        scene, [body, shirt, vest, u_pants, d_boots],
        PREVIEW_DIR / "ward_tamsin_fix.png",
        eye=Vector((-0.45, -2.05, 1.10)), target=Vector((0.0, 0.0, 1.00)),
    )


def build_hair_stage(cache_dir: Path, manifest_entries: list[dict]):
    """Build and export 7 additional Ward hair styles + 3 additional facial hair styles (hair cards/meshes only)."""
    clear_scene("Stage_Hair")
    fit_body, body, rig, dz, bone_map = build_reference_mannequin()
    head_min, _ = body_region_bounds(body, {"head"})

    hair_specs = [
        ("SK_Hair_ShortCrop", "hair/short01", "short01.mhclo", "Short Cropped Hair", False, [0.22, 0.17, 0.13, 1.0]),
        ("SK_Hair_ShortPractical", "hair/short03", "short03.mhclo", "Practical Short Cut", False, [0.30, 0.22, 0.16, 1.0]),
        ("SK_Hair_ShortTrim", "hair/short04", "short04.mhclo", "Trim Side-Swept Hair", False, [0.20, 0.16, 0.13, 1.0]),
        ("SK_Hair_Bob", "hair/bob02", "bob02.mhclo", "Chin-Length Bob", True, [0.32, 0.24, 0.18, 1.0]),
        ("SK_Hair_Ponytail", "hair/ponytail01", "ponytail01.mhclo", "Pulled-Back Ponytail", True, [0.26, 0.18, 0.13, 1.0]),
        ("SK_Hair_Braid", "hair/braid01", "braid01.mhclo", "Long Braided Hair", True, [0.22, 0.16, 0.12, 1.0]),
        ("SK_Hair_Long", "hair/long01", "long01.mhclo", "Long Flowing Hair", True, [0.28, 0.20, 0.14, 1.0]),
        ("SK_Hair_Afro", "hair/afro01", "afro01.mhclo", "Textured Short Afro", False, [0.14, 0.12, 0.11, 1.0]),
    ]

    for asset_name, rel_dir, mhclo_file, display, is_draped, tint in hair_specs:
        src_dir = cache_dir / rel_dir
        obj = load_mhclo_grounded(src_dir / mhclo_file, fit_body, dz, asset_name)
        tex = copy_hair_textures(src_dir, asset_name.replace("SK_", ""))
        obj.data.materials.clear()
        obj.data.materials.append(
            make_pbr_material(
                f"MAT_{asset_name}",
                diffuse_path=REPO_ROOT / tex["diffuse"] if "diffuse" in tex else None,
                normal_path=REPO_ROOT / tex["normal"] if "normal" in tex else None,
                base_color=tuple(tint[:3]),
                roughness=0.68,
                alpha_clip=True,
            )
        )
        if is_draped:
            assign_draped_head_weights(obj, rig, head_min.z + 0.02)
        else:
            assign_rigid_weights(obj, rig, {"head": 1.0})

        manifest_entries.append(
            export_garment_fbx(
                obj, rig, HAIR_DIR / f"{asset_name}.fbx",
                slot="Hair", display_name=display, body_mask_bits=MASK_NONE,
                textures=tex, max_tris=3800, default_tint=tint,
                wear_amount=0.10, dust_amount=0.12,
                source=f"MPFB2 CC0 Hair Cards ({Path(rel_dir).name})",
            )
        )

    beard_specs = [
        ("SK_Beard_Scruffy", "clothes/wdg_scruffy_beard", "wdg_scruffy_beard.mhclo", "Scruffy Frontier Beard", [0.22, 0.16, 0.12, 1.0]),
        ("SK_Beard_Heavy", "clothes/rehmanpolanski_beard_viking", "rehmanpolanski_beard_viking.mhclo", "Heavy Veteran Beard", [0.28, 0.22, 0.17, 1.0]),
        ("SK_Beard_Moustache", "clothes/rehmanpolanski_moustache_viking", "rehmanpolanski_moustache_viking.mhclo", "Frontier Moustache", [0.26, 0.19, 0.14, 1.0]),
    ]

    for asset_name, rel_dir, mhclo_file, display, tint in beard_specs:
        src_dir = cache_dir / rel_dir
        obj = load_mhclo_grounded(src_dir / mhclo_file, fit_body, dz, asset_name)
        tex = copy_hair_textures(src_dir, asset_name.replace("SK_", ""))
        obj.data.materials.clear()
        obj.data.materials.append(
            make_pbr_material(
                f"MAT_{asset_name}",
                diffuse_path=REPO_ROOT / tex["diffuse"] if "diffuse" in tex else None,
                normal_path=REPO_ROOT / tex["normal"] if "normal" in tex else None,
                base_color=tuple(tint[:3]),
                roughness=0.72,
                alpha_clip=True,
            )
        )
        assign_rigid_weights(obj, rig, {"head": 1.0})
        manifest_entries.append(
            export_garment_fbx(
                obj, rig, HAIR_DIR / f"{asset_name}.fbx",
                slot="FacialHair", display_name=display, body_mask_bits=MASK_NONE,
                textures=tex, max_tris=3200, default_tint=tint,
                wear_amount=0.10, dust_amount=0.12,
                source=f"MPFB2 CC0 Facial Hair ({Path(rel_dir).name})",
            )
        )


def collect_skin_sets() -> list[dict]:
    normal = rel(TEX_SKIN_DIR / "T_Skin_Shared_N.png")
    rough = rel(TEX_SKIN_DIR / "T_Skin_Shared_R.png")
    skins = []
    for p in sorted(TEX_SKIN_DIR.glob("T_Skin_*_D.png")):
        sid = p.stem.replace("T_Skin_", "").replace("_D", "")
        skins.append({
            "id": sid,
            "diffuse": rel(p),
            "normal": normal,
            "roughness": rough,
        })
    return skins


def collect_eye_and_eyebrow_textures() -> dict:
    return {
        "eyes": {
            p.stem.replace("T_Eye_", "").replace("_D", "").lower(): rel(p)
            for p in sorted(TEX_SKIN_DIR.glob("T_Eye_*_D.png"))
        },
        "eyebrows": [rel(p) for p in sorted(TEX_SKIN_DIR.glob("T_Eyebrow_*_D.png"))],
    }


def write_manifest(entries: list[dict], merge_existing: bool):
    by_name: dict[str, dict] = {}
    if merge_existing and MANIFEST_PATH.exists():
        old = json.loads(MANIFEST_PATH.read_text())
        for item in old.get("items", []):
            by_name[item["assetName"]] = item
    for item in entries:
        by_name[item["assetName"]] = item

    ordered_items = sorted(by_name.values(), key=lambda x: (not x.get("hero", False), x["slot"], x["assetName"]))
    mannequin_manifest_path = CHAR_ROOT / "Mannequins/mannequin-manifest.json"
    mannequins = []
    if mannequin_manifest_path.exists():
        mannequins = json.loads(mannequin_manifest_path.read_text()).get("mannequins", [])

    by_slot: dict[str, int] = {}
    equip_links: dict[str, str] = {}
    for item in ordered_items:
        by_slot[item["slot"]] = by_slot.get(item["slot"], 0) + 1
        if item.get("linkedEquipmentId"):
            equip_links[item["linkedEquipmentId"]] = item["assetName"]

    manifest = {
        "schema": "ashfall-wardrobe-sourceart/1",
        "generator": "unreal/Ashfall/Tools/characters/build_wardrobe_library.py",
        "skeleton": {
            "rigType": "game_engine",
            "boneCount": 53,
            "referenceMannequin": "unreal/Ashfall/SourceArt/Characters/Mannequins/SK_Body_Male.fbx",
            "fbxExportSettings": {
                "apply_scale_options": "FBX_SCALE_ALL",
                "add_leaf_bones": False,
                "use_mesh_modifiers": False,
                "axis_forward": "-Y",
                "axis_up": "Z",
            },
        },
        "summary": {
            "totalItems": len(ordered_items),
            "heroItems": sum(1 for x in ordered_items if x.get("hero")),
            "wardItems": sum(1 for x in ordered_items if not x.get("hero")),
            "countsBySlot": by_slot,
            "equipmentLinks": equip_links,
        },
        "mannequins": mannequins,
        "skins": collect_skin_sets(),
        "facialTextures": collect_eye_and_eyebrow_textures(),
        "sharedMaterialTextures": {
            "wearMask": rel(TEX_MAT_DIR / "T_Armor_Wear_M.png"),
            "armorMetalNormal": rel(TEX_MAT_DIR / "T_Armor_Metal_N.png"),
            "armorMetalRoughness": rel(TEX_MAT_DIR / "T_Armor_Metal_R.png"),
            "fabricLeatherNormal": rel(TEX_MAT_DIR / "T_Fabric_Leather_N.png"),
            "fabricLeatherRoughness": rel(TEX_MAT_DIR / "T_Fabric_Leather_R.png"),
        },
        "items": ordered_items,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {MANIFEST_PATH}: {len(ordered_items)} items, {len(manifest['skins'])} skin sets")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["hero", "ward", "hair", "all"], default="all")
    args = parser.parse_args(argv)

    cache_dir = ensure_mpfb_cache()
    GARMENTS_DIR.mkdir(parents=True, exist_ok=True)
    HAIR_DIR.mkdir(parents=True, exist_ok=True)
    TEX_GARMENT_DIR.mkdir(parents=True, exist_ok=True)
    TEX_HAIR_DIR.mkdir(parents=True, exist_ok=True)

    entries: list[dict] = []
    if args.stage in ("hero", "all"):
        build_hero_stage(cache_dir, entries)
    if args.stage in ("ward", "all"):
        build_ward_stage(cache_dir, entries)
    if args.stage in ("hair", "all"):
        build_hair_stage(cache_dir, entries)

    write_manifest(entries, merge_existing=(args.stage != "all"))


if __name__ == "__main__":
    main()
