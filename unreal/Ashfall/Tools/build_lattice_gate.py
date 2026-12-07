"""Headless Blender 5.2 hard-surface builder for the Ward Lattice Gate.

Builds a monumental 6.70 m sandstone + gunmetal steel + brushed alloy + cyan conduit
Lattice Gate with an integrated ergonomic Lattice Jack console facing -Y (Ward plaza).

Outputs:
  - unreal/Ashfall/SourceArt/Environment/LatticeGate/LatticeGate.blend
  - unreal/Ashfall/SourceArt/Environment/LatticeGate/SM_LatticeGate.glb
  - 4 Cycles preview renders in scratch/lattice_previews/ (when --render-previews is set)

Run ONLY via coordinated lock (never concurrently with UE jobs, never --factory-startup):
  flock -w 300 ~/.local/state/ward-programme/unity.lock \
    systemd-run --user --scope -p MemoryHigh=6G -p MemoryMax=7G -p MemorySwapMax=1G \
    env -i HOME="$HOME" PATH=/usr/bin:/bin \
    blender -b --python-exit-code 1 -P unreal/Ashfall/Tools/build_lattice_gate.py -- --render-previews
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "LatticeGate"
TEX_DIR = OUT_DIR / "Textures"
BLEND_PATH = OUT_DIR / "LatticeGate.blend"
GLB_PATH = OUT_DIR / "SM_LatticeGate.glb"
DEFAULT_PREVIEW_DIR = Path("/home/teknetik/.gemini/antigravity/brain/9988efd2-fdf5-400a-88c3-0f35e3fa6ace/scratch/lattice_previews")

SLOT_NAMES = (
    "Lattice_StonePlinth",
    "Lattice_DarkSteel",
    "Lattice_TrimAlloy",
    "Lattice_ConduitGlow",
    "Lattice_ConsoleScreen",
)

RING_CENTER_Z = 3.65
RING_OUTER_R = 2.95
RING_INNER_R = 2.08
TOTAL_HEIGHT_TARGET = 6.70


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_material(
    name: str,
    tex_prefix: str,
    uv_scale: float = 1.0,
    emissive_strength: float = 0.0,
    metallic_mul: float = 1.0,
    roughness_offset: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-900, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-700, 0)
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    def load_img(suffix: str, colorspace: str):
        p = TEX_DIR / f"{tex_prefix}_{suffix}.png"
        if not p.exists():
            raise FileNotFoundError(f"Missing texture: {p}")
        img = bpy.data.images.load(str(p), check_existing=True)
        img.colorspace_settings.name = colorspace
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    bc = load_img("BaseColor", "sRGB")
    bc.location = (-400, 320)

    orm = load_img("ORM", "Non-Color")
    orm.location = (-400, 40)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-140, 40)
    nt.links.new(orm.outputs["Color"], sep.inputs["Color"])

    # Multiply AO subtly into BaseColor for Cycles preview clarity
    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.55
    ao_mix.location = (-40, 300)
    nt.links.new(bc.outputs["Color"], ao_mix.inputs[6])
    nt.links.new(sep.outputs["Red"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

    if abs(roughness_offset) > 1e-4:
        r_add = nt.nodes.new("ShaderNodeMath")
        r_add.operation = "ADD"
        r_add.use_clamp = True
        r_add.inputs[1].default_value = roughness_offset
        r_add.location = (40, 80)
        nt.links.new(sep.outputs["Green"], r_add.inputs[0])
        nt.links.new(r_add.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

    if abs(metallic_mul - 1.0) > 1e-4:
        m_mul = nt.nodes.new("ShaderNodeMath")
        m_mul.operation = "MULTIPLY"
        m_mul.use_clamp = True
        m_mul.inputs[1].default_value = metallic_mul
        m_mul.location = (40, -60)
        nt.links.new(sep.outputs["Blue"], m_mul.inputs[0])
        nt.links.new(m_mul.outputs["Value"], bsdf.inputs["Metallic"])
    else:
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    nrm_tex = load_img("Normal", "Non-Color")
    nrm_tex.location = (-400, -260)
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.location = (-80, -260)
    nrm_map.inputs["Strength"].default_value = 1.0
    nt.links.new(nrm_tex.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive_strength > 0.0:
        em = load_img("Emissive", "sRGB")
        em.location = (-400, -540)
        nt.links.new(em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emissive_strength

    return mat


def create_materials() -> dict[str, bpy.types.Material]:
    return {
        "Lattice_StonePlinth": make_pbr_material("Lattice_StonePlinth", "T_Lattice_Stone", uv_scale=1.0, metallic_mul=0.0),
        "Lattice_DarkSteel": make_pbr_material("Lattice_DarkSteel", "T_Lattice_Steel", uv_scale=1.0),
        "Lattice_TrimAlloy": make_pbr_material("Lattice_TrimAlloy", "T_Lattice_Alloy", uv_scale=1.0),
        "Lattice_ConduitGlow": make_pbr_material("Lattice_ConduitGlow", "T_Lattice_Conduit", uv_scale=1.0, emissive_strength=5.5),
        "Lattice_ConsoleScreen": make_pbr_material("Lattice_ConsoleScreen", "T_Lattice_Console", uv_scale=1.0, emissive_strength=3.6, metallic_mul=0.0),
    }


def box_project_uvs(bm: bmesh.types.BMesh, uv_layer, tile_meters: float = 1.4, xform: Matrix | None = None) -> None:
    inv = 1.0 / max(1e-4, tile_meters)
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = (xform @ loop.vert.co) if xform is not None else loop.vert.co
            if az >= ax and az >= ay:
                u, v = p.x * inv, p.y * inv
            elif ax >= ay:
                u, v = p.y * inv, p.z * inv
            else:
                u, v = p.x * inv, p.z * inv
            loop[uv_layer].uv = (u, v)


def finalize_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat_idx: int,
    materials: list[bpy.types.Material],
    smooth_deg: float = 36.0,
    box_uv_scale: float | None = 1.4,
    xform: Matrix | None = None,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    if box_uv_scale is not None:
        box_project_uvs(bm, uv_layer, tile_meters=box_uv_scale, xform=xform)
    for f in bm.faces:
        f.material_index = mat_idx
        f.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for m in materials:
        mesh.materials.append(m)

    # Set sharp edges by dihedral angle so bevels stay crisp without faceting
    thresh = math.radians(smooth_deg)
    bm2 = bmesh.new()
    bm2.from_mesh(mesh)
    for e in bm2.edges:
        if len(e.link_faces) == 2:
            ang = e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0)
            e.smooth = ang <= thresh
        else:
            e.smooth = False
    bm2.to_mesh(mesh)
    bm2.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if xform is not None:
        obj.matrix_world = xform
    return obj


def bm_add_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    bevel: float = 0.02,
    bevel_segs: int = 2,
    taper_top: tuple[float, float] = (1.0, 1.0),
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts:
        tx = taper_top[0] if v.co.z > 0 else 1.0
        ty = taper_top[1] if v.co.z > 0 else 1.0
        v.co.x = v.co.x * sx * tx
        v.co.y = v.co.y * sy * ty
        v.co.z = v.co.z * sz
    if bevel > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=min(bevel, min(sx, sy, sz) * 0.28),
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    cx, cy, cz = center
    bmesh.ops.translate(tmp, vec=Vector((cx, cy, cz)), verts=tmp.verts)
    merge_bm(bm, tmp)


def bm_add_prism(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    rx: float,
    ry: float,
    height: float,
    sides: int = 8,
    bevel: float = 0.015,
    taper_top: float = 1.0,
    rot_z: float = math.pi / 8.0,
) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cone(
        tmp,
        cap_ends=True,
        cap_tris=False,
        segments=sides,
        radius1=1.0,
        radius2=taper_top,
        depth=height,
    )
    for v in tmp.verts:
        x, y = v.co.x, v.co.y
        xr = x * math.cos(rot_z) - y * math.sin(rot_z)
        yr = x * math.sin(rot_z) + y * math.cos(rot_z)
        v.co.x = xr * rx
        v.co.y = yr * ry
    if bevel > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=bevel,
            segments=2,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.translate(tmp, vec=Vector(center), verts=tmp.verts)
    merge_bm(bm, tmp)


def bm_add_cylinder_axis(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    radius: float,
    sides: int = 12,
    bevel: float = 0.008,
) -> None:
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=sides, radius1=radius, radius2=radius, depth=length)
    if bevel > 0.0:
        cap_edges = [e for e in tmp.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < 0.5]
        if cap_edges:
            bmesh.ops.bevel(tmp, geom=cap_edges, offset=min(bevel, radius * 0.35), segments=1, affect="EDGES", clamp_overlap=True)
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized()).to_matrix().to_4x4()
    mid = (p0 + p1) * 0.5
    xform = Matrix.Translation(mid) @ rot
    bmesh.ops.transform(tmp, matrix=xform, verts=tmp.verts)
    merge_bm(bm, tmp)


def bm_add_tube_points(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radius: float,
    sides: int = 12,
) -> None:
    """Sweep a circular tube along a 3D polyline with smooth mitered rings and end caps."""
    n_pts = len(pts)
    if n_pts < 2:
        return
    rings = []
    prev_up = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            t1 = (pts[i] - pts[i - 1]).normalized()
            t2 = (pts[i + 1] - pts[i]).normalized()
            tan = (t1 + t2)
            tan = tan.normalized() if tan.length > 1e-5 else t1
        if abs(tan.dot(prev_up)) > 0.94:
            prev_up = Vector((1.0, 0.0, 0.0)) if abs(tan.x) < 0.9 else Vector((0.0, 1.0, 0.0))
        binorm = tan.cross(prev_up).normalized()
        norm = binorm.cross(tan).normalized()
        prev_up = norm
        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            v_pos = p + (binorm * math.cos(ang) + norm * math.sin(ang)) * radius
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            ns = (s + 1) % sides
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))


def merge_bm(dst: bmesh.types.BMesh, src: bmesh.types.BMesh) -> None:
    vmap = {}
    for v in src.verts:
        vmap[v] = dst.verts.new(v.co)
    for f in src.faces:
        try:
            nf = dst.faces.new([vmap[v] for v in f.verts])
            nf.smooth = f.smooth
        except ValueError:
            pass
    src.free()


def build_swept_ring_layer(
    name: str,
    profile_ry: list[tuple[float, float]],
    mat_idx: int,
    materials: list[bpy.types.Material],
    segments: int = 96,
    u_repeats: float = 8.0,
    angle_start_deg: float = 0.0,
    angle_end_deg: float = 360.0,
    closed_ends: bool = False,
) -> bpy.types.Object:
    """Sweep a 2D (radius, y) cross-section around the X-Z ring centered at (0, 0, RING_CENTER_Z)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    m = len(profile_ry)
    rings = []
    full_circle = abs((angle_end_deg - angle_start_deg) - 360.0) < 1e-3 and not closed_ends
    n_steps = segments if full_circle else segments + 1

    # Perimeter arc length for V coordinate
    arc_v = [0.0]
    for j in range(1, m):
        dr = profile_ry[j][0] - profile_ry[j - 1][0]
        dy = profile_ry[j][1] - profile_ry[j - 1][1]
        arc_v.append(arc_v[-1] + math.hypot(dr, dy))
    dr = profile_ry[0][0] - profile_ry[-1][0]
    dy = profile_ry[0][1] - profile_ry[-1][1]
    total_v = arc_v[-1] + math.hypot(dr, dy)
    total_v = max(total_v, 1e-4)

    thetas = []
    for i in range(n_steps):
        frac = i / segments
        deg = angle_start_deg + frac * (angle_end_deg - angle_start_deg)
        th = math.radians(deg)
        thetas.append((frac, th))
        # Angle 0 is crown (+Z), +90 is +X, 180 is -Z, 270 is -X
        sx = math.sin(th)
        cz = math.cos(th)
        ring = []
        for r, y in profile_ry:
            ring.append(bm.verts.new((sx * r, y, RING_CENTER_Z + cz * r)))
        rings.append(ring)

    n_rings = len(rings)
    loop_count = n_rings if full_circle else n_rings - 1
    for i in range(loop_count):
        ni = (i + 1) % n_rings
        u0 = (i / segments) * u_repeats
        u1 = ((i + 1) / segments) * u_repeats
        r0, r1 = rings[i], rings[ni]
        for j in range(m):
            nj = (j + 1) % m
            v0 = arc_v[j] / total_v
            v1 = (arc_v[nj] if nj > 0 else total_v) / total_v
            face = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            face.loops[0][uv_layer].uv = (u0, v0)
            face.loops[1][uv_layer].uv = (u0, v1)
            face.loops[2][uv_layer].uv = (u1, v1)
            face.loops[3][uv_layer].uv = (u1, v0)

    if closed_ends and not full_circle:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f1 = bm.faces.new(rings[-1])
        for f in (f0, f1):
            for l in f.loops:
                l[uv_layer].uv = (0.5, 0.5)

    return finalize_part(name, bm, mat_idx, materials, smooth_deg=20.0, box_uv_scale=None)


def build_dais_and_bollards(mats: list[bpy.types.Material]) -> list[bpy.types.Object]:
    objs = []
    # 1. Sandstone tiered dais (within 7.30m x 4.55m, front edge at Y=-2.28m meeting Approach step)
    bm_stone = bmesh.new()
    # Lower main platform: Z = 0.0..0.28, X in [-3.65, 3.65], Y in [-2.28, 2.22]
    # Built as 3 segmented ashlar slabs so expansion channels show real shadow relief!
    bm_add_box(bm_stone, (0.0, -0.03, 0.14), (7.28, 4.48, 0.28), bevel=0.025, taper_top=(0.985, 0.985))
    # Front approach threshold step: Z = 0.28..0.40, X in [-1.85, 1.85], Y in [-2.05, -1.62]
    bm_add_box(bm_stone, (0.0, -1.83, 0.34), (3.60, 0.44, 0.12), bevel=0.018)
    # Upper stepped dais: Z = 0.28..0.52, X in [-3.10, 3.10], Y in [-1.62, 1.62]
    bm_add_box(bm_stone, (0.0, 0.0, 0.40), (6.16, 3.24, 0.24), bevel=0.022, taper_top=(0.988, 0.988))
    # Center walkway stone threshold pad under console & ring
    bm_add_box(bm_stone, (0.0, -0.02, 0.535), (2.40, 3.06, 0.03), bevel=0.010)
    # Side masonry wing plinths supporting the cradles
    for sx in (-1.0, 1.0):
        bm_add_box(bm_stone, (sx * 2.18, 0.0, 0.55), (1.42, 2.35, 0.06), bevel=0.014)

    # 4 Corner stone bollard bases
    bollard_xy = [(-3.18, -1.78), (3.18, -1.78), (-3.18, 1.78), (3.18, 1.78)]
    for bx, by in bollard_xy:
        bm_add_prism(bm_stone, (bx, by, 0.54), rx=0.34, ry=0.34, height=0.52, sides=8, bevel=0.018, taper_top=0.88)

    objs.append(finalize_part("Dais_Stone", bm_stone, 0, mats, smooth_deg=35.0, box_uv_scale=1.6))

    # 2. Dark steel dais corner anchor plates, floor trench grates, bollard caps
    bm_steel = bmesh.new()
    bm_alloy = bmesh.new()
    bm_glow = bmesh.new()

    # Corner anchor shoes on lower dais
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bm_add_box(bm_steel, (sx * 3.45, sy * 2.08, 0.15), (0.36, 0.36, 0.30), bevel=0.015)
            bm_add_box(bm_alloy, (sx * 3.45, sy * 2.08, 0.31), (0.24, 0.24, 0.03), bevel=0.008)

    # Recessed industrial steel grate floor plates in center of upper dais (inside ring throat & front apron)
    bm_add_box(bm_steel, (0.0, 0.0, 0.535), (1.88, 1.32, 0.04), bevel=0.010)
    for gx in (-0.65, -0.32, 0.0, 0.32, 0.65):
        bm_add_box(bm_alloy, (gx, 0.0, 0.558), (0.08, 1.18, 0.012), bevel=0.004)

    # 4 Bollard armored emitter caps + alloy collars + vertical cyan light slits
    for bx, by in bollard_xy:
        sgn_y = -1.0 if by < 0 else 1.0
        sgn_x = -1.0 if bx < 0 else 1.0
        bm_add_prism(bm_alloy, (bx, by, 0.83), rx=0.31, ry=0.31, height=0.06, sides=8, bevel=0.008)
        bm_add_prism(bm_steel, (bx, by, 1.01), rx=0.27, ry=0.27, height=0.30, sides=8, bevel=0.015, taper_top=0.84)
        bm_add_prism(bm_alloy, (bx, by, 1.18), rx=0.18, ry=0.18, height=0.04, sides=8, bevel=0.006)
        # Vertical cyan status slit facing plaza / outer corner
        bm_add_box(bm_glow, (bx + sgn_x * 0.06, by + sgn_y * 0.225, 1.01), (0.055, 0.03, 0.22), bevel=0.004)
        bm_add_box(bm_glow, (bx + sgn_x * 0.225, by + sgn_y * 0.06, 1.01), (0.03, 0.055, 0.22), bevel=0.004)

    objs.append(finalize_part("Dais_Steel", bm_steel, 1, mats, smooth_deg=35.0, box_uv_scale=1.2))
    objs.append(finalize_part("Dais_Alloy", bm_alloy, 2, mats, smooth_deg=35.0, box_uv_scale=0.9))
    objs.append(finalize_part("Dais_Glow", bm_glow, 3, mats, smooth_deg=35.0, box_uv_scale=0.5))
    return objs


def build_cradle_and_buttresses(mats: list[bpy.types.Material]) -> list[bpy.types.Object]:
    bm_steel = bmesh.new()
    bm_alloy = bmesh.new()
    bm_glow = bmesh.new()

    # Twin heavy A-frame cradles gripping lower flanks of the ring (Z=0.52..2.30)
    for sx in (-1.0, 1.0):
        # Main base pedestal block under ring flank
        bm_add_box(bm_steel, (sx * 2.08, 0.0, 0.94), (1.10, 1.16, 0.84), bevel=0.025, taper_top=(0.86, 0.88))
        # Upper angled cradle jaw gripping ring between ~132..162 deg
        bm_add_box(bm_steel, (sx * 1.98, 0.0, 1.66), (0.86, 1.02, 0.72), bevel=0.022, taper_top=(0.82, 0.92))
        # Outer sloped A-frame buttress shoulder
        bm_add_box(bm_steel, (sx * 2.52, 0.0, 0.98), (0.48, 1.38, 0.88), bevel=0.020, taper_top=(0.55, 0.80))

        # Front & rear longitudinal buttress spurs bracing the ring against sway
        for sy in (-1.0, 1.0):
            bm_add_box(bm_steel, (sx * 1.92, sy * 0.74, 0.92), (0.52, 0.56, 0.76), bevel=0.018, taper_top=(0.85, 0.55))
            # Alloy locking clamp collar & bolted inspection plate
            bm_add_box(bm_alloy, (sx * 2.04, sy * 0.56, 1.48), (0.64, 0.12, 0.34), bevel=0.010)
            bm_add_box(bm_alloy, (sx * 2.54, sy * 0.42, 0.86), (0.14, 0.32, 0.44), bevel=0.008)
            # Diagonal titanium tension strut from outer dais shoe up to cradle shoulder
            p0 = Vector((sx * 2.78, sy * 0.88, 0.56))
            p1 = Vector((sx * 2.12, sy * 0.46, 1.72))
            bm_add_cylinder_axis(bm_alloy, p0, p1, radius=0.055, sides=12)
            bm_add_box(bm_steel, (p0.x, p0.y, 0.58), (0.24, 0.24, 0.12), bevel=0.010)

        # Louvered radiator vent fins on outer cradle flank
        for vz in (0.76, 0.88, 1.00, 1.12):
            bm_add_box(bm_alloy, (sx * 2.72, 0.0, vz), (0.12, 0.72, 0.045), bevel=0.006)

        # Curved armored power conduit feeding from dais corner trench up into cradle junction
        c_pts = [
            Vector((sx * 3.05, 0.0, 0.54)),
            Vector((sx * 2.95, 0.0, 0.84)),
            Vector((sx * 2.74, 0.0, 1.14)),
            Vector((sx * 2.38, 0.0, 1.32)),
        ]
        bm_add_tube_points(bm_steel, c_pts, radius=0.052, sides=12)
        # Cyan junction indicator ring on cradle face
        bm_add_box(bm_glow, (sx * 2.04, -0.60, 1.48), (0.36, 0.06, 0.055), bevel=0.005)
        bm_add_box(bm_glow, (sx * 2.04, 0.60, 1.48), (0.36, 0.06, 0.055), bevel=0.005)

    # Lower central bridge saddle connecting left & right cradles (behind console, Z=0.52..1.05)
    bm_add_box(bm_steel, (0.0, 0.0, 0.78), (3.10, 0.94, 0.52), bevel=0.024)
    bm_add_box(bm_alloy, (0.0, 0.48, 0.84), (1.40, 0.10, 0.36), bevel=0.010)

    # Rear spine anchor buttresses (Y = +0.55..+1.35) so rear view has strong architectural mass
    for sx in (-0.95, 0.95):
        bm_add_box(bm_steel, (sx, 0.92, 0.98), (0.48, 0.96, 0.92), bevel=0.020, taper_top=(0.82, 0.58))
        bm_add_box(bm_alloy, (sx, 0.44, 1.24), (0.32, 0.16, 0.28), bevel=0.010)
        bm_add_cylinder_axis(bm_alloy, Vector((sx, 1.28, 0.58)), Vector((sx, 0.46, 1.28)), radius=0.05, sides=12)

    return [
        finalize_part("Cradle_Steel", bm_steel, 1, mats, smooth_deg=35.0, box_uv_scale=1.2),
        finalize_part("Cradle_Alloy", bm_alloy, 2, mats, smooth_deg=35.0, box_uv_scale=0.8),
        finalize_part("Cradle_Glow", bm_glow, 3, mats, smooth_deg=35.0, box_uv_scale=0.5),
    ]


def build_ring_assembly(mats: list[bpy.types.Material]) -> list[bpy.types.Object]:
    objs = []

    # Layer A: Primary Structural Steel Chassis (chamfered octagonal section, R=2.24..2.95, Y=-0.42..+0.42)
    chassis_profile = [
        (2.24, -0.26),
        (2.34, -0.39),
        (2.48, -0.42),
        (2.74, -0.42),
        (2.89, -0.32),
        (2.95, -0.20),
        (2.95, 0.20),
        (2.89, 0.32),
        (2.74, 0.42),
        (2.48, 0.42),
        (2.34, 0.39),
        (2.24, 0.26),
    ]
    objs.append(build_swept_ring_layer("Ring_SteelChassis", chassis_profile, 1, mats, segments=96, u_repeats=8.0))

    # Layer A2: Outer structural spine ribs (recessed dorsal rails on front & rear shoulders)
    for sy in (-1.0, 1.0):
        rib_profile = [
            (2.84, sy * 0.22),
            (2.99, sy * 0.24),
            (2.99, sy * 0.34),
            (2.84, sy * 0.36),
        ]
        objs.append(build_swept_ring_layer(f"Ring_SpineRail_{'F' if sy < 0 else 'R'}", rib_profile, 1, mats, segments=96, u_repeats=8.0))

    # Layer B: Inner Brushed Alloy Accelerator Liner (R=2.12..2.26)
    liner_profile = [
        (2.12, -0.20),
        (2.18, -0.29),
        (2.26, -0.29),
        (2.26, 0.29),
        (2.18, 0.29),
        (2.12, 0.20),
    ]
    objs.append(build_swept_ring_layer("Ring_AlloyLiner", liner_profile, 2, mats, segments=96, u_repeats=16.0))

    # Layer B2: 72 Radial Inner Throat Cooling Vanes
    bm_vanes = bmesh.new()
    for k in range(72):
        deg = k * 5.0
        # Leave bottom cradle burial cleanly clear (162..198 deg)
        if 160.0 < deg < 200.0:
            continue
        th = math.radians(deg)
        rot_y = Matrix.Rotation(th, 4, "Y")
        tmp = bmesh.new()
        bm_add_box(tmp, (0.0, 0.0, 2.13), (0.032, 0.36, 0.11), bevel=0.005)
        bmesh.ops.transform(tmp, matrix=Matrix.Translation((0.0, 0.0, RING_CENTER_Z)) @ rot_y, verts=tmp.verts)
        merge_bm(bm_vanes, tmp)
    objs.append(finalize_part("Ring_CoolingVanes", bm_vanes, 2, mats, smooth_deg=35.0, box_uv_scale=0.6))

    # Layer C: Recessed Dual Cyan Energy Conduits (front bezel, rear bezel, and inner throat emitter band)
    for sy, label in ((-1.0, "F"), (1.0, "R")):
        conduit_profile = [
            (2.13, sy * 0.22),
            (2.18, sy * 0.22),
            (2.18, sy * 0.285),
            (2.13, sy * 0.285),
        ]
        objs.append(build_swept_ring_layer(f"Ring_Conduit_{label}", conduit_profile, 3, mats, segments=96, u_repeats=12.0))

    throat_conduit = [
        (2.08, -0.095),
        (2.135, -0.095),
        (2.135, 0.095),
        (2.08, 0.095),
    ]
    objs.append(build_swept_ring_layer("Ring_Conduit_Throat", throat_conduit, 3, mats, segments=96, u_repeats=16.0))

    # Layer D: 7 Mechanical Field-Lock Stabilizer Clamps around arch (0, ±45, ±90, ±135 deg)
    # Plus dorsal telemetry crest at 0 deg reaching Z=6.70m
    bm_c_steel = bmesh.new()
    bm_c_alloy = bmesh.new()
    bm_c_glow = bmesh.new()

    clamp_angles = (0.0, 45.0, 90.0, 135.0, 225.0, 270.0, 315.0)
    for deg in clamp_angles:
        th = math.radians(deg)
        xf = Matrix.Translation((0.0, 0.0, RING_CENTER_Z)) @ Matrix.Rotation(th, 4, "Y")

        def add_local(dst, fn, *args, **kwargs):
            tmp = bmesh.new()
            fn(tmp, *args, **kwargs)
            bmesh.ops.transform(tmp, matrix=xf, verts=tmp.verts)
            merge_bm(dst, tmp)

        # Armored beveled dark-steel outer shroud straddling the ring (R = 2.07..3.03)
        add_local(bm_c_steel, bm_add_box, (0.0, 0.0, 2.58), (0.64, 0.98, 0.92), bevel=0.025, taper_top=(0.86, 0.90))
        # Outer cap rib
        add_local(bm_c_steel, bm_add_box, (0.0, 0.0, 3.01), (0.44, 0.72, 0.14), bevel=0.015, taper_top=(0.82, 0.85))
        if abs(deg) < 1e-3:
            # Dorsal crown telemetry crest: top reaches 3.65 + 3.05 = 6.70 m exact!
            add_local(bm_c_steel, bm_add_box, (0.0, 0.0, 3.00), (0.20, 0.56, 0.10), bevel=0.012, taper_top=(0.70, 0.80))
            add_local(bm_c_alloy, bm_add_box, (0.0, -0.25, 3.01), (0.12, 0.06, 0.08), bevel=0.005)

        # Twin brushed-alloy mechanical clamping jaws on front & rear shoulders + radiator fins
        for sy in (-1.0, 1.0):
            add_local(bm_c_alloy, bm_add_box, (0.0, sy * 0.48, 2.56), (0.50, 0.10, 0.68), bevel=0.010)
            # 4 hex fasteners per clamp face
            for bx in (-0.17, 0.17):
                for bz in (2.32, 2.80):
                    add_local(bm_c_alloy, bm_add_prism, (bx, sy * 0.54, bz), rx=0.032, ry=0.032, height=0.035, sides=6, bevel=0.004)
            # Side radiator fins on clamp flanks
            for tx in (-0.34, 0.34):
                for rz in (2.42, 2.54, 2.66, 2.78):
                    add_local(bm_c_alloy, bm_add_box, (tx, sy * 0.18, rz), (0.08, 0.24, 0.045), bevel=0.005)

        # Recessed inward-pointing cyan emitter core inside ring throat
        add_local(bm_c_steel, bm_add_box, (0.0, 0.0, 2.11), (0.44, 0.62, 0.14), bevel=0.012)
        add_local(bm_c_glow, bm_add_box, (0.0, 0.0, 2.04), (0.34, 0.36, 0.045), bevel=0.004)
        # Small outer flank telemetry strip
        add_local(bm_c_glow, bm_add_box, (0.0, -0.52, 2.56), (0.28, 0.03, 0.045), bevel=0.004)
        add_local(bm_c_glow, bm_add_box, (0.0, 0.52, 2.56), (0.28, 0.03, 0.045), bevel=0.004)

    objs.append(finalize_part("RingClamps_Steel", bm_c_steel, 1, mats, smooth_deg=35.0, box_uv_scale=1.1))
    objs.append(finalize_part("RingClamps_Alloy", bm_c_alloy, 2, mats, smooth_deg=35.0, box_uv_scale=0.7))
    objs.append(finalize_part("RingClamps_Glow", bm_c_glow, 3, mats, smooth_deg=35.0, box_uv_scale=0.5))
    return objs


def build_lattice_console(mats: list[bpy.types.Material]) -> list[bpy.types.Object]:
    """Build the ergonomic Lattice Jack terminal console on the front dais (-Y), keeping aperture open."""
    bm_steel = bmesh.new()
    bm_alloy = bmesh.new()
    bm_glow = bmesh.new()

    # Console pedestal base bolted onto upper dais at Y = -1.06m (front edge ~ -1.36m, top Z = 1.42m)
    bm_add_box(bm_steel, (0.0, -1.06, 0.57), (1.16, 0.68, 0.10), bevel=0.015)
    bm_add_box(bm_alloy, (0.0, -1.06, 0.635), (1.02, 0.56, 0.03), bevel=0.008)

    # Tapered pedestal column (Z = 0.65..1.10)
    bm_add_box(bm_steel, (0.0, -1.04, 0.875), (0.84, 0.44, 0.45), bevel=0.020, taper_top=(0.94, 0.92))
    # Front maintenance louver panel on pedestal
    for lz in (0.74, 0.82, 0.90, 0.98):
        bm_add_box(bm_alloy, (0.0, -1.26, lz), (0.56, 0.03, 0.032), bevel=0.004)

    # Flanking brushed-alloy protective bumper rails (left & right of console head)
    for sx in (-1.0, 1.0):
        rail_pts = [
            Vector((sx * 0.50, -0.92, 0.66)),
            Vector((sx * 0.54, -1.16, 0.86)),
            Vector((sx * 0.54, -1.32, 1.18)),
            Vector((sx * 0.50, -1.12, 1.38)),
            Vector((sx * 0.46, -0.88, 1.24)),
        ]
        bm_add_tube_points(bm_alloy, rail_pts, radius=0.028, sides=10)

    # Side neural-link jack port socket on viewer's left (-X)
    bm_add_box(bm_steel, (-0.47, -1.06, 1.00), (0.10, 0.18, 0.18), bevel=0.010)
    bm_add_box(bm_alloy, (-0.525, -1.06, 1.00), (0.03, 0.11, 0.11), bevel=0.006)
    bm_add_box(bm_glow, (-0.542, -1.06, 1.00), (0.015, 0.065, 0.065), bevel=0.003)

    # Twin curved armored umbilical cables linking console rear to lower ring manifold
    for sx in (-0.24, 0.24):
        umb_pts = [
            Vector((sx, -0.84, 0.96)),
            Vector((sx, -0.64, 0.84)),
            Vector((sx, -0.44, 0.78)),
            Vector((sx, -0.28, 0.88)),
        ]
        bm_add_tube_points(bm_steel, umb_pts, radius=0.044, sides=12)
        bm_add_box(bm_alloy, (sx, -0.82, 0.96), (0.12, 0.06, 0.12), bevel=0.008)

    # Console angled head housing + sun-visor hood (tilted -38 deg around X so front -Y tilts UPWARD toward +Z)
    tilt_rad = math.radians(-38.0)
    head_center = Vector((0.0, -1.06, 1.26))
    head_xf = Matrix.Translation(head_center) @ Matrix.Rotation(tilt_rad, 4, "X")

    def add_head(dst, fn, *args, **kwargs):
        tmp = bmesh.new()
        fn(tmp, *args, **kwargs)
        bmesh.ops.transform(tmp, matrix=head_xf, verts=tmp.verts)
        merge_bm(dst, tmp)

    # Main monitor bezel chassis (local -Y is front screen face, local +Z is top edge)
    add_head(bm_steel, bm_add_box, (0.0, 0.0, 0.0), (0.94, 0.26, 0.56), bevel=0.020)
    # Sun-visor overhang hood shielding top and upper flanks from desert sun glare
    add_head(bm_steel, bm_add_box, (0.0, -0.14, 0.265), (0.96, 0.14, 0.05), bevel=0.010)
    for sx in (-1.0, 1.0):
        add_head(bm_steel, bm_add_box, (sx * 0.455, -0.11, 0.08), (0.05, 0.08, 0.38), bevel=0.008)
    # Lower keyboard / tactile control lip with glowing cyan strip
    add_head(bm_alloy, bm_add_box, (0.0, -0.15, -0.24), (0.86, 0.12, 0.06), bevel=0.008)
    add_head(bm_glow, bm_add_box, (0.0, -0.19, -0.215), (0.64, 0.03, 0.025), bevel=0.003)

    # Console screen quad (material slot 4: Lattice_ConsoleScreen)
    # Width 0.78m, height 0.40m, seated cleanly at local Y = -0.132m (no z-fighting with bezel)
    bm_screen = bmesh.new()
    uv_layer = bm_screen.loops.layers.uv.verify()
    sw, sh = 0.39, 0.20
    sy = -0.134
    sz_off = 0.025
    # Looking from -Y toward +Y: -X is left (U=0), +X is right (U=1); -Z is bottom (V=0), +Z is top (V=1)
    v_bl = bm_screen.verts.new(head_xf @ Vector((-sw, sy, -sh + sz_off)))
    v_br = bm_screen.verts.new(head_xf @ Vector((sw, sy, -sh + sz_off)))
    v_tr = bm_screen.verts.new(head_xf @ Vector((sw, sy, sh + sz_off)))
    v_tl = bm_screen.verts.new(head_xf @ Vector((-sw, sy, sh + sz_off)))
    face = bm_screen.faces.new((v_bl, v_br, v_tr, v_tl))
    face.loops[0][uv_layer].uv = (0.0, 0.0)
    face.loops[1][uv_layer].uv = (1.0, 0.0)
    face.loops[2][uv_layer].uv = (1.0, 1.0)
    face.loops[3][uv_layer].uv = (0.0, 1.0)

    return [
        finalize_part("Console_Steel", bm_steel, 1, mats, smooth_deg=35.0, box_uv_scale=0.9),
        finalize_part("Console_Alloy", bm_alloy, 2, mats, smooth_deg=35.0, box_uv_scale=0.7),
        finalize_part("Console_Glow", bm_glow, 3, mats, smooth_deg=35.0, box_uv_scale=0.4),
        finalize_part("Console_Screen", bm_screen, 4, mats, smooth_deg=35.0, box_uv_scale=None),
    ]


def join_and_validate(parts: list[bpy.types.Object], mats: list[bpy.types.Material]) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    hero = bpy.context.view_layer.objects.active
    hero.name = "SM_LatticeGate"
    hero.data.name = "SM_LatticeGate"

    # Ground bottom to exact Z=0 and center X/Y
    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ v.co for v in hero.data.vertices]
    min_z = min(p.z for p in pts)
    max_z = max(p.z for p in pts)
    height = max_z - min_z
    scale = TOTAL_HEIGHT_TARGET / height
    for v in hero.data.vertices:
        v.co.x *= scale
        v.co.y *= scale
        v.co.z = (v.co.z - min_z) * scale

    hero.location = (0.0, 0.0, 0.0)
    hero.rotation_euler = (0.0, 0.0, 0.0)
    hero.scale = (1.0, 1.0, 1.0)
    hero.data.update()

    # Validate hygiene
    n_verts = len(hero.data.vertices)
    n_polys = len(hero.data.polygons)
    n_tris = sum(max(1, len(p.vertices) - 2) for p in hero.data.polygons)
    for v in hero.data.vertices:
        if any(math.isnan(c) or math.isinf(c) for c in v.co):
            raise RuntimeError("NaN/Inf vertex coordinate detected")
    if not hero.data.uv_layers:
        raise RuntimeError("Missing UV layer on SM_LatticeGate")
    slot_names = [m.name if m else None for m in hero.data.materials]
    if tuple(slot_names) != SLOT_NAMES:
        raise RuntimeError(f"Unexpected material slots: {slot_names}")

    xs = [v.co.x for v in hero.data.vertices]
    ys = [v.co.y for v in hero.data.vertices]
    zs = [v.co.z for v in hero.data.vertices]
    print(
        f"BUILT SM_LatticeGate: verts={n_verts} polys={n_polys} tris={n_tris} "
        f"bounds=([{min(xs):.3f}..{max(xs):.3f}], [{min(ys):.3f}..{max(ys):.3f}], [{min(zs):.3f}..{max(zs):.3f}]) "
        f"slots={slot_names}"
    )
    return hero


def render_previews(preview_dir: Path) -> None:
    preview_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -1.65

    # Warm desert world sky + sunlit directional key matching Ashfall plaza
    world = bpy.data.worlds.new("WardDesertSky")
    scene.world = world
    world.use_nodes = True
    wt = world.node_tree
    wt.nodes.clear()
    wout = wt.nodes.new("ShaderNodeOutputWorld")
    bg = wt.nodes.new("ShaderNodeBackground")
    sky = wt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_elevation = math.radians(32.0)
    sky.sun_rotation = math.radians(225.0)
    sky.air_density = 1.3
    bg.inputs["Strength"].default_value = 0.75
    wt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    # Explicit sunlit directional key so Cycles previews match outdoor Ward sunlight
    sun_data = bpy.data.lights.new("WardSun", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.94, 0.84)
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("WardSun", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(52.0), math.radians(12.0), math.radians(-38.0)), "XYZ")
    scene.collection.objects.link(sun_obj)

    # Warm sandstone ground plane around dais
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=4, y_segments=4, size=24.0)
    g_mesh = bpy.data.meshes.new("PreviewGround")
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    g_obj = bpy.data.objects.new("PreviewGround", g_mesh)
    scene.collection.objects.link(g_obj)
    g_mat = bpy.data.materials.new("PreviewSandstone")
    g_mat.use_nodes = True
    bsdf = g_mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.48, 0.39, 0.28, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    g_obj.data.materials.append(g_mat)

    # Subtle cyan console accent light
    lt_data = bpy.data.lights.new("ConsoleFill", type="POINT")
    lt_data.energy = 120.0
    lt_data.color = (0.18, 0.88, 1.0)
    lt_data.shadow_soft_size = 0.3
    lt_obj = bpy.data.objects.new("ConsoleFill", lt_data)
    lt_obj.location = (0.0, -1.45, 1.45)
    scene.collection.objects.link(lt_obj)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 34.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    shots = [
        ("01_front.png", Vector((0.0, -12.6, 2.55)), Vector((0.0, 0.0, 3.20)), 32.0),
        ("02_three_quarter.png", Vector((-8.6, -9.4, 3.10)), Vector((0.0, 0.0, 3.20)), 34.0),
        ("03_console_closeup.png", Vector((-0.55, -2.55, 1.82)), Vector((0.0, -1.02, 1.22)), 42.0),
        ("04_rear_three_quarter.png", Vector((8.2, 8.8, 3.25)), Vector((0.0, 0.0, 3.15)), 34.0),
    ]
    for fname, eye, tgt, lens in shots:
        cam_data.lens = lens
        cam_obj.location = eye
        direction = tgt - eye
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(preview_dir / fname)
        bpy.ops.render.render(write_still=True)
        print(f"rendered {preview_dir / fname}")

    # Clean temporary preview scene objects before exit (keep SM_LatticeGate untouched if saved earlier)
    bpy.data.objects.remove(g_obj, do_unlink=True)
    bpy.data.objects.remove(sun_obj, do_unlink=True)
    bpy.data.objects.remove(lt_obj, do_unlink=True)
    bpy.data.objects.remove(cam_obj, do_unlink=True)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--render-previews", action="store_true")
    ap.add_argument("--preview-dir", type=Path, default=DEFAULT_PREVIEW_DIR)
    return ap.parse_args(argv)


def main() -> None:
    args = parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()
    mat_map = create_materials()
    mats = [mat_map[name] for name in SLOT_NAMES]

    parts = []
    parts.extend(build_dais_and_bollards(mats))
    parts.extend(build_cradle_and_buttresses(mats))
    parts.extend(build_ring_assembly(mats))
    parts.extend(build_lattice_console(mats))
    hero = join_and_validate(parts, mats)

    # Save clean .blend with full PBR node trees
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    if args.render_previews:
        render_previews(args.preview_dir)

    # Strip image textures in-memory after saving .blend & rendering so the GLB stays light
    # while still exporting all 5 named material slots for Unreal Interchange.
    for mat in mats:
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf_n = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf_n.outputs["BSDF"], out_n.inputs["Surface"])

    # Export triangulated GLB (so tangents & 5 material slots export cleanly)
    tri_mod = hero.modifiers.new(name="TriangulateForExport", type="TRIANGULATE")
    tri_mod.quad_method = "BEAUTY"
    tri_mod.ngon_method = "BEAUTY"
    tri_mod.keep_custom_normals = True
    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_tangents=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )
    hero.modifiers.remove(tri_mod)
    print(f"exported {GLB_PATH} ({GLB_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
