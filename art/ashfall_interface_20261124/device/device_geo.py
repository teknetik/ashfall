"""Geometry helpers for the Anchor device (Blender 5.2, bmesh). All sizes are given in millimetres and stored in metres.

Device frame (Blender, also the build frame): X toward the little finger (ulnar), Y toward the elbow, Z out of the back
of the hand (dorsal). The origin is the centre of the module's underside. The glTF exporter turns this into
+X ulnar, +Y dorsal (up), +Z toward the hand.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

MM = 0.001
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------------------------------------------- arm
class ArmEnvelope:
    """The measured forearm, as an outer envelope sampled by angle and distance from the wrist (mm)."""

    def __init__(self, s0=60.0, cuff_off=4.0, fit=(31.0, 89.0), smooth=True, lock=None):
        d = json.load(open(os.path.join(HERE, "work", "arm_fit.json")))
        if smooth:  # the low-passed upper envelope (arm_fit.py): smooth outlines, never inside the raw section
            for st in d["stations"]:
                st["radius_mm"] = st["radius_smooth_mm"]
        self.n = d["n_angles"]
        self.st = d["stations"]
        self.s = [x["s_mm"] for x in self.st]
        self.s0 = s0
        self.cuff_off = cuff_off
        self.h0 = self.top_h(0.0, s0) + cuff_off  # module underside, at the centre line
        # the forearm thickens toward the elbow: tilt the module to the least-squares line of its top surface
        ss = [fit[0] + k * 2.0 for k in range(int((fit[1] - fit[0]) / 2) + 1)]
        hs = [self.top_h(0.0, s) for s in ss]
        ms, mh = sum(ss) / len(ss), sum(hs) / len(hs)
        self.k = sum((a - ms) * (b - mh) for a, b in zip(ss, hs)) / sum((a - ms) ** 2 for a in ss)
        if lock is not None:  # (h0 mm, slope k): keep a published device frame instead of the fitted one
            print("fitted frame h0 %.4f mm, k %.6f; locked to h0 %.4f mm, k %.6f" % (self.h0, self.k, lock[0], lock[1]))
            self.h0, self.k = lock
        self.N = math.sqrt(1 + self.k * self.k)
        self.tilt_deg = math.degrees(math.atan(self.k))

    def _station(self, s):
        s = min(max(s, self.s[0]), self.s[-1])
        for i in range(len(self.s) - 1):
            if self.s[i] <= s <= self.s[i + 1]:
                t = (s - self.s[i]) / (self.s[i + 1] - self.s[i])
                return i, t
        return len(self.s) - 2, 1.0

    def _r_at(self, st, theta):
        f = (theta + math.pi) / (2 * math.pi) * self.n - 0.5
        i0 = math.floor(f)
        t = f - i0
        r = st["radius_mm"]
        return r[i0 % self.n] * (1 - t) + r[(i0 + 1) % self.n] * t

    def wh(self, theta, s, off=0.0):
        i, t = self._station(s)
        a, b = self.st[i], self.st[i + 1]
        c = [a["centre_wh_mm"][k] * (1 - t) + b["centre_wh_mm"][k] * t for k in range(2)]
        r = self._r_at(a, theta) * (1 - t) + self._r_at(b, theta) * t
        return c[0] + (r + off) * math.cos(theta), c[1] + (r + off) * math.sin(theta)

    def top_h(self, w, s):
        """Height of the top (dorsal) surface at lateral position w."""
        best = None
        prev = None
        for k in range(0, 1801):
            th = math.radians(k * 0.1)
            x, y = self.wh(th, s)
            if prev is not None and (prev[0] - w) * (x - w) <= 0:
                f = (prev[0] - w) / (prev[0] - x) if prev[0] != x else 0.0
                hh = prev[1] + f * (y - prev[1])
                best = hh if best is None else max(best, hh)
            prev = (x, y)
        return best

    def p(self, theta, s, off=0.0):
        """Device-frame point (mm) on the arm surface offset outward by off."""
        x, y = self.wh(theta, s, off)
        return self.to_dev(x, s, y)

    def to_dev(self, w, s, h):
        ds, dh = s - self.s0, h - self.h0
        return Vector((w, (ds + self.k * dh) / self.N, (-self.k * ds + dh) / self.N))

    def vec_dev(self, vw, vs, vh):
        return Vector((vw, (vs + self.k * vh) / self.N, (-self.k * vs + vh) / self.N))

    def frame_at(self, theta, s, off):
        """Frame on the offset surface: u along the arc (increasing theta), w outward, v = w x u (along the arm)."""
        a = self.wh(theta - 0.01, s, off)
        b = self.wh(theta + 0.01, s, off)
        tw, th = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tw, th)
        tw, th = tw / L, th / L
        u = self.vec_dev(tw, 0.0, th).normalized()
        w = self.vec_dev(th, 0.0, -tw).normalized()  # outward for counter-clockwise theta
        v = w.cross(u).normalized()
        return Frame(self.p(theta, s, off), u, v, w)

    def theta_for_x(self, x_target, s, off, upper=True):
        """Angle on the upper (dorsal) half where the offset contour reaches device X = x_target."""
        rng = range(0, 1801) if upper else range(-1800, 1)
        prev = None
        for k in rng:
            th = math.radians(k * 0.1)
            x = self.wh(th, s, off)[0]
            if prev is not None and (prev[1] - x_target) * (x - x_target) <= 0:
                f = (prev[1] - x_target) / (prev[1] - x) if prev[1] != x else 0.0
                return prev[0] + f * (th - prev[0])
            prev = (th, x)
        raise ValueError("no crossing")


# ---------------------------------------------------------------------------------------------------- 2D outlines
def octagon(w, h, c):
    """Stretched octagon, w across X, h along Y, 45-degree corner cuts of length c along each axis. CCW."""
    x, y = w / 2, h / 2
    return [(x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y), (x - c, -y)]


def oct_offset(w, h, c, d):
    return w + 2 * d, h + 2 * d, c + d * (2 - math.sqrt(2))


def rrect(w, h, r, seg=4):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def circle(r, n=24, phase=0.5):
    return [(r * math.cos(2 * math.pi * (k + phase) / n), r * math.sin(2 * math.pi * (k + phase) / n)) for k in range(n)]


def mirror_x(poly):
    return [(-x, y) for (x, y) in reversed(poly)]


def mirror_y(poly):
    return [(x, -y) for (x, y) in reversed(poly)]


# ----------------------------------------------------------------------------------------------------- bmesh solids
class Frame:
    """Local frame for building: p = o + x*u + y*v + z*w (all mm)."""

    def __init__(self, o=(0, 0, 0), u=(1, 0, 0), v=(0, 1, 0), w=(0, 0, 1)):
        self.o, self.u, self.v, self.w = Vector(o), Vector(u), Vector(v), Vector(w)

    def __call__(self, x, y, z):
        return self.o + self.u * x + self.v * y + self.w * z


WORLD = Frame()


def _face(bm, vs):
    try:
        return bm.faces.new(vs)
    except ValueError:
        return None


def loft_solid(bm, loops, cap_bottom=True, cap_top=True):
    """Loops: list of lists of Vectors (mm), same count each, closed rings bottom to top. Caps are n-gons."""
    rings = [[bm.verts.new(p * MM) for p in loop] for loop in loops]
    n = len(loops[0])
    faces = []
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            f = _face(bm, (a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
            if f:
                faces.append(f)
    if cap_bottom:
        f = _face(bm, list(reversed(rings[0])))
        if f:
            faces.append(f)
    if cap_top:
        f = _face(bm, rings[-1])
        if f:
            faces.append(f)
    return faces


def prism(bm, poly, z0, z1, frame=WORLD, poly_top=None, cap_bottom=True):
    top = poly_top or poly
    return loft_solid(bm, [[frame(x, y, z0) for x, y in poly], [frame(x, y, z1) for x, y in top]],
                      cap_bottom=cap_bottom)


def ring_stack(bm, outer_loops, inner_loops, frame=WORLD, cap_bottom=True):
    """A ring solid: outer wall loops [(poly, z)] bottom to top, inner wall loops [(poly, z)] bottom to top.
    All polygons have the same vertex count and correspond index to index (CCW)."""
    O = [[bm.verts.new(frame(x, y, z) * MM) for x, y in poly] for poly, z in outer_loops]
    I = [[bm.verts.new(frame(x, y, z) * MM) for x, y in poly] for poly, z in inner_loops]
    n = len(O[0])
    for a, b in zip(O[:-1], O[1:]):
        for i in range(n):
            _face(bm, (a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for a, b in zip(I[:-1], I[1:]):
        for i in range(n):
            _face(bm, (a[(i + 1) % n], a[i], b[i], b[(i + 1) % n]))
    ot, it = O[-1], I[-1]
    for i in range(n):
        _face(bm, (ot[i], ot[(i + 1) % n], it[(i + 1) % n], it[i]))
    if cap_bottom:
        ob_, ib = O[0], I[0]
        for i in range(n):
            _face(bm, (ob_[(i + 1) % n], ob_[i], ib[i], ib[(i + 1) % n]))


def cylinder_between(bm, a, b, r, n=16, cap=True, phase=0.5):
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    fr = Frame(a, u, v, ax)
    L = (b - a).length
    return prism(bm, circle(r, n, phase), 0.0, L, fr, cap_bottom=cap)


def _set_uv(f, layer, uvs):
    for lp, uv in zip(f.loops, uvs):
        lp[layer].uv = uv


def grid_solid(bm, P_out, P_in, uv_out=None, uv_in=None, layers=()):
    """Closed solid from two (rows x cols) grids of Vectors (mm): outer surface and inner surface.
    uv_out / uv_in: optional (rows x cols) grids of (u, v) written to every layer in `layers` (side faces take the
    outer surface's values, which leaves them as thin strips)."""
    R, C = len(P_out), len(P_out[0])
    vo = [[bm.verts.new(p * MM) for p in row] for row in P_out]
    vi = [[bm.verts.new(p * MM) for p in row] for row in P_in]
    lay = [bm.loops.layers.uv.get(n) or bm.loops.layers.uv.new(n) for n in layers]

    def put(f, uvs):
        if f is not None and uv_out is not None:
            for L in lay:
                _set_uv(f, L, uvs)

    UO = uv_out
    UI = uv_in if uv_in is not None else uv_out
    for i in range(R - 1):
        for j in range(C - 1):
            f = _face(bm, (vo[i][j], vo[i][j + 1], vo[i + 1][j + 1], vo[i + 1][j]))
            if UO:
                put(f, (UO[i][j], UO[i][j + 1], UO[i + 1][j + 1], UO[i + 1][j]))
            f = _face(bm, (vi[i][j], vi[i + 1][j], vi[i + 1][j + 1], vi[i][j + 1]))
            if UO:
                put(f, (UI[i][j], UI[i + 1][j], UI[i + 1][j + 1], UI[i][j + 1]))
    for j in range(C - 1):  # first and last rows
        f = _face(bm, (vo[0][j], vi[0][j], vi[0][j + 1], vo[0][j + 1]))
        if UO:
            put(f, (UO[0][j], (UO[0][j][0], UO[0][j][1] - 1.5), (UO[0][j + 1][0], UO[0][j + 1][1] - 1.5), UO[0][j + 1]))
        f = _face(bm, (vo[R - 1][j + 1], vi[R - 1][j + 1], vi[R - 1][j], vo[R - 1][j]))
        if UO:
            a_, b_ = UO[R - 1][j + 1], UO[R - 1][j]
            put(f, (a_, (a_[0], a_[1] + 1.5), (b_[0], b_[1] + 1.5), b_))
    for i in range(R - 1):  # first and last columns
        f = _face(bm, (vo[i + 1][0], vi[i + 1][0], vi[i][0], vo[i][0]))
        if UO:
            a_, b_ = UO[i + 1][0], UO[i][0]
            put(f, (a_, (a_[0] - 1.5, a_[1]), (b_[0] - 1.5, b_[1]), b_))
        f = _face(bm, (vo[i][C - 1], vi[i][C - 1], vi[i + 1][C - 1], vo[i + 1][C - 1]))
        if UO:
            a_, b_ = UO[i][C - 1], UO[i + 1][C - 1]
            put(f, (a_, (a_[0] + 1.5, a_[1]), (b_[0] + 1.5, b_[1]), b_))


def arm_slab(bm, arm, th0, th1, s_rows, off_in, off_out, nth=4, uv=None, r_ref=45.0):
    """A rigid plate wrapped round the arm between two angles (radians) and over rows of s (mm).
    uv: None, or (layers, u_offset): writes (theta * r_ref + u_offset, s) mm coordinates to those UV layers, the inner
    face shifted by +400 mm in v so it becomes its own island."""
    ths = [th0 + (th1 - th0) * k / nth for k in range(nth + 1)]
    P_out = [[arm.p(t, s, off_out) for t in ths] for s in s_rows]
    P_in = [[arm.p(t, s, off_in) for t in ths] for s in s_rows]
    if uv is None:
        grid_solid(bm, P_out, P_in)
        return
    layers, uoff = uv
    UO = [[(t * r_ref + uoff, s) for t in ths] for s in s_rows]
    UI = [[(t * r_ref + uoff, s + 400.0) for t in ths] for s in s_rows]
    grid_solid(bm, P_out, P_in, UO, UI, layers)


def profile_v(profile):
    """Weighted arc length along a closed (s, off, weight) profile: v at each row and the closing value."""
    v = [0.0]
    for i in range(len(profile)):
        s0, o0, w = profile[i]
        s1, o1, _ = profile[(i + 1) % len(profile)]
        v.append(v[-1] + w * math.hypot(s1 - s0, o1 - o0))
    return v


def sweep_tube(bm, arm, profile, nth, strip=0, keep=None, th0=-math.pi / 2, K=3, r_ref=45.0):
    """Revolve a closed (s, off, uv_weight) profile round the arm into a closed tube surface.
    UV layers: "Pattern" = (arc mm from th0 at r_ref, s mm), continuous for the procedural weave; "UVMap" = atlas
    preparation in mm: u = arc, v = weighted profile arc length (weight < 1 shrinks hidden faces), each of the K
    sectors round the arm and each strip shifted far apart so every one is its own island for packing.
    keep: indices of the profile rows to use (LOD1); v always comes from the full profile so a LOD1 sweep with nth a
    divisor of the LOD0 one lands exactly on LOD0's UVs. The seam (th0) is on the palm side."""
    v_all = profile_v(profile)
    rows_i = list(range(len(profile))) if keep is None else list(keep)
    ths = [th0 + 2 * math.pi * k / nth for k in range(nth + 1)]
    ring = [[bm.verts.new(arm.p(ths[k], profile[i][0], profile[i][1]) * MM) for k in range(nth)] for i in rows_i]
    pat = bm.loops.layers.uv.get("Pattern") or bm.loops.layers.uv.new("Pattern")
    atl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    faces = []
    m = len(rows_i)
    for a in range(m):
        b = (a + 1) % m
        ia, ib = rows_i[a], rows_i[b]
        va = v_all[ia]
        vb = v_all[ib] if b != 0 else v_all[-1]
        if b == 0 and keep is not None and rows_i[0] != 0:
            vb = v_all[ib] + v_all[-1]
        for j in range(nth):
            f = _face(bm, (ring[a][j], ring[b][j], ring[b][(j + 1) % nth], ring[a][(j + 1) % nth]))
            if f is None:
                continue
            sec = (j * K) // nth
            corners = ((ia, j, va), (ib, j, vb), (ib, j + 1, vb), (ia, j + 1, va))
            for lp, (ii, jj, vv) in zip(f.loops, corners):
                u = (ths[jj] - th0) * r_ref
                lp[pat].uv = (u, profile[ii][0])
                lp[atl].uv = (u + 1000.0 * sec + 4000.0 * strip, vv)
            faces.append(f)
    return faces


def lathe(bm, frame, prof, n=32, phase=0.5):
    """Surface of revolution about the frame's w axis. prof: list of (radius, z) mm from the axis outwards or in any
    order; a radius of 0 makes a pole (fan). Open ends are left open."""
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new(frame(0, 0, z) * MM)])
        else:
            rings.append([bm.verts.new(frame(r * math.cos(2 * math.pi * (k + phase) / n),
                                             r * math.sin(2 * math.pi * (k + phase) / n), z) * MM) for k in range(n)])
    for A, B in zip(rings[:-1], rings[1:]):
        for k in range(n):
            if len(A) == 1:
                _face(bm, (A[0], B[k], B[(k + 1) % n]))
            elif len(B) == 1:
                _face(bm, (A[k], A[(k + 1) % n], B[0]))
            else:
                _face(bm, (A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]))


# --------------------------------------------------------------------------------------------------- object helpers
def new_object(name, bm, coll, kind=0.0, smooth=True, recalc=True):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    if recalc:  # closed solids only; open surfaces (lathe, the mark) are built with the right winding
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    at = me.attributes.new("kind", "FLOAT", "FACE")
    at.data.foreach_set("value", [kind] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def set_kind(ob, kind):
    at = ob.data.attributes["kind"]
    at.data.foreach_set("value", [kind] * len(ob.data.polygons))


def apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = old.name
    bpy.data.meshes.remove(old)


def boolean(ob, cutter, op="DIFFERENCE"):
    m = ob.modifiers.new("Bool", "BOOLEAN")
    m.operation = op
    m.solver = "EXACT"
    m.object = cutter
    apply_modifiers(ob)
    bpy.data.objects.remove(cutter, do_unlink=True)


def cutter_object(name, bm, coll):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def bisect(ob, co_mm, normal):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector(co_mm) * MM, plane_no=Vector(normal), clear_outer=True,
                           dist=1e-7)
    edges = [e for e in bm.edges if e.is_boundary]
    if edges:
        bmesh.ops.edgeloop_fill(bm, edges=edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.shade_smooth()


def hs_stack(ob, width_mm, segments=2, angle=30.0):
    """Angle-limited rounded bevel. Normals are finished later by finish_normals (sharp by angle, weighted)."""
    if width_mm <= 0:
        return None
    b = ob.modifiers.new("Bevel", "BEVEL")
    b.limit_method = "ANGLE"
    b.angle_limit = math.radians(angle)
    b.width = width_mm * MM
    b.segments = segments
    b.profile = 0.5
    b.use_clamp_overlap = True
    b.harden_normals = False
    b.miter_outer = "MITER_ARC"
    return b


def finish_normals(ob, sharp_deg=50.0):
    """Mark edges sharper than sharp_deg as sharp (bevel segments stay smooth), then Weighted Normal (face area,
    keep sharp) applied: flat faces shade flat, rounded bevels catch a continuous highlight."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    lim = math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) < lim
        else:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(ob.data)
    bm.free()
    w = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    w.keep_sharp = True
    w.weight = 50
    w.mode = "FACE_AREA"
    apply_modifiers(ob)


def mark_edge_faces(ob, max_w_mm=1.6):
    """Face attribute "bev" = 1 on narrow strip faces: the segments of the modelled bevels, thin rims and lips, small
    cylinder facets. The edge-wear shader needs it because on real rounded bevels the Bevel node finds nothing (the
    shading normal already follows the rounding). Width = area / longest edge."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    lay = bm.faces.layers.float.get("bev") or bm.faces.layers.float.new("bev")
    n = 0
    for f in bm.faces:
        L = max(e.calc_length() for e in f.edges)
        w = f.calc_area() / L if L > 0 else 0.0
        f[lay] = 1.0 if w < max_w_mm * MM else 0.0
        n += int(f[lay])
    bm.to_mesh(ob.data)
    bm.free()
    return n


def delete_down_faces(ob, z_mm, tol_mm=0.02):
    """Delete hidden faces that point straight down at a given height (parts stacked on other parts)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    kill = [f for f in bm.faces if f.normal.z < -0.999 and abs(f.calc_center_median().z - z_mm * MM) < tol_mm * MM]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return len(kill)


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)
