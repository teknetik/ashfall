"""Field Supply props overhaul (23 November 2026): Tamsin's stock and shop fittings as modelled hero props.

Carl's playtest note (23 Nov 2026): "Her shop items could use an overhaul in Blender, they are basic geometry."

Called by art/field_supply_20261005/field_supply_interior.py build() in place of its 5 Oct box-and-cylinder fittings
(set FS_PROPS=legacy in the environment to author the 5 Oct version again). Same anchors, footprints and record values
as before (COUNTER, CASE, CABINET, PACKWALL, SHELF, STAND, the pack hooks): routes, Tamsin's counter, the walk-in
colliders and the NPC points do not move. Shop-local Unity metres (see field_supply_interior.py); the closest intended
view is a customer at the counter, about 1 m away.

Construction: bevelled boxes in local frames, lathed (turned) parts for the nano cells and fittings, bent-rod hooks
and handles, printed labels from one atlas (labels/labels.png, cells in labels/labels.json). Parts:
  InteriorFittings  (wear channels on) steel, paint and timber of the fittings: bevels carry the worn-arris weight, so
                    Masonry Lit wears and grimes edges, handles and corners only.
  InteriorSupplies  (wear channels on) the stock: moulded medkit and trauma cases, machined nano cells and surge packs,
                    canvas bundles and webbing.
  InteriorLabels    printed labels and stencils (alpha-clipped atlas, UVs set in post_build from each label's frame).
  InteriorGlass, InteriorScreens, InteriorGlow, InteriorDeck (counter boards) as before.
"""
import json, math
from pathlib import Path
from mathutils import Vector
import ward_masonry as WM
from ward_masonry import drng, lerp

HERE = Path(__file__).resolve().parent
LABELS = json.loads((HERE / "labels/labels.json").read_text())
_labels = []          # (centre, right, up, n, w, h, cell) in Unity coordinates, for post_build


def FI():
    import field_supply_interior as m
    return m


def lod0():
    return WM.S.LOD == 0


def reset():
    _labels.clear()


# ======================================================================================================== primitives
def V(p):
    return Vector(p)


def obox(part, o, ex, ey, ez, lo, hi, mat, bev=0.0, segs=2, bid=0, skip=()):
    """Box in a local frame: corner = o + ex*x + ey*y + ez*z for (x, y, z) in [lo, hi]; ey is the box's 'up'.
    bev > 0 bevels every closed edge (deferred to Part.finalize, one segment at LOD1)."""
    o, ex, ey, ez = V(o), V(ex), V(ey), V(ez)

    def P(x, y, z):
        return tuple(o + ex * x + ey * y + ez * z)
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    c = [P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1), P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)]
    vs, made = part.hexa(c, mat, bid, skip)
    if bev > 0:
        edges = {e for f in made.values() for e in f.edges if len(e.link_faces) == 2}
        part.bevel_edges(list(edges), bev, segs)
    return vs, made


def rbox(part, lo, hi, mat, bev=0.0, segs=2, bid=0, skip=()):
    return obox(part, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), lo, hi, mat, bev, segs, bid, skip)


def lathe(part, a, axis, prof, mat, sides=16, bid=0, caps=True):
    """Turned part: prof = [(t, r), ...] along `axis` from `a` (metres). Repeated t gives a flat shoulder. Closed with
    end caps where the end radius is > 0. Faces get cylindrical UVs through the block's cyl axis."""
    a, ax = V(a), V(axis).normalized()
    if not lod0():
        sides = max(6, sides // 2)
    ref = Vector((0, 1, 0)) if abs(ax.y) < 0.9 else Vector((1, 0, 0))
    s1 = ax.cross(ref).normalized()
    s2 = ax.cross(s1).normalized()
    bm = part.bm
    idx = part.mi(mat)
    rings = []
    for t, r in prof:
        if r <= 1e-5:
            rings.append([bm.verts.new(a + ax * t)])
            continue
        rings.append([bm.verts.new(a + ax * t + (s1 * math.cos(2 * math.pi * i / sides) + s2 * math.sin(2 * math.pi * i / sides)) * r)
                      for i in range(sides)])
    fs = []
    for r0, r1 in zip(rings, rings[1:]):
        if len(r0) == 1 and len(r1) == 1:
            continue
        for i in range(sides):
            j = (i + 1) % sides
            if len(r0) == 1:
                fs.append(bm.faces.new([r0[0], r1[i], r1[j]]))
            elif len(r1) == 1:
                fs.append(bm.faces.new([r0[i], r0[j], r1[0]]))
            elif (r0[i].co - r1[i].co).length < 1e-7:
                continue
            else:
                fs.append(bm.faces.new([r0[i], r0[j], r1[j], r1[i]]))
    if caps:
        if len(rings[0]) > 1:
            fs.append(bm.faces.new(rings[0][::-1]))
        if len(rings[-1]) > 1:
            fs.append(bm.faces.new(rings[-1]))
    for f in fs:
        f.material_index = idx
        f[part.blk] = bid
    import bmesh
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return fs


def rod(part, pts, r, mat, sides=8, tip=None):
    """Bent rod (hooks, handles): straight runs with small spheres at the bends; tip = ball radius at the end."""
    part.tube(pts, r, mat, sides if lod0() else 6)
    if tip:
        part.sphere(pts[-1], tip, mat, 10 if lod0() else 6)


def screw(part, p, n, r=0.004, mat="VH_Steel", h=0.0025):
    """Domed or flat screw / bolt head standing on a face with outward normal n (LOD0 only)."""
    if not lod0():
        return
    lathe(part, p, n, [(0, r), (h * 0.5, r), (h, r * 0.55), (h, 0)], mat, 8)


def hexbolt(part, p, n, r=0.0065, h=0.005, mat="VH_Steel"):
    if not lod0():
        return
    lathe(part, p, n, [(0, r * 1.25), (0.0012, r * 1.25), (0.0012, r), (h, r), (h + 0.001, r * 0.7), (h + 0.001, 0)], mat, 6)


def label(s, c, n, up, w, h, cell, lift=0.0007):
    """A printed label/stencil quad of w x h metres centred on c on a face with outward normal n; up is the label's
    up. Its UVs come from labels.json in post_build."""
    c, n, up = V(c), V(n).normalized(), V(up).normalized()
    right = up.cross(-n).normalized()           # Unity: right = up x forward, the viewer looks along -n
    c = c + n * lift
    corners = [c - right * w / 2 - up * h / 2, c + right * w / 2 - up * h / 2, c + right * w / 2 + up * h / 2, c - right * w / 2 + up * h / 2]
    bm = s.ilabel.bm
    vs = [bm.verts.new(p) for p in corners]
    if (corners[1] - corners[0]).cross(corners[3] - corners[0]).dot(n) < 0:
        vs = vs[::-1]
    f = bm.faces.new(vs)
    f.material_index = s.ilabel.mi("FSP_Labels")
    f[s.ilabel.blk] = 0
    _labels.append((c, right, up, n, w, h, cell))


def post_build(part, ob):
    """Label UVs: every label face gets its atlas cell, mapped through the label's own frame (in Blender space after
    the kit's Unity -> Blender reflection)."""
    if "_InteriorLabels_" not in part.name:
        return
    U = WM.U
    size = LABELS["size"]
    ls = [(U(c), U(r), U(u), U(n), w, h, LABELS["cells"][cell]) for (c, r, u, n, w, h, cell) in _labels]
    uv = ob.data.uv_layers["UVMap"]
    verts = ob.data.vertices
    for poly in ob.data.polygons:
        cen = poly.center
        best = None
        for L in ls:
            o, r, u, n, w, h, cell = L
            d = cen - o
            if abs(d.dot(n)) < 2e-3 and abs(d.dot(r)) <= w / 2 + 1e-4 and abs(d.dot(u)) <= h / 2 + 1e-4:
                best = L
                break
        if best is None:
            continue
        o, r, u, n, w, h, (cx, cy, cw, ch) = best
        for li in poly.loop_indices:
            p = verts[ob.data.loops[li].vertex_index].co
            sx = max(0.0, min(1.0, (p - o).dot(r) / w + 0.5))
            ty = max(0.0, min(1.0, (p - o).dot(u) / h + 0.5))
            uv.data[li].uv = ((cx + sx * cw) / size, 1 - (cy + (1 - ty) * ch) / size)


def blk(part, key, tint=(0.5, 0.5, 0.5), cyl=None, jitter=0.0):
    """A block with a stable texture offset (no draw from the shop's layout RNG) and no vertex erosion."""
    rr = drng("fsp_blk", key)
    t = tuple(max(0.0, min(1.0, c * (1 + rr.uniform(-jitter, jitter)))) for c in tint)
    return part.new_block(tint=t, off=(rr.uniform(0, 8), rr.uniform(0, 8)), erode=0.0, cyl=cyl)


# ======================================================================================================== stock
def nano_cell(s, c, axis="y", length=0.13, r=0.024, detail=True, key=0):
    """Nano recharge cell: machined gunmetal end caps (knurled grip rings, chamfers), a smoked core behind four axial
    guard ribs, a thin cyan status ring under the top cap, a brass ring contact and centre pin on top."""
    sup = s.isup
    ax = V({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1), "-x": (-1, 0, 0)}[axis] if isinstance(axis, str) else axis).normalized()
    a = V(c) - ax * (length / 2)
    L = length
    sides = (16 if detail else 10)
    cap = 0.030 * L / 0.13
    b = blk(sup, ("cell", key), cyl=(tuple(a), tuple(ax)))
    if not lod0():
        # LOD1: one turned profile (caps, core, status ring) at six sides
        lathe(sup, a, ax, [(0, 0), (0, r * 0.9), (0.004, r), (cap, r), (cap, r * 0.82)], "FSP_Gunmetal", 12, b)
        lathe(sup, a, ax, [(cap, r * 0.82), (L - cap - 0.004, r * 0.82)], "FSP_CellCore", 12, b, caps=False)
        lathe(sup, a, ax, [(L - cap - 0.004, r * 0.86), (L - cap, r * 0.86)], "FS_NanoGlow", 12, b, caps=False)
        lathe(sup, a, ax, [(L - cap, r * 0.82), (L - cap, r), (L - 0.004, r), (L, r * 0.6), (L, 0)], "FSP_Gunmetal", 12, b)
        return
    knurl = []
    if detail and lod0():
        for k in range(2):
            t0 = 0.009 + k * 0.007
            knurl += [(t0, r), (t0 + 0.0015, r * 0.95), (t0 + 0.004, r * 0.95), (t0 + 0.0055, r)]
    bot = [(0, 0), (0, r * 0.45), (0.002, r * 0.5), (0.002, r * 0.9), (0.005, r)] + knurl + [(cap - 0.003, r), (cap, r * 0.9), (cap, r * 0.84)]
    lathe(sup, a, ax, bot, "FSP_Gunmetal", sides, b)
    top = [(L - cap, r * 0.84), (L - cap, r * 0.9), (L - cap + 0.003, r)]
    top += [(L - 0.006, r), (L - 0.003, r * 0.9), (L - 0.003, r * 0.62), (L, r * 0.6), (L, 0)]
    lathe(sup, a, ax, top, "FSP_Gunmetal", sides, b)
    # status ring just under the top cap (restrained cyan), core between the caps
    lathe(sup, a, ax, [(L - cap - 0.004, r * 0.86), (L - cap, r * 0.86)], "FS_NanoGlow", sides, b, caps=False)
    lathe(sup, a, ax, [(cap, r * 0.8), (L - cap - 0.004, r * 0.8)], "FSP_CellCore", sides, b, caps=False)
    # top contacts: brass ring and centre pin
    if lod0():
        lathe(sup, a + ax * L, ax, [(0, r * 0.42), (0.0015, r * 0.42), (0.0015, r * 0.3), (0, r * 0.3)], "VH_Brass", 12, caps=False)
        lathe(sup, a + ax * L, ax, [(0, r * 0.13), (0.004, r * 0.13), (0.005, r * 0.08), (0.005, 0)], "VH_Brass", 8)
    # guard ribs over the core
    if detail:
        ref = Vector((0, 1, 0)) if abs(ax.y) < 0.9 else Vector((1, 0, 0))
        e1 = ax.cross(ref).normalized()
        e2 = ax.cross(e1).normalized()
        n_ribs = 4 if lod0() else 3
        for k in range(n_ribs):
            th = 2 * math.pi * (k + 0.5) / n_ribs
            rd = e1 * math.cos(th) + e2 * math.sin(th)
            tg = ax.cross(rd)
            o = a + rd * (r * 0.84)
            obox(sup, o, tg, ax, rd, (-0.0028, cap - 0.001, 0.0), (0.0028, L - cap + 0.001, r * 0.16), "FSP_Gunmetal",
                 0.0008 if lod0() else 0.0, 1, b)


def surge_pack(s, base, face=(-1, 0, 0), key=0):
    """Nano surge pack: two cells clamped upright on a machined base plate either side of a finned regulator with a
    cyan status window, a rubber-gripped carry bail over the top; label on the plate's front edge."""
    sup = s.isup
    x, y, z = base
    b = blk(sup, ("surge", key))
    rbox(sup, (x - 0.055, y, z - 0.095), (x + 0.055, y + 0.014, z + 0.095), "FSP_Gunmetal", 0.003, 1, b)
    for i, dz in enumerate((-0.05, 0.05)):
        nano_cell(s, (x, y + 0.014 + 0.07, z + dz), axis="y", length=0.14, r=0.026, key=(key, i))
        for yy in (y + 0.04, y + 0.12):
            lathe(sup, (x, yy, z + dz), (0, 1, 0), [(0, 0.0285), (0.012, 0.0285)], "VH_Steel", 16, b, caps=False)
    # regulator: moulded block, fins, a status window on the front
    rbox(sup, (x - 0.03, y + 0.014, z - 0.022), (x + 0.03, y + 0.135, z + 0.022), "FSP_MouldGrey", 0.004, 2, b)
    if lod0():
        for k in range(5):
            yy = y + 0.05 + k * 0.016
            rbox(sup, (x - 0.036, yy, z - 0.026), (x + 0.036, yy + 0.004, z + 0.026), "VH_Steel", 0.001, 1, b)
    rbox(sup, (x - 0.0335, y + 0.03, z - 0.012), (x - 0.03, y + 0.042, z + 0.012), "FS_NanoGlow")
    # carry bail
    rod(sup, [(x, y + 0.155, z - 0.05), (x, y + 0.19, z - 0.035), (x, y + 0.19, z + 0.035), (x, y + 0.155, z + 0.05)], 0.004, "VH_Steel", 8)
    lathe(sup, (x, y + 0.19, z - 0.028), (0, 0, 1), [(0, 0.0075), (0.056, 0.0075)], "VH_Rubber", 10, b)
    label(s, (x - 0.055, y + 0.007, z), (-1, 0, 0), (0, 1, 0), 0.056, 0.0125, "surge_tag")


def medkit(s, c, n, up, w=0.26, h=0.15, dpt=0.11, kind="med", key=0, part=None):
    """Moulded medical case. c = centre of the lid face, n = the lid's outward normal, up = the handle side. Lid and
    tray shells with rounded mouldings either side of a rubber gasket, a raised label panel, two steel draw latches
    across the seam, a rubber-gripped handle on the top edge."""
    sup = part or s.isup
    n, up = V(n).normalized(), V(up).normalized()
    R = up.cross(-n).normalized()
    c = V(c)
    mat = {"med": "FSP_MouldRed", "trauma": "FSP_MouldOlive"}[kind]
    b = blk(sup, ("kit", key), jitter=0.06)
    rad = min(0.014, h * 0.1)
    lid = dpt * 0.42
    # local frame: x along R, y along up, z into the case (-n); origin = lid face centre
    def F(lo, hi, m, bev, segs=3, skip=()):
        return obox(sup, c, R, up, -n, lo, hi, m, bev, segs, b, skip)
    F((-w / 2, -h / 2, 0.0), (w / 2, h / 2, lid - 0.003), mat, rad, 3)
    F((-w / 2, -h / 2, lid + 0.003), (w / 2, h / 2, dpt), mat, rad, 3)
    F((-w / 2 + 0.004, -h / 2 + 0.004, lid - 0.005), (w / 2 - 0.004, h / 2 - 0.004, lid + 0.005), "VH_Rubber", 0.002, 1)
    # raised label panel on the lid
    pw, ph = w - 0.05, h - 0.045
    F((-pw / 2, -ph / 2 - 0.004, -0.003), (pw / 2, ph / 2 - 0.004, 0.002), mat, 0.003, 2)
    pc = c + n * 0.003 - up * 0.004
    if kind == "med":
        sz = min(pw, ph) * 0.86
        label(s, pc, n, up, sz, sz, "cross_lid")
    else:
        lw = min(pw * 0.92, ph * 1.84)
        label(s, pc, n, up, lw, lw / 2, "trauma")
    # draw latches across the seam on the top edge, near the ends
    for side in ((-1, 1) if lod0() else ()):
        zx = side * (w / 2 - 0.05)
        top = h / 2
        F((zx - 0.016, top - 0.002, lid - 0.022), (zx + 0.016, top + 0.006, lid + 0.022), "VH_Steel", 0.0015, 1)
        F((zx - 0.011, top + 0.006, lid - 0.018), (zx + 0.011, top + 0.009, lid + 0.006), "VH_Steel", 0.001, 1)
        if lod0():
            F((zx - 0.006, top + 0.009, lid - 0.004), (zx + 0.006, top + 0.012, lid + 0.004), "VH_Dark", 0.0, 1)
    # handle: two moulded posts and a gripped bar along the top edge, over the tray (hinge side away from the lid)
    hz = lid + (dpt - lid) * 0.5
    for side in (-1, 1):
        F((side * 0.05 - 0.012, h / 2 - 0.002, hz - 0.012), (side * 0.05 + 0.012, h / 2 + 0.014, hz + 0.012), mat, 0.004, 2)
    pa = c + up * (h / 2 + 0.022) - n * hz
    lathe(sup, pa - R * 0.062, R, [(0, 0.0085), (0.124, 0.0085)], "VH_Rubber", 12, b)
    if lod0():
        for k in range(6):
            lathe(sup, pa - R * 0.05 + R * (k * 0.02), R, [(0, 0.0092), (0.008, 0.0092)], "VH_Rubber", 12, b, caps=False)


def canvas_bundle(s, lo, hi, key=0, tag=None, tag_face=None):
    """A folded canvas bundle (spare packs, folded webbing) tied with two webbing straps with steel cam buckles."""
    sup = s.isup
    b = blk(sup, ("bundle", key), tint=(0.5, 0.5, 0.5), jitter=0.08)
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    rbox(sup, lo, hi, "FSP_Canvas", min(0.025, (y1 - y0) * 0.3), 3, b)
    long_x = (x1 - x0) > (z1 - z0)
    for t in (0.28, 0.72):
        if long_x:
            xs = lerp(x0, x1, t)
            rbox(sup, (xs - 0.013, y0 - 0.003, z0 - 0.003), (xs + 0.013, y1 + 0.003, z1 + 0.003), "FSP_Webbing", 0.002, 1, b)
            if lod0():
                rbox(sup, (xs - 0.018, y1 + 0.002, lerp(z0, z1, 0.5) - 0.02), (xs + 0.018, y1 + 0.008, lerp(z0, z1, 0.5) + 0.02), "VH_Steel", 0.0015, 1)
        else:
            zs = lerp(z0, z1, t)
            rbox(sup, (x0 - 0.003, y0 - 0.003, zs - 0.013), (x1 + 0.003, y1 + 0.003, zs + 0.013), "FSP_Webbing", 0.002, 1, b)
            if lod0():
                rbox(sup, (lerp(x0, x1, 0.5) - 0.02, y1 + 0.002, zs - 0.018), (lerp(x0, x1, 0.5) + 0.02, y1 + 0.008, zs + 0.018), "VH_Steel", 0.0015, 1)
    if tag and tag_face:
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        nx, ny, nz = tag_face
        p = (x1 if nx > 0 else x0 if nx < 0 else cx, cy, z1 if nz > 0 else z0 if nz < 0 else cz)
        label(s, p, tag_face, (0, 1, 0), 0.09, 0.045, tag, lift=0.004)


def webbing_roll(s, c, axis, length, r, key=0):
    """A roll of webbing: wound tape (stepped radii on the end faces) with a steel buckle tucked under the tail."""
    sup = s.isup
    ax = V(axis).normalized()
    a = V(c) - ax * (length / 2)
    b = blk(sup, ("roll", key), cyl=(tuple(a), tuple(ax)), jitter=0.06)
    prof = [(0.0, 0.0), (0.0, r * 0.28)]
    for k in range(5 if lod0() else 2):
        rr = r * (0.28 + 0.72 * (k + 1) / (5 if lod0() else 2))
        prof += [(0.002 if k % 2 else 0.0, rr)]
    prof += [(0.004, r), (length - 0.004, r), (length, r * 0.97)]
    for k in range(5 if lod0() else 2):
        rr = r * (1 - 0.72 * (k + 1) / (5 if lod0() else 2))
        prof += [(length - (0.002 if k % 2 else 0.0), max(rr, r * 0.28))]
    prof += [(length, 0.0)]
    lathe(sup, a, ax, prof, "FSP_Webbing", 16, b)


# ======================================================================================================== counter
def counter(s):
    """Tamsin's counter on the same footprint: a welded box-section frame with pressed teal panels (bolted, swaged),
    bare steel kick plates, a four-board timber top with a steel angle nosing, her stock shelf, and the glazed cell case
    at the rear end (angle-iron frame, inset panes, felt tray with rubber cradles)."""
    F = FI()
    m, d, sup, gl = s.ifit, s.ideck, s.isup, s.iglass
    c = F.COUNTER
    B = F.BASE
    x0, x1, z0, z1, top = c["x0"], c["x1"], c["z0"], c["z1"], c["top"]
    bf = blk(m, "counter_frame")
    bt = blk(m, "counter_teal", tint=(0.5, 0.5, 0.5))
    # recessed plinth
    rbox(m, (x0 + 0.05, B, z0 + 0.05), (x1 - 0.03, B + 0.1, z1 - 0.05), "VH_Dark", 0.004, 1, bf, skip=("bottom",))
    # frame: 40 mm box-section posts and rails
    posts_z = [z0, lerp(z0, z1, 1 / 3), lerp(z0, z1, 2 / 3), z1]
    for i, pz in enumerate(posts_z):
        for px in ((x0, x1 - 0.04) if i in (0, 3) else (x0,)):
            zz = min(max(pz, z0 + 0.02), z1 - 0.02)
            rbox(m, (px - 0.02, B + 0.08, zz - 0.02), (px + 0.02, top - 0.03, zz + 0.02), "VH_Steel", 0.003, 1, bf)
    for yy in (B + 0.1, top - 0.07):
        rbox(m, (x0 - 0.018, yy, z0 + 0.02), (x0 + 0.018, yy + 0.036, z1 - 0.02), "VH_Steel", 0.003, 1, bf)
        for zz in (z0, z1):
            rbox(m, (x0 + 0.02, yy, zz - 0.018), (x1 - 0.06, yy + 0.036, zz + 0.018), "VH_Steel", 0.003, 1, bf)
    # front bays: pressed teal panels with a swaged inner field, bolts at the corners, bare steel kick plates
    for i, (a, b2) in enumerate(zip(posts_z, posts_z[1:])):
        za, zb = a + 0.024, b2 - 0.024
        ya, yb = B + 0.14, top - 0.075
        rbox(m, (x0 - 0.03, ya, za), (x0 - 0.018, yb, zb), "FSP_PaintTeal", 0.003, 1, bt)
        rbox(m, (x0 - 0.034, ya + 0.06, za + 0.06), (x0 - 0.029, yb - 0.06, zb - 0.06), "FSP_PaintTeal", 0.004, 2, bt)
        for yy in (ya + 0.025, yb - 0.025):
            for zz in (za + 0.025, (za + zb) / 2, zb - 0.025):
                hexbolt(s.ifit, (x0 - 0.03, yy, zz), (-1, 0, 0), 0.006, 0.004)
        rbox(m, (x0 - 0.036, B + 0.13, za + 0.02), (x0 - 0.03, B + 0.3, zb - 0.02), "VH_Steel", 0.002, 1, bf)
        if lod0():
            for zz in (za + 0.06, zb - 0.06):
                screw(m, (x0 - 0.036, B + 0.215, zz), (-1, 0, 0), 0.005)
    # end panels
    for zz, sg in ((z1, 1), (z0, -1)):
        za, zb = sorted((zz + sg * 0.018, zz + sg * 0.03))
        rbox(m, (x0 + 0.024, B + 0.14, za), (x1 - 0.064, top - 0.075, zb), "FSP_PaintTeal", 0.003, 1, bt)
        za2, zb2 = sorted((zz + sg * 0.03, zz + sg * 0.034))
        rbox(m, (x0 + 0.08, B + 0.2, za2), (x1 - 0.12, top - 0.135, zb2), "FSP_PaintTeal", 0.004, 2, bt)
    # timber top: four boards along z, 3 mm gaps, rounded arrises; steel angle nosing on the customer edge
    tx0, tx1 = x0 - 0.07, x1 + 0.05
    nb = 4
    for k in range(nb):
        rr = drng("fsp_top", k)
        bx0 = lerp(tx0, tx1, k / nb) + (0.0015 if k else 0.0)
        bx1 = lerp(tx0, tx1, (k + 1) / nb) - (0.0015 if k < nb - 1 else 0.0)
        bid = d.new_block(off=(rr.uniform(0, 8), rr.uniform(0, 8)), tint=(0.5, 0.5, 0.5), erode=0.0)
        rbox(d, (bx0, top, z0 - 0.06), (bx1, top + 0.055 - rr.uniform(0, 0.002), z1 + 0.06), "SS_Timber", 0.005, 2, bid)
    rbox(m, (tx0 - 0.006, top - 0.03, z0 - 0.06), (tx0, top + 0.058, z1 + 0.06), "VH_Steel", 0.0015, 1, bf)
    rbox(m, (tx0 - 0.006, top + 0.055, z0 - 0.06), (tx0 + 0.045, top + 0.061, z1 + 0.06), "VH_Steel", 0.0015, 1, bf)
    if lod0():
        zz = z0 + 0.1
        while zz < z1:
            screw(m, (tx0 + 0.02, top + 0.061, zz), (0, 1, 0), 0.0045, h=0.0012)
            zz += 0.3
    # her side: a folded steel shelf with stock
    rbox(m, (x0 + 0.06, B + 0.42, z0 + 0.06), (x1 - 0.05, B + 0.445, z1 - 0.06), "VH_PaintedSteel", 0.002, 1, bf)
    rbox(m, (x1 - 0.05, B + 0.39, z0 + 0.06), (x1 - 0.045, B + 0.445, z1 - 0.06), "VH_PaintedSteel", 0.0015, 1, bf)
    yb = B + 0.445
    medkit(s, (x0 + 0.24, yb + 0.11, z1 - 0.3), (0, 1, 0), (1, 0, 0), w=0.26, h=0.15, dpt=0.11, key="u0")
    medkit(s, (x0 + 0.24, yb + 0.11, z1 - 0.62), (0, 1, 0), (1, 0, 0), w=0.28, h=0.16, dpt=0.11, kind="trauma", key="u1")
    canvas_bundle(s, (x0 + 0.12, yb, z1 - 1.12), (x0 + 0.48, yb + 0.13, z1 - 0.82), key="u2")
    medkit(s, (x0 + 0.24, yb + 0.11, z1 - 1.42), (0, 1, 0), (1, 0, 0), w=0.26, h=0.15, dpt=0.11, key="u3")
    # glazed case on the rear end
    ty = top + 0.055
    cz0, cz1, ch = F.CASE["z0"], F.CASE["z1"], F.CASE["h"]
    cx0, cx1 = x0 - 0.02, x1 - 0.02
    bc = blk(m, "case")
    rbox(m, (cx0 - 0.012, ty, cz0 - 0.012), (cx1 + 0.012, ty + 0.035, cz1 + 0.012), "VH_PaintedSteel", 0.003, 1, bc)
    rbox(sup, (cx0 + 0.008, ty + 0.035, cz0 + 0.008), (cx1 - 0.008, ty + 0.04, cz1 - 0.008), "FS_Felt", 0.0, 1)
    for (px, pz) in ((cx0, cz0), (cx0, cz1), (cx1, cz0), (cx1, cz1)):
        sx = -1 if px == cx0 else 1
        sz = -1 if pz == cz0 else 1
        rbox(m, (min(px, px + sx * 0.014), ty + 0.035, min(pz, pz + sz * 0.002)), (max(px, px + sx * 0.014), ty + ch, max(pz, pz + sz * 0.002)), "VH_Steel", 0.0008, 1, bc)
        rbox(m, (min(px, px + sx * 0.002), ty + 0.035, min(pz, pz + sz * 0.014)), (max(px, px + sx * 0.002), ty + ch, max(pz, pz + sz * 0.014)), "VH_Steel", 0.0008, 1, bc)
    for (lo, hi) in (((cx0 - 0.002, ty + ch - 0.016, cz0 - 0.002), (cx1 + 0.002, ty + ch, cz0 + 0.014)),
                     ((cx0 - 0.002, ty + ch - 0.016, cz1 - 0.014), (cx1 + 0.002, ty + ch, cz1 + 0.002)),
                     ((cx0 - 0.002, ty + ch - 0.016, cz0 - 0.002), (cx0 + 0.014, ty + ch, cz1 + 0.002)),
                     ((cx1 - 0.014, ty + ch - 0.016, cz0 - 0.002), (cx1 + 0.002, ty + ch, cz1 + 0.002))):
        rbox(m, lo, hi, "VH_Steel", 0.001, 1, bc)
    gi = 0.006
    rbox(gl, (cx0 + gi - 0.003, ty + 0.04, cz0 + 0.004), (cx0 + gi, ty + ch - 0.016, cz1 - 0.004), "FS_CaseGlass")
    rbox(gl, (cx1 - gi, ty + 0.04, cz0 + 0.004), (cx1 - gi + 0.003, ty + ch - 0.016, cz1 - 0.004), "FS_CaseGlass")
    rbox(gl, (cx0 + 0.004, ty + 0.04, cz0 + gi - 0.003), (cx1 - 0.004, ty + ch - 0.016, cz0 + gi), "FS_CaseGlass")
    rbox(gl, (cx0 + 0.004, ty + 0.04, cz1 - gi), (cx1 - 0.004, ty + ch - 0.016, cz1 - gi + 0.003), "FS_CaseGlass")
    rbox(gl, (cx0 + 0.004, ty + ch - 0.012, cz0 + 0.004), (cx1 - 0.004, ty + ch - 0.009, cz1 - 0.004), "FS_CaseGlass")
    # brass lock on the customer side of the lid frame
    lathe(m, (cx0 - 0.002, ty + ch - 0.008, (cz0 + cz1) / 2), (-1, 0, 0), [(0, 0.009), (0.004, 0.009), (0.005, 0.006), (0.005, 0)], "VH_Brass", 12)
    label(s, (cx0 - 0.012, ty + 0.0175, lerp(cz0, cz1, 0.68)), (-1, 0, 0), (0, 1, 0), 0.056, 0.028, "nano_tag")
    # cells in rubber cradles, two surge packs at the back
    for i in range(6):
        zc = lerp(cz0 + 0.1, cz1 - 0.1, i / 5)
        xc = lerp(cx0, cx1, 0.42)
        for dx in (-0.045, 0.045):
            rbox(sup, (xc + dx - 0.008, ty + 0.04, zc - 0.03), (xc + dx + 0.008, ty + 0.052, zc + 0.03), "VH_Rubber", 0.003, 1)
        nano_cell(s, (xc, ty + 0.04 + 0.026, zc), axis="x", length=0.13, key=("case", i))
    for i in range(2):
        surge_pack(s, (lerp(cx0, cx1, 0.8), ty + 0.04, lerp(cz0 + 0.22, cz1 - 0.22, i)), key=("case", i))


# ======================================================================================================== cabinet
def cabinet(s):
    """The med and nano cabinet on the north wall behind Tamsin: a painted steel carcass with a face frame, a stencilled
    fascia, two glazed doors in bevelled box-section frames on three knuckle hinges each, D-pulls and a brass lock on the
    meeting stiles, folded steel shelves; stock as before (cases, racked cells, surge packs); the enamel plaque above."""
    F = FI()
    m, gl, sup = s.ifit, s.iglass, s.isup
    c = F.CABINET
    x0, x1, z0, z1, y0, y1 = c["x0"], c["x1"], c["z0"], c["z1"], c["y0"], c["y1"]
    XI = F.XI
    t = 0.02
    b = blk(m, "cabinet")
    pm = "VH_PaintedSteel"
    rbox(m, (x0 + 0.02, y0, z0), (x1, y0 + t, z1), pm, 0.003, 1, b)                    # bottom
    rbox(m, (x0 - 0.012, y1 - t, z0 - 0.012), (x1, y1, z1 + 0.012), pm, 0.005, 2, b)    # top with a small overhang
    rbox(m, (x0 + 0.02, y0, z0), (x1, y1 - t, z0 + t), pm, 0.003, 1, b)
    rbox(m, (x0 + 0.02, y0, z1 - t), (x1, y1 - t, z1), pm, 0.003, 1, b)
    rbox(m, (x1 - 0.012, y0, z0), (x1, y1, z1), "VH_PaintedSteel", 0.0, 1, b)            # back
    # wall brackets under the carcass
    for zz in (z0 + 0.2, z1 - 0.2):
        rbox(m, (x1 - 0.2, y0 - 0.035, zz - 0.02), (x1 - 0.01, y0 - 0.005, zz + 0.02), "VH_Steel", 0.002, 1, b)
        rbox(m, (x1 - 0.012, y0 - 0.16, zz - 0.02), (x1 - 0.004, y0 - 0.005, zz + 0.02), "VH_Steel", 0.002, 1, b)
        hexbolt(m, (x1 - 0.012, y0 - 0.12, zz), (-1, 0, 0))
    zm = (z0 + z1) / 2
    yf = y1 - 0.095            # door head; fascia above
    # face frame: stiles, rails, the centre mullion and the fascia
    ff = 0.03
    for (lo, hi) in (((x0 - 0.004, y0, z0), (x0 + 0.02, y1 - t, z0 + ff)), ((x0 - 0.004, y0, z1 - ff), (x0 + 0.02, y1 - t, z1)),
                     ((x0 - 0.004, y0, z0), (x0 + 0.02, y0 + 0.04, z1)), ((x0 - 0.004, yf, z0), (x0 + 0.02, y1 - t, z1)),
                     ((x0 - 0.004, y0, zm - 0.014), (x0 + 0.02, yf, zm + 0.014))):
        rbox(m, lo, hi, pm, 0.003, 2, b)
    label(s, (x0 - 0.004, (yf + y1 - t) / 2, zm), (-1, 0, 0), (0, 1, 0), 0.3, 0.075, "stencil_mednano")
    label(s, (x0 - 0.004, y0 + 0.02, zm), (-1, 0, 0), (0, 1, 0), 0.14, 0.035, "keep_locked")
    # shelves: folded steel with a front lip
    shelves = [y0 + 0.04, y0 + 0.47, y0 + 0.86]
    for yy in shelves[1:]:
        rbox(m, (x0 + 0.03, yy - 0.012, z0 + t), (x1 - 0.012, yy, z1 - t), "VH_Steel", 0.0015, 1, b)
        rbox(m, (x0 + 0.03, yy - 0.03, z0 + t), (x0 + 0.036, yy, z1 - t), "VH_Steel", 0.0015, 1, b)
    # doors (closed): box-section frames, inset glass, hinges on the outer stiles, D-pulls and a lock at the meeting stiles
    for side, (za, zb) in enumerate(((z0 + ff + 0.002, zm - 0.016), (zm + 0.016, z1 - ff - 0.002))):
        bd = blk(m, ("door", side))
        ya, yb = y0 + 0.042, yf - 0.002
        fw = 0.038
        for (lo, hi) in (((x0 - 0.026, ya, za), (x0 - 0.004, yb, za + fw)), ((x0 - 0.026, ya, zb - fw), (x0 - 0.004, yb, zb)),
                         ((x0 - 0.026, ya, za + fw), (x0 - 0.004, ya + fw, zb - fw)), ((x0 - 0.026, yb - fw, za + fw), (x0 - 0.004, yb, zb - fw))):
            rbox(m, lo, hi, pm, 0.004, 2, bd)
        rbox(gl, (x0 - 0.017, ya + fw - 0.004, za + fw - 0.004), (x0 - 0.013, yb - fw + 0.004, zb - fw + 0.004), "FS_CaseGlass")
        hz = za if side == 0 else zb             # hinge edge
        for yy in (ya + 0.12, (ya + yb) / 2, yb - 0.12):
            lathe(m, (x0 - 0.03, yy - 0.035, hz), (0, 1, 0), [(0, 0), (0, 0.007), (0.002, 0.008), (0.068, 0.008), (0.07, 0.007), (0.07, 0)], "VH_Steel", 10)
            rbox(m, (x0 - 0.026, yy - 0.03, min(hz, hz + (0.025 if side == 0 else -0.025))), (x0 - 0.024, yy + 0.03, max(hz, hz + (0.025 if side == 0 else -0.025))), "VH_Steel", 0.0, 1)
        pz = zb - 0.022 if side == 0 else za + 0.022  # pull on the meeting stile
        ym = (ya + yb) / 2
        for yy in (ym - 0.07, ym + 0.07):
            lathe(m, (x0 - 0.026, yy, pz), (-1, 0, 0), [(0, 0.008), (0.004, 0.008), (0.006, 0.0055), (0.006, 0)], "VH_Steel", 10)
        rod(m, [(x0 - 0.03, ym - 0.07, pz), (x0 - 0.055, ym - 0.06, pz), (x0 - 0.055, ym + 0.06, pz), (x0 - 0.03, ym + 0.07, pz)], 0.0055, "VH_Steel", 10)
        if side == 0:
            lathe(m, (x0 - 0.026, ym + 0.13, pz), (-1, 0, 0), [(0, 0.008), (0.005, 0.008), (0.006, 0.0065), (0.006, 0)], "VH_Brass", 12)
            if lod0():
                rbox(m, (x0 - 0.0325, ym + 0.124, pz - 0.0008), (x0 - 0.0315, ym + 0.136, pz + 0.0008), "VH_Dark")
    # stock: bottom shelf cases standing with the lids out, middle shelf racked cells, top shelf surge packs and pouches
    xs = x0 + 0.03
    k = 0
    for (za, zb) in ((z0 + t + 0.02, zm - 0.03), (zm + 0.03, z1 - t - 0.02)):
        z = za
        while True:
            trauma = k % 3 == 2
            w = 0.3 if trauma else 0.26
            if z + w > zb:
                break
            h = 0.17 if trauma else 0.15
            medkit(s, (xs, shelves[0] + h / 2, z + w / 2), (-1, 0, 0), (0, 1, 0), w=w, h=h, dpt=0.24,
                   kind="trauma" if trauma else "med", key=("cab", k))
            z += w + 0.03
            k += 1
    for side, (za, zb) in enumerate(((z0 + 0.05, zm - 0.04), (zm + 0.04, z1 - 0.05))):
        rbox(sup, (x0 + 0.05, shelves[1], za), (x1 - 0.03, shelves[1] + 0.012, zb), "VH_Dark", 0.002, 1)
        rbox(sup, (x0 + 0.05, shelves[1] + 0.05, za), (x1 - 0.03, shelves[1] + 0.058, zb), "VH_Steel", 0.0015, 1)
        for row in range(2):
            xr = x0 + 0.1 + row * 0.11
            n = 6
            for i in range(n):
                nano_cell(s, (xr, shelves[1] + 0.012 + 0.065, lerp(za + 0.04, zb - 0.04, i / (n - 1))), axis="y",
                          length=0.13, detail=False, key=("cab", side, row, i))
    for i, zc in enumerate((z0 + 0.15, z0 + 0.4, zm + 0.18, zm + 0.44, z1 - 0.2)):
        if i % 2 == 0:
            surge_pack(s, (x0 + 0.16, shelves[2], zc), key=("cab", i))
        else:
            canvas_bundle(s, (x0 + 0.07, shelves[2], zc - 0.1), (x0 + 0.27, shelves[2] + 0.11, zc + 0.1), key=("cab", i))
    # enamel plaque over the cabinet: a domed white disc with a rolled rim, red cross, four screws
    pz, py = zm, y1 + 0.22
    lathe(m, (XI - 0.004, py, pz), (-1, 0, 0), [(0, 0.16), (0.012, 0.16), (0.016, 0.152), (0.017, 0.14), (0.017, 0.0)], "FS_MedWhite", 32)
    rbox(m, (XI - 0.0222, py - 0.028, pz - 0.095), (XI - 0.0205, py + 0.028, pz + 0.095), "FS_MedRed", 0.0, 1)
    rbox(m, (XI - 0.0222, py - 0.095, pz - 0.028), (XI - 0.0205, py + 0.095, pz + 0.028), "FS_MedRed", 0.0, 1)
    for th in (45, 135, 225, 315):
        screw(m, (XI - 0.016, py + 0.135 * math.sin(math.radians(th)), pz + 0.135 * math.cos(math.radians(th))), (-1, 0, 0), 0.005)


# ======================================================================================================== pack wall
def pack_wall(s):
    """Rear-wall pack rack: slotted C-channel uprights on anchored base plates, two box-section hook rails on bolted
    cleats, bent-rod hooks with ball tips on welded plates (hook points as before), a slatted shelf on gusseted brackets
    with folded stock and webbing rolls."""
    F = FI()
    m = s.ifit
    p = F.PACKWALL
    B = F.BASE
    z = p["z"]
    b = blk(m, "packwall")
    ups = [p["x0"] + i * (p["x1"] - p["x0"]) / 4 for i in range(5)]
    for x in ups:
        rbox(m, (x - 0.025, B + 0.05, z), (x + 0.025, 2.75, z + 0.005), "VH_PaintedSteel", 0.0, 1, b)
        for sx in (-1, 1):
            rbox(m, (x + sx * 0.025 - (0.004 if sx > 0 else 0), B + 0.05, z), (x + sx * 0.025 + (0.0 if sx > 0 else 0.004), 2.75, z + 0.04),
                 "VH_PaintedSteel", 0.0012, 1, b)
        if lod0():
            yy = B + 0.2
            while yy < 2.68:
                rbox(m, (x - 0.007, yy, z + 0.005), (x + 0.007, yy + 0.028, z + 0.0058), "VH_Dark")
                yy += 0.1
        rbox(m, (x - 0.06, B, z), (x + 0.06, B + 0.008, z + 0.09), "VH_Steel", 0.002, 1, b)
        for sx in (-0.042, 0.042):
            hexbolt(m, (x + sx, B + 0.008, z + 0.065), (0, 1, 0), 0.006, 0.006)
        rbox(m, (x - 0.035, 2.75, z), (x + 0.035, 2.758, z + 0.05), "VH_Steel", 0.0015, 1, b)
        for yy in (0.62, 2.62):
            hexbolt(m, (x, yy, z + 0.0058), (0, 0, 1), 0.006, 0.005)
    hooks = []
    for name, ry, xs in (("top", p["rail_top"], [lerp(p["x0"], p["x1"], (i + 0.5) / 4) for i in range(4)]),
                         ("low", p["rail_low"], [lerp(p["x0"], p["x1"], i / 4) for i in (0.5, 1.5, 2.5, 3.5)])):
        rbox(m, (p["x0"] - 0.05, ry - 0.025, z + 0.04), (p["x1"] + 0.05, ry + 0.025, z + 0.07), "VH_Steel", 0.003, 1, b)
        for ex in (p["x0"] - 0.05, p["x1"] + 0.05):
            rbox(m, (ex - 0.003, ry - 0.022, z + 0.042), (ex + 0.003, ry + 0.022, z + 0.068), "VH_Rubber", 0.002, 1)
        for x in ups:
            rbox(m, (x - 0.02, ry - 0.035, z + 0.04), (x + 0.02, ry + 0.035, z + 0.044), "VH_Steel", 0.0015, 1, b)
            for yy in (ry - 0.03, ry + 0.03):
                screw(m, (x, yy, z + 0.044), (0, 0, 1), 0.0045)
        for i, x in enumerate(xs):
            if name == "low" and i % 2 == 1:
                continue          # the low rail's hooks stagger under the gaps between the top row's packs
            rbox(m, (x - 0.02, ry - 0.03, z + 0.07), (x + 0.02, ry + 0.03, z + 0.075), "VH_Steel", 0.0015, 1, b)
            for yy in (ry - 0.018, ry + 0.018):
                screw(m, (x, yy, z + 0.075), (0, 0, 1), 0.004)
            rod(m, [(x, ry, z + 0.075), (x, ry, z + 0.2), (x, ry + 0.06, z + 0.24)], 0.0075, "VH_Steel", 8, tip=0.011)
            hooks.append({"name": f"{name}_{i}", "pos": [round(x, 3), round(ry, 3), round(z + 0.2, 3)], "facing": [0, 0, 1]})
    # slatted timber shelf on gusseted brackets
    sy = p["shelf"]
    for x in ups[1:-1]:
        m.closed_solid([(x - 0.003, sy, z + 0.04), (x - 0.003, sy, z + 0.4), (x - 0.003, sy - 0.2, z + 0.04),
                        (x + 0.003, sy, z + 0.04), (x + 0.003, sy, z + 0.4), (x + 0.003, sy - 0.2, z + 0.04)],
                       [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]], "VH_PaintedSteel", b)
        rbox(m, (x - 0.02, sy - 0.006, z + 0.04), (x + 0.02, sy, z + 0.4), "VH_PaintedSteel", 0.0015, 1, b)
    for k in range(4):
        rr = drng("fs_slat", k)
        bid = s.ifit.new_block(off=(rr.uniform(0, 8), rr.uniform(0, 8)), tint=(0.5, 0.5, 0.5), erode=0.0)
        za = z + 0.06 + k * 0.088
        rbox(m, (p["x0"] + 0.4, sy, za), (p["x1"] - 0.4, sy + 0.028 - rr.uniform(0, 0.002), za + 0.075), "SS_Timber", 0.004, 2, bid)
        for x in ups[1:-1]:
            screw(m, (x, sy + 0.028, za + 0.0375), (0, 1, 0), 0.004, h=0.0012)
    # folded stock: canvas bundles with straps, webbing rolls lying along the shelf
    x = p["x0"] + 0.5
    k = 0
    tags = ["tag_field", None, "tag_rucksack", None]
    while x < p["x1"] - 0.7:
        rr = drng("fs_stock", k)
        ww = rr.uniform(0.28, 0.4)
        if k % 3 == 2:
            webbing_roll(s, (x + ww / 2, sy + 0.03 + 0.065, z + 0.22), (1, 0, 0), ww * 0.5, 0.065, key=k)
            webbing_roll(s, (x + ww / 2 + 0.02, sy + 0.03 + 0.05, z + 0.34), (0, 0, 1), 0.05, 0.05, key=(k, 1))
        else:
            canvas_bundle(s, (x, sy + 0.028, z + 0.08), (x + ww, sy + 0.028 + rr.uniform(0.1, 0.16), z + 0.36), key=("pw", k),
                          tag=tags[k % 4], tag_face=(0, 0, 1))
        x += ww + rr.uniform(0.05, 0.12)
        k += 1
    s.rec.setdefault("_hooks", []).extend(hooks)


# ======================================================================================================== magazine shelf
def _slate(s, i, z_left, y_bottom, w, h, tilt, x_face, key):
    """A rugged field slate leaning back on a tier: moulded bezel with rubber corner bumpers and a status LED; its
    screen (cover i of the atlas, UVs exactly as the 5 Oct shelf) sits 1 mm proud of the bezel."""
    F = FI()
    m, sc, sup = s.ifit, s.iscreen, s.isup
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def P(zz, yy, d):
        lift = yy - y_bottom
        return (x_face - lift * st / ct + d, yy, zz)
    zr = z_left - w
    yt = y_bottom + h * ct
    pad = 0.016
    # bezel: an oriented, bevelled slab (frame along the lean)
    o = Vector(P(zr - pad, y_bottom - pad, -0.002))
    ey = (Vector(P(zr - pad, yt + pad, -0.002)) - o)
    Ly = ey.length
    ey.normalize()
    ex = Vector((0, 0, 1))
    ez = ex.cross(ey).normalized()
    if ez.x > 0:
        ez = -ez                          # into the slate (towards the wall)
    Lz = (z_left + pad) - (zr - pad)
    bb = blk(sup, ("slate", key))
    obox(sup, o, ex, ey, ez, (0, 0, 0), (Lz, Ly, 0.014), "FSP_MouldGrey", 0.005, 2, bb)
    if lod0():
        for (u, v) in ((0, 0), (Lz, 0), (0, Ly), (Lz, Ly)):
            c = o + ex * u + ey * v
            obox(sup, c, ex, ey, ez, (-0.006 if u == 0 else -0.018, -0.006 if v == 0 else -0.018, -0.002),
                 (0.018 if u == 0 else 0.006, 0.018 if v == 0 else 0.006, 0.016), "VH_Rubber", 0.004, 2, bb)
        led = o + ex * (Lz - 0.03) + ey * 0.007 - ez * 0.0005
        obox(sup, led, ex, ey, ez, (-0.003, -0.0015, -0.0005), (0.003, 0.0015, 0.0), "FS_NanoGlow")
    # screen face, exactly as before (own block whose box projection lands on cover i)
    s_ = 0.25 / w
    ou = i * 0.25 + z_left * s_
    ov = F.COVER_V[0] - y_bottom * s_
    bid = sc.new_block(off=(ou, ov), scale=s_, tint=(1, 1, 1), erode=0.0)
    q = [P(zr, y_bottom, 0.0), P(z_left, y_bottom, 0.0), P(z_left, yt, 0.0), P(zr, yt, 0.0)]
    q2 = [P(zr, y_bottom, -0.001), P(z_left, y_bottom, -0.001), P(z_left, yt, -0.001), P(zr, yt, -0.001)]
    sc.hexa([q2[0], q2[1], q2[2], q2[3], q[0], q[1], q[2], q[3]], "FS_Screens", bid, skip=())


def magazine_shelf(s):
    """The digital magazine shelf: sloped steel cheeks, a teal base cabinet with louvred doors and D-pulls, three tiers
    of lipped steel ledges with a charging strip each, rugged slates showing the four covers, and the FIELD READS
    lightbox in a bevelled frame on brackets."""
    F = FI()
    m, sc = s.ifit, s.iscreen
    sh = F.SHELF
    B = F.BASE
    x, z0, z1 = sh["x"], sh["z0"], sh["z1"]
    depth = 0.42
    xf = x + depth
    b = blk(m, "shelf")
    bt = blk(m, "shelf_teal")
    # cheeks: sloped front edge following the stepped tiers
    for zz in (z0, z1 - 0.03):
        top_x = x + 0.2
        m.hexa([(x, B, zz), (xf, B, zz), (xf, B, zz + 0.03), (x, B, zz + 0.03),
                (x, 2.2, zz), (top_x, 2.2, zz), (top_x, 2.2, zz + 0.03), (x, 2.2, zz + 0.03)], "VH_PaintedSteel", b)
    rbox(m, (x, B, z0), (x + 0.012, 2.2, z1), "VH_PaintedSteel", 0.0, 1, b)
    # base cabinet with two doors
    rbox(m, (x + 0.012, B + 0.05, z0 + 0.03), (xf - 0.03, B + 0.62, z1 - 0.03), "FSP_PaintTeal", 0.003, 1, bt)
    rbox(m, (x + 0.012, B, z0 + 0.03), (xf - 0.06, B + 0.05, z1 - 0.03), "VH_Dark", 0.0, 1, b, skip=("bottom",))
    zm = (z0 + z1) / 2
    for side, (za, zb) in enumerate(((z0 + 0.034, zm - 0.002), (zm + 0.002, z1 - 0.034))):
        bd = blk(m, ("shelfdoor", side))
        rbox(m, (xf - 0.03, B + 0.055, za), (xf - 0.012, B + 0.615, zb), "FSP_PaintTeal", 0.004, 2, bd)
        if lod0():
            for k in range(5):
                yy = B + 0.42 + k * 0.03
                rbox(m, (xf - 0.016, yy, za + 0.12), (xf - 0.008, yy + 0.012, zb - 0.12), "FSP_PaintTeal", 0.002, 1, bd)
        hz = zb - 0.06 if side == 0 else za + 0.06
        rod(m, [(xf - 0.012, B + 0.3, hz), (xf + 0.018, B + 0.31, hz), (xf + 0.018, B + 0.39, hz), (xf - 0.012, B + 0.4, hz)], 0.005, "VH_Steel", 8)
    rbox(m, (x + 0.012, B + 0.62, z0 + 0.03), (xf, B + 0.645, z1 - 0.03), "VH_Steel", 0.003, 1, b)
    # tiers
    w, h, tilt = 0.16, 0.24 / math.cos(math.radians(sh["tilt"])), sh["tilt"]
    order = [(0, 1, 2, 3, 0), (1, 2, 3, 0, 1), (2, 3, 0, 1, 2)]
    for ti, ty in enumerate(sh["tiers"]):
        ledge_x = xf - 0.06 - ti * 0.08
        rbox(m, (x + 0.012, ty - 0.016, z0 + 0.03), (ledge_x, ty, z1 - 0.03), "VH_Steel", 0.002, 1, b)
        rbox(m, (ledge_x - 0.004, ty - 0.03, z0 + 0.03), (ledge_x + 0.002, ty + 0.03, z1 - 0.03), "VH_Steel", 0.0015, 1, b)
        rbox(m, (x + 0.012, ty + 0.19, z0 + 0.03), (x + 0.05, ty + 0.225, z1 - 0.03), "VH_Steel", 0.003, 1, b)
        # charging strip at the back of the ledge
        rbox(m, (x + 0.06, ty, z0 + 0.05), (x + 0.085, ty + 0.018, z1 - 0.05), "VH_Dark", 0.002, 1, b)
        n = 5
        span = (z1 - 0.03) - (z0 + 0.03)
        gap = (span - n * w) / (n + 1)
        for k in range(n):
            zl = (z1 - 0.03) - gap - k * (w + gap)
            _slate(s, order[ti][k], zl, ty + 0.002, w, h, tilt, ledge_x - 0.02, (ti, k))
            if lod0():
                rbox(m, (x + 0.0855, ty + 0.007, zl - w / 2 - 0.003), (x + 0.0865, ty + 0.011, zl - w / 2 + 0.003), "FS_NanoGlow")
    # lightbox: bevelled steel frame round the FIELD READS band, two brackets to the wall
    ly0, ly1 = 2.22, 2.4
    rbox(m, (x, ly0 - 0.02, z0), (x + 0.16, ly1 + 0.02, z1), "VH_PaintedSteel", 0.006, 2, b)
    rbox(m, (x + 0.15, ly0 - 0.006, z0 + 0.012), (x + 0.168, ly0 + 0.006, z1 - 0.012), "VH_Steel", 0.002, 1, b)
    rbox(m, (x + 0.15, ly1 - 0.006 + 0.0, z0 + 0.012), (x + 0.168, ly1 + 0.006, z1 - 0.012), "VH_Steel", 0.002, 1, b)
    W = z1 - z0 - 0.06
    s_ = 1.0 / W
    bid = sc.new_block(off=(0.0 + (z1 - 0.03) * s_, F.BAND_V[0] - ly0 * s_), scale=s_, tint=(1, 1, 1), erode=0.0)
    rbox(sc, (x + 0.16, ly0, z0 + 0.03), (x + 0.162, ly0 + W * (F.BAND_V[1] - F.BAND_V[0]), z1 - 0.03), "FS_Screens", 0.0, 1, bid)
    for zz in (z0 + 0.25, z1 - 0.25):
        rbox(m, (x, ly1 + 0.02, zz - 0.015), (x + 0.12, ly1 + 0.03, zz + 0.015), "VH_Steel", 0.002, 1, b)


# ======================================================================================================== pack stand
def pack_stand(s):
    """Free-standing A-frame pack stand: square timber legs with rubber feet, a ridge beam in welded steel caps, low
    tie rails, and a steel hook bar on each face (the 5 Oct hooks floated 4 cm off the legs); hook points unchanged."""
    F = FI()
    m = s.ifit
    B = F.BASE
    cx, cz = F.STAND["x"], F.STAND["z"]
    half = 0.65
    hooks = []
    bw = blk(m, "stand_timber")
    bs = blk(m, "stand_steel")
    for side in (-1, 1):
        for zz in (cz - half, cz + half):
            a = Vector((cx + side * 0.32, B, zz))
            t = Vector((cx + side * 0.04, 2.0, zz))
            ey = (t - a)
            Ly = ey.length
            ey.normalize()
            ex = Vector((0, 0, 1))
            ez = ex.cross(ey).normalized()
            rr = drng("fsp_leg", side, zz)
            bid = m.new_block(off=(rr.uniform(0, 8), rr.uniform(0, 8)), tint=(0.5, 0.5, 0.5), erode=0.0)
            obox(m, a + Vector((0, 0.008, 0)), ex, ey, ez, (-0.03, 0, -0.03), (0.03, Ly - 0.04, 0.03), "SS_Timber", 0.005, 2, bid)
            rbox(m, (a.x - 0.04, B, zz - 0.04), (a.x + 0.04, B + 0.014, zz + 0.04), "VH_Rubber", 0.003, 1)
        rbox(m, (cx + side * 0.3 - 0.022, B + 0.23, cz - half - 0.035), (cx + side * 0.3 + 0.022, B + 0.272, cz + half + 0.035), "SS_Timber", 0.004, 2, bw)
        for zz in (cz - half - 0.032, cz + half + 0.032):
            hexbolt(m, (cx + side * 0.3, B + 0.251, zz), (0, 0, -1 if zz < cz else 1), 0.008, 0.005)
        # hook bar on this face, bolted through cleats on the legs
        xb = cx + side * 0.11
        rbox(m, (xb - 0.012, 1.705, cz - half + 0.03), (xb + 0.012, 1.735, cz + half - 0.03), "VH_Steel", 0.002, 1, bs)
        for zz in (cz - half + 0.03, cz + half - 0.03):
            rbox(m, (min(xb, cx + side * 0.085) - 0.004, 1.69, zz - 0.035 if zz < cz else zz - 0.005),
                 (max(xb, cx + side * 0.085) + 0.004, 1.75, zz + 0.005 if zz < cz else zz + 0.035), "VH_Steel", 0.0015, 1, bs)
        for k, zz in enumerate((cz - 0.32, cz + 0.32)):
            hx = cx + side * 0.13
            rbox(m, (min(xb, hx) - 0.002, 1.7, zz - 0.02), (max(xb, hx) + 0.002, 1.74, zz + 0.02), "VH_Steel", 0.0015, 1, bs)
            rod(m, [(hx, 1.72, zz), (hx + side * 0.12, 1.72, zz), (hx + side * 0.16, 1.78, zz)], 0.0075, "VH_Steel", 8, tip=0.011)
            hooks.append({"name": f"stand_{'e' if side > 0 else 'w'}{k}", "pos": [round(hx + side * 0.12, 3), 1.72, round(zz, 3)],
                          "facing": [side, 0, 0]})
    rbox(m, (cx - 0.035, 1.965, cz - half - 0.06), (cx + 0.035, 2.035, cz + half + 0.06), "SS_Timber", 0.006, 2, bw)
    for zz in (cz - half, cz + half):
        rbox(m, (cx - 0.065, 1.93, zz - 0.022), (cx + 0.065, 2.06, zz - 0.018), "VH_Steel", 0.0015, 1, bs)
        rbox(m, (cx - 0.065, 1.93, zz + 0.018), (cx + 0.065, 2.06, zz + 0.022), "VH_Steel", 0.0015, 1, bs)
        for sx in (-0.04, 0.04):
            hexbolt(m, (cx + sx, 1.99, zz + 0.022), (0, 0, 1), 0.007, 0.005)
            hexbolt(m, (cx + sx, 1.99, zz - 0.022), (0, 0, -1), 0.007, 0.005)
    s.rec.setdefault("_hooks", []).extend(hooks)


# ======================================================================================================== services
def services(s):
    """The distribution board on the rear wall (carcass, hinged ochre door with a pressed panel, quarter-turn latch,
    louvres, cable glands where the conduit enters, WARD GRID plate and hazard label) and the junction box on the north
    wall (screwed lid, gland). The conduit runs stay in field_supply_interior.services()."""
    F = FI()
    m = s.ifit
    ZR, XI = F.ZR, F.XI
    b = blk(m, "board")
    bo = blk(m, "board_door")
    rbox(m, (2.4, 1.35, ZR), (3.1, 2.3, ZR + 0.15), "VH_PaintedSteel", 0.005, 2, b)
    rbox(m, (2.425, 1.375, ZR + 0.15), (3.075, 2.275, ZR + 0.168), "FSP_PaintOchre", 0.004, 2, bo)
    rbox(m, (2.49, 1.45, ZR + 0.168), (3.01, 2.0, ZR + 0.172), "FSP_PaintOchre", 0.004, 2, bo)
    for yy in (1.48, 1.8, 2.12):
        lathe(m, (2.418, yy, ZR + 0.159), (0, 1, 0), [(0, 0), (0, 0.007), (0.002, 0.008), (0.09, 0.008), (0.092, 0.007), (0.092, 0)], "VH_Steel", 10)
    lathe(m, (3.03, 1.82, ZR + 0.168), (0, 0, 1), [(0, 0.018), (0.006, 0.018), (0.008, 0.015), (0.008, 0)], "VH_Steel", 14)
    rbox(m, (3.026, 1.795, ZR + 0.176), (3.034, 1.845, ZR + 0.19), "VH_Steel", 0.002, 1)
    if lod0():
        for k in range(6):
            yy = 2.06 + k * 0.03
            rbox(m, (2.6, yy, ZR + 0.168), (2.9, yy + 0.012, ZR + 0.176), "FSP_PaintOchre", 0.002, 1, bo)
    label(s, (2.75, 1.565, ZR + 0.172), (0, 0, 1), (0, 1, 0), 0.26, 0.065, "grid_plate")
    label(s, (2.75, 1.79, ZR + 0.172), (0, 0, 1), (0, 1, 0), 0.12, 0.12, "hazard")
    for gx in (2.75, 2.55, 2.95):
        lathe(m, (gx, 2.3, ZR + 0.07), (0, 1, 0), [(0, 0.03), (0.008, 0.03), (0.008, 0.024), (0.03, 0.024), (0.034, 0.018), (0.034, 0)], "VH_Steel", 6 if gx != 2.75 else 12)
    # junction box on the north wall, behind the bay end of the counter
    rbox(m, (XI - 0.11, 1.35, -1.48), (XI, 1.55, -1.22), "VH_PaintedSteel", 0.004, 2, b)
    rbox(m, (XI - 0.118, 1.36, -1.47), (XI - 0.11, 1.54, -1.23), "VH_PaintedSteel", 0.003, 1, b)
    for yy in (1.375, 1.525):
        for zz in (-1.455, -1.245):
            screw(m, (XI - 0.118, yy, zz), (-1, 0, 0), 0.005)
    lathe(m, (XI - 0.06, 1.55, -1.35), (0, 1, 0), [(0, 0.026), (0.008, 0.026), (0.008, 0.02), (0.026, 0.02), (0.026, 0)], "VH_Steel", 12)
