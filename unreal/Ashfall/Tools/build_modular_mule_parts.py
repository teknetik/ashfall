"""Headless Blender 5.2 hard-surface builder for all separable Modular Yard Mule components.

Authoring datum matches build_mule.py (archive/unity-r17-final):
  - Blender axes: -X forward, -Y driver's left, +Z up, metres.
  - Wheel centres: FL=(-1.02,-0.74,0.43), FR=(-1.02,+0.74,0.43), RL=(+1.02,-0.74,0.43), RR=(+1.02,+0.74,0.43).
  - Nose hood hinge pivot: (-0.65, 0.0, 0.99).
  - Power cassette slide pivot: (+0.75, 0.0, 0.80).
  - Pip bracket deck mount: (+0.44, 0.0, 1.06) -> UE vehicle origin (0, -44, 106) cm.

When imported via Unreal Interchange (Blender (x,y,z) -> UE (x*100, -y*100, z*100)),
attaching with UE FRotator(0, -90, 0) maps Blender -X -> UE +Y (forward) and Blender -Y -> UE +X (left).

Outputs under unreal/Ashfall/SourceArt/Environment/MuleModules/:
  - SM_Mule_ChassisBase.glb
  - SM_Mule_NoseHood.glb
  - SM_Mule_Wheel_Stock.glb
  - SM_Mule_Wheel_AllTerrain.glb
  - SM_Mule_Controller_Burned.glb
  - SM_Mule_Controller_Stock.glb
  - SM_Mule_Controller_Tuned.glb
  - SM_Mule_PowerCassette_Standard.glb
  - SM_Mule_PowerCassette_HighCap.glb
  - SM_Mule_Bed_Flatbed.glb
  - SM_Mule_Bed_Seating.glb
  - SM_Mule_Bed_HeavyRack.glb
  - SM_Mule_ArmorKit.glb
  - SM_Mule_WeaponMount.glb
  - SM_Mule_LuggageRack.glb
  - SM_Mule_PipBracket.glb
  - SM_Mule_StrippedChassis.glb
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "MuleModules"

SLOT_SPECS = (
    ("Garage_FrameSteel", 1.0, 0.0),   # 0: dark steel rails, cage, uprights
    ("MuleMod_Armor", 0.35, 0.0),      # 1: Karaveen ochre/ivory painted steel body/armor
    ("MuleMod_Alloy", 0.95, 0.0),      # 2: brushed aluminum/alloy fins, rims, floor, racks
    ("MuleMod_Rubber", 0.0, 0.0),      # 3: tyres, seat pads, hoses
    ("MuleMod_Cell", 0.65, 3.6),       # 4: glowing cyan nano-cell & Lattice strips
    ("Garage_Hazard", 0.25, 0.0),      # 5: yellow/black hazard trim
    ("Garage_WorkLamp", 0.4, 3.8),     # 6: amber/warm headlamps & status indicators
)

S_STEEL, S_ARMOR, S_ALLOY, S_RUB, S_CELL, S_HAZ, S_LAMP = range(7)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_materials() -> list[bpy.types.Material]:
    mats = []
    for name, metal, emit in SLOT_SPECS:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Metallic"].default_value = metal
        if emit > 0.0:
            bsdf.inputs["Emission Strength"].default_value = emit
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mats.append(mat)
    return mats


def merge_bm(dst: bmesh.types.BMesh, src: bmesh.types.BMesh) -> None:
    me = bpy.data.meshes.new("_tmp_mule")
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


def add_box(bm: bmesh.types.BMesh, center, size, bevel: float = 0.008, rot_euler=(0.0, 0.0, 0.0)) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0.0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bevel, min(sx, sy, sz) * 0.28), segments=1, affect="EDGES", clamp_overlap=True)
    if any(abs(a) > 1e-5 for a in rot_euler):
        bmesh.ops.rotate(tmp, verts=tmp.verts, matrix=Euler(rot_euler, "XYZ").to_matrix())
    bmesh.ops.translate(tmp, vec=Vector(center), verts=tmp.verts)
    merge_bm(bm, tmp)


def add_cyl(bm: bmesh.types.BMesh, p0, p1, radius: float, sides: int = 16, bevel: float = 0.004) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    vec = v1 - v0
    length = vec.length
    if length < 1e-5:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=sides, radius1=radius, radius2=radius, depth=length)
    if bevel > 0.0:
        cap_edges = [e for e in tmp.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < 0.5]
        if cap_edges:
            bmesh.ops.bevel(tmp, geom=cap_edges, offset=min(bevel, radius * 0.3), segments=1, affect="EDGES", clamp_overlap=True)
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((v0 + v1) * 0.5) @ rot, verts=tmp.verts)
    merge_bm(bm, tmp)


def add_pipe(bm: bmesh.types.BMesh, pts: list[tuple[float, float, float]], r: float = 0.025, sides: int = 10) -> None:
    for i in range(len(pts) - 1):
        add_cyl(bm, pts[i], pts[i + 1], r, sides=sides, bevel=0.002)


def box_uv(bm: bmesh.types.BMesh, tile_m: float = 1.0) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    inv = 1.0 / max(1e-4, tile_m)
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = loop.vert.co
            if az >= ax and az >= ay:
                u, v = p.x * inv, p.y * inv
            elif ax >= ay:
                u, v = p.y * inv, p.z * inv
            else:
                u, v = p.x * inv, p.z * inv
            loop[uv_layer].uv = (u, v)


def make_obj(name: str, slot_bms: list[tuple[int, bmesh.types.BMesh]], mats: list[bpy.types.Material], smooth_deg: float = 40.0) -> bpy.types.Object:
    combined = bmesh.new()
    for mat_idx, bm in slot_bms:
        if len(bm.faces) == 0:
            bm.free()
            continue
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        box_uv(bm, 0.9)
        for f in bm.faces:
            f.material_index = mat_idx
            f.smooth = True
        merge_bm(combined, bm)
    mesh = bpy.data.meshes.new(name)
    combined.to_mesh(mesh)
    combined.free()
    for m in mats:
        mesh.materials.append(m)

    thresh = math.radians(smooth_deg)
    bm2 = bmesh.new()
    bm2.from_mesh(mesh)
    for e in bm2.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) <= thresh
        else:
            e.smooth = False
    bm2.to_mesh(mesh)
    bm2.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def export_glb(obj: bpy.types.Object, out_path: Path) -> None:
    tri = obj.modifiers.new(name="Tri", type="TRIANGULATE")
    tri.quad_method = "BEAUTY"
    tri.ngon_method = "BEAUTY"
    tri.keep_custom_normals = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_tangents=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )
    obj.modifiers.remove(tri)
    print(f"exported {out_path.name} ({out_path.stat().st_size} bytes)")


def _add_chassis_and_cage(bm_steel, bm_armor, bm_alloy, bm_rub, bm_cell, bm_haz, with_operator=True):
    # Main longitudinal rails & crossmembers
    for y in (-0.31, 0.31):
        add_box(bm_steel, (0.0, y, 0.54), (2.90, 0.115, 0.17), bevel=0.01)
    for x in (-1.28, -0.72, 0.0, 0.54, 1.35):
        add_box(bm_steel, (x, 0.0, 0.57), (0.10, 0.80 if x < -0.7 else 1.12, 0.11), bevel=0.008)
    add_box(bm_alloy, (0.13, 0.0, 0.405), (2.50, 0.90, 0.032), bevel=0.006)
    add_box(bm_steel, (-0.16, 0.0, 0.745), (0.88, 1.19, 0.045), bevel=0.008)
    for side in (-1, 1):
        add_box(bm_steel, (-0.05, side * 0.62, 0.69), (1.00, 0.065, 0.14), bevel=0.008)
        add_box(bm_alloy, (-0.22, side * 0.76, 0.57), (0.50, 0.25, 0.045), bevel=0.006)
    for x in (-1.64, 1.67):
        add_box(bm_steel, (x, 0.0, 0.63), (0.10, 1.30, 0.11), bevel=0.015)
    # Bolted frame patch & power cassette tray guides
    add_box(bm_armor, (0.05, -0.664, 0.72), (0.42, 0.024, 0.17), bevel=0.004)
    for y in (-0.55, 0.55):
        add_box(bm_alloy, (1.02, y, 0.68), (1.30, 0.045, 0.045), bevel=0.005)
        add_box(bm_steel, (1.02, y, 0.775), (1.30, 0.025, 0.11), bevel=0.005)
    add_box(bm_steel, (0.38, 0.0, 0.79), (0.035, 1.08, 0.20), bevel=0.005)
    # Nose electronics tray + fixed side cheeks
    add_box(bm_alloy, (-1.12, 0.0, 0.78), (0.81, 0.82, 0.045), bevel=0.006)
    for side in (-1, 1):
        add_box(bm_steel, (-1.13, side * 0.40, 0.84), (0.98, 0.05, 0.18), bevel=0.008)
    # Suspension towers, wishbones & uprights (4 corners)
    for x in (-1.02, 1.02):
        for side in (-1, 1):
            add_cyl(bm_steel, (x, side * 0.38, 0.58), (x, side * 0.38, 0.99), 0.048, 12)
            for z, tz in ((0.44, 0.38), (0.66, 0.66)):
                for dx in (-0.16, 0.16):
                    add_cyl(bm_alloy, (x + dx, side * 0.38, z), (x, side * 0.68, tz), 0.022, 10)
            add_cyl(bm_steel, (x, side * 0.68, 0.36), (x, side * 0.68, 0.68), 0.038, 12)
            add_cyl(bm_alloy, (x, side * 0.64, 0.43), (x, side * 0.76, 0.43), 0.052, 14)
            add_cyl(bm_steel, (x, side * 0.63, 0.43), (x, side * 0.70, 0.43), 0.145, 20)
            add_cyl(bm_haz, (x, side * 0.40, 0.94), (x, side * 0.62, 0.43), 0.032, 12)

    if with_operator:
        # Seat, steering column, dash pod, side console, and rollover cage
        add_box(bm_steel, (0.04, -0.12, 0.89), (0.37, 0.42, 0.24), bevel=0.01)
        add_box(bm_rub, (-0.10, -0.12, 1.135), (0.45, 0.49, 0.10), bevel=0.03)
        add_box(bm_rub, (0.16, -0.12, 1.40), (0.12, 0.49, 0.49), bevel=0.03, rot_euler=(0.0, -0.12, 0.0))
        add_box(bm_rub, (0.19, -0.12, 1.73), (0.13, 0.32, 0.15), bevel=0.025)
        for side in (-1, 1):
            yy = side * 0.55
            add_pipe(bm_steel, [(-0.45, yy, 0.78), (-0.45, yy, 1.02), (-0.48, yy, 1.91), (-0.42, yy, 2.055), (-0.33, yy, 2.085), (0.22, yy, 2.085), (0.34, yy, 1.99), (0.35, yy, 0.83)], 0.032, 12)
            add_box(bm_alloy, (0.35, yy, 0.815), (0.16, 0.12, 0.035), bevel=0.006)
        add_pipe(bm_steel, [(-0.33, -0.55, 2.085), (-0.33, 0.55, 2.085)], 0.032, 12)
        add_pipe(bm_steel, [(0.22, -0.55, 2.085), (0.22, 0.55, 2.085)], 0.032, 12)
        add_cyl(bm_steel, (-0.46, -0.15, 0.93), (-0.30, -0.15, 1.38), 0.026, 12)
        # Steering wheel
        c = Vector((-0.30, -0.15, 1.38))
        for a in range(16):
            th0 = 2 * math.pi * a / 16
            th1 = 2 * math.pi * (a + 1) / 16
            u, v = Vector((0, 1, 0)), Vector((-0.94, 0, 0.34))
            add_cyl(bm_rub, c + 0.17 * (u * math.cos(th0) + v * math.sin(th0)), c + 0.17 * (u * math.cos(th1) + v * math.sin(th1)), 0.016, 8)
        add_box(bm_steel, (-0.50, 0.17, 1.49), (0.08, 0.34, 0.23), bevel=0.015)
        add_box(bm_cell, (-0.45, 0.17, 1.51), (0.012, 0.23, 0.105), bevel=0.004)
        add_box(bm_steel, (0.03, 0.37, 1.20), (0.35, 0.17, 0.20), bevel=0.015)


def build_chassis_base(mats):
    bm_steel, bm_armor, bm_alloy, bm_rub, bm_cell, bm_haz = (bmesh.new() for _ in range(6))
    _add_chassis_and_cage(bm_steel, bm_armor, bm_alloy, bm_rub, bm_cell, bm_haz, with_operator=True)
    obj = make_obj("SM_Mule_ChassisBase", [(S_STEEL, bm_steel), (S_ARMOR, bm_armor), (S_ALLOY, bm_alloy), (S_RUB, bm_rub), (S_CELL, bm_cell), (S_HAZ, bm_haz)], mats)
    export_glb(obj, OUT_DIR / "SM_Mule_ChassisBase.glb")


def build_nose_hood(mats):
    """Pivoted at (0,0,0) = hinge (-0.65, 0, 0.99) in Yard Mule coordinates."""
    bm_armor, bm_steel, bm_alloy, bm_lamp, bm_cell = (bmesh.new() for _ in range(5))
    # Hood coordinates shifted by (+0.65, 0, -0.99) so hinge sits at local origin!
    ox, oz = 0.65, -0.99
    add_box(bm_armor, (-1.15 + ox, 0.0, 1.03 + oz), (0.98, 1.20, 0.045), bevel=0.012, rot_euler=(0.0, -0.17, 0.0))
    add_box(bm_armor, (-1.59 + ox, 0.0, 0.91 + oz), (0.08, 1.18, 0.12), bevel=0.01)
    add_box(bm_armor, (-1.02 + ox, -0.29, 1.095 + oz), (0.44, 0.28, 0.015), bevel=0.004, rot_euler=(0.0, -0.17, 0.0))
    for y in (-0.58, 0.58):
        add_cyl(bm_alloy, (0.0, y - 0.05, 0.0), (0.0, y + 0.05, 0.0), 0.022, 12)
        add_box(bm_steel, (-0.06, y, 0.04), (0.12, 0.06, 0.025), bevel=0.005)
    for y in (-0.43, 0.43):
        add_box(bm_steel, (-1.62 + ox, y, 0.92 + oz), (0.07, 0.25, 0.105), bevel=0.015)
        add_box(bm_lamp, (-1.66 + ox, y, 0.92 + oz), (0.02, 0.18, 0.035), bevel=0.005)
    add_box(bm_steel, (-1.66 + ox, 0.0, 0.92 + oz), (0.06, 0.30, 0.12), bevel=0.01)
    add_cyl(bm_cell, (-1.69 + ox, 0.0, 0.93 + oz), (-1.70 + ox, 0.0, 0.93 + oz), 0.036, 16)
    obj = make_obj("SM_Mule_NoseHood", [(S_ARMOR, bm_armor), (S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_LAMP, bm_lamp), (S_CELL, bm_cell)], mats)
    export_glb(obj, OUT_DIR / "SM_Mule_NoseHood.glb")


def _build_wheel(mats, name: str, all_terrain: bool):
    bm_rub, bm_steel, bm_alloy, bm_armor = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    radius = 0.42 if all_terrain else 0.40
    width = 0.30 if all_terrain else 0.26
    add_cyl(bm_rub, (0.0, -width * 0.5, 0.0), (0.0, width * 0.5, 0.0), radius, 32, bevel=0.035)
    lugs = 24 if all_terrain else 16
    for i in range(lugs):
        th = 2.0 * math.pi * i / lugs
        for row in (-1, 0, 1) if all_terrain else (-1, 1):
            t = th + (row % 2) * 0.06
            px = (radius + 0.008) * math.sin(t)
            pz = (radius + 0.008) * math.cos(t)
            add_box(bm_rub, (px, row * (width * 0.28), pz), (0.075, width * 0.26, 0.028), bevel=0.004, rot_euler=(0.0, t, 0.0))
    rim_bm = bm_armor if all_terrain else bm_steel
    add_cyl(rim_bm, (0.0, -width * 0.46, 0.0), (0.0, width * 0.46, 0.0), 0.23, 24, bevel=0.01)
    for ss in (-1, 1):
        add_cyl(bm_alloy, (0.0, ss * (width * 0.48), 0.0), (0.0, ss * (width * 0.52), 0.0), 0.24 if all_terrain else 0.21, 24, bevel=0.005)
        add_cyl(bm_alloy, (0.0, ss * (width * 0.45), 0.0), (0.0, ss * (width * 0.56), 0.0), 0.085, 16)
    obj = make_obj(name, [(S_RUB, bm_rub), (S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_ARMOR, bm_armor)], mats)
    export_glb(obj, OUT_DIR / f"{name}.glb")


def build_controllers(mats):
    # Burned starter controller
    bm_steel, bm_rub, bm_haz = bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (-1.02, 0.16, 0.87), (0.42, 0.34, 0.15), bevel=0.015, rot_euler=(0.05, 0.0, 0.08))
    add_box(bm_steel, (-1.24, -0.26, 0.86), (0.26, 0.22, 0.10), bevel=0.01)
    add_cyl(bm_rub, (-0.86, -0.10, 0.85), (-0.72, 0.15, 0.88), 0.016, 8)
    add_box(bm_haz, (-1.02, 0.16, 0.96), (0.14, 0.14, 0.03), bevel=0.004)
    export_glb(make_obj("SM_Mule_Controller_Burned", [(S_STEEL, bm_steel), (S_RUB, bm_rub), (S_HAZ, bm_haz)], mats), OUT_DIR / "SM_Mule_Controller_Burned.glb")

    # Clean stock rebuilt controller
    bm_alloy, bm_steel, bm_cell, bm_rub = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_alloy, (-1.00, 0.18, 0.885), (0.43, 0.35, 0.16), bevel=0.02)
    for i in range(9):
        add_box(bm_steel, (-1.16 + i * 0.04, 0.18, 0.985), (0.015, 0.33, 0.04), bevel=0.002)
    add_box(bm_steel, (-1.24, -0.27, 0.865), (0.27, 0.23, 0.10), bevel=0.01)
    add_box(bm_cell, (-1.00, 0.18, 0.97), (0.36, 0.04, 0.02), bevel=0.003)
    add_pipe(bm_rub, [(-0.83, 0.03, 0.88), (-0.72, 0.28, 0.84), (-0.56, 0.42, 0.78)], 0.016, 8)
    export_glb(make_obj("SM_Mule_Controller_Stock", [(S_ALLOY, bm_alloy), (S_STEEL, bm_steel), (S_CELL, bm_cell), (S_RUB, bm_rub)], mats), OUT_DIR / "SM_Mule_Controller_Stock.glb")

    # Tuned high-torque controller (copper-wound core + heavy cooling fins)
    bm_alloy, bm_armor, bm_steel, bm_cell, bm_rub = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_alloy, (-1.02, 0.02, 0.90), (0.50, 0.64, 0.18), bevel=0.02)
    for i in range(11):
        add_box(bm_steel, (-1.22 + i * 0.04, 0.14, 1.01), (0.016, 0.38, 0.05), bevel=0.002)
    add_cyl(bm_armor, (-1.22, -0.22, 0.91), (-0.86, -0.22, 0.91), 0.11, 18, bevel=0.01)
    add_box(bm_cell, (-1.02, 0.02, 1.00), (0.44, 0.06, 0.025), bevel=0.004)
    add_pipe(bm_rub, [(-0.82, -0.18, 0.91), (-0.65, -0.35, 0.82)], 0.018, 8)
    export_glb(make_obj("SM_Mule_Controller_Tuned", [(S_ALLOY, bm_alloy), (S_ARMOR, bm_armor), (S_STEEL, bm_steel), (S_CELL, bm_cell), (S_RUB, bm_rub)], mats), OUT_DIR / "SM_Mule_Controller_Tuned.glb")


def build_cassettes(mats):
    """Pivoted at (0,0,0) = power_cassette origin (0.75, 0, 0.80) so sliding out along +X works cleanly."""
    # Standard cassette
    bm_steel, bm_alloy, bm_cell, bm_armor = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (0.0, 0.0, 0.0), (0.62, 1.02, 0.18), bevel=0.02)
    for x in (-0.28, 0.28):
        add_box(bm_alloy, (x, 0.0, 0.0), (0.045, 1.04, 0.185), bevel=0.008)
    add_box(bm_alloy, (0.33, 0.0, 0.0), (0.04, 1.02, 0.19), bevel=0.01)
    add_pipe(bm_steel, [(0.36, -0.22, -0.02), (0.44, -0.22, -0.02), (0.44, 0.22, -0.02), (0.36, 0.22, -0.02)], 0.018, 10)
    add_box(bm_armor, (0.365, 0.0, 0.05), (0.02, 0.10, 0.05), bevel=0.004)
    add_box(bm_cell, (0.355, -0.24, 0.04), (0.015, 0.22, 0.04), bevel=0.003)
    export_glb(make_obj("SM_Mule_PowerCassette_Standard", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_CELL, bm_cell), (S_ARMOR, bm_armor)], mats), OUT_DIR / "SM_Mule_PowerCassette_Standard.glb")

    # High-Cap dual cell cassette
    bm_steel, bm_alloy, bm_cell, bm_haz = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (0.04, 0.0, 0.0), (0.70, 1.04, 0.21), bevel=0.02)
    add_box(bm_alloy, (0.40, 0.0, 0.0), (0.05, 1.04, 0.22), bevel=0.01)
    for y in (-0.32, 0.32):
        add_box(bm_cell, (0.06, y, 0.05), (0.58, 0.24, 0.14), bevel=0.01)
    add_box(bm_haz, (0.43, 0.0, 0.05), (0.02, 0.18, 0.06), bevel=0.004)
    add_pipe(bm_alloy, [(0.43, -0.24, -0.03), (0.52, -0.24, -0.03), (0.52, 0.24, -0.03), (0.43, 0.24, -0.03)], 0.02, 10)
    export_glb(make_obj("SM_Mule_PowerCassette_HighCap", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_CELL, bm_cell), (S_HAZ, bm_haz)], mats), OUT_DIR / "SM_Mule_PowerCassette_HighCap.glb")


def build_beds(mats):
    # Standard Flatbed
    bm_steel, bm_alloy, bm_armor, bm_lamp = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (0.99, 0.0, 1.10), (1.31, 1.41, 0.06), bevel=0.015)
    for i in range(9):
        add_box(bm_alloy, (0.42 + i * 0.14, 0.0, 1.135), (0.10, 1.30, 0.012), bevel=0.003)
    for side in (-1, 1):
        yy = side * 0.70
        add_box(bm_armor, (0.98, yy, 1.215), (1.35, 0.035, 0.17), bevel=0.008)
        for x in (0.36, 0.98, 1.60):
            add_cyl(bm_steel, (x, yy, 1.12), (x, yy, 1.56), 0.024, 10)
        add_cyl(bm_steel, (0.36, yy, 1.56), (1.60, yy, 1.56), 0.024, 10)
    add_box(bm_steel, (1.69, 0.0, 1.26), (0.04, 1.38, 0.18), bevel=0.008)
    for y in (-0.46, 0.46):
        add_box(bm_lamp, (1.72, y, 1.05), (0.02, 0.14, 0.035), bevel=0.004)
    export_glb(make_obj("SM_Mule_Bed_Flatbed", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_ARMOR, bm_armor), (S_LAMP, bm_lamp)], mats), OUT_DIR / "SM_Mule_Bed_Flatbed.glb")

    # Crew Seating Bed
    bm_steel, bm_alloy, bm_rub, bm_armor = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (0.99, 0.0, 1.10), (1.31, 1.41, 0.06), bevel=0.015)
    for side in (-1, 1):
        yy = side * 0.42
        add_box(bm_alloy, (1.00, yy, 1.28), (1.12, 0.42, 0.06), bevel=0.01)
        add_box(bm_rub, (1.00, yy, 1.34), (1.08, 0.38, 0.08), bevel=0.025)
        add_box(bm_rub, (1.00, side * 0.22, 1.58), (1.08, 0.09, 0.36), bevel=0.025)
        add_pipe(bm_steel, [(0.44, side * 0.68, 1.12), (0.44, side * 0.68, 1.52), (1.56, side * 0.68, 1.52), (1.56, side * 0.68, 1.12)], 0.022, 10)
    add_box(bm_armor, (1.66, 0.0, 1.22), (0.06, 1.34, 0.14), bevel=0.008)
    export_glb(make_obj("SM_Mule_Bed_Seating", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_RUB, bm_rub), (S_ARMOR, bm_armor)], mats), OUT_DIR / "SM_Mule_Bed_Seating.glb")

    # Heavy Expedition Cage Rack Bed
    bm_steel, bm_alloy, bm_armor, bm_haz, bm_lamp = (bmesh.new() for _ in range(5))
    add_box(bm_steel, (0.99, 0.0, 1.10), (1.34, 1.44, 0.07), bevel=0.015)
    for side in (-1, 1):
        yy = side * 0.71
        add_box(bm_armor, (0.99, yy, 1.25), (1.36, 0.04, 0.24), bevel=0.01)
        for x in (0.36, 0.77, 1.19, 1.61):
            add_cyl(bm_steel, (x, yy, 1.12), (x, yy, 1.78), 0.026, 10)
        add_cyl(bm_steel, (0.36, yy, 1.78), (1.61, yy, 1.78), 0.026, 10)
        add_cyl(bm_alloy, (0.36, yy, 1.54), (1.61, yy, 1.54), 0.02, 10)
    # Crossbars + side tool locker boxes
    add_cyl(bm_steel, (0.38, -0.71, 1.78), (0.38, 0.71, 1.78), 0.026, 10)
    add_box(bm_armor, (0.64, -0.50, 1.28), (0.48, 0.34, 0.30), bevel=0.015)
    add_box(bm_haz, (1.69, 0.0, 1.18), (0.05, 1.36, 0.12), bevel=0.006)
    for y in (-0.48, 0.48):
        add_box(bm_lamp, (1.72, y, 1.05), (0.02, 0.16, 0.04), bevel=0.004)
    export_glb(make_obj("SM_Mule_Bed_HeavyRack", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_ARMOR, bm_armor), (S_HAZ, bm_haz), (S_LAMP, bm_lamp)], mats), OUT_DIR / "SM_Mule_Bed_HeavyRack.glb")


def build_armor_kit(mats):
    bm_steel, bm_armor, bm_haz = bmesh.new(), bmesh.new(), bmesh.new()
    # Front tubular bullbar + lower skid plate
    add_pipe(bm_steel, [(-1.73, -0.62, 0.56), (-1.78, -0.62, 0.94), (-1.78, 0.62, 0.94), (-1.73, 0.62, 0.56)], 0.032, 12)
    add_cyl(bm_steel, (-1.78, -0.62, 0.75), (-1.78, 0.62, 0.75), 0.026, 10)
    add_box(bm_armor, (-1.71, 0.0, 0.68), (0.05, 1.14, 0.24), bevel=0.01)
    add_box(bm_haz, (-1.75, 0.0, 0.60), (0.03, 0.90, 0.08), bevel=0.005)
    # Side rocker armor skirts
    for side in (-1, 1):
        add_box(bm_armor, (-0.06, side * 0.70, 0.76), (1.06, 0.045, 0.28), bevel=0.01)
    # Cab brow shield
    add_box(bm_armor, (-0.42, 0.0, 2.09), (0.24, 1.14, 0.045), bevel=0.01, rot_euler=(0.0, 0.28, 0.0))
    export_glb(make_obj("SM_Mule_ArmorKit", [(S_STEEL, bm_steel), (S_ARMOR, bm_armor), (S_HAZ, bm_haz)], mats), OUT_DIR / "SM_Mule_ArmorKit.glb")


def build_weapon_mount(mats):
    bm_steel, bm_alloy, bm_cell, bm_armor = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Rollcage corner clamp at X=-0.30, Y=+0.55, Z=2.09
    add_box(bm_steel, (-0.30, 0.55, 2.11), (0.18, 0.14, 0.10), bevel=0.01)
    add_cyl(bm_alloy, (-0.30, 0.55, 2.15), (-0.30, 0.55, 2.28), 0.045, 14)
    add_box(bm_armor, (-0.28, 0.55, 2.31), (0.34, 0.16, 0.14), bevel=0.015)
    # Pulse emitter barrel pointing forward (-X)
    add_cyl(bm_steel, (-0.44, 0.55, 2.31), (-0.82, 0.55, 2.31), 0.036, 16)
    for dx in (-0.54, -0.64, -0.74):
        add_cyl(bm_cell, (dx, 0.55, 2.31), (dx - 0.03, 0.55, 2.31), 0.044, 16)
    add_box(bm_alloy, (-0.18, 0.64, 2.31), (0.20, 0.10, 0.16), bevel=0.01)
    export_glb(make_obj("SM_Mule_WeaponMount", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_CELL, bm_cell), (S_ARMOR, bm_armor)], mats), OUT_DIR / "SM_Mule_WeaponMount.glb")


def build_luggage_rack(mats):
    bm_steel, bm_alloy, bm_armor, bm_rub = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Overhead rollcage tubular basket
    add_box(bm_steel, (-0.05, 0.0, 2.13), (0.64, 1.12, 0.04), bevel=0.008)
    for x in (-0.35, 0.25):
        add_cyl(bm_steel, (x, -0.54, 2.20), (x, 0.54, 2.20), 0.02, 10)
    for y in (-0.54, 0.54):
        add_cyl(bm_steel, (-0.35, y, 2.20), (0.25, y, 2.20), 0.02, 10)
    # Strapped field pack & spare kit case on rack
    add_box(bm_armor, (-0.06, -0.22, 2.23), (0.48, 0.44, 0.18), bevel=0.02)
    add_box(bm_alloy, (-0.06, 0.26, 2.21), (0.44, 0.38, 0.14), bevel=0.015)
    add_cyl(bm_rub, (-0.28, 0.26, 2.31), (0.16, 0.26, 2.31), 0.075, 14)
    export_glb(make_obj("SM_Mule_LuggageRack", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_ARMOR, bm_armor), (S_RUB, bm_rub)], mats), OUT_DIR / "SM_Mule_LuggageRack.glb")


def build_pip_bracket(mats):
    """Dedicated Pip docking cradle bolted directly behind the operator bulkhead at X=+0.44, Y=0, Z=1.06."""
    bm_steel, bm_alloy, bm_cell, bm_haz = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Base mounting saddle bridging chassis crossmember at X=0.38..0.52
    add_box(bm_steel, (0.44, 0.0, 1.00), (0.34, 0.64, 0.07), bevel=0.01)
    # Foot dock plate at Z=1.055 (Pip folded feet rest flush at Z=1.06)
    add_box(bm_alloy, (0.44, 0.0, 1.045), (0.38, 0.56, 0.03), bevel=0.008)
    # Left & right vertical lock stanchions + cyan Lattice handshake rail
    for side in (-1, 1):
        add_box(bm_steel, (0.44, side * 0.29, 1.22), (0.16, 0.05, 0.34), bevel=0.01)
        add_box(bm_haz, (0.44, side * 0.32, 1.22), (0.12, 0.02, 0.24), bevel=0.004)
    add_box(bm_steel, (0.29, 0.0, 1.24), (0.05, 0.58, 0.32), bevel=0.01)
    add_box(bm_cell, (0.32, 0.0, 1.28), (0.025, 0.44, 0.08), bevel=0.005)
    export_glb(make_obj("SM_Mule_PipBracket", [(S_STEEL, bm_steel), (S_ALLOY, bm_alloy), (S_CELL, bm_cell), (S_HAZ, bm_haz)], mats), OUT_DIR / "SM_Mule_PipBracket.glb")


def build_stripped_chassis(mats):
    """Static Bay 2 stripped Yard Mule frame on jack stands for ambient NPC mechanic work."""
    bm_steel, bm_armor, bm_alloy, bm_rub, bm_cell, bm_haz = (bmesh.new() for _ in range(6))
    _add_chassis_and_cage(bm_steel, bm_armor, bm_alloy, bm_rub, bm_cell, bm_haz, with_operator=False)
    # Add 4 jack stands under chassis rails (wheels removed)
    for x in (-0.95, 0.95):
        for y in (-0.31, 0.31):
            add_box(bm_haz, (x, y, 0.14), (0.26, 0.26, 0.26), bevel=0.012)
            add_box(bm_steel, (x, y, 0.36), (0.08, 0.08, 0.22), bevel=0.008)
    # Propped-open hood frame
    add_box(bm_armor, (-0.98, 0.0, 1.34), (0.88, 1.18, 0.04), bevel=0.01, rot_euler=(0.0, 0.95, 0.0))
    obj = make_obj("SM_Mule_StrippedChassis", [(S_STEEL, bm_steel), (S_ARMOR, bm_armor), (S_ALLOY, bm_alloy), (S_RUB, bm_rub), (S_CELL, bm_cell), (S_HAZ, bm_haz)], mats)
    export_glb(obj, OUT_DIR / "SM_Mule_StrippedChassis.glb")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for fn in (
        lambda m: build_chassis_base(m),
        lambda m: build_nose_hood(m),
        lambda m: _build_wheel(m, "SM_Mule_Wheel_Stock", False),
        lambda m: _build_wheel(m, "SM_Mule_Wheel_AllTerrain", True),
        lambda m: build_controllers(m),
        lambda m: build_cassettes(m),
        lambda m: build_beds(m),
        lambda m: build_armor_kit(m),
        lambda m: build_weapon_mount(m),
        lambda m: build_luggage_rack(m),
        lambda m: build_pip_bracket(m),
        lambda m: build_stripped_chassis(m),
    ):
        clear_scene()
        fn(make_materials())


if __name__ == "__main__":
    main()
