"""Headless Blender 5.2 + MPFB 2.0.17 base mannequin FBX generator for Ashfall.

Generates SK_Body_Male.fbx, SK_Body_Female.fbx, and SK_Body_Child.fbx under
unreal/Ashfall/SourceArt/Characters/Mannequins/ with:
  - UE5-compatible game_engine skeleton (53 bones: Root, pelvis, spine_01..03, limbs, fingers)
  - 6 anatomical skin body-zone material slots (MAT_Body_{Head,Torso,Arms,Hands,Legs,Feet})
  - MAT_Body_Eyes (low-poly eyeballs) + MAT_Body_Eyebrows (eyebrow cards) rigidly skinned to `head`
  - Morph targets (Build_Heavy, Build_Lean, Age_Older) with fitted eye/eyebrow deltas
  - mannequin-manifest.json recording geometry, bones, material polygon counts, and CC0 provenance

Run via coordinated lock (never concurrently with UE jobs, never with --factory-startup):
  flock -w 300 ~/.local/state/ward-programme/unity.lock \
    systemd-run --user --scope -p MemoryHigh=6G -p MemoryMax=7G -p MemorySwapMax=1G \
    env -i HOME="$HOME" PATH=/usr/bin:/bin \
    blender -b --python-exit-code 1 -P unreal/Ashfall/Tools/characters/export_mpfb_mannequins.py
"""

import json
import os
import zipfile
from pathlib import Path

import bpy
from mathutils import Vector

from bl_ext.user_default.mpfb.entities.clothes.mhclo import Mhclo
from bl_ext.user_default.mpfb.services import ClothesService, HumanService, TargetService


REPO_ROOT = Path(__file__).resolve().parents[4]
OUT_DIR = REPO_ROOT / "unreal/Ashfall/SourceArt/Characters/Mannequins"
SKIN_TEX_DIR = REPO_ROOT / "unreal/Ashfall/SourceArt/Characters/Textures/Skin"
MPFB_ZIP = Path(os.path.expanduser("~/.local/share/mpfb-downloads/makehuman_system_assets_cc0.zip"))
MPFB_CACHE_DIR = Path("/tmp/ashfall_mpfb_cc0_cache")

BODY_SLOTS = [
    ("MAT_Body_Head", (0.76, 0.57, 0.46)),
    ("MAT_Body_Torso", (0.74, 0.55, 0.44)),
    ("MAT_Body_Arms", (0.72, 0.53, 0.42)),
    ("MAT_Body_Hands", (0.75, 0.56, 0.45)),
    ("MAT_Body_Legs", (0.71, 0.52, 0.41)),
    ("MAT_Body_Feet", (0.69, 0.50, 0.39)),
]
SLOT_INDEX_BY_NAME = {name: idx for idx, (name, _) in enumerate(BODY_SLOTS)}


def ensure_mpfb_cache() -> Path:
    marker = MPFB_CACHE_DIR / "eyes/low-poly/low-poly.mhclo"
    if not marker.exists():
        MPFB_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(MPFB_ZIP) as z:
            z.extractall(MPFB_CACHE_DIR)
    return MPFB_CACHE_DIR


def bone_to_body_slot(bone_name: str) -> str | None:
    n = bone_name.lower()
    if n in ("head", "neck_01"):
        return "MAT_Body_Head"
    if n in ("pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"):
        return "MAT_Body_Torso"
    if n in ("hand_l", "hand_r") or any(
        n.startswith(prefix) for prefix in ("thumb_", "index_", "middle_", "ring_", "pinky_")
    ):
        return "MAT_Body_Hands"
    if n in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"):
        return "MAT_Body_Arms"
    if n in ("thigh_l", "thigh_r", "calf_l", "calf_r"):
        return "MAT_Body_Legs"
    if n in ("foot_l", "foot_r", "ball_l", "ball_r"):
        return "MAT_Body_Feet"
    return None


def clear_scene(scene_name: str):
    scene = bpy.data.scenes.new(scene_name)
    bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    for old in list(bpy.data.scenes):
        if old != scene:
            for obj in list(old.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.scenes.remove(old)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for arm in list(bpy.data.armatures):
        if arm.users == 0:
            bpy.data.armatures.remove(arm)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    return scene


def make_body_material(name: str, rgb: tuple[float, float, float], roughness: float = 0.60):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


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


def load_fitted_mhclo_part(mhclo_path: Path, basemesh, mat_name: str, rgb: tuple[float, float, float], roughness: float):
    """Load an MHCLO part (eyes/eyebrows), fit to basemesh, assign single material & 100% head weight."""
    mhclo = Mhclo()
    mhclo.load(str(mhclo_path))
    part = mhclo.load_mesh(bpy.context)
    part.location = (0.0, 0.0, 0.0)
    ClothesService.fit_clothes_to_human(part, basemesh, mhclo=mhclo, set_parent=False)
    bake_all_shape_keys(part)
    # Remove any modifiers (e.g. subdiv)
    for mod in list(part.modifiers):
        part.modifiers.remove(mod)
    part.data.materials.clear()
    part.data.materials.append(make_body_material(mat_name, rgb, roughness=roughness))
    for poly in part.data.polygons:
        poly.material_index = 0
        poly.use_smooth = True
    part.vertex_groups.clear()
    vg = part.vertex_groups.new(name="head")
    vg.add(list(range(len(part.data.vertices))), 1.0, "REPLACE")
    return part


def create_macro_variant_coords(
    base_macro: dict,
    overrides: dict,
    eyes_mhclo: Path,
    brows_mhclo: Path,
) -> tuple[list[Vector], list[Vector], list[Vector]]:
    macro = dict(base_macro)
    macro.update(overrides)
    tmp = HumanService.create_human(macro_detail_dict=macro)
    # Fit eyes & eyebrows BEFORE baking MASK modifier so mhclo indices match full basemesh
    tmp_eyes = load_fitted_mhclo_part(eyes_mhclo, tmp, "_tmp_eyes", (0.9, 0.9, 0.9), 0.1)
    tmp_brows = load_fitted_mhclo_part(brows_mhclo, tmp, "_tmp_brows", (0.2, 0.15, 0.1), 0.7)
    eye_coords = [v.co.copy() for v in tmp_eyes.data.vertices]
    brow_coords = [v.co.copy() for v in tmp_brows.data.vertices]

    bake_all_shape_keys(tmp)
    body_coords = [v.co.copy() for v in tmp.data.vertices]

    for o in (tmp_eyes, tmp_brows, tmp):
        mesh = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    return body_coords, eye_coords, brow_coords


def add_morph_targets_with_parts(
    body,
    eyes,
    brows,
    base_macro: dict,
    eyes_mhclo: Path,
    brows_mhclo: Path,
) -> list[str]:
    morph_specs = [
        (
            "Build_Heavy",
            {
                "weight": min(1.0, base_macro["weight"] + 0.35),
                "muscle": min(1.0, base_macro["muscle"] + 0.25),
            },
        ),
        (
            "Build_Lean",
            {
                "weight": max(0.05, base_macro["weight"] - 0.32),
                "muscle": max(0.15, base_macro["muscle"] - 0.25),
            },
        ),
        ("Age_Older", {"age": min(0.92, max(base_macro["age"] + 0.35, 0.55))}),
    ]
    created = []
    for obj in (body, eyes, brows):
        if not obj.data.shape_keys:
            obj.shape_key_add(name="Basis", from_mix=False)

    for morph_name, overrides in morph_specs:
        try:
            body_c, eye_c, brow_c = create_macro_variant_coords(
                base_macro, overrides, eyes_mhclo, brows_mhclo
            )
            if (
                len(body_c) != len(body.data.vertices)
                or len(eye_c) != len(eyes.data.vertices)
                or len(brow_c) != len(brows.data.vertices)
            ):
                print(f"[warn] skipping morph {morph_name}: vertex count mismatch")
                continue
            for obj, coords in ((body, body_c), (eyes, eye_c), (brows, brow_c)):
                sk = obj.shape_key_add(name=morph_name, from_mix=False)
                for idx, co in enumerate(coords):
                    sk.data[idx].co = co
                sk.value = 0.0
            created.append(morph_name)
        except Exception as exc:
            print(f"[warn] failed morph {morph_name}: {exc}")
    return created


def assign_body_zone_materials(body, rig) -> dict[str, int]:
    body.data.materials.clear()
    for mat_name, rgb in BODY_SLOTS:
        body.data.materials.append(make_body_material(mat_name, rgb))

    rig_bones = {b.name for b in rig.data.bones}
    group_to_slot: dict[int, str] = {}
    for vg in body.vertex_groups:
        if vg.name in rig_bones:
            slot = bone_to_body_slot(vg.name)
            if slot is not None:
                group_to_slot[vg.index] = slot

    vert_slot: list[str] = ["MAT_Body_Torso"] * len(body.data.vertices)
    for vert in body.data.vertices:
        slot_weights: dict[str, float] = {}
        for g in vert.groups:
            slot = group_to_slot.get(g.group)
            if slot:
                slot_weights[slot] = slot_weights.get(slot, 0.0) + g.weight
        if slot_weights:
            vert_slot[vert.index] = max(slot_weights.items(), key=lambda kv: kv[1])[0]

    counts = {name: 0 for name, _ in BODY_SLOTS}
    for poly in body.data.polygons:
        poly_weights: dict[str, float] = {}
        for vid in poly.vertices:
            s = vert_slot[vid]
            poly_weights[s] = poly_weights.get(s, 0.0) + 1.0
        chosen = max(poly_weights.items(), key=lambda kv: kv[1])[0]
        poly.material_index = SLOT_INDEX_BY_NAME[chosen]
        counts[chosen] += 1
    return counts


def ground_rig_and_mesh(rig, body) -> tuple[float, float]:
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = body.evaluated_get(depsgraph)
    z_vals = [(evaluated.matrix_world @ v.co).z for v in evaluated.data.vertices]
    min_z, max_z = min(z_vals), max(z_vals)
    dz = -min_z
    if abs(dz) > 1e-5:
        for v in body.data.vertices:
            v.co.z += dz
        if body.data.shape_keys:
            for kb in body.data.shape_keys.key_blocks:
                for p in kb.data:
                    p.co.z += dz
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
    return min_z, max_z


def build_and_export_mannequin(name: str, macro_overrides: dict, cache_dir: Path) -> dict:
    clear_scene(f"Scene_{name}")
    base_macro = TargetService.get_default_macro_info_dict()
    base_macro.update(macro_overrides)

    eyes_mhclo = cache_dir / "eyes/low-poly/low-poly.mhclo"
    brows_mhclo = cache_dir / "eyebrows/eyebrow001/eyebrow001.mhclo"

    body = HumanService.create_human(macro_detail_dict=base_macro)
    body.name = name
    body.data.name = f"{name}_Mesh"

    # Fit eyes & eyebrows BEFORE MASK modifier / baking so mhclo vertex refs match basemesh.
    eyes = load_fitted_mhclo_part(eyes_mhclo, body, "MAT_Body_Eyes", (0.85, 0.85, 0.85), roughness=0.08)
    brows = load_fitted_mhclo_part(brows_mhclo, body, "MAT_Body_Eyebrows", (0.18, 0.14, 0.10), roughness=0.72)

    # Must attach rig BEFORE applying MASK modifier (MASK deletes joint-* helper geometry).
    # CRITICAL: Armature MUST be named "Armature" so UE5 Interchange strips the dummy root
    # and keeps `Root` as bone #0 at scale (1,1,1) across all bodies and modular garments!
    rig = HumanService.add_builtin_rig(body, "game_engine")
    rig.name = "Armature"
    rig.data.name = "Armature"

    bake_all_shape_keys(body)
    morph_names = add_morph_targets_with_parts(body, eyes, brows, base_macro, eyes_mhclo, brows_mhclo)

    slot_counts = assign_body_zone_materials(body, rig)
    slot_counts["MAT_Body_Eyes"] = len(eyes.data.polygons)
    slot_counts["MAT_Body_Eyebrows"] = len(brows.data.polygons)

    # Join eyes + eyebrows into body while preserving material slots, UVs, weights, and matching shape keys.
    bpy.ops.object.select_all(action="DESELECT")
    eyes.select_set(True)
    brows.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()

    min_z, max_z = ground_rig_and_mesh(rig, body)

    # Bake native Unreal centimeters (scale_length=0.01, vertices/morphs/bones * 100.0)
    # so FBX Armature & Root both have exact Lcl Scaling (1, 1, 1) — zero 0.01x anim collapse!
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 0.01
    for v in body.data.vertices:
        v.co *= 100.0
    if body.data.shape_keys:
        for kb in body.data.shape_keys.key_blocks:
            for p in kb.data:
                p.co *= 100.0
    body.data.update()

    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in rig.data.edit_bones:
        eb.head *= 100.0
        eb.tail *= 100.0
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    fbx_path = OUT_DIR / f"{name}.fbx"
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = rig

    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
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

    tri_count = sum(max(1, len(p.vertices) - 2) for p in body.data.polygons)
    return {
        "name": name,
        "fbx": str(fbx_path.relative_to(REPO_ROOT)),
        "rigType": "game_engine",
        "boneCount": len(rig.data.bones),
        "bones": [b.name for b in rig.data.bones],
        "vertexCount": len(body.data.vertices),
        "polygonCount": len(body.data.polygons),
        "triangleCount": tri_count,
        "heightMeters": round(float(max_z - min_z), 4),
        "materialSlots": [m.name for m in body.data.materials if m],
        "materialSlotFaces": slot_counts,
        "morphTargets": morph_names,
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cache_dir = ensure_mpfb_cache()

    specs = [
        (
            "SK_Body_Male",
            {
                "gender": 1.0,
                "age": 0.56,
                "muscle": 0.62,
                "weight": 0.48,
                "proportions": 0.55,
                "height": 0.52,
                "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
            },
        ),
        (
            "SK_Body_Female",
            {
                "gender": 0.0,
                "age": 0.50,
                "muscle": 0.44,
                "weight": 0.44,
                "proportions": 0.55,
                "height": 0.48,
                "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
            },
        ),
        (
            "SK_Body_Child",
            {
                "gender": 0.5,
                "age": 0.21,
                "muscle": 0.34,
                "weight": 0.38,
                "proportions": 0.50,
                "height": 0.48,
                "race": {"caucasian": 1.0, "asian": 0.0, "african": 0.0},
            },
        ),
    ]

    mannequins = [build_and_export_mannequin(name, macro, cache_dir) for name, macro in specs]
    manifest = {
        "generator": "unreal/Ashfall/Tools/characters/export_mpfb_mannequins.py",
        "source": "MakeHuman Community / MPFB 2.0.17 (CC0 graphical assets)",
        "blenderVersion": bpy.app.version_string,
        "mannequins": mannequins,
    }
    manifest_path = OUT_DIR / "mannequin-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Exported {len(mannequins)} mannequins -> {manifest_path}")
    for m in mannequins:
        print(
            f"  {m['name']}: height={m['heightMeters']}m tris={m['triangleCount']} "
            f"bones={m['boneCount']} slots={len(m['materialSlots'])} morphs={m['morphTargets']}"
        )


if __name__ == "__main__":
    main()
