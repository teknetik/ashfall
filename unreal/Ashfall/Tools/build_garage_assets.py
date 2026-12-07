"""Headless Blender 5.2 hard-surface builder for the East Gate Engineering & Logistics Garage.

Outputs multi-material PBR GLBs under unreal/Ashfall/SourceArt/Environment/EastGateGarage/:
  - SM_Garage_MainShell.glb
  - SM_Garage_OverheadCrane.glb
  - SM_Garage_FabricationStall.glb
  - SM_Garage_WashGantry.glb
  - SM_Garage_EastGateSignGantry.glb
  - SM_Garage_PartsCage.glb
  - SM_Garage_WorkBench.glb
  - SM_Garage_BayTerminal.glb
  - SM_Garage_ToolChest.glb
  - SM_Garage_WheelRack.glb
  - SM_Garage_NanoCellRack.glb
  - SM_Garage_EngineBlockStand.glb
  - SM_Garage_OilDrum.glb
  - SM_Garage_CableSpool.glb
  - SM_Garage_JackStand.glb
  - SM_Garage_CargoCanopy.glb

Run under unity.lock:
  flock -w 300 ~/.local/state/ward-programme/unity.lock \
    systemd-run --user --scope -p MemoryHigh=6G -p MemoryMax=7G -p MemorySwapMax=1G \
    env -i HOME="$HOME" PATH=/usr/bin:/bin \
    blender -b --python-exit-code 1 -P unreal/Ashfall/Tools/build_garage_assets.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "EastGateGarage"
TEX_DIR = OUT_DIR / "Textures"

SLOT_SPECS = (
    ("Garage_Concrete", "T_Garage_Concrete", 0.0, 0.0),
    ("Garage_Corrugated", "T_Garage_CorrugatedSteel", 1.0, 0.0),
    ("Garage_FrameSteel", "T_Garage_FrameSteel", 1.0, 0.0),
    ("Garage_Hazard", "T_Garage_Hazard", 0.25, 0.0),
    ("Garage_WorkLamp", "T_Garage_WorkLamp", 0.5, 4.0),
    ("Garage_Diagnostic", "T_Garage_Diagnostic", 0.0, 3.2),
    ("Garage_Sign", "T_Garage_Sign", 0.35, 1.4),
    ("MuleMod_Armor", "T_MuleMod_Armor", 0.4, 0.0),
    ("MuleMod_Rubber", "T_MuleMod_Rubber", 0.0, 0.0),
    ("MuleMod_Alloy", "T_MuleMod_Alloy", 1.0, 0.0),
    ("MuleMod_Cell", "T_MuleMod_Cell", 0.7, 3.6),
)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_materials() -> list[bpy.types.Material]:
    mats = []
    for name, _tex, metal, emit in SLOT_SPECS:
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
    me = bpy.data.meshes.new("_tmp_merge")
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


def add_box(bm: bmesh.types.BMesh, center, size, bevel: float = 0.015, rot_euler=(0.0, 0.0, 0.0)) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0.0:
        bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(bevel, min(sx, sy, sz) * 0.25), segments=1, affect="EDGES", clamp_overlap=True)
    if any(abs(a) > 1e-5 for a in rot_euler):
        from mathutils import Euler
        bmesh.ops.rotate(tmp, verts=tmp.verts, matrix=Euler(rot_euler, "XYZ").to_matrix())
    bmesh.ops.translate(tmp, vec=Vector(center), verts=tmp.verts)
    merge_bm(bm, tmp)


def add_cyl(bm: bmesh.types.BMesh, p0, p1, radius: float, sides: int = 16, bevel: float = 0.005) -> None:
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


def add_ibeam(bm: bmesh.types.BMesh, p0, p1, width: float = 0.22, depth: float = 0.22, thick: float = 0.025) -> None:
    """Create an I-beam profile between p0 and p1."""
    v0, v1 = Vector(p0), Vector(p1)
    vec = v1 - v0
    length = vec.length
    if length < 1e-4:
        return
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized()).to_matrix().to_4x4()
    xform = Matrix.Translation((v0 + v1) * 0.5) @ rot
    tmp = bmesh.new()
    # Web + 2 flanges in local Z axis
    for cx, cy, sx, sy in (
        (0.0, 0.0, thick, depth - 2 * thick),
        (0.0, (depth - thick) * 0.5, width, thick),
        (0.0, -(depth - thick) * 0.5, width, thick),
    ):
        t2 = bmesh.new()
        bmesh.ops.create_cube(t2, size=1.0)
        for v in t2.verts:
            v.co.x = v.co.x * sx + cx
            v.co.y = v.co.y * sy + cy
            v.co.z = v.co.z * length
        merge_bm(tmp, t2)
    bmesh.ops.transform(tmp, matrix=xform, verts=tmp.verts)
    merge_bm(bm, tmp)


def box_uv(bm: bmesh.types.BMesh, tile_m: float = 2.0) -> None:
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


def planar_rect_uv(bm: bmesh.types.BMesh, min_x: float, max_x: float, min_z: float, max_z: float) -> None:
    uv_layer = bm.loops.layers.uv.verify()
    dx = max(1e-4, max_x - min_x)
    dz = max(1e-4, max_z - min_z)
    for face in bm.faces:
        for loop in face.loops:
            p = loop.vert.co
            loop[uv_layer].uv = ((p.x - min_x) / dx, (p.z - min_z) / dz)


def make_obj(name: str, slot_bms: list[tuple[int, bmesh.types.BMesh, float]], mats: list[bpy.types.Material], smooth_deg: float = 38.0) -> bpy.types.Object:
    combined = bmesh.new()
    for mat_idx, bm, tile_m in slot_bms:
        if len(bm.faces) == 0:
            bm.free()
            continue
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if tile_m > 0.0:
            box_uv(bm, tile_m)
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


# Slot indices:
S_CONC, S_CORR, S_STEEL, S_HAZ, S_LAMP, S_DIAG, S_SIGN, S_ARMOR, S_RUB, S_ALLOY, S_CELL = range(11)


def build_main_shell(mats):
    """16m x 14m x 5.6m 3-bay open-front industrial garage (open face at -Y)."""
    bm_conc, bm_corr, bm_steel, bm_haz, bm_lamp = (bmesh.new() for _ in range(5))

    # Concrete apron slab & front beveled threshold ramp
    add_box(bm_conc, (0.0, 0.0, 0.06), (16.4, 14.4, 0.12), bevel=0.02)
    add_box(bm_conc, (0.0, -7.45, 0.03), (16.0, 0.85, 0.06), bevel=0.015, rot_euler=(0.08, 0.0, 0.0))

    # Bay dividing hazard strips along floor
    for x in (-7.65, -2.55, 2.55, 7.65):
        add_box(bm_haz, (x, -0.5, 0.125), (0.24, 12.6, 0.015), bevel=0.004)
    # Rear safety bumper curb
    add_box(bm_haz, (0.0, 5.95, 0.20), (15.4, 0.26, 0.16), bevel=0.02)

    # Structural steel I-beam columns (4 front, 4 mid, 4 rear) -> 3 bays of 5.1m width
    col_xs = (-7.75, -2.55, 2.55, 7.75)
    for x in col_xs:
        for y in (-6.6, 0.0, 6.6):
            h = 4.95 if y < 0 else (5.30 if y == 0 else 4.75)
            add_ibeam(bm_steel, (x, y, 0.12), (x, y, h), 0.26, 0.26, 0.03)
            # Base gusset foot + hazard bumper
            add_box(bm_steel, (x, y, 0.17), (0.42, 0.42, 0.10), bevel=0.01)
            if y < 0:
                add_box(bm_haz, (x, y, 0.65), (0.31, 0.31, 0.90), bevel=0.015)

    # Overhead roof trusses & longitudinal crane runway rails
    for x in col_xs:
        add_ibeam(bm_steel, (x, -6.7, 4.90), (x, 0.0, 5.28), 0.22, 0.26, 0.028)
        add_ibeam(bm_steel, (x, 0.0, 5.28), (x, 6.7, 4.72), 0.22, 0.26, 0.028)
        add_ibeam(bm_steel, (x, -6.4, 4.55), (x, 6.4, 4.55), 0.16, 0.16, 0.02)
    for y in (-6.6, -2.2, 2.2, 6.6):
        z = 4.86 if y < -3 else (5.20 if abs(y) < 3 else 4.68)
        add_ibeam(bm_steel, (-7.85, y, z), (7.85, y, z), 0.18, 0.22, 0.025)
    # Crane runway beams along X at front & mid
    for y in (-4.4, 1.4):
        add_ibeam(bm_steel, (-7.65, y, 3.95), (7.65, y, 3.95), 0.18, 0.24, 0.025)

    # Corrugated rear wall + side walls (with personnel cutout on +X side and clerestory gap at top)
    add_box(bm_corr, (0.0, 6.72, 2.40), (15.7, 0.16, 4.55), bevel=0.01)
    # West (-X) solid side wall
    add_box(bm_corr, (-7.86, 0.0, 2.45), (0.16, 13.4, 4.60), bevel=0.01)
    # East (+X) side wall with open side doorway Y in [-4.5, -2.4]
    add_box(bm_corr, (7.86, -5.65, 2.45), (0.16, 2.1, 4.60), bevel=0.01)
    add_box(bm_corr, (7.86, 2.15, 2.45), (0.16, 9.1, 4.60), bevel=0.01)
    add_box(bm_corr, (7.86, -3.45, 3.70), (0.16, 2.3, 2.10), bevel=0.01)
    add_box(bm_haz, (7.84, -3.45, 2.62), (0.22, 2.32, 0.14), bevel=0.01)

    # Pitched corrugated roof panels with clerestory skylight gap
    add_box(bm_corr, (0.0, -3.55, 5.22), (16.6, 7.2, 0.14), bevel=0.015, rot_euler=(0.06, 0.0, 0.0))
    add_box(bm_corr, (0.0, 3.55, 5.10), (16.6, 7.2, 0.14), bevel=0.015, rot_euler=(-0.09, 0.0, 0.0))
    # Fascia header strip across front opening
    add_box(bm_corr, (0.0, -6.78, 4.92), (16.2, 0.18, 0.56), bevel=0.015)
    add_box(bm_haz, (0.0, -6.82, 4.62), (16.1, 0.20, 0.14), bevel=0.01)

    # Bay number header plaques
    for bx in (-5.15, 0.0, 5.15):
        add_box(bm_steel, (bx, -6.86, 4.94), (1.35, 0.10, 0.42), bevel=0.01)

    # Suspended warm sodium bay lamp housings (2 per bay = 6)
    for bx in (-5.15, 0.0, 5.15):
        for by in (-3.2, 2.0):
            add_box(bm_steel, (bx, by, 4.55), (1.15, 0.34, 0.10), bevel=0.01)
            add_box(bm_lamp, (bx, by, 4.48), (1.02, 0.24, 0.05), bevel=0.006)

    obj = make_obj(
        "SM_Garage_MainShell",
        [(S_CONC, bm_conc, 3.2), (S_CORR, bm_corr, 3.0), (S_STEEL, bm_steel, 2.0), (S_HAZ, bm_haz, 1.2), (S_LAMP, bm_lamp, 0.6)],
        mats,
    )
    export_glb(obj, OUT_DIR / "SM_Garage_MainShell.glb")


def build_overhead_crane(mats):
    bm_steel, bm_haz, bm_alloy = bmesh.new(), bmesh.new(), bmesh.new()
    add_ibeam(bm_steel, (-7.4, 0.0, 0.14), (7.4, 0.0, 0.14), 0.24, 0.28, 0.03)
    add_box(bm_haz, (0.0, 0.0, 0.14), (14.2, 0.27, 0.08), bevel=0.01)
    # Trolley carriage offset over Bay 1/2
    add_box(bm_steel, (2.2, 0.0, 0.08), (0.95, 0.56, 0.32), bevel=0.02)
    add_box(bm_haz, (2.2, 0.0, -0.10), (0.48, 0.34, 0.16), bevel=0.01)
    add_cyl(bm_alloy, (2.2, 0.0, -0.16), (2.2, 0.0, -1.55), 0.025, 10)
    add_box(bm_haz, (2.2, 0.0, -1.62), (0.18, 0.14, 0.20), bevel=0.02)
    add_cyl(bm_steel, (2.2, -0.05, -1.78), (2.2, 0.05, -1.78), 0.045, 12)
    obj = make_obj("SM_Garage_OverheadCrane", [(S_STEEL, bm_steel, 1.5), (S_HAZ, bm_haz, 0.8), (S_ALLOY, bm_alloy, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_OverheadCrane.glb")


def build_fabrication_stall(mats):
    bm_conc, bm_corr, bm_steel, bm_haz, bm_lamp = (bmesh.new() for _ in range(5))
    add_box(bm_conc, (0.0, 0.0, 0.05), (4.4, 3.8, 0.10), bevel=0.015)
    for x in (-2.05, 2.05):
        for y in (-1.75, 1.75):
            add_ibeam(bm_steel, (x, y, 0.10), (x, y, 3.15), 0.14, 0.14, 0.02)
    add_box(bm_corr, (0.0, 1.82, 1.60), (4.2, 0.12, 3.00), bevel=0.01)
    add_box(bm_corr, (-2.12, 0.0, 1.60), (0.12, 3.6, 3.00), bevel=0.01)
    add_box(bm_corr, (2.12, 0.0, 1.60), (0.12, 3.6, 3.00), bevel=0.01)
    add_box(bm_corr, (0.0, 0.0, 3.22), (4.6, 4.1, 0.12), bevel=0.015, rot_euler=(0.07, 0.0, 0.0))
    add_box(bm_haz, (0.0, -1.80, 3.05), (4.3, 0.16, 0.12), bevel=0.01)
    # Welded exhaust hood + lamp
    add_box(bm_steel, (0.0, 0.85, 2.55), (1.8, 0.95, 0.45), bevel=0.02)
    add_cyl(bm_steel, (0.0, 0.85, 2.75), (0.0, 0.85, 3.65), 0.18, 12)
    add_box(bm_lamp, (0.0, -0.3, 2.95), (1.2, 0.24, 0.06), bevel=0.006)
    obj = make_obj("SM_Garage_FabricationStall", [(S_CONC, bm_conc, 2.0), (S_CORR, bm_corr, 2.2), (S_STEEL, bm_steel, 1.6), (S_HAZ, bm_haz, 1.0), (S_LAMP, bm_lamp, 0.6)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_FabricationStall.glb")


def build_wash_gantry(mats):
    bm_conc, bm_steel, bm_haz, bm_alloy = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_conc, (0.0, 0.0, 0.04), (4.6, 5.4, 0.08), bevel=0.015)
    # Grated drain trench in center
    add_box(bm_steel, (0.0, 0.0, 0.085), (1.4, 4.2, 0.02), bevel=0.005)
    for x in (-2.05, 2.05):
        for y in (-1.4, 1.4):
            add_ibeam(bm_steel, (x, y, 0.08), (x, y, 3.45), 0.16, 0.16, 0.02)
            add_box(bm_haz, (x, y, 0.50), (0.22, 0.22, 0.80), bevel=0.01)
        add_ibeam(bm_steel, (x, -1.5, 3.40), (x, 1.5, 3.40), 0.16, 0.16, 0.02)
    for y in (-1.4, 1.4):
        add_ibeam(bm_steel, (-2.15, y, 3.45), (2.15, y, 3.45), 0.18, 0.22, 0.02)
    # Spray pipe manifold + nozzles
    add_cyl(bm_alloy, (-1.9, 0.0, 3.22), (1.9, 0.0, 3.22), 0.04, 12)
    for nx in (-1.2, -0.4, 0.4, 1.2):
        add_cyl(bm_alloy, (nx, 0.0, 3.22), (nx, 0.0, 3.04), 0.02, 8)
    obj = make_obj("SM_Garage_WashGantry", [(S_CONC, bm_conc, 2.0), (S_STEEL, bm_steel, 1.6), (S_HAZ, bm_haz, 1.0), (S_ALLOY, bm_alloy, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_WashGantry.glb")


def build_sign_gantry(mats):
    bm_steel, bm_haz, bm_sign = bmesh.new(), bmesh.new(), bmesh.new()
    for x in (-4.1, 4.1):
        add_ibeam(bm_steel, (x, 0.0, 0.0), (x, 0.0, 5.15), 0.24, 0.24, 0.03)
        add_box(bm_haz, (x, 0.0, 0.55), (0.32, 0.32, 1.05), bevel=0.015)
    add_ibeam(bm_steel, (-4.3, 0.0, 4.55), (4.3, 0.0, 4.55), 0.20, 0.24, 0.025)
    add_ibeam(bm_steel, (-4.3, 0.0, 5.25), (4.3, 0.0, 5.25), 0.20, 0.24, 0.025)
    for dx in (-3.2, -1.6, 0.0, 1.6, 3.2):
        add_cyl(bm_steel, (dx, 0.0, 4.55), (dx, 0.0, 5.25), 0.04, 10)
    # Sign backboard
    add_box(bm_steel, (0.0, 0.0, 5.10), (5.8, 0.16, 1.65), bevel=0.02)
    # Front/back planar UV-mapped sign faces
    for side_y in (-0.095, 0.095):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co.x = v.co.x * 5.6
            v.co.y = v.co.y * 0.02 + side_y
            v.co.z = v.co.z * 1.50 + 5.10
        planar_rect_uv(tmp, -2.8, 2.8, 4.35, 5.85)
        merge_bm(bm_sign, tmp)
    obj = make_obj("SM_Garage_EastGateSignGantry", [(S_STEEL, bm_steel, 1.8), (S_HAZ, bm_haz, 1.0), (S_SIGN, bm_sign, -1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_EastGateSignGantry.glb")


def build_parts_cage(mats):
    bm_conc, bm_corr, bm_steel, bm_haz, bm_alloy = (bmesh.new() for _ in range(5))
    add_box(bm_conc, (0.0, 0.0, 0.04), (6.0, 4.4, 0.08), bevel=0.015)
    for x in (-2.85, 0.0, 2.85):
        for y in (-2.05, 2.05):
            add_ibeam(bm_steel, (x, y, 0.08), (x, y, 3.00), 0.12, 0.12, 0.018)
    add_box(bm_corr, (0.0, 2.10, 1.50), (5.8, 0.10, 2.85), bevel=0.01)
    add_box(bm_corr, (0.0, 0.0, 3.06), (6.2, 4.7, 0.10), bevel=0.015)
    # Shelving racks inside
    for sx in (-1.9, 1.9):
        for sz in (0.55, 1.25, 1.95):
            add_box(bm_alloy, (sx, 1.35, sz), (1.75, 0.85, 0.05), bevel=0.008)
        for dx in (-0.82, 0.82):
            for dy in (0.95, 1.75):
                add_cyl(bm_steel, (sx + dx, dy, 0.08), (sx + dx, dy, 2.15), 0.03, 8)
    add_box(bm_haz, (-2.85, -2.05, 0.5), (0.18, 0.18, 0.8), bevel=0.01)
    add_box(bm_haz, (2.85, -2.05, 0.5), (0.18, 0.18, 0.8), bevel=0.01)
    obj = make_obj("SM_Garage_PartsCage", [(S_CONC, bm_conc, 2.0), (S_CORR, bm_corr, 2.0), (S_STEEL, bm_steel, 1.6), (S_HAZ, bm_haz, 1.0), (S_ALLOY, bm_alloy, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_PartsCage.glb")


def build_workbench(mats):
    bm_steel, bm_alloy, bm_armor, bm_lamp = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    for lx in (-0.98, 0.98):
        for ly in (-0.34, 0.34):
            add_box(bm_steel, (lx, ly, 0.43), (0.07, 0.07, 0.86), bevel=0.008)
    add_box(bm_alloy, (0.0, 0.0, 0.89), (2.16, 0.82, 0.06), bevel=0.01)
    add_box(bm_steel, (0.0, 0.0, 0.28), (1.92, 0.66, 0.04), bevel=0.008)
    # Tool drawers + vise
    add_box(bm_armor, (-0.58, 0.0, 0.58), (0.76, 0.68, 0.52), bevel=0.015)
    add_box(bm_steel, (0.76, -0.30, 0.98), (0.20, 0.24, 0.14), bevel=0.01)
    # Pegboard backboard + work lamp bar
    add_box(bm_steel, (0.0, 0.36, 1.38), (2.12, 0.05, 0.92), bevel=0.008)
    add_box(bm_steel, (0.0, 0.12, 1.80), (1.90, 0.32, 0.07), bevel=0.008)
    add_box(bm_lamp, (0.0, 0.06, 1.76), (1.60, 0.16, 0.03), bevel=0.004)
    obj = make_obj("SM_Garage_WorkBench", [(S_STEEL, bm_steel, 1.2), (S_ALLOY, bm_alloy, 1.0), (S_ARMOR, bm_armor, 1.0), (S_LAMP, bm_lamp, 0.5)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_WorkBench.glb")


def build_bay_terminal(mats):
    bm_steel, bm_alloy, bm_haz, bm_diag = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (0.0, 0.0, 0.06), (0.90, 0.68, 0.12), bevel=0.015)
    add_box(bm_steel, (0.0, 0.05, 0.68), (0.74, 0.44, 1.12), bevel=0.02)
    add_box(bm_haz, (0.0, -0.18, 0.24), (0.76, 0.04, 0.22), bevel=0.005)
    # Angled upper diagnostic hood + crisp screen
    add_box(bm_alloy, (0.0, -0.02, 1.36), (0.82, 0.52, 0.44), bevel=0.02, rot_euler=(-0.35, 0.0, 0.0))
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    for v in tmp.verts:
        v.co.x *= 0.68
        v.co.y *= 0.02
        v.co.z *= 0.36
    planar_rect_uv(tmp, -0.34, 0.34, -0.18, 0.18)
    from mathutils import Euler
    bmesh.ops.rotate(tmp, verts=tmp.verts, matrix=Euler((-0.35, 0.0, 0.0), "XYZ").to_matrix())
    bmesh.ops.translate(tmp, vec=Vector((0.0, -0.27, 1.44)), verts=tmp.verts)
    merge_bm(bm_diag, tmp)
    obj = make_obj("SM_Garage_BayTerminal", [(S_STEEL, bm_steel, 1.0), (S_ALLOY, bm_alloy, 1.0), (S_HAZ, bm_haz, 0.8), (S_DIAG, bm_diag, -1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_BayTerminal.glb")


def build_tool_chest(mats):
    bm_armor, bm_alloy, bm_rub = bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_armor, (0.0, 0.0, 0.58), (0.92, 0.52, 0.84), bevel=0.02)
    add_box(bm_alloy, (0.0, 0.0, 1.02), (0.94, 0.54, 0.05), bevel=0.01)
    for z in (0.28, 0.44, 0.60, 0.76, 0.90):
        add_box(bm_alloy, (0.0, -0.265, z), (0.80, 0.025, 0.04), bevel=0.005)
    for cx in (-0.36, 0.36):
        for cy in (-0.18, 0.18):
            add_cyl(bm_rub, (cx - 0.03, cy, 0.07), (cx + 0.03, cy, 0.07), 0.07, 12)
    obj = make_obj("SM_Garage_ToolChest", [(S_ARMOR, bm_armor, 1.0), (S_ALLOY, bm_alloy, 1.0), (S_RUB, bm_rub, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_ToolChest.glb")


def build_wheel_rack(mats):
    bm_steel, bm_rub, bm_alloy = bmesh.new(), bmesh.new(), bmesh.new()
    for x in (-0.95, 0.95):
        for y in (-0.32, 0.32):
            add_box(bm_steel, (x, y, 0.85), (0.06, 0.06, 1.70), bevel=0.008)
    for z in (0.28, 1.15):
        for y in (-0.28, 0.28):
            add_cyl(bm_steel, (-0.95, y, z), (0.95, y, z), 0.03, 10)
    for z in (0.64, 1.52):
        for x in (-0.54, 0.0, 0.54):
            add_cyl(bm_rub, (x - 0.13, 0.0, z), (x + 0.13, 0.0, z), 0.39, 24, bevel=0.03)
            add_cyl(bm_alloy, (x - 0.14, 0.0, z), (x + 0.14, 0.0, z), 0.21, 18)
    obj = make_obj("SM_Garage_WheelRack", [(S_STEEL, bm_steel, 1.2), (S_RUB, bm_rub, 0.8), (S_ALLOY, bm_alloy, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_WheelRack.glb")


def build_nanocell_rack(mats):
    bm_steel, bm_alloy, bm_cell = bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (0.0, 0.0, 0.90), (1.30, 0.72, 1.80), bevel=0.02)
    for z in (0.42, 0.96, 1.48):
        add_box(bm_alloy, (0.0, 0.0, z - 0.16), (1.16, 0.64, 0.04), bevel=0.008)
        for x in (-0.32, 0.32):
            add_box(bm_cell, (x, -0.02, z), (0.50, 0.56, 0.20), bevel=0.015)
    obj = make_obj("SM_Garage_NanoCellRack", [(S_STEEL, bm_steel, 1.2), (S_ALLOY, bm_alloy, 1.0), (S_CELL, bm_cell, 0.8)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_NanoCellRack.glb")


def build_engine_block_stand(mats):
    bm_steel, bm_alloy, bm_armor = bmesh.new(), bmesh.new(), bmesh.new()
    add_box(bm_steel, (0.0, 0.0, 0.06), (0.95, 0.85, 0.07), bevel=0.01)
    add_cyl(bm_steel, (0.0, 0.30, 0.08), (0.0, 0.22, 0.95), 0.05, 12)
    add_cyl(bm_steel, (0.0, 0.22, 0.88), (0.0, -0.04, 0.88), 0.045, 12)
    add_box(bm_alloy, (0.0, -0.14, 0.88), (0.52, 0.42, 0.34), bevel=0.02)
    for i in range(6):
        add_box(bm_steel, (-0.20 + i * 0.08, -0.14, 1.08), (0.025, 0.36, 0.08), bevel=0.004)
    add_box(bm_armor, (0.0, -0.36, 0.86), (0.34, 0.08, 0.22), bevel=0.01)
    obj = make_obj("SM_Garage_EngineBlockStand", [(S_STEEL, bm_steel, 1.0), (S_ALLOY, bm_alloy, 1.0), (S_ARMOR, bm_armor, 0.8)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_EngineBlockStand.glb")


def build_oil_drum(mats):
    bm_armor, bm_steel = bmesh.new(), bmesh.new()
    add_cyl(bm_armor, (0.0, 0.0, 0.0), (0.0, 0.0, 0.88), 0.29, 24, bevel=0.015)
    for z in (0.28, 0.58, 0.87):
        add_cyl(bm_steel, (0.0, 0.0, z - 0.015), (0.0, 0.0, z + 0.015), 0.302, 24)
    obj = make_obj("SM_Garage_OilDrum", [(S_ARMOR, bm_armor, 1.0), (S_STEEL, bm_steel, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_OilDrum.glb")


def build_cable_spool(mats):
    bm_armor, bm_rub, bm_steel = bmesh.new(), bmesh.new(), bmesh.new()
    for x in (-0.24, 0.24):
        add_cyl(bm_armor, (x - 0.025, 0.0, 0.44), (x + 0.025, 0.0, 0.44), 0.44, 24, bevel=0.01)
    add_cyl(bm_rub, (-0.22, 0.0, 0.44), (0.22, 0.0, 0.44), 0.33, 24)
    add_cyl(bm_steel, (-0.30, 0.0, 0.44), (0.30, 0.0, 0.44), 0.055, 12)
    obj = make_obj("SM_Garage_CableSpool", [(S_ARMOR, bm_armor, 1.0), (S_RUB, bm_rub, 0.8), (S_STEEL, bm_steel, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_CableSpool.glb")


def build_jack_stand(mats):
    bm_haz, bm_steel = bmesh.new(), bmesh.new()
    add_box(bm_haz, (0.0, 0.0, 0.14), (0.28, 0.28, 0.26), bevel=0.015)
    add_box(bm_steel, (0.0, 0.0, 0.33), (0.07, 0.07, 0.22), bevel=0.008)
    add_box(bm_steel, (0.0, 0.0, 0.44), (0.14, 0.09, 0.04), bevel=0.006)
    obj = make_obj("SM_Garage_JackStand", [(S_HAZ, bm_haz, 0.8), (S_STEEL, bm_steel, 1.0)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_JackStand.glb")


def build_cargo_canopy(mats):
    bm_steel, bm_corr, bm_haz, bm_lamp = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    for x in (-3.2, 3.2):
        for y in (-2.2, 2.2):
            add_ibeam(bm_steel, (x, y, 0.0), (x, y, 3.75), 0.16, 0.16, 0.02)
            add_box(bm_haz, (x, y, 0.5), (0.22, 0.22, 0.85), bevel=0.01)
    add_box(bm_corr, (0.0, 0.0, 3.85), (7.2, 5.2, 0.12), bevel=0.015, rot_euler=(0.05, 0.0, 0.0))
    for bx in (-1.6, 1.6):
        add_box(bm_lamp, (bx, 0.0, 3.68), (1.0, 0.24, 0.05), bevel=0.005)
    obj = make_obj("SM_Garage_CargoCanopy", [(S_STEEL, bm_steel, 1.6), (S_CORR, bm_corr, 2.4), (S_HAZ, bm_haz, 1.0), (S_LAMP, bm_lamp, 0.6)], mats)
    export_glb(obj, OUT_DIR / "SM_Garage_CargoCanopy.glb")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        build_main_shell,
        build_overhead_crane,
        build_fabrication_stall,
        build_wash_gantry,
        build_sign_gantry,
        build_parts_cage,
        build_workbench,
        build_bay_terminal,
        build_tool_chest,
        build_wheel_rack,
        build_nanocell_rack,
        build_engine_block_stand,
        build_oil_drum,
        build_cable_spool,
        build_jack_stand,
        build_cargo_canopy,
    ]
    for fn in builders:
        clear_scene()
        mats = make_materials()
        fn(mats)


if __name__ == "__main__":
    main()
