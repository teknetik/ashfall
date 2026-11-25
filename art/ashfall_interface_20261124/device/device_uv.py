"""Contact-face removal, UV layout and LOD1 UV transfer for the Anchor device (Blender 5.2, bmesh).

- occlusion_pass: one BVH of every part (and the arm); faces whose outward rays meet another part within CONTACT_MM
  are deleted (back-to-back contact faces nobody can see), faces covered within HIDDEN_MM get the face attribute
  "hidden" = 1 so the packer gives them little texture space.
- pack_metal / pack_webbing: Smart UV Project (metal) or the preset sweep islands (webbing), hidden islands shrunk,
  then a concave island pack.
- transfer_uv: per LOD1 face, the UV of the nearest LOD0 triangle facing the same way, extended affinely, so LOD1
  samples the same texture set without smearing across islands.
"""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

MM = 0.001
CONTACT_MM = 0.12
ENCLOSED_MM = 12.0


def _bm(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    return bm


def _tangents(n):
    t1 = n.orthogonal().normalized()
    return t1, n.cross(t1).normalized()


def occlusion_pass(parts, extra_bms=()):
    """parts: list of mesh objects (modifiers applied, world = device frame).
    Samples every face at its centre and just inside each corner and edge midpoint. A face is deleted when at every
    sample the outward ray meets another part within CONTACT_MM or from inside (the sample is buried in another
    solid). It is flagged "hidden" when at every sample five rays (the normal and four 55-degree tilts) all meet
    something within ENCLOSED_MM: back faces of contacts, closed cavities, faces under covers.
    Returns (deleted, hidden) counts."""
    verts, polys, owner = [], [], []
    for pi, ob in enumerate(parts):
        bm = _bm(ob)
        base = len(verts)
        verts += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            polys.append([base + v.index for v in f.verts])
            owner.append(pi)
        bm.free()
    for bm in extra_bms:
        base = len(verts)
        verts += [v.co.copy() for v in bm.verts]
        for f in bm.faces:
            polys.append([base + v.index for v in f.verts])
            owner.append(-1)
    tree = BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)
    lim = ENCLOSED_MM * MM
    ca, sa = math.cos(math.radians(55)), math.sin(math.radians(55))

    deleted = hidden = 0
    for pi, ob in enumerate(parts):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        hid = bm.faces.layers.int.get("hidden") or bm.faces.layers.int.new("hidden")
        kill = []
        for f in bm.faces:
            n = f.normal.copy()
            f[hid] = 0
            if n.length < 0.5:
                continue
            c = f.calc_center_median()
            pts = [c] + [c.lerp(v.co, 0.97) for v in f.verts] + \
                  [c.lerp((e.verts[0].co + e.verts[1].co) * 0.5, 0.97) for e in f.edges]
            t1, t2 = _tangents(n)
            dirs = [n] + [(n * ca + t * sa).normalized() for t in (t1, -t1, t2, -t2)]
            buried = True
            enclosed = True
            for p in pts:
                start = p + n * 1e-5
                loc, nrm, idx, dist = tree.ray_cast(start, n, 0.05)
                b_here = loc is not None and owner[idx] != pi and (dist < CONTACT_MM * MM or nrm.dot(n) > 0)
                if not b_here:
                    buried = False
                if enclosed:
                    for d in dirs:
                        loc, nrm, idx, dist = tree.ray_cast(start, d, lim)
                        if loc is None:
                            enclosed = False
                            break
                if not buried and not enclosed:
                    break
            if buried:
                kill.append(f)
            elif enclosed:
                f[hid] = 1
                hidden += 1
        deleted += len(kill)
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges[:])
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    return deleted, hidden


def _islands(bm, uvl):
    """UV islands as lists of faces (connected through shared UV coordinates at shared vertices)."""
    seen = set()
    out = []
    key = lambda lp: (lp.vert.index, round(lp[uvl].uv.x, 6), round(lp[uvl].uv.y, 6))  # noqa: E731
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isl = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            isl.append(g)
            ks = {key(lp) for lp in g.loops}
            for e in g.edges:
                for h in e.link_faces:
                    if h.index in seen:
                        continue
                    if any(key(lp) in ks for lp in h.loops if lp.vert in e.verts):
                        shared = [lp for lp in h.loops if lp.vert in e.verts]
                        if len(shared) == 2 and all(key(lp) in ks for lp in shared):
                            seen.add(h.index)
                            stack.append(h)
        out.append(isl)
    return out


def shrink_hidden_islands(ob, factor=0.12, factor_back=1.0, layer="UVMap"):
    """Shrink UV islands that are mostly hidden (factor) or mostly face the palm side, which first person never
    shows (factor_back), so the visible faces get the texture space."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv[layer]
    hid = bm.faces.layers.int.get("hidden")
    n = 0
    for isl in _islands(bm, uvl):
        a_h = sum(f.calc_area() for f in isl if hid and f[hid])
        a = sum(f.calc_area() for f in isl)
        a_b = sum(f.calc_area() for f in isl if f.normal.z < -0.35)
        if a <= 0:
            continue
        if a_h / a >= 0.6:
            fac = factor
        elif a_b / a >= 0.6:
            fac = factor_back
        else:
            continue
        loops = [lp for f in isl for lp in f.loops]
        c = sum((lp[uvl].uv for lp in loops), Vector((0, 0))) / len(loops)
        for lp in loops:
            lp[uvl].uv = c + (lp[uvl].uv - c) * fac
        n += 1
    bm.to_mesh(ob.data)
    bm.free()
    return n


def _edit(ob):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")


def pack(ob, margin=0.0025):
    me = ob.data
    me.uv_layers.active = me.uv_layers["UVMap"]
    _edit(ob)
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True,
                            merge_overlap=False, margin_method="FRACTION", margin=margin, pin=False,
                            shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def smart_project(ob, angle=66.0):
    me = ob.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    me.uv_layers.active = uv
    _edit(ob)
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.002, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def uv_stats(ob, size=2048, layer="UVMap"):
    """Packed fraction of the sheet (visible faces), and px/mm on visible faces at `size`."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uvl = bm.loops.layers.uv[layer]
    hid = bm.faces.layers.int.get("hidden")
    a3 = a2 = a2_all = a3f = a2f = 0.0
    for f in bm.faces:
        uv = [lp[uvl].uv for lp in f.loops]
        ar = 0.0
        for i in range(1, len(uv) - 1):
            ar += abs((uv[i] - uv[0]).cross(uv[i + 1] - uv[0])) / 2
        a2_all += ar
        if hid and f[hid]:
            continue
        a3 += f.calc_area() / (MM * MM)
        a2 += ar
        if f.normal.z >= -0.35:
            a3f += f.calc_area() / (MM * MM)
            a2f += ar
    bm.free()
    dens = size * math.sqrt(a2 / a3) if a3 > 0 else 0.0
    dens_f = size * math.sqrt(a2f / a3f) if a3f > 0 else 0.0
    return {"fill_all": round(a2_all, 3), "fill_visible": round(a2, 3), "px_per_mm_visible": round(dens, 2),
            "visible_area_mm2": round(a3, 1), "px_per_mm_front": round(dens_f, 2), "front_area_mm2": round(a3f, 1)}


def planar_uv(ob, fn):
    """Set UVMap from a function of the device-frame position in mm."""
    me = ob.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        co = me.vertices[lp.vertex_index].co / MM
        uv.data[lp.index].uv = fn(co)


def mesh_hash(obs, layer="UVMap"):
    """A digest of the vertex positions and UVs of the given meshes, face by face. The baked maps belong to exactly
    one LOD0: the bake records this value and its reuse mode refuses any other."""
    import hashlib
    h = hashlib.sha1()
    for ob in obs:
        me = ob.data
        uv = me.uv_layers[layer].data
        for p in me.polygons:
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                t = uv[li].uv
                h.update(("%.7f %.7f %.7f %.6f %.6f;" % (co.x, co.y, co.z, t.x, t.y)).encode())
    return h.hexdigest()


def transfer_uv(dst, src, layer="UVMap"):
    """UVs of dst (LOD1) from src (LOD0): each dst face takes the affine UV map of the nearest src triangle whose
    normal agrees, extended over its corners."""
    sb = bmesh.new()
    sb.from_mesh(src.data)
    bmesh.ops.triangulate(sb, faces=sb.faces[:])
    sb.faces.ensure_lookup_table()
    suv = sb.loops.layers.uv[layer]
    tree = BVHTree.FromBMesh(sb)
    db = bmesh.new()
    db.from_mesh(dst.data)
    duv = db.loops.layers.uv.get(layer) or db.loops.layers.uv.new(layer)
    bad = 0
    for f in db.faces:
        c = f.calc_center_median()
        n = f.normal
        best = None
        for loc, nrm, idx, dist in tree.find_nearest_range(c, 3.0 * MM):
            score = dist / MM - 2.0 * sb.faces[idx].normal.dot(n)
            if best is None or score < best[0]:
                best = (score, idx)
        if best is None:
            loc, nrm, idx, dist = tree.find_nearest(c)
            best = (0, idx)
            bad += 1
        t = sb.faces[best[1]]
        a, b, cc = (lp.vert.co for lp in t.loops)
        ua, ub, uc = (Vector((lp[suv].uv.x, lp[suv].uv.y, 0.0)) for lp in t.loops)
        tn = t.normal
        for lp in f.loops:
            p = lp.vert.co - tn * (lp.vert.co - a).dot(tn)
            q = barycentric_transform(p, a, b, cc, ua, ub, uc)
            lp[duv].uv = (q.x, q.y)
    db.to_mesh(dst.data)
    db.free()
    sb.free()
    return bad
