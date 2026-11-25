"""Build the Anchor wrist device, LOD0 and LOD1 game meshes grouped by material, into anchor_device.blend.

Run: blender.sh /abs/path/build_device.py
Everything is in the device frame (see device_geo.py): X toward the little finger (ulnar), Y toward the elbow, Z out of
the back of the forearm; origin = centre of the module's underside. Sizes in mm in this file, stored in metres.
Next steps: make_screen.py (any time), bake_textures.py, export_device.py, attach_data.py, render_review.py.

Construction (revision 2, after the review of 24 Nov 2026): a polymer cradle conforming to the forearm; steel side
skirts that wrap down the radial and ulnar sides; a steel chassis plate; an anodised bezel with a recessed glass
screen, two cyan light pipes and an amber lamp in lipped channels; four corner guards with countersunk screws; a round
projector lens in a machined bezel on the sloped end facing the hand; a band of pocketed steel links with polymer or
lamp inserts and pinned knuckles, closing with a buckle under the wrist; a thin webbing sleeve with rounded 2.4 mm
edges, two cross straps with buckles and one orange stripe.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import device_geo as G  # noqa: E402
import device_uv as U  # noqa: E402
from device_geo import MM  # noqa: E402

HERE = G.HERE
BLEND = os.path.join(HERE, "anchor_device.blend")

# kinds (face attribute "kind", read by the bake shaders)
STEEL, ANOD, POLY, BRIGHT = 0.0, 1.0, 2.0, 3.0
WEB, STRAP, STRIPE = 10.0, 11.0, 12.0
GLASS = 20.0

# layout along the arm, mm from the wrist joint toward the elbow
S0 = 60.0
S_MODULE = (21.0, 99.0)
S_SLEEVE = (0.6, 121.0)
S_STRAPS = ((101.6, 109.6), (112.4, 120.4))
S_STRIPE = (110.1, 111.9)
# The link band stays at 36-88 mm although the module is centred on 60: its links are straight between their two
# rows, and 2 mm nearer the wrist they cross the bulge of the body's own wrist band (5-30 mm), which tore the pockets.
LINK_ROWS = (36.0, 44.0, 62.0, 80.0, 88.0)
# The device frame is locked to the first export of 24 Nov 2026 (16:50), which the game already mounts from
# attach.json: origin 60 mm from the wrist joint and 41.604 mm above the forearm axis, tilted 7.734 degrees
# (slope 0.135809). A new fit of the longer module would move the origin 2 mm and turn it 1.8 degrees, and the sleeve
# is only 1.4 mm off the skin. Values recovered from that export's attach.json ("device_in_body_gltf_rest").
FRAME_LOCK = (41.6040, 0.135809)
EMIT_ELEV_FOREARM = 35.0  # degrees above the forearm axis

# module (device frame, mm)
CRADLE = (70.0, 76.0, 11.3)
PLATE = (71.0, 77.0, 11.8)
BEZEL = (66.0, 72.0, 10.0)
SCREEN = (44.0, 50.0, 8.0)
Z_PLATE, Z_BEZEL, Z_TOP, Z_GLASS, Z_GUARD = 7.0, 11.0, 18.0, 15.8, 20.8
SKIRT_X = (34.0, 37.6)
SKIRT_Y = 27.0
PLATE_T = 1.2  # skirt armour plate thickness
CYAN_X, CYAN_LEN = 27.5, 37.6
AMBER_Y, AMBER_LEN = 31.0, 20.0
LINK_OFF = (4.2, 7.8)
SLEEVE_OFF = (1.4, 3.8)

LOD1_TARGET = 6000


def smoothstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Parts:
    def __init__(self, lod):
        self.lod = lod
        self.coll = bpy.data.collections.new("AnchorParts_LOD%d" % lod)
        bpy.context.scene.collection.children.link(self.coll)
        self.groups = {k: [] for k in ("metal", "webbing", "glass", "cyan", "amber", "emitter", "mark")}

    def seg(self, s):
        return 1 if self.lod else s

    def add(self, name, bm, group, kind, bevel=None, seg=2, smooth=True, recalc=True):
        ob = G.new_object(name, bm, self.coll, kind, smooth=smooth, recalc=recalc)
        if bevel:
            G.hs_stack(ob, bevel, self.seg(seg))
            G.apply_modifiers(ob)
        self.groups[group].append(ob)
        return ob

    def keep(self, group, ob):
        self.groups[group].append(ob)
        return ob


def bevel_now(ob, w, seg):
    G.hs_stack(ob, w, seg)
    G.apply_modifiers(ob)


def chevron_mark():
    """The Anchor mark in screen coordinates (right, up), mm, as the wearer sees it in first person: an inverted A
    (a V, its point toward the bottom of the view) with a small solid triangle in its open top. This is the
    revision-1 mark (crossbar-less A over a small triangle), scaled 1.4x for the larger screen and turned 180 degrees
    on the owner's instruction ("I liked the upside down A"). In the device frame the V's point faces -X (radial)."""
    k = 1.4
    chev = [(-7.5, -5.5), (0.0, 7.5), (7.5, -5.5), (4.9, -5.5), (0.0, 3.0), (-4.9, -5.5)]
    tri = [(0.0, 0.6), (-2.3, -3.4), (2.3, -3.4)]
    dy = -1.0  # centre the upright A's bounding box (y -5.5 .. 7.5) before turning it

    def turn(pts):
        out = [(-k * x, -k * (y + dy)) for x, y in pts]  # 180-degree turn
        area2 = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1]))
        # counter-clockwise in (right, up) = facing out of the screen. A clockwise outline faces the glass, and the
        # contact-face pass then deletes it (that removed the V and left only the small triangle on 24 Nov).
        return out if area2 > 0 else out[::-1]

    return turn(chev), turn(tri)


def screen_to_dev(poly):
    # first person, left forearm across the view with the back of the hand toward the eye: screen right = toward
    # the hand (-Y), screen up = little-finger side (+X)
    return [(u, -r) for (r, u) in poly]


def countersink(ob, frame, r_top=2.2, depth=1.0):
    b = bmesh.new()
    rs = min(1.3, 0.6 * r_top)
    G.lathe(b, frame, [(0.0, 3.0), (r_top + 1.6, 3.0), (r_top + 1.6, 0.0), (r_top, 0.0), (rs, -depth),
                       (rs, -depth - 2.0), (0.0, -depth - 2.0)], n=24)
    G.boolean(ob, G.cutter_object("Sink", b, ob.users_collection[0]))


def screw_head(P, name, frame, r_top=2.15, depth=1.0, recess=0.2):
    """Flat countersunk head with a hex socket, its top `recess` below the surface."""
    b = bmesh.new()
    hexp = []
    a = 0.62
    n = 24
    for k in range(n):
        ph = 2 * math.pi * (k + 0.5) / n
        d = math.radians((math.degrees(ph) % 60.0) - 30.0)
        rr = a / math.cos(d)
        hexp.append((rr * math.cos(ph), rr * math.sin(ph)))
    zt = -recess
    zb = -depth + 0.05
    rb = min(1.3, 0.6 * r_top) + 0.05
    G.ring_stack(b, [(G.circle(rb, n), zb), (G.circle(r_top - 0.15, n), zt - 0.12), (G.circle(r_top - 0.35, n), zt)],
                 [(hexp, zt - 0.5), (hexp, zt)], frame, cap_bottom=False)
    vb = [b.verts.new(frame(x, y, zb) * MM) for x, y in G.circle(rb, n)]
    b.faces.new(list(reversed(vb)))
    vf = [b.verts.new(frame(x, y, zt - 0.5) * MM) for x, y in hexp]
    b.faces.new(vf)
    return P.add(name, b, "metal", BRIGHT)


def slope_z(y, slope_p0, e):
    """Height of the emitter slope plane at device Y (mm)."""
    return slope_p0.z + (y - slope_p0.y) * math.cos(e) / math.sin(e)


def lipped_channel(P, ob_bezel, name, slot_w, slot_l, center, along_y, light_group, light_kind=0.0):
    """Cut a channel into the bezel top, line it with a thin steel lip and seat a frosted light pipe in it."""
    lod = P.lod
    if along_y:
        F = G.Frame((center[0], center[1], 0.0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    else:
        F = G.Frame((center[0], center[1], 0.0), (0, 1, 0), (-1, 0, 0), (0, 0, 1))
    b = bmesh.new()
    G.prism(b, G.rrect(slot_w, slot_l, 1.0, 3), Z_TOP - 2.0, Z_TOP + 3.0, F)
    G.boolean(ob_bezel, G.cutter_object(name + "Slot", b, P.coll))
    if not lod:
        b = bmesh.new()
        G.ring_stack(b, [(G.rrect(slot_w + 1.3, slot_l + 1.3, 1.6, 3), Z_TOP - 0.05),
                         (G.rrect(slot_w + 1.3, slot_l + 1.3, 1.6, 3), Z_TOP + 0.32)],
                     [(G.rrect(slot_w - 0.3, slot_l - 0.3, 0.85, 3), Z_TOP - 1.9),
                      (G.rrect(slot_w - 0.3, slot_l - 0.3, 0.85, 3), Z_TOP + 0.32)], F)
        P.add(name + "Lip", b, "metal", STEEL, bevel=0.12, seg=1)
    b = bmesh.new()
    G.prism(b, G.rrect(slot_w - 1.0, slot_l - 1.0, 0.9, 3 if not lod else 1), Z_TOP - 2.0, Z_TOP - 0.75, F)
    P.add(name + "Pipe", b, light_group, light_kind, bevel=0.42 if not lod else None, seg=2)


def build(arm, lod=0):
    P = Parts(lod)
    sg = P.seg
    k_tilt = arm.tilt_deg
    e = math.radians(EMIT_ELEV_FOREARM + k_tilt)  # throw elevation in the device frame
    n_slope = Vector((0.0, -math.cos(e), math.sin(e)))
    slope_p0 = Vector((0.0, -CRADLE[1] / 2 - 0.5, 3.0))
    v_up = Vector((0.0, math.sin(e), math.cos(e)))
    zc = 11.0  # lens centre height: the sleeve rides up over the body's wrist band here and hides the ring's lowest
    #            half millimetre; any higher and the ring breaks the bezel's top edge
    o_lens = slope_p0 + v_up * ((zc - slope_p0.z) / v_up.z)
    Fs = G.Frame(o_lens, (1, 0, 0), v_up, n_slope)

    def arm_cutter(off):
        loops = []
        ns, nt = (21, 72) if not lod else (11, 36)  # coarse: the conforming underside is hidden against the sleeve
        for i in range(ns):
            s = S0 - 48.0 + 96.0 / (ns - 1) * i
            loops.append([arm.p(-math.pi + 2 * math.pi * (k + 0.5) / nt, s, off) for k in range(nt)])
        b = bmesh.new()
        G.loft_solid(b, loops)
        return G.cutter_object("ArmCutter", b, P.coll)

    def recess(ob):
        b = bmesh.new()
        G.prism(b, G.circle(8.05, 32 if not lod else 16), -2.6, 4.0, Fs)
        G.boolean(ob, G.cutter_object("LensRecess", b, P.coll))

    # ---------------------------------------------------------------- cradle (matte polymer core)
    b = bmesh.new()
    G.prism(b, G.octagon(*CRADLE), -36.0, Z_PLATE)
    cradle = G.new_object("Cradle", b, P.coll, POLY)
    G.boolean(cradle, arm_cutter(4.0))
    G.bisect(cradle, slope_p0, n_slope)
    bevel_now(cradle, 1.0, sg(2))
    recess(cradle)
    P.keep("metal", cradle)

    # ---------------------------------------------------------------- steel side skirts wrapping down both sides
    for sx in (-1, 1):
        x0, x1 = SKIRT_X
        poly = [(x0, -SKIRT_Y + 2.5), (x1 - 1.2, -SKIRT_Y), (x1, -SKIRT_Y + 1.2), (x1, SKIRT_Y - 1.2),
                (x1 - 1.2, SKIRT_Y), (x0, SKIRT_Y - 2.5)]
        if sx < 0:
            poly = G.mirror_x(poly)
        b = bmesh.new()
        top = [(x - sx * 1.6 if abs(x) > x1 - 0.01 else x, y) for x, y in poly]  # chamfered top edge
        G.loft_solid(b, [[Vector((x, y, -36.0)) for x, y in poly], [Vector((x, y, Z_PLATE + 1.4)) for x, y in poly],
                         [Vector((x, y, Z_PLATE + 3.0)) for x, y in top]])
        sk = G.new_object("Skirt%+d" % sx, b, P.coll, STEEL)
        G.boolean(sk, arm_cutter(4.0))
        bevel_now(sk, 1.4, sg(2))
        P.keep("metal", sk)

    # ---------------------------------------------------------------- chassis plate (blackened steel)
    b = bmesh.new()  # a ring: its middle is under the bezel and would only waste texture space
    G.ring_stack(b, [(G.octagon(*PLATE), Z_PLATE), (G.octagon(*PLATE), Z_BEZEL)],
                 [([(x, y + 4.0) for x, y in G.octagon(60.0, 58.0, 9.0)], Z_PLATE),
                  ([(x, y + 4.0) for x, y in G.octagon(60.0, 58.0, 9.0)], Z_BEZEL)])
    plate = G.new_object("ChassisPlate", b, P.coll, STEEL)
    G.bisect(plate, slope_p0, n_slope)
    bevel_now(plate, 1.5, sg(2))
    recess(plate)
    P.keep("metal", plate)

    # ---------------------------------------------------------------- bezel with recessed screen opening
    Oo = G.octagon(*BEZEL)
    So = G.octagon(*G.oct_offset(*SCREEN, 0.05))
    St = G.octagon(*G.oct_offset(*SCREEN, 1.0))
    b = bmesh.new()  # solid, with the screen recess cut from the top
    G.prism(b, Oo, Z_BEZEL, Z_TOP)
    bezel = G.new_object("Bezel", b, P.coll, ANOD)
    b = bmesh.new()
    G.loft_solid(b, [[Vector((x, y, Z_GLASS - 0.3)) for x, y in So], [Vector((x, y, Z_GLASS + 0.25)) for x, y in So],
                     [Vector((x, y, Z_TOP)) for x, y in St], [Vector((x, y, Z_TOP + 5.0)) for x, y in St]])
    G.boolean(bezel, G.cutter_object("ScreenRecess", b, P.coll))
    G.bisect(bezel, slope_p0, n_slope)
    bevel_now(bezel, 1.2, sg(2))
    for sx in (-1, 1):
        lipped_channel(P, bezel, "Cyan%+d" % sx, 4.4, CYAN_LEN, (sx * CYAN_X, 0.0), True, "cyan")
    lipped_channel(P, bezel, "Amber", 4.4, AMBER_LEN, (0.0, AMBER_Y), False, "amber")
    recess(bezel)
    P.keep("metal", bezel)

    # ---------------------------------------------------------------- corner guards with countersunk screws
    g0 = [(36.2, 20.0), (36.2, 27.4), (24.2, 39.4), (12.0, 39.4), (12.0, 34.4), (22.0, 34.4), (31.2, 25.2),
          (31.2, 20.0)]
    screws = []
    for name, poly, sx, sy in (("GuardPP", g0, 1, 1), ("GuardNP", G.mirror_x(g0), -1, 1),
                               ("GuardPN", G.mirror_y(g0), 1, -1), ("GuardNN", G.mirror_y(G.mirror_x(g0)), -1, -1)):
        b = bmesh.new()
        G.prism(b, poly, Z_PLATE - 0.6, Z_GUARD)
        gob = G.new_object(name, b, P.coll, STEEL)
        if sy < 0:
            G.bisect(gob, slope_p0 + n_slope * 0.3, n_slope)
        bevel_now(gob, 1.8, sg(2))
        sp = Vector((sx * 28.4, sy * 31.6, Z_GUARD))
        if sy > 0 and not lod:
            Fsc = G.Frame(sp)
            countersink(gob, Fsc, r_top=1.8)
            screws.append((name, Fsc))
        if sy < 0:
            recess(gob)
        P.keep("metal", gob)
    for name, Fsc in screws:
        screw_head(P, name + "Screw", Fsc, r_top=1.75)

    # ---------------------------------------------------------------- skirt armour plates (a second layer, 1.2 mm)
    for sx in (-1, 1):
        Fp = G.Frame((sx * SKIRT_X[1], 0.0, -2.0), (0, 1, 0), (0, 0, 1), (sx, 0, 0))
        pl = [(-21.0, -6.5), (19.0, -6.5), (22.0, -3.5), (22.0, 7.5), (-18.0, 7.5), (-21.0, 4.5)]
        b = bmesh.new()
        G.loft_solid(b, [[Fp(x, y, -0.3) for x, y in pl], [Fp(x, y, PLATE_T) for x, y in pl]])
        sp_ = P.add("SkirtPlate%+d" % sx, b, "metal", ANOD, bevel=0.5, seg=2)
        if not lod:
            for yy in (-17.5, 18.5):
                Fsc = G.Frame(Fp(yy, 4.6, PLATE_T), (0, 1, 0), (0, 0, 1), (sx, 0, 0))
                countersink(sp_, Fsc, r_top=1.2, depth=0.7)
                screw_head(P, "SkirtScrew", Fsc, r_top=1.15, depth=0.7, recess=0.1)
    # ---------------------------------------------------------------- side skirts: buttons (radial), lamp (ulnar)
    xr = -SKIRT_X[1] - PLATE_T
    Frad = lambda y, z: G.Frame((xr, y, z), (0, 1, 0), (0, 0, 1), (-1, 0, 0))  # noqa: E731
    for y in (-7.0, 3.0):
        b = bmesh.new()
        G.prism(b, G.rrect(6.2, 3.6, 1.0, 3 if not lod else 1), -0.4, 1.3, Frad(y, -2.0))
        P.add("Button", b, "metal", POLY, bevel=0.35 if not lod else None, seg=2)
    if not lod:
        for y in (-11.6, -2.0, 7.6):
            b = bmesh.new()
            G.prism(b, G.rrect(1.8, 7.4, 0.6, 2), -0.4, 2.4, Frad(y, -2.0))
            P.add("ButtonGuard", b, "metal", STEEL, bevel=0.3, seg=1)
    xu = SKIRT_X[1] + PLATE_T
    Ful = G.Frame((xu, -9.0, 1.5), (0, -1, 0), (0, 0, 1), (1, 0, 0))
    if not lod:
        b = bmesh.new()
        G.ring_stack(b, [(G.rrect(10.4, 6.2, 1.6, 3), -0.3), (G.rrect(10.4, 6.2, 1.6, 3), 1.1)],
                     [(G.rrect(8.0, 3.8, 0.9, 3), -0.3), (G.rrect(8.0, 3.8, 0.9, 3), 1.1)], Ful)
        P.add("SideLampHousing", b, "metal", STEEL, bevel=0.3, seg=2)
    b = bmesh.new()
    G.prism(b, G.rrect(7.9, 3.7, 0.85, 3 if not lod else 1), -0.3, 0.55, Ful)
    P.add("SideLamp", b, "amber", 0.0, bevel=0.3 if not lod else None, seg=2)

    # ---------------------------------------------------------------- screen glass and the Anchor mark
    b = bmesh.new()
    G.prism(b, G.octagon(*SCREEN), Z_GLASS - 0.3, Z_GLASS)
    glass = P.add("ScreenGlass", b, "glass", GLASS)
    chev, tri = chevron_mark()
    b = bmesh.new()
    for poly in (chev, tri):
        pts = screen_to_dev(poly)
        vs = [b.verts.new(Vector((x, y, Z_GLASS + 0.04)) * MM) for x, y in pts]
        b.faces.new(vs)
    P.add("Mark", b, "mark", 0.0, recalc=False)

    # ---------------------------------------------------------------- projector: bezel ring, seat, domed lens
    n_l = 40 if not lod else 16
    b = bmesh.new()
    if not lod:
        G.lathe(b, Fs, [(8.0, -2.2), (8.0, 0.0), (8.2, 0.0), (8.2, 0.25), (8.0, 0.7), (7.3, 1.05), (6.2, 1.05),
                        (5.5, 0.45), (5.25, -1.9)], n=n_l)
    else:
        G.lathe(b, Fs, [(8.2, 0.0), (8.2, 0.25), (7.3, 1.05), (6.2, 1.05), (5.25, -1.9)], n=n_l)
    P.add("LensBezel", b, "metal", STEEL, recalc=False)
    if not lod:
        b = bmesh.new()
        G.lathe(b, Fs, [(5.3, -2.0), (5.3, -1.2), (4.85, -1.2)], n=n_l)
        P.add("LensSeat", b, "metal", ANOD, recalc=False)
    b = bmesh.new()
    if not lod:
        G.lathe(b, Fs, [(4.9, -2.0), (4.9, -1.15), (4.6, -0.75), (3.6, -0.32), (2.85, -0.22), (2.75, -0.02),
                        (2.0, 0.22), (1.0, 0.36), (0.0, 0.4)], n=n_l)
    else:
        G.lathe(b, Fs, [(5.3, -1.9), (4.9, -1.15), (3.6, -0.32), (2.0, 0.22), (0.0, 0.4)], n=n_l)
    P.add("Lens", b, "emitter", 0.0, recalc=False)
    emitter_pos = Fs(0, 0, 0.4)

    # ---------------------------------------------------------------- link band: hinge barrels, links, knuckles, buckle
    r_mean = 46.0
    s_lo, s_hi = LINK_ROWS[0], LINK_ROWS[-1]
    sb = 0.5 * (s_lo + s_hi)  # the band's own centre line
    off_mid = 0.5 * (LINK_OFF[0] + LINK_OFF[1])
    th_u = arm.theta_for_x(36.0, sb, off_mid)
    th_r = arm.theta_for_x(-36.0, sb, off_mid)
    gap = 1.8 / r_mean
    buck = 24.0 / r_mean
    th_u0 = th_u - 1.2 / r_mean
    th_r0 = th_r + 1.2 / r_mean - 2 * math.pi
    spans = [(th_u0, -math.pi / 2 + buck / 2), (-math.pi / 2 - buck / 2, th_r0)]
    lamp_links = {(0, 0), (0, 1), (1, 0)}
    joints = [th_u0, th_r0 + 2 * math.pi]
    rows = [s_lo, s_hi]  # two rows: straight tapered links (three gave a kink that crumpled the bevels)
    pa, pb = s_lo + 4.4, s_hi - 4.4  # the two rows of every link's pocket

    def ruled_slab(b, th0, th1, s_rows, off_in, off_out, nth):
        """A plate like G.arm_slab whose rows lie on the straight lines between the pocket's two rows. The pocket
        floor is straight along the arm while the arm is not (it has a waist behind the wrist band), so a lamp block
        or insert laid on the true surface dipped under the floor at one end and looked torn."""
        ths = [th0 + (th1 - th0) * k / nth for k in range(nth + 1)]

        def grid(off):
            return [[arm.p(t, pa, off).lerp(arm.p(t, pb, off), (s_ - pa) / (pb - pa)) for t in ths] for s_ in s_rows]

        G.grid_solid(b, grid(off_out), grid(off_in))

    for side, (a, bnd) in enumerate(spans):
        n = max(1, round(abs(a - bnd) * r_mean / 14.5))
        step = (a - bnd) / n
        for i in range(n):
            t0 = a - i * step - gap / 2
            t1 = a - (i + 1) * step + gap / 2
            idx = i if side == 0 else n - 1 - i
            b = bmesh.new()
            G.arm_slab(b, arm, t0, t1, rows, LINK_OFF[0], LINK_OFF[1], nth=4 if not lod else 2)
            link = G.new_object("Link", b, P.coll, STEEL)
            ins = 2.4 / r_mean
            lamp = (side, idx) in lamp_links
            if not lod:
                b = bmesh.new()
                G.arm_slab(b, arm, t0 - ins, t1 + ins, [s_lo + 4.4, s_hi - 4.4], LINK_OFF[1] - 0.9, 10.0, nth=3)
                G.boolean(link, G.cutter_object("Pocket", b, P.coll))
            bevel_now(link, 0.4, sg(2))
            P.keep("metal", link)
            gi = 0.3 / r_mean
            if not lod or lamp:
                b = bmesh.new()
                o_in = LINK_OFF[1] - 1.2
                o_out = LINK_OFF[1] - (0.3 if lamp else 0.42)
                if lod:
                    o_in, o_out = LINK_OFF[1] - 0.2, LINK_OFF[1] + 0.35
                sr = [s_lo + 4.4 + 0.3, s_hi - 4.4 - 0.3]
                if lamp:
                    tm = 0.5 * (t0 + t1)
                    hw = 2.6 / r_mean
                    ruled_slab(b, tm - hw, tm + hw, [sb - 9.0, sb + 9.0], o_in, o_out, 2)
                    P.add("LampLink", b, "amber", 0.0, bevel=0.25, seg=2)
                    if not lod:  # polymer fills the rest of the pocket around the lamp block
                        for s_a, s_b in (((s_lo + 4.7), sb - 9.6), (sb + 9.6, s_hi - 4.7)):
                            b = bmesh.new()
                            ruled_slab(b, t0 - ins - gi, t1 + ins + gi, [s_a, s_b], LINK_OFF[1] - 1.2,
                                       LINK_OFF[1] - 0.42, 3)
                            P.add("LinkInsert", b, "metal", POLY, bevel=0.2, seg=1)
                else:
                    G.arm_slab(b, arm, t0 - ins - gi, t1 + ins + gi, sr, o_in, o_out, nth=3)
                    P.add("LinkInsert", b, "metal", POLY, bevel=0.2, seg=1)
            if i > 0:
                joints.append(a - i * step)
    joints += [spans[0][1], spans[1][0]]
    # knuckles and pins
    n_k = 10 if not lod else 6
    for th in joints:
        if not lod:
            for (ka, kb) in ((s_lo + 0.6, s_lo + 11.0), (sb - 6.0, sb + 6.0), (s_hi - 11.0, s_hi - 0.6)):
                b = bmesh.new()
                G.cylinder_between(b, arm.p(th, ka, off_mid), arm.p(th, kb, off_mid), 2.25, n_k)
                P.add("Knuckle", b, "metal", STEEL)
            b = bmesh.new()
            G.cylinder_between(b, arm.p(th, s_lo - 0.4, off_mid), arm.p(th, s_hi + 0.4, off_mid), 1.05, 8)
            P.add("Pin", b, "metal", BRIGHT)
            for sx_, ss in ((-1, s_lo - 0.4), (1, s_hi + 0.4)):
                pa, pb = arm.p(th, ss, off_mid), arm.p(th, ss + sx_ * 0.7, off_mid)
                ax = (pb - pa).normalized()
                u = ax.orthogonal().normalized()
                Fc = G.Frame(pa, u, ax.cross(u), ax)
                b = bmesh.new()
                G.lathe(b, Fc, [(1.0, -0.6), (1.45, 0.0), (1.2, 0.45), (0.0, 0.62)], n=8)
                P.add("PinCap", b, "metal", BRIGHT, recalc=False)
        else:
            b = bmesh.new()
            G.cylinder_between(b, arm.p(th, s_lo + 0.6, off_mid), arm.p(th, s_hi - 0.6, off_mid), 2.25, n_k)
            P.add("Knuckle", b, "metal", STEEL)
    b = bmesh.new()
    G.arm_slab(b, arm, -math.pi / 2 + buck / 2 - gap / 2, -math.pi / 2 - buck / 2 + gap / 2, rows,
               LINK_OFF[0], LINK_OFF[1] + 0.4, nth=6 if not lod else 3)
    P.add("Buckle", b, "metal", STEEL, bevel=0.5, seg=2)
    lw = (buck / 2) - 4.0 / r_mean
    b = bmesh.new()
    G.arm_slab(b, arm, -math.pi / 2 + lw, -math.pi / 2 - lw, [sb - 14.0, sb, sb + 14.0], LINK_OFF[1] + 0.3,
               LINK_OFF[1] + 1.8, nth=4 if not lod else 2)
    P.add("BuckleLatch", b, "metal", BRIGHT, bevel=0.35, seg=2)

    # ---------------------------------------------------------------- webbing: sleeve, straps, stripe, strap tails
    nth = 60 if not lod else 24
    s0c, s1c = S_SLEEVE
    i0, o0 = SLEEVE_OFF
    rr = 0.5 * (o0 - i0)
    oc = 0.5 * (o0 + i0)

    def half_round(s_c, sign, phis):
        # sign -1: distal edge (bulges toward the hand), +1: proximal edge
        return [(s_c + sign * rr * math.cos(math.radians(p)), oc + rr * math.sin(math.radians(p)), 1.0) for p in phis]

    prof = half_round(s0c, -1, (90,))
    outer_vis1 = [3.0, 6.0, 9.5, 13.0, 16.5, 20.0, 23.5, 27.0, 30.5, 34.0]
    hidden_mid = [48.0, 62.0, 76.0, 88.0]
    outer_vis2 = [91.5, 95.0, 98.5, 102.0, 105.5, 109.0, 112.5, 116.0, 119.0]
    prof += [(s, o0, 1.0) for s in outer_vis1]
    prof[-1] = (prof[-1][0], o0, 0.15)
    prof += [(s, o0, 0.15) for s in hidden_mid[:-1]] + [(hidden_mid[-1], o0, 1.0)]
    prof += [(s, o0, 1.0) for s in outer_vis2]
    prof += half_round(s1c - rr, 1, (90, 45, 0, -45))
    prof += [(s1c - rr, i0, 0.08)]
    prof += [(s, i0, 0.08) for s in (112.5, 105.5, 98.5, 91.5, 76.0, 62.0, 48.0, 34.0, 27.0, 20.0, 13.0, 6.0)]
    prof += [(s0c + 0.0, i0, 1.0)]
    prof += half_round(s0c, -1, (-45, 0, 45))
    # indices for LOD1: every other outer ring, the edges' 0 and +-90 points
    keep1 = [0]
    for i in range(1, len(prof)):
        s, o, _ = prof[i]
        if abs(o - o0) < 1e-6 and s in (6.0, 13.0, 20.0, 27.0, 34.0, 62.0, 88.0, 95.0, 102.0, 109.0, 116.0):
            keep1.append(i)
        elif abs(o - oc) < 1e-3 or (abs(o - i0) < 1e-6 and s in (s1c - rr, 105.5, 91.5, 62.0, 34.0, 20.0, 6.0, s0c)):
            keep1.append(i)
    b = bmesh.new()
    G.sweep_tube(b, arm, prof, nth, strip=0, keep=None if not lod else keep1)
    P.add("Sleeve", b, "webbing", WEB)
    for k, (a, bb) in enumerate(S_STRAPS):
        sp = [(a, o0 - 0.05, 1.0), (a, o0 + 1.15, 1.0), (a + 0.35, o0 + 1.55, 1.0), (a + 1.0, o0 + 1.7, 1.0),
              (0.5 * (a + bb), o0 + 1.7, 1.0), (bb - 1.0, o0 + 1.7, 1.0), (bb - 0.35, o0 + 1.55, 1.0),
              (bb, o0 + 1.15, 1.0), (bb, o0 - 0.05, 0.04)]
        keep_s = [0, 1, 3, 4, 5, 7, 8]
        b = bmesh.new()
        G.sweep_tube(b, arm, sp, nth, strip=1 + k, keep=None if not lod else keep_s)
        P.add("Strap", b, "webbing", STRAP)
    a, bb = S_STRIPE
    sp = [(a, o0 - 0.05, 1.0), (a, o0 + 0.2, 1.0), (a + 0.3, o0 + 0.38, 1.0), (bb - 0.3, o0 + 0.38, 1.0),
          (bb, o0 + 0.2, 1.0), (bb, o0 - 0.05, 0.04)]
    b = bmesh.new()
    G.sweep_tube(b, arm, sp, nth, strip=3, keep=None if not lod else [0, 1, 2, 3, 4, 5])
    P.add("Stripe", b, "webbing", STRIPE)

    # strap buckles and tails on the ulnar-dorsal side (seen in first person)
    th_sb = math.radians(52.0)
    for k, (a, bb) in enumerate(S_STRAPS):
        sm = 0.5 * (a + bb)
        F = arm.frame_at(th_sb, sm, o0 + 1.6)
        b = bmesh.new()
        rs = 4 if not lod else 1  # corner segments
        G.ring_stack(b, [(G.rrect(9.0, 12.2, 1.4, rs), 0.0), (G.rrect(9.0, 12.2, 1.4, rs), 1.8)],
                     [(G.rrect(5.6, 9.0, 0.7, rs), 0.0), (G.rrect(5.6, 9.0, 0.7, rs), 1.8)], F)
        P.add("StrapBuckle", b, "metal", STEEL, bevel=0.3 if not lod else None, seg=2)
        if not lod:
            b = bmesh.new()
            G.prism(b, G.rrect(1.4, 10.6, 0.5, 2), 0.25, 1.55, F)
            P.add("StrapBuckleBar", b, "metal", BRIGHT, bevel=0.2, seg=1)
        b = bmesh.new()
        G.arm_slab(b, arm, th_sb + 2.0 / 52.0, th_sb + 15.0 / 52.0, [a + 0.6, sm, bb - 0.6], o0 + 1.65, o0 + 2.85,
                   nth=4 if not lod else 2, uv=(("Pattern", "UVMap"), 40000.0 + 1000.0 * k))
        P.add("StrapTail", b, "webbing", STRAP, bevel=0.3, seg=1)

    return P, emitter_pos, n_slope, e


def apply_all(P):
    for items in P.groups.values():
        for ob in items:
            G.apply_modifiers(ob)


def arm_mesh(arm):
    b = bmesh.new()
    loops = []
    for i in range(70):
        s = -12.0 + 2.5 * i
        loops.append([arm.p(-math.pi + 2 * math.pi * (k + 0.5) / 96, s, 0.0) for k in range(96)])
    G.loft_solid(b, loops)
    return b


def join_groups(P, suffix=""):
    out = {}
    names = {"metal": "AnchorMetal", "webbing": "AnchorWebbing", "glass": "AnchorGlass", "cyan": "AnchorGlowCyan",
             "amber": "AnchorLampAmber", "emitter": "AnchorEmitterLens", "mark": "AnchorMark"}
    for group, obs in P.groups.items():
        if not obs:
            continue
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, object=obs[0]):
            bpy.ops.object.join()
        j = obs[0]
        j.name = names[group] + suffix
        j.data.name = j.name
        out[group] = j
    return out


def finish(P, arm):
    apply_all(P)
    parts = [ob for items in P.groups.values() for ob in items]
    am = arm_mesh(arm)
    deleted, hidden = U.occlusion_pass(parts, [am])
    am.free()
    for ob in parts:
        G.finish_normals(ob)
        G.mark_edge_faces(ob)
    by = {}
    for ob in parts:
        k = ob.name.split(".")[0].rstrip("+-0123456789")
        by[k] = by.get(k, 0) + G.tri_count(ob)
    print("LOD%d tris by part:" % P.lod, sorted(by.items(), key=lambda kv: -kv[1]))
    print("LOD%d contact faces deleted %d, hidden faces %d" % (P.lod, deleted, hidden))
    return join_groups(P, "" if P.lod == 0 else "_LOD1"), deleted, hidden


def glass_uv(co):
    w, h, _ = SCREEN
    return ((h / 2 - co.y) / h, (co.x + w / 2) / w)


def main():
    for ob in bpy.data.objects[:]:
        bpy.data.objects.remove(ob, do_unlink=True)
    arm = G.ArmEnvelope(s0=S0, fit=S_MODULE, lock=FRAME_LOCK)
    print("h0 %.2f mm  tilt %.2f deg" % (arm.h0, arm.tilt_deg))
    P0, emitter_pos, n_slope, e = build(arm, 0)
    g0, deleted0, hidden0 = finish(P0, arm)
    P1, _, _, _ = build(arm, 1)
    g1, deleted1, _ = finish(P1, arm)

    # ---- UVs, LOD0
    U.smart_project(g0["metal"], 66.0)
    n_sh = U.shrink_hidden_islands(g0["metal"], 0.12, 0.45)
    U.pack(g0["metal"], 0.002)
    U.shrink_hidden_islands(g0["webbing"], 0.15, 1.0)
    U.pack(g0["webbing"], 0.002)
    for g in (g0, g1):
        U.planar_uv(g["glass"], glass_uv)
        U.planar_uv(g["mark"], glass_uv)
        for k in ("cyan", "amber", "emitter"):
            U.planar_uv(g[k], lambda co: (0.5, 0.5))
    stats = {"metal": U.uv_stats(g0["metal"]), "webbing": U.uv_stats(g0["webbing"]), "metal_hidden_islands": n_sh}
    print("UV", stats)

    # ---- LOD1 is built to its budget (fewer segments, no small bevels, no lamp housing or buckle bars). Collapse
    # decimation shredded the thin links, so it is only a fallback now and says so. Then LOD1 takes LOD0's UVs.
    tri1 = {k: G.tri_count(o) for k, o in g1.items()}
    over = sum(tri1.values()) - LOD1_TARGET
    print("LOD1 as built: %d triangles (budget %d)" % (sum(tri1.values()), LOD1_TARGET))
    if over > 0:
        print("WARNING: LOD1 is over budget, collapse-decimating its metal")
        m = g1["metal"]
        ratio = max(0.3, 1.0 - over / tri1["metal"])
        dec = m.modifiers.new("Decimate", "DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = ratio
        dec.use_collapse_triangulate = True
        G.apply_modifiers(m)
        G.finish_normals(m, 50.0)
        print("LOD1 metal decimated, ratio %.3f" % ratio)
    for k in ("metal", "webbing"):
        bad = U.transfer_uv(g1[k], g0[k])
        print("LOD1 UV transfer", k, "fallbacks", bad)

    # ---- hierarchy
    root = bpy.data.objects.new("AnchorDevice", None)
    root.empty_display_size = 0.03
    bpy.context.scene.collection.objects.link(root)
    for ob in g0.values():
        ob.parent = root
    lod1 = bpy.data.objects.new("AnchorDevice_LOD1Parts", None)
    bpy.context.scene.collection.objects.link(lod1)
    for ob in g1.values():
        ob.parent = lod1
        ob.hide_render = True
        ob.hide_set(True)
    em = bpy.data.objects.new("Emitter", None)
    em.empty_display_type = "SINGLE_ARROW"
    em.empty_display_size = 0.02
    # glTF local +Z must point along the throw: Blender local -Y = throw, local X = device X
    x = Vector((1, 0, 0))
    y = -n_slope
    z = x.cross(y)
    mtx = Matrix.Identity(4)
    for i in range(3):
        mtx[i][0], mtx[i][1], mtx[i][2], mtx[i][3] = x[i], y[i], z[i], emitter_pos[i] * MM
    em.matrix_world = mtx
    bpy.context.scene.collection.objects.link(em)
    em.parent = root

    lod0_hash = U.mesh_hash([g0["metal"], g0["webbing"]])
    tris = {ob.name: G.tri_count(ob) for ob in g0.values()}
    tris1 = {ob.name: G.tri_count(ob) for ob in g1.values()}
    # the mark is the V (4 triangles) and the small triangle; both must face out of the screen (+Z)
    for g in (g0, g1):
        me = g["mark"].data
        assert G.tri_count(g["mark"]) == 5 and all(p.normal.z > 0.99 for p in me.polygons), \
            "the Anchor mark lost a face or faces the glass"
    info = {"h0_mm": arm.h0, "s0_mm": S0, "tilt_deg": arm.tilt_deg, "slope_k": arm.k,
            "emit_elev_device_deg": math.degrees(e), "emit_elev_forearm_deg": EMIT_ELEV_FOREARM,
            "emitter_pos_mm": list(emitter_pos), "throw_device_blender": list(n_slope), "tris": tris,
            "tris_total": sum(tris.values()), "tris_lod1": tris1, "tris_lod1_total": sum(tris1.values()),
            "contact_faces_deleted": [deleted0, deleted1], "hidden_faces_lod0": hidden0, "uv": stats,
            "lod0_hash": lod0_hash, "lod1_decimated": over > 0,
            "layout_mm": {"module": S_MODULE, "sleeve": S_SLEEVE, "straps": S_STRAPS, "stripe": S_STRIPE,
                          "link_rows": LINK_ROWS, "screen_xy": SCREEN[:2], "bezel_xy": BEZEL[:2],
                          "module_top_z": Z_GUARD, "glass_z": Z_GLASS, "sleeve_offsets": SLEEVE_OFF,
                          "link_offsets": LINK_OFF}}
    os.makedirs(os.path.join(HERE, "work"), exist_ok=True)
    json.dump(info, open(os.path.join(HERE, "work", "build_info.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("RESULT ok", BLEND)


main()
