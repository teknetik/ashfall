"""Headless Blender 5.2 procedural mesh kit for Ashfall Ward-edge & Outer Berms terrain dressing.

Outputs multi-material GLBs with vertex colors (`COLOR_0`) under
unreal/Ashfall/SourceArt/Environment/TerrainDress/:

  Ward Edge & Path/Road Dressing (10 meshes):
    - SM_TD_EarthMound_Wide.glb
    - SM_TD_EarthMound_Long.glb
    - SM_TD_CrackedApronSlab.glb
    - SM_TD_YardDrainTrench.glb
    - SM_TD_CurbStone_Seg.glb
    - SM_TD_GradedPath_Strip.glb
    - SM_TD_FlagstoneCluster.glb
    - SM_TD_GardenTerraceBed.glb
    - SM_TD_IrrigationRunnel.glb
    - SM_TD_RubbleGravelPile.glb

  Outer Berms Landforms & Rocks (9 meshes):
    - SM_TD_BermsHill_Broad.glb
    - SM_TD_BermsRidge_Strata.glb
    - SM_TD_BermsMesa_Cap.glb
    - SM_TD_Boulder_Large_A.glb
    - SM_TD_Boulder_Large_B.glb
    - SM_TD_Rock_Med_A.glb
    - SM_TD_Rock_Med_B.glb
    - SM_TD_ScreeCluster.glb
    - SM_TD_WashCobbles.glb

  Static Desert & Garden Foliage (7 meshes):
    - SM_TD_BunchGrass_A.glb
    - SM_TD_BunchGrass_B.glb
    - SM_TD_DesertScrub_A.glb
    - SM_TD_DesertScrub_B.glb
    - SM_TD_AgaveCluster.glb
    - SM_TD_DryThornBush.glb
    - SM_TD_GardenHerbCluster.glb

Run under Blender resource cap:
  ~/.local/state/ward-programme/blender.sh unreal/Ashfall/Tools/build_terrain_assets.py
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = REPO_ROOT / "unreal" / "Ashfall" / "SourceArt" / "Environment" / "TerrainDress"

SLOT_SPECS = (
    "TD_SandstoneRock",
    "TD_CompactedEarth",
    "TD_GardenSoil",
    "TD_WeatheredCurb",
    "TD_GradedPath",
    "TD_Foliage_Dry",
    "TD_Foliage_Scrub",
    "TD_Foliage_Garden",
)

(
    S_ROCK,
    S_EARTH,
    S_SOIL,
    S_CURB,
    S_PATH,
    S_FOL_DRY,
    S_FOL_SCRUB,
    S_FOL_GARDEN,
) = range(len(SLOT_SPECS))


# ---------------------------------------------------------------------------
# Pure math / deterministic noise helpers


def _hash2(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0x1000000)


def _vnoise2(x: float, y: float, seed: int) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash2(ix, iy, seed)
    b = _hash2(ix + 1, iy, seed)
    c = _hash2(ix, iy + 1, seed)
    d = _hash2(ix + 1, iy + 1, seed)
    return (a * (1.0 - ux) + b * ux) * (1.0 - uy) + (c * (1.0 - ux) + d * ux) * uy


def fbm2(x: float, y: float, seed: int, octaves: int = 4) -> float:
    val = 0.0
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        val += amp * _vnoise2(x * freq, y * freq, seed + i * 79)
        norm += amp
        amp *= 0.5
        freq *= 2.03
    return val / max(1e-6, norm)


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# Blender scene / mesh utilities


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_materials() -> list[bpy.types.Material]:
    mats = []
    for name in SLOT_SPECS:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        mats.append(mat)
    return mats


def merge_bm(dst: bmesh.types.BMesh, src: bmesh.types.BMesh) -> None:
    me = bpy.data.meshes.new("_tmp_td_merge")
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


def set_bm_vertex_color(bm: bmesh.types.BMesh, fn) -> None:
    """Assign linear/byte RGBA per loop using callback fn(co, normal) -> (r, g, b, a)."""
    col_layer = bm.loops.layers.color.get("Col")
    if col_layer is None:
        col_layer = bm.loops.layers.color.new("Col")
    for face in bm.faces:
        n = face.normal
        for loop in face.loops:
            rgba = fn(loop.vert.co, n)
            loop[col_layer] = (
                max(0.0, min(1.0, float(rgba[0]))),
                max(0.0, min(1.0, float(rgba[1]))),
                max(0.0, min(1.0, float(rgba[2]))),
                max(0.0, min(1.0, float(rgba[3]))),
            )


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


def finalize_mesh_obj(
    name: str,
    parts: list[tuple[int, bmesh.types.BMesh, float]],
    mats: list[bpy.types.Material],
    smooth_deg: float = 55.0,
) -> bpy.types.Object:
    combined = bmesh.new()
    # Ensure color layer and UV layer exist on combined before merge
    combined.loops.layers.uv.verify()
    combined.loops.layers.color.new("Col")
    for mat_idx, bm, tile_m in parts:
        if len(bm.faces) == 0:
            bm.free()
            continue
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if tile_m > 0.0:
            box_uv(bm, tile_m)
        else:
            bm.loops.layers.uv.verify()
        if bm.loops.layers.color.get("Col") is None:
            set_bm_vertex_color(bm, lambda _co, _n: (1.0, 1.0, 0.25, 1.0))
        for f in bm.faces:
            f.material_index = mat_idx
            f.smooth = True
        merge_bm(combined, bm)

    mesh = bpy.data.meshes.new(name)
    combined.to_mesh(mesh)
    combined.free()
    for m in mats:
        mesh.materials.append(m)

    # Ensure active color attribute is set properly for Blender 5.2 glTF exporter
    if mesh.color_attributes:
        mesh.color_attributes.active_color = mesh.color_attributes[0]
        mesh.color_attributes.render_color_index = 0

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
        export_vertex_color="ACTIVE",
        export_materials="EXPORT",
    )
    obj.modifiers.remove(tri)
    print(f"exported {out_path.name} ({out_path.stat().st_size} bytes)")


# ---------------------------------------------------------------------------
# Procedural shape generators


def make_height_grid_mound(
    nx: int,
    ny: int,
    size_x: float,
    size_y: float,
    height_fn,
    skirt_z: float,
    vc_z_low: float,
    vc_z_high: float,
) -> bmesh.types.BMesh:
    """Build a triangulated sculpted terrain/mound patch with buried perimeter skirt and RVT vertex colors."""
    bm = bmesh.new()
    verts = []
    for j in range(ny + 1):
        v = j / ny
        y = (v - 0.5) * size_y
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = (u - 0.5) * size_x
            # Radial/box edge falloff to 0 at perimeter, dropping to skirt_z on outer ring
            ex = abs(u * 2.0 - 1.0)
            ey = abs(v * 2.0 - 1.0)
            edge_dist = max(ex, ey)
            falloff = 1.0 - smoothstep(0.55, 0.96, edge_dist)
            z = height_fn(x, y, u, v, falloff)
            if i == 0 or i == nx or j == 0 or j == ny:
                z = skirt_z
            elif edge_dist > 0.92:
                z = z * 0.3 + skirt_z * 0.7
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    for j in range(ny):
        for i in range(nx):
            v00 = verts[j][i]
            v10 = verts[j][i + 1]
            v11 = verts[j + 1][i + 1]
            v01 = verts[j + 1][i]
            bm.faces.new((v00, v10, v11, v01))

    # Close underside at skirt_z so mounds/hills are watertight solid manifolds (never hollow single-sided shells)
    ring = (
        [verts[0][i] for i in range(nx)]
        + [verts[j][nx] for j in range(ny)]
        + [verts[ny][i] for i in range(nx, 0, -1)]
        + [verts[j][0] for j in range(ny, 0, -1)]
    )
    v_bot = bm.verts.new((0.0, 0.0, skirt_z))
    n_ring = len(ring)
    for k in range(n_ring):
        bm.faces.new((ring[(k + 1) % n_ring], ring[k], v_bot))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    set_bm_vertex_color(
        bm,
        lambda co, n: (
            smoothstep(vc_z_low, vc_z_high, co.z),
            0.65 + 0.35 * max(0.0, n.z),
            0.35 + 0.30 * (1.0 - smoothstep(vc_z_low, vc_z_high, co.z)),
            1.0,
        ),
    )
    return bm


def add_sculpted_rock(
    bm: bmesh.types.BMesh,
    center,
    radii,
    seed: int,
    subdiv: int = 3,
    strata_freq: float = 2.6,
    strata_amp: float = 0.14,
    flat_top: bool = False,
    skirt_drop: float = -0.35,
) -> None:
    """Create a faceted stratified sandstone boulder/rock/mesa in bm."""
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=1.0)
    rx, ry, rz = radii
    rng = random.Random(seed)
    # Random shear/plane cuts for crisp sandstone facets
    cut_planes = []
    for _ in range(5):
        nx = rng.uniform(-1.0, 1.0)
        ny = rng.uniform(-1.0, 1.0)
        nz = rng.uniform(0.15, 0.95)
        n = Vector((nx, ny, nz)).normalized()
        cut_planes.append((n, rng.uniform(0.62, 0.88)))

    for v in tmp.verts:
        p = v.co.copy()
        n1 = fbm2(p.x * 1.8 + p.z * 0.7, p.y * 1.8 - p.z * 0.5, seed, octaves=4)
        n2 = fbm2(p.x * 4.2 + 7.1, p.y * 4.2 + p.z * 3.1, seed + 19, octaves=3)
        # Flatten top for mesa/shelf feel
        if flat_top and p.z > 0.42:
            p.z = 0.42 + (p.z - 0.42) * 0.18
        # Planar chipping along facets
        for pn, dist in cut_planes:
            d = p.dot(pn)
            if d > dist:
                p -= pn * (d - dist) * 0.72
        # Horizontal strata steps
        strata = math.sin(p.z * strata_freq * math.pi) * strata_amp
        disp = 0.78 + 0.38 * n1 + 0.14 * n2 + strata
        v.co = Vector((p.x * rx * disp, p.y * ry * disp, p.z * rz * disp))
        # Sink underside into ground skirt
        if v.co.z < -rz * 0.15:
            v.co.z = min(v.co.z, skirt_drop)
        v.co += Vector(center)

    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    set_bm_vertex_color(
        tmp,
        lambda co, n: (
            smoothstep(center[2] + skirt_drop * 0.55, center[2] + rz * 0.08, co.z),
            0.55 + 0.45 * smoothstep(-0.2, 0.9, n.z),
            0.25 + 0.55 * max(0.0, n.z),
            1.0,
        ),
    )
    merge_bm(bm, tmp)


def add_box(bm: bmesh.types.BMesh, center, size, bevel: float = 0.02, rot_euler=(0.0, 0.0, 0.0)) -> None:
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size
    for v in tmp.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if bevel > 0.0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=min(bevel, min(sx, sy, sz) * 0.25),
            segments=1,
            affect="EDGES",
            clamp_overlap=True,
        )
    if any(abs(a) > 1e-5 for a in rot_euler):
        bmesh.ops.rotate(tmp, verts=tmp.verts, matrix=Euler(rot_euler, "XYZ").to_matrix())
    bmesh.ops.translate(tmp, vec=Vector(center), verts=tmp.verts)
    merge_bm(bm, tmp)


def add_quad_frond(
    bm: bmesh.types.BMesh,
    base_pos,
    yaw_rad: float,
    tilt_rad: float,
    width: float,
    height: float,
    arch: float,
    uv_rect: tuple[float, float, float, float],
    segs_v: int = 4,
    vc_season: float = 0.25,
    vc_jitter: float = 0.5,
) -> None:
    """Create a curved, slightly V-folded botanical frond mapped to an atlas quadrant (u0, v0, u1, v1)."""
    u0, v0, u1, v1 = uv_rect
    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")

    rot_z = Matrix.Rotation(yaw_rad, 3, "Z")
    rows = []
    for j in range(segs_v + 1):
        t = j / segs_v
        local_y = math.sin(t * tilt_rad) * height * 0.85 + (t * t) * arch
        local_z = math.cos(t * tilt_rad * 0.65) * height * t
        # Slight upward arch near base, droop near tip
        local_z = height * t * math.cos(tilt_rad * 0.45) - (t * t) * arch * 0.45
        hw = width * 0.5 * (1.0 - 0.15 * t)
        v_left = Vector((-hw, local_y, local_z + 0.03 * width))
        v_mid = Vector((0.0, local_y, local_z))
        v_right = Vector((hw, local_y, local_z + 0.03 * width))
        row_v = []
        for p in (v_left, v_mid, v_right):
            wp = rot_z @ p + Vector(base_pos)
            row_v.append((bm.verts.new(wp), t))
        rows.append(row_v)

    u_vals = (u0, 0.5 * (u0 + u1), u1)
    for j in range(segs_v):
        for i in range(2):
            v00, t0 = rows[j][i]
            v10, _ = rows[j][i + 1]
            v11, t1 = rows[j + 1][i + 1]
            v01, _ = rows[j + 1][i]
            face = bm.faces.new((v00, v10, v11, v01))
            uvs = (
                (u_vals[i], v0 + (v1 - v0) * t0),
                (u_vals[i + 1], v0 + (v1 - v0) * t0),
                (u_vals[i + 1], v0 + (v1 - v0) * t1),
                (u_vals[i], v0 + (v1 - v0) * t1),
            )
            ts = (t0, t0, t1, t1)
            for loop, uv_c, tv in zip(face.loops, uvs, ts):
                loop[uv_layer].uv = uv_c
                # Canopy vertex color convention: R=season, G=jitter, B=tip dryness, A=crown AO
                loop[col_layer] = (
                    vc_season,
                    vc_jitter,
                    0.15 + 0.55 * tv,
                    0.48 + 0.52 * tv,
                )


# ---------------------------------------------------------------------------
# Ward Edge & Path/Road Dressing (10 meshes)


def build_earth_mound_wide(mats):
    def h(x, y, u, v, falloff):
        n = fbm2(x * 0.45 + 3.1, y * 0.45 + 7.4, 3101, octaves=4)
        ridge = math.sin(x * 0.65 + n * 2.2) * 0.04
        return (0.12 + 0.22 * n + ridge) * falloff

    bm = make_height_grid_mound(28, 22, 7.6, 5.2, h, skirt_z=-0.24, vc_z_low=-0.06, vc_z_high=0.10)
    obj = finalize_mesh_obj("SM_TD_EarthMound_Wide", [(S_EARTH, bm, 3.0)], mats, smooth_deg=65.0)
    export_glb(obj, OUT_DIR / "SM_TD_EarthMound_Wide.glb")


def build_earth_mound_long(mats):
    def h(x, y, u, v, falloff):
        n = fbm2(x * 0.35 + 11.2, y * 0.55 + 2.7, 3102, octaves=4)
        # Asymmetric bank biased toward +Y side (against perimeter walls)
        asym = 0.65 + 0.55 * smoothstep(0.15, 0.75, v)
        return (0.22 + 0.38 * n) * asym * falloff

    bm = make_height_grid_mound(34, 16, 9.6, 3.2, h, skirt_z=-0.26, vc_z_low=-0.08, vc_z_high=0.12)
    obj = finalize_mesh_obj("SM_TD_EarthMound_Long", [(S_EARTH, bm, 3.0)], mats, smooth_deg=65.0)
    export_glb(obj, OUT_DIR / "SM_TD_EarthMound_Long.glb")


def build_cracked_apron_slab(mats):
    bm = bmesh.new()
    # Slightly tilted irregular weathered concrete slab with buried perimeter skirt
    nx, ny = 14, 12
    verts = []
    for j in range(ny + 1):
        v = j / ny
        y = (v - 0.5) * 3.2
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = (u - 0.5) * 4.2
            chip = fbm2(x * 1.4, y * 1.4, 3103, octaves=3)
            edge = max(abs(u * 2.0 - 1.0), abs(v * 2.0 - 1.0))
            if i in (0, nx) or j in (0, ny):
                z = -0.08
                x += (chip - 0.5) * 0.25
                y += (chip - 0.5) * 0.22
            elif edge > 0.85:
                z = 0.03 * (1.0 - smoothstep(0.85, 1.0, edge)) - 0.02
            else:
                z = 0.055 + (chip - 0.5) * 0.03 + x * 0.008
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    ring = (
        [verts[0][i] for i in range(nx)]
        + [verts[j][nx] for j in range(ny)]
        + [verts[ny][i] for i in range(nx, 0, -1)]
        + [verts[j][0] for j in range(ny, 0, -1)]
    )
    v_bot = bm.verts.new((0.0, 0.0, -0.08))
    n_ring = len(ring)
    for k in range(n_ring):
        bm.faces.new((ring[(k + 1) % n_ring], ring[k], v_bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    set_bm_vertex_color(bm, lambda co, n: (smoothstep(-0.05, 0.04, co.z), 0.72 + 0.28 * max(0.0, n.z), 0.4, 1.0))
    obj = finalize_mesh_obj("SM_TD_CrackedApronSlab", [(S_CURB, bm, 2.0)], mats, smooth_deg=35.0)
    export_glb(obj, OUT_DIR / "SM_TD_CrackedApronSlab.glb")


def build_yard_drain_trench(mats):
    bm = bmesh.new()
    # Low recessed concrete border + flush steel grate ribs (total height <= 5 cm)
    add_box(bm, (0.0, -0.36, 0.015), (4.0, 0.14, 0.05), bevel=0.012)
    add_box(bm, (0.0, 0.36, 0.015), (4.0, 0.14, 0.05), bevel=0.012)
    add_box(bm, (-1.93, 0.0, 0.015), (0.14, 0.86, 0.05), bevel=0.012)
    add_box(bm, (1.93, 0.0, 0.015), (0.14, 0.86, 0.05), bevel=0.012)
    add_box(bm, (0.0, 0.0, -0.01), (3.8, 0.62, 0.03), bevel=0.005)
    for k in range(-9, 10):
        add_box(bm, (k * 0.19, 0.0, 0.025), (0.06, 0.56, 0.02), bevel=0.004)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    set_bm_vertex_color(bm, lambda co, n: (smoothstep(-0.02, 0.02, co.z), 0.6 + 0.4 * max(0.0, n.z), 0.3, 1.0))
    obj = finalize_mesh_obj("SM_TD_YardDrainTrench", [(S_CURB, bm, 1.6)], mats, smooth_deg=30.0)
    export_glb(obj, OUT_DIR / "SM_TD_YardDrainTrench.glb")


def build_curb_stone_seg(mats):
    bm = bmesh.new()
    # 3 chipped stone curb blocks with buried skirt
    for idx, cx in enumerate((-1.05, 0.0, 1.05)):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.subdivide_edges(tmp, edges=tmp.edges, cuts=3, use_grid_fill=True)
        for v in tmp.verts:
            vx = v.co.x * 1.02
            vy = v.co.y * 0.42
            vz = (v.co.z + 0.5) * 0.28 - 0.10
            n = fbm2(vx * 3.1 + idx * 5.7, vy * 3.1 + vz * 2.2, 3105 + idx, octaves=3)
            if vz > 0.06:
                vy *= 0.88
            v.co = Vector((cx + vx + (n - 0.5) * 0.03, vy + (n - 0.5) * 0.03, vz + (n - 0.5) * 0.025))
        merge_bm(bm, tmp)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    set_bm_vertex_color(bm, lambda co, n: (smoothstep(-0.08, 0.06, co.z), 0.65 + 0.35 * max(0.0, n.z), 0.3, 1.0))
    obj = finalize_mesh_obj("SM_TD_CurbStone_Seg", [(S_CURB, bm, 1.5)], mats, smooth_deg=35.0)
    export_glb(obj, OUT_DIR / "SM_TD_CurbStone_Seg.glb")


def build_graded_path_strip(mats):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    nx, ny = 18, 22
    verts = []
    for j in range(ny + 1):
        v = j / ny
        y = (v - 0.5) * 6.0
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = (u - 0.5) * 2.8
            # Crown + shallow twin wheel tracks at u=0.30 and u=0.70, feathered edges to -0.06 m
            edge_x = smoothstep(0.72, 1.0, abs(u * 2.0 - 1.0))
            edge_y = smoothstep(0.80, 1.0, abs(v * 2.0 - 1.0))
            edge = max(edge_x, edge_y)
            rut = math.exp(-((u - 0.30) / 0.11) ** 2) + math.exp(-((u - 0.70) / 0.11) ** 2)
            crown = math.exp(-((u - 0.50) / 0.22) ** 2)
            n = fbm2(x * 1.1, y * 0.7, 3106, octaves=3)
            z = (0.065 * crown - 0.028 * rut + (n - 0.5) * 0.025) * (1.0 - edge) - 0.06 * edge
            row.append((bm.verts.new((x, y, z)), u, v * 2.0, 1.0 - edge))
        verts.append(row)

    col_layer = bm.loops.layers.color.new("Col")
    for j in range(ny):
        for i in range(nx):
            v00, u00, w00, e00 = verts[j][i]
            v10, u10, w10, e10 = verts[j][i + 1]
            v11, u11, w11, e11 = verts[j + 1][i + 1]
            v01, u01, w01, e01 = verts[j + 1][i]
            face = bm.faces.new((v00, v10, v11, v01))
            for loop, uu, vv, ee in zip(face.loops, (u00, u10, u11, u01), (w00, w10, w11, w01), (e00, e10, e11, e01)):
                loop[uv_layer].uv = (uu, vv)
                loop[col_layer] = (ee, 0.85, 0.2, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = finalize_mesh_obj("SM_TD_GradedPath_Strip", [(S_PATH, bm, -1.0)], mats, smooth_deg=70.0)
    export_glb(obj, OUT_DIR / "SM_TD_GradedPath_Strip.glb")


def build_flagstone_cluster(mats):
    bm_earth = make_height_grid_mound(
        14, 12, 3.2, 2.2, lambda x, y, u, v, f: (0.03 + 0.03 * fbm2(x, y, 3107, 3)) * f,
        skirt_z=-0.06, vc_z_low=-0.03, vc_z_high=0.03,
    )
    bm_stones = bmesh.new()
    rng = random.Random(3108)
    for idx in range(7):
        ang = idx * 0.92 + rng.uniform(-0.2, 0.2)
        dist = 0.0 if idx == 0 else rng.uniform(0.48, 1.05)
        cx = math.cos(ang) * dist * 1.15
        cy = math.sin(ang) * dist * 0.72
        sx = rng.uniform(0.45, 0.78)
        sy = rng.uniform(0.36, 0.62)
        add_box(bm_stones, (cx, cy, 0.028), (sx, sy, 0.065), bevel=0.025, rot_euler=(rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(0, 3.14)))
    bmesh.ops.recalc_face_normals(bm_stones, faces=bm_stones.faces)
    set_bm_vertex_color(bm_stones, lambda co, n: (smoothstep(-0.02, 0.025, co.z), 0.75 + 0.25 * max(0.0, n.z), 0.25, 1.0))
    obj = finalize_mesh_obj("SM_TD_FlagstoneCluster", [(S_CURB, bm_stones, 1.4), (S_EARTH, bm_earth, 2.0)], mats, smooth_deg=40.0)
    export_glb(obj, OUT_DIR / "SM_TD_FlagstoneCluster.glb")


def build_garden_terrace_bed(mats):
    """4.8m x 2.2m x 0.38m raised stone/timber retaining frame filled with sculpted dark garden loam."""
    bm_curb = bmesh.new()
    # Retaining walls around perimeter with buried skirt (-0.12 m)
    add_box(bm_curb, (0.0, -1.00, 0.12), (4.80, 0.22, 0.44), bevel=0.02)
    add_box(bm_curb, (0.0, 1.00, 0.12), (4.80, 0.22, 0.44), bevel=0.02)
    add_box(bm_curb, (-2.29, 0.0, 0.12), (0.22, 2.20, 0.44), bevel=0.02)
    add_box(bm_curb, (2.29, 0.0, 0.12), (0.22, 2.20, 0.44), bevel=0.02)
    # Center divider tie
    add_box(bm_curb, (0.0, 0.0, 0.12), (0.16, 1.84, 0.42), bevel=0.015)
    bmesh.ops.recalc_face_normals(bm_curb, faces=bm_curb.faces)
    set_bm_vertex_color(bm_curb, lambda co, n: (smoothstep(-0.08, 0.08, co.z), 0.68 + 0.32 * max(0.0, n.z), 0.3, 1.0))

    # Mounded sculpted soil bed inside frame
    bm_soil = make_height_grid_mound(
        22, 12, 4.42, 1.84,
        lambda x, y, u, v, f: 0.24 + (0.09 * fbm2(x * 1.4, y * 1.4, 3109, 3) + 0.05 * math.cos(y * 3.8)) * (0.35 + 0.65 * f),
        skirt_z=0.14, vc_z_low=0.12, vc_z_high=0.22,
    )
    set_bm_vertex_color(bm_soil, lambda co, n: (1.0, 0.72 + 0.28 * max(0.0, n.z), 0.10, 1.0))
    obj = finalize_mesh_obj("SM_TD_GardenTerraceBed", [(S_CURB, bm_curb, 1.8), (S_SOIL, bm_soil, 1.6)], mats, smooth_deg=45.0)
    export_glb(obj, OUT_DIR / "SM_TD_GardenTerraceBed.glb")


def build_irrigation_runnel(mats):
    """4.4m x 0.90m dressed-stone aquifer irrigation channel with damp depressed center trough."""
    bm_curb = bmesh.new()
    for side in (-0.34, 0.34):
        add_box(bm_curb, (0.0, side, 0.02), (4.4, 0.20, 0.18), bevel=0.02)
    bmesh.ops.recalc_face_normals(bm_curb, faces=bm_curb.faces)
    set_bm_vertex_color(bm_curb, lambda co, n: (smoothstep(-0.05, 0.05, co.z), 0.65 + 0.35 * max(0.0, n.z), 0.25, 1.0))

    bm_soil = make_height_grid_mound(
        18, 8, 4.30, 0.56,
        lambda x, y, u, v, f: 0.025 + 0.02 * fbm2(x * 2.0, y * 2.0, 3110, 3) - 0.03 * math.exp(-((v - 0.5) / 0.25) ** 2),
        skirt_z=-0.04, vc_z_low=-0.03, vc_z_high=0.02,
    )
    obj = finalize_mesh_obj("SM_TD_IrrigationRunnel", [(S_CURB, bm_curb, 1.5), (S_SOIL, bm_soil, 1.4)], mats, smooth_deg=40.0)
    export_glb(obj, OUT_DIR / "SM_TD_IrrigationRunnel.glb")


def build_rubble_gravel_pile(mats):
    bm_earth = make_height_grid_mound(
        20, 16, 3.3, 2.6,
        lambda x, y, u, v, f: (0.28 + 0.26 * fbm2(x * 1.3, y * 1.3, 3111, 4)) * f,
        skirt_z=-0.12, vc_z_low=-0.04, vc_z_high=0.14,
    )
    bm_rocks = bmesh.new()
    rng = random.Random(3112)
    for idx in range(7):
        ang = rng.uniform(0.0, math.tau)
        dist = rng.uniform(0.15, 0.95)
        cx = math.cos(ang) * dist * 1.1
        cy = math.sin(ang) * dist * 0.85
        cz = 0.26 * (1.0 - dist * 0.55)
        add_sculpted_rock(
            bm_rocks, (cx, cy, cz),
            (rng.uniform(0.22, 0.42), rng.uniform(0.18, 0.34), rng.uniform(0.14, 0.26)),
            seed=3200 + idx, subdiv=2, strata_freq=2.0, strata_amp=0.08, skirt_drop=-0.12,
        )
    obj = finalize_mesh_obj("SM_TD_RubbleGravelPile", [(S_EARTH, bm_earth, 2.0), (S_ROCK, bm_rocks, 1.6)], mats, smooth_deg=55.0)
    export_glb(obj, OUT_DIR / "SM_TD_RubbleGravelPile.glb")


# ---------------------------------------------------------------------------
# Outer Berms Landforms & Rocks (9 meshes)


def build_berms_hill_broad(mats):
    """26m x 20m wind-sculpted asymmetric desert dune/hill with <= 22 deg walkable flanks & -0.9m skirt."""
    def h(x, y, u, v, falloff):
        n1 = fbm2(x * 0.11 + 4.3, y * 0.11 + 8.1, 4101, octaves=4)
        n2 = fbm2(x * 0.32 - 2.1, y * 0.32 + 1.9, 4102, octaves=3)
        # Wind-sculpted crest slightly offset +X
        crest = math.exp(-((u - 0.56) ** 2 / 0.11 + (v - 0.48) ** 2 / 0.13))
        return (2.9 * crest + 0.85 * n1 + 0.25 * n2) * falloff

    bm = make_height_grid_mound(38, 32, 26.0, 20.0, h, skirt_z=-1.80, vc_z_low=-0.35, vc_z_high=0.65)
    obj = finalize_mesh_obj("SM_TD_BermsHill_Broad", [(S_EARTH, bm, 4.5)], mats, smooth_deg=70.0)
    export_glb(obj, OUT_DIR / "SM_TD_BermsHill_Broad.glb")


def build_berms_ridge_strata(mats):
    """20m x 11m horizontally stepped sandstone outcrop ridge with talus skirt (-1.6m)."""
    bm = bmesh.new()
    # Base talus + 3 overlapping stratified rock spines
    add_sculpted_rock(bm, (-3.6, 0.4, 1.4), (6.8, 4.8, 3.2), seed=4201, subdiv=4, strata_freq=3.4, strata_amp=0.16, flat_top=True, skirt_drop=-1.6)
    add_sculpted_rock(bm, (1.2, -0.5, 2.2), (6.2, 4.2, 4.4), seed=4202, subdiv=4, strata_freq=3.8, strata_amp=0.18, flat_top=False, skirt_drop=-1.6)
    add_sculpted_rock(bm, (5.2, 0.8, 1.1), (4.8, 3.6, 2.6), seed=4203, subdiv=3, strata_freq=3.0, strata_amp=0.15, flat_top=True, skirt_drop=-1.6)
    obj = finalize_mesh_obj("SM_TD_BermsRidge_Strata", [(S_ROCK, bm, 3.6)], mats, smooth_deg=50.0)
    export_glb(obj, OUT_DIR / "SM_TD_BermsRidge_Strata.glb")


def build_berms_mesa_cap(mats):
    """17m x 13m flat-topped eroded sandstone mesa/butte with stepped strata walls."""
    bm = bmesh.new()
    add_sculpted_rock(bm, (0.0, 0.0, 2.1), (8.2, 6.2, 4.6), seed=4301, subdiv=4, strata_freq=4.2, strata_amp=0.19, flat_top=True, skirt_drop=-1.6)
    add_sculpted_rock(bm, (-3.2, 2.0, 0.8), (4.4, 3.6, 2.4), seed=4302, subdiv=3, strata_freq=3.2, strata_amp=0.14, flat_top=True, skirt_drop=-1.4)
    obj = finalize_mesh_obj("SM_TD_BermsMesa_Cap", [(S_ROCK, bm, 3.6)], mats, smooth_deg=48.0)
    export_glb(obj, OUT_DIR / "SM_TD_BermsMesa_Cap.glb")


def build_boulder_large_a(mats):
    bm = bmesh.new()
    add_sculpted_rock(bm, (0.0, 0.0, 0.75), (2.2, 1.8, 1.55), seed=4401, subdiv=3, strata_freq=3.2, strata_amp=0.16, flat_top=False, skirt_drop=-0.90)
    add_sculpted_rock(bm, (1.1, -0.5, 0.35), (1.1, 0.95, 0.85), seed=4402, subdiv=3, strata_freq=2.8, strata_amp=0.12, flat_top=False, skirt_drop=-0.70)
    obj = finalize_mesh_obj("SM_TD_Boulder_Large_A", [(S_ROCK, bm, 2.4)], mats, smooth_deg=30.0)
    export_glb(obj, OUT_DIR / "SM_TD_Boulder_Large_A.glb")


def build_boulder_large_b(mats):
    bm = bmesh.new()
    add_sculpted_rock(bm, (0.0, 0.0, 0.85), (1.9, 2.1, 1.75), seed=4501, subdiv=3, strata_freq=3.6, strata_amp=0.17, flat_top=False, skirt_drop=-0.90)
    add_sculpted_rock(bm, (-0.9, 0.8, 0.30), (1.2, 1.0, 0.75), seed=4502, subdiv=2, strata_freq=2.6, strata_amp=0.12, flat_top=False, skirt_drop=-0.70)
    obj = finalize_mesh_obj("SM_TD_Boulder_Large_B", [(S_ROCK, bm, 2.4)], mats, smooth_deg=30.0)
    export_glb(obj, OUT_DIR / "SM_TD_Boulder_Large_B.glb")


def build_rock_med_a(mats):
    bm = bmesh.new()
    add_sculpted_rock(bm, (0.0, 0.0, 0.28), (0.95, 0.78, 0.65), seed=4601, subdiv=3, strata_freq=2.8, strata_amp=0.12, flat_top=False, skirt_drop=-0.30)
    obj = finalize_mesh_obj("SM_TD_Rock_Med_A", [(S_ROCK, bm, 1.6)], mats, smooth_deg=28.0)
    export_glb(obj, OUT_DIR / "SM_TD_Rock_Med_A.glb")


def build_rock_med_b(mats):
    bm = bmesh.new()
    add_sculpted_rock(bm, (0.0, 0.0, 0.26), (0.92, 0.68, 0.56), seed=4701, subdiv=3, strata_freq=3.0, strata_amp=0.14, flat_top=False, skirt_drop=-0.30)
    obj = finalize_mesh_obj("SM_TD_Rock_Med_B", [(S_ROCK, bm, 1.6)], mats, smooth_deg=28.0)
    export_glb(obj, OUT_DIR / "SM_TD_Rock_Med_B.glb")


def build_scree_cluster(mats):
    bm = bmesh.new()
    rng = random.Random(4801)
    for i in range(11):
        ang = rng.uniform(0.0, math.tau)
        r = rng.uniform(0.15, 1.15)
        cx = math.cos(ang) * r * 1.1
        cy = math.sin(ang) * r * 0.9
        sz = rng.uniform(0.16, 0.36)
        add_sculpted_rock(bm, (cx, cy, 0.06), (sz * 1.25, sz * 0.95, sz * 0.75), seed=4810 + i, subdiv=2, strata_freq=2.0, strata_amp=0.08, skirt_drop=-0.12)
    obj = finalize_mesh_obj("SM_TD_ScreeCluster", [(S_ROCK, bm, 1.4)], mats, smooth_deg=28.0)
    export_glb(obj, OUT_DIR / "SM_TD_ScreeCluster.glb")


def build_wash_cobbles(mats):
    bm_earth = make_height_grid_mound(
        16, 12, 3.4, 2.2,
        lambda x, y, u, v, f: (0.06 + 0.06 * fbm2(x * 1.5, y * 1.5, 4901, 3)) * f,
        skirt_z=-0.08, vc_z_low=-0.04, vc_z_high=0.04,
    )
    bm_rocks = bmesh.new()
    rng = random.Random(4902)
    for i in range(9):
        cx = rng.uniform(-1.15, 1.15)
        cy = rng.uniform(-0.72, 0.72)
        s = rng.uniform(0.16, 0.32)
        add_sculpted_rock(bm_rocks, (cx, cy, 0.03), (s * 1.2, s * 0.95, s * 0.52), seed=4910 + i, subdiv=2, strata_freq=1.2, strata_amp=0.04, skirt_drop=-0.08)
    obj = finalize_mesh_obj("SM_TD_WashCobbles", [(S_EARTH, bm_earth, 2.0), (S_ROCK, bm_rocks, 1.4)], mats, smooth_deg=55.0)
    export_glb(obj, OUT_DIR / "SM_TD_WashCobbles.glb")


# ---------------------------------------------------------------------------
# Static Desert & Garden Foliage (7 meshes mapped to 4-quadrant T_TD_DesertFoliage)

# PNG quadrant -> Blender UV (v=1 is top of PNG):
UV_Q1_GRASS = (0.02, 0.52, 0.48, 0.98)
UV_Q2_SCRUB = (0.52, 0.52, 0.98, 0.98)
UV_Q3_AGAVE = (0.02, 0.02, 0.48, 0.48)
UV_Q4_GARDEN = (0.52, 0.02, 0.98, 0.48)


def build_foliage_tuft(name: str, mat_slot: int, uv_rect: tuple[float, float, float, float], seed: int, n_fronds: int, w_range, h_range, r_spread: float, tilt_range, arch_range, season_bias: float):
    bm = bmesh.new()
    rng = random.Random(seed)
    for k in range(n_fronds):
        ang = (k / n_fronds) * math.tau + rng.uniform(-0.25, 0.25)
        rad = rng.uniform(0.0, r_spread)
        bx = math.cos(ang) * rad
        by = math.sin(ang) * rad
        add_quad_frond(
            bm,
            (bx, by, -0.02),
            yaw_rad=ang + math.pi * 0.5,
            tilt_rad=rng.uniform(*tilt_range),
            width=rng.uniform(*w_range),
            height=rng.uniform(*h_range),
            arch=rng.uniform(*arch_range),
            uv_rect=uv_rect,
            segs_v=4,
            vc_season=max(0.0, min(1.0, season_bias + rng.uniform(-0.12, 0.12))),
            vc_jitter=rng.uniform(0.2, 0.8),
        )
    obj = finalize_mesh_obj(name, [(mat_slot, bm, -1.0)], make_materials(), smooth_deg=80.0)
    export_glb(obj, OUT_DIR / f"{name}.glb")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ward_and_berms_builders = [
        build_earth_mound_wide,
        build_earth_mound_long,
        build_cracked_apron_slab,
        build_yard_drain_trench,
        build_curb_stone_seg,
        build_graded_path_strip,
        build_flagstone_cluster,
        build_garden_terrace_bed,
        build_irrigation_runnel,
        build_rubble_gravel_pile,
        build_berms_hill_broad,
        build_berms_ridge_strata,
        build_berms_mesa_cap,
        build_boulder_large_a,
        build_boulder_large_b,
        build_rock_med_a,
        build_rock_med_b,
        build_scree_cluster,
        build_wash_cobbles,
    ]
    for fn in ward_and_berms_builders:
        clear_scene()
        mats = make_materials()
        fn(mats)

    foliage_specs = (
        ("SM_TD_BunchGrass_A", S_FOL_DRY, UV_Q1_GRASS, 5101, 6, (0.42, 0.58), (0.38, 0.56), 0.14, (0.18, 0.45), (0.04, 0.12), 0.20),
        ("SM_TD_BunchGrass_B", S_FOL_DRY, UV_Q1_GRASS, 5102, 8, (0.48, 0.68), (0.44, 0.66), 0.18, (0.22, 0.55), (0.06, 0.16), 0.32),
        ("SM_TD_DesertScrub_A", S_FOL_SCRUB, UV_Q2_SCRUB, 5201, 7, (0.65, 0.85), (0.62, 0.88), 0.22, (0.28, 0.62), (0.06, 0.14), 0.15),
        ("SM_TD_DesertScrub_B", S_FOL_SCRUB, UV_Q2_SCRUB, 5202, 9, (0.75, 1.05), (0.72, 1.08), 0.28, (0.32, 0.68), (0.08, 0.18), 0.22),
        ("SM_TD_AgaveCluster", S_FOL_SCRUB, UV_Q3_AGAVE, 5301, 10, (0.48, 0.66), (0.58, 0.84), 0.16, (0.42, 0.85), (0.08, 0.20), 0.08),
        ("SM_TD_DryThornBush", S_FOL_DRY, UV_Q2_SCRUB, 5401, 7, (0.62, 0.82), (0.58, 0.84), 0.20, (0.34, 0.72), (0.10, 0.22), 0.55),
        ("SM_TD_GardenHerbCluster", S_FOL_GARDEN, UV_Q4_GARDEN, 5501, 8, (0.52, 0.70), (0.42, 0.64), 0.20, (0.26, 0.62), (0.05, 0.14), 0.04),
    )
    for spec in foliage_specs:
        clear_scene()
        build_foliage_tuft(*spec)

    glbs = sorted(OUT_DIR.glob("SM_TD_*.glb"))
    print(f"Total terrain dressing GLBs: {len(glbs)}")


if __name__ == "__main__":
    main()
