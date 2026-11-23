# phase3/art/vest/build.py: the Field Vest as bench parts (armour phase 3 DESIGN.md 1.3), a drop-in for the greybox
# family `vest` (phase3/data/vest.parts.json): same nodes, poses, helpers and params; only the meshes are real.
# Run from the repository root, through the shared Blender slot:
#   SH/blender.sh art/armour_crafting_20261122/phase3/art/vest/build.py -- --nobake        geometry + parts.json (seconds)
#   SH/blender.sh art/armour_crafting_20261122/phase3/art/vest/build.py -- --size 2048 --spp 16   the bake
# Each part is authored in its own frame in Unity terms (x right, y up, z forward; common.ub), centred where the
# greybox box was, so every place in data/layout.json still lands the part where the tested stand-in landed.
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import common as K
from common import G, MT, CT, MM, ub, flat, ucyl, ulathe
import bpy
from mathutils import Vector, Matrix

F = K.Family('vest', __file__, budget=20000)
M = F.mats
DIRT = ((0.16, 0.12, 0.09), 0.85, 0.75)
# the salvaged chest plates: old olive paint flaked to rusty steel (the worn vest's plates read rusty, field_vest_fix)
M['salvage'] = MT.make('salvage', (0.26, 0.26, 0.20), 0.0, 0.62, var=0.1, edge=((0.60, 0.58, 0.54), 1.0, 0.28, 1.0),
                       dirt=DIRT, rust=((0.40, 0.19, 0.08), 0.35, 0.9, 35), bumps=[('noise', 700, 0.3)], edge_width=0.0011,
                       flake=((0.34, 0.29, 0.24), 0.9, 0.52, 0.2))
M['salvage_dead'] = MT.make('salvage_dead', (0.24, 0.235, 0.19), 0.0, 0.66, var=0.12, edge=((0.55, 0.52, 0.48), 1.0, 0.34, 1.0),
                            dirt=DIRT, rust=((0.40, 0.18, 0.07), 0.7, 0.75, 30), bumps=[('noise', 600, 0.4)], edge_width=0.0011,
                            flake=((0.34, 0.27, 0.21), 0.9, 0.6, 0.32))
M['webbing'] = MT.make('webbing', (0.19, 0.19, 0.14), 0.0, 0.86, var=0.1, dirt=((0.12, 0.1, 0.07), 0.9, 0.7),
                       bumps=[('weave', 5200, 0.45)], grime=0.7)
M['canvas_pad'] = MT.make('canvas_pad', (0.27, 0.26, 0.18), 0.0, 0.88, var=0.12, dirt=((0.16, 0.13, 0.09), 0.9, 0.8),
                          bumps=[('weave', 3000, 0.5)], grime=0.8, tone2=((0.24, 0.22, 0.15), 120, 0.5, 0.8, 0.4))
M['pattern'] = MT.make('pattern', (0.62, 0.53, 0.38), 0.0, 0.82, var=0.06, dirt=((0.36, 0.28, 0.18), 0.9, 0.6),
                       bumps=[('noise', 2600, 0.15)], grime=0.5, tone2=((0.45, 0.36, 0.24), 70, 0.5, 0.8, 0.4), bevel_r=0.0)
E = K.grey_entries()
rnd = random.Random(23)
PW, PD = 0.16, 0.20                      # the plate, as the greybox (DESIGN 1.3; the cut path runs 1 mm outside it)
PLATE = G.rounded_rect(PW, PD, 0.014, 6)
RIVETS = [(sx * 0.065, z) for z in (-0.08, -0.027, 0.027, 0.08) for sx in (-1, 1)]


def put(o, pid, bevel=None, angle=40):
    K.finish_part(o, bevel, angle)
    return K.place(o, 'vest', E['vest.' + pid], E)


def ragged(w, h, r, n=72, amp=0.0012, seed=0, chip=None):
    """A torch-cut outline: a rounded rectangle walked at n points with small steps in and out."""
    rr = random.Random(seed)
    base = G.rounded_rect(w, h, r, 8)
    pts = []
    L = len(base)
    for i in range(L):
        a, b = Vector(base[i] + (0,)), Vector(base[(i + 1) % L] + (0,))
        k = max(1, int(round((b - a).length / ((2 * (w + h)) / n))))
        for j in range(k):
            p = a.lerp(b, j / k)
            nrm = Vector((p.x, p.y, 0)).normalized()
            p = p + nrm * rr.uniform(-amp, amp * 0.4)
            pts.append((p.x, p.y))
    if chip:      # one corner cropped off on a slant (salvage)
        cx, cz, d = chip
        pts = [(x, z) if (x - cx) * math.copysign(1, cx) + (z - cz) * math.copysign(1, cz) < -d else
               (x - math.copysign(1, cx) * max(0, (x - cx) * math.copysign(1, cx) + (z - cz) * math.copysign(1, cz) + d) * .5,
                z - math.copysign(1, cz) * max(0, (x - cx) * math.copysign(1, cx) + (z - cz) * math.copysign(1, cz) + d) * .5)
               for x, z in pts]
    return pts


def crack_cutters(path, half=0.00035, y0=-0.01, y1=0.01):
    cs = []
    for (a, b) in zip(path, path[1:]):
        ax, az = a; bx, bz = b
        dx, dz = bx - ax, bz - az; L = math.hypot(dx, dz); nx, nz = -dz / L * half, dx / L * half
        poly = [(ax + nx, az + nz), (bx + nx, bz + nz), (bx - nx, bz - nz), (ax - nx, az - nz)]
        if (poly[1][0] - poly[0][0]) * (poly[3][1] - poly[0][1]) - (poly[1][1] - poly[0][1]) * (poly[3][0] - poly[0][0]) < 0:
            poly = poly[::-1]
        cs.append(flat('_crack', poly, y0, y1, None))
    return cs


def dent(x, y, z, r, depth):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=ub(x, y + r - depth, z), segments=16, ring_count=8)
    return bpy.context.active_object


def holes(pts, r, y0=-0.01, y1=0.01):
    return [flat('_h', G.circle(r, 12), y0, y1, None, cx=x, cz=z) for x, z in pts]


# ---------------------------------------------------------------- salvaged sheets (stock) with the plates inside them
def stock(pid, seed, dead=False, inner=True):
    outer = ragged(0.19, 0.23, 0.01, 72, 0.0011, seed, chip=(0.095, -0.115, 0.012) if seed % 2 else (-0.095, 0.115, 0.010))
    o = flat(pid, outer, -0.002, 0.002, M['salvage_dead' if dead else 'salvage'])
    cut = holes([(0.0875, 0.1075), (-0.0875, -0.1075), (-0.0875, 0.1075)], 0.0028)     # the old bolt holes of the carrier it came off
    if inner:       # the plate is cut out of it: the plate node fills the hole until it is lifted
        cut.append(flat('_in', G.rounded_rect(PW + 0.0003, PD + 0.0003, 0.014 + 0.00015, 6), -0.01, 0.01, None))
    if dead:        # the one that buzzes: a crack in from the edge and a bad dent
        cut += crack_cutters([(0.096, 0.03), (0.078, 0.036), (0.062, 0.031), (0.049, 0.044), (0.038, 0.041)])
        cut.append(dent(-0.03, 0.002, -0.05, 0.03, 0.0012))
    G.boolean(o, cut)
    return put(o, pid, 0.0004)


for pid, seed in (('stock_a', 3), ('stock_b', 8)):
    stock(pid, seed)
stock('stock_c', 5, dead=True, inner=False)


def plate(pid, mat='salvage'):
    o = flat(pid, PLATE, -0.0016, 0.0016, M[mat])
    return put(o, pid, 0.0003)


plate('plate_front')
plate('plate_back')

# ---------------------------------------------------------------- canvas backings, liner, pattern
for pid in ('backing_front', 'backing_back'):
    pad = flat(pid, G.rounded_rect(0.146, 0.186, 0.016, 6), -0.0013, 0.0009, M['canvas_pad'])
    G.bevel(pad, 0.0007, 2, 30)
    rim = [(x, z) for x, z in G.rounded_rect(0.141, 0.181, 0.0135, 6)]
    bind = G.tube_path('_bind', [ub(x, -0.0001, z) for x, z in rim], 0.0013, 6, M['webbing'], closed=True)
    put(G.join(pid, [pad, bind]), pid)

lin = flat('liner_plate', G.rounded_rect(0.12, 0.14, 0.008, 4), -0.0015, 0.0001, M['alloy_sheet'])
# two pressed ribs running front to back (the stadium's long axis swapped onto z; the swap mirrors it, so reversed)
ribs = [flat('_rib', [(p[1], p[0]) for p in G.stadium(0.11, 0.008, 6)][::-1], 0.0001, 0.0013, M['alloy_sheet'], cx=x)
        for x in (-0.03, 0.03)]
put(G.join('liner_plate', [lin] + ribs), 'liner_plate', 0.0003)

pat = flat('pattern', G.rounded_rect(PW, PD, 0.014, 6), -0.0004, -0.0001, M['pattern'])
G.boolean(pat, holes([(0, 0.088)], 0.004))          # the hanging hole: it lives on Torr's board
G.displace(pat, lambda co: co + Vector((0, 0, max(0.0, (-co.x - 0.05) + (co.y + 0.07)) * 0.012)))   # one corner lifts
put(pat, 'pattern')

# ---------------------------------------------------------------- harness, webbing, buckles
yoke = flat('harness', G.rounded_rect(0.128, 0.024, 0.006, 4), -0.0012, 0.0012, M['webbing'], cz=-0.017)
tails = [flat('_tail', G.rounded_rect(0.026, 0.046, 0.004, 3), -0.0019, 0.0006, M['webbing'], cx=x, cz=0.006) for x in (-0.05, 0.05)]
pads = [flat('_pad', G.rounded_rect(0.034, 0.03, 0.007, 3), -0.0019, 0.0016, M['canvas_pad'], cx=x, cz=-0.017) for x in (-0.05, 0.05)]
for p_ in pads:
    G.bevel(p_, 0.0008, 2, 30)
rings = [G.ring('_dring', ub(x, 0, 0.026), K.UY, 0.0075, 0.0012, 16, 6, M['steel_dark']) for x in (-0.05, 0.05)]
put(G.join('harness', [yoke] + tails + pads + rings), 'harness')

for pid in ('webbing_l', 'webbing_r'):
    w = flat(pid, G.rounded_rect(0.028, 0.196, 0.002, 2), -0.0015, 0.0001, M['webbing'])
    fold = flat('_fold', G.rounded_rect(0.028, 0.026, 0.003, 2), 0.0001, 0.0014, M['webbing'], cz=0.083)
    tip = flat('_tip', G.rounded_rect(0.024, 0.012, 0.003, 2), 0.0001, 0.0009, M['polymer'], cz=-0.091)
    put(G.join(pid, [w, fold, tip]), pid)

for pid in ('buckle_l', 'buckle_r'):
    fr = flat(pid, G.rounded_rect(0.03, 0.02, 0.004, 3), -0.003, -0.0008, M['steel_dark'])
    G.boolean(fr, [flat('_slot', G.rounded_rect(0.024, 0.0055, 0.0015, 2), -0.01, 0.01, None, cz=sz) for sz in (-0.0045, 0.0045)])
    bar = ucyl('_bar', (-0.0125, -0.0019, 0), (0.0125, -0.0019, 0), 0.0012, 10, M['steel_dark'])
    cam = flat('_cam', G.rounded_rect(0.024, 0.009, 0.002, 2), -0.0008, 0.0006, M['steel_dark'], cz=0.004)
    cam.data.transform(Matrix.Rotation(math.radians(-12), 4, ub(1, 0, 0)))
    put(G.join(pid, [fr, bar, cam]), pid, 0.0003)

# ---------------------------------------------------------------- rivets
def rivet(name, mat, drop=0.0, peened=False):
    """A dome-head rivet. Origin as the greybox (the place it is set down on); the head's underside sits `drop` below it
    and the shank goes down through what it holds (the greybox cylinder stood on the origin, 2 mm proud of the plate)."""
    h0 = -drop
    if peened:
        prof = [(h0 - 0.0062, 0.0), (h0 - 0.0062, 0.0021), (h0 - 0.0052, 0.0019), (h0, 0.0016), (h0, 0.0036), (h0 + 0.0005, 0.0035),
                (h0 + 0.0013, 0.0029), (h0 + 0.0017, 0.0016), (h0 + 0.0018, 0.0)]
    else:
        prof = [(h0 - 0.0065, 0.0), (h0 - 0.0065, 0.0013), (h0 - 0.0062, 0.0016), (h0, 0.0016), (h0, 0.0035), (h0 + 0.0004, 0.00345),
                (h0 + 0.0012, 0.0030), (h0 + 0.0019, 0.0022), (h0 + 0.0024, 0.0011), (h0 + 0.0025, 0.0)]
    return ulathe(name, prof, 12, (0, 0, 0), (0, 1, 0), mat)


for i in range(1, 17):
    put(rivet('rivet_%02d' % i, M['steel']), 'rivet_%02d' % i, angle=50)

# ---------------------------------------------------------------- the finished vest, laid open, and its repair
parts = []
for sx in (-1, 1):
    # the padded carrier halves, front (left) and back (right) laid open with their shoulders meeting in the middle
    pnl = flat('_panel', G.rounded_rect(0.166, 0.214, 0.024, 6), -0.0045, 0.0113, M['canvas_pad'], cx=sx * 0.085)
    G.bevel(pnl, 0.0030, 3, 30, clamp=False)
    rim = G.tube_path('_rim', [ub(sx * 0.085 + x, 0.0098, z) for x, z in G.rounded_rect(0.158, 0.206, 0.02, 6)], 0.0016, 6,
                      M['webbing'], closed=True)
    pocket = flat('_pocket', G.rounded_rect(0.164, 0.204, 0.016, 6), 0.0113, 0.0149, M['webbing'], cx=sx * 0.085)
    G.bevel(pocket, 0.0008, 1, 30)
    parts += [pnl, rim, pocket]
    # waist strap tab and a side-release buckle at the bottom of each half (the strap_*_snug marks are here)
    parts.append(flat('_tab', G.rounded_rect(0.034, 0.026, 0.003, 2), 0.0105, 0.0135, M['webbing'], cx=sx * 0.152))
    bk = flat('_bk', G.rounded_rect(0.016, 0.026, 0.003, 3), 0.0128, 0.0186, M['polymer'], cx=sx * 0.162)
    G.bevel(bk, 0.0007, 2, 30, clamp=False)
    G.boolean(bk, [flat('_bks', G.rounded_rect(0.003, 0.016, 0.001, 2), 0.016, 0.03, None, cx=sx * 0.162 + d) for d in (-0.004, 0.004)])
    parts.append(bk)
for sz in (-1, 1):     # padded shoulder straps joining the halves, a buckle on each
    sh = flat('_shoulder', G.rounded_rect(0.07, 0.04, 0.008, 3), 0.0108, 0.0152, M['canvas_pad'], cz=sz * 0.062)
    G.bevel(sh, 0.0015, 2, 30)
    parts.append(sh)
    parts.append(flat('_shweb', G.rounded_rect(0.09, 0.024, 0.003, 2), 0.0152, 0.0166, M['webbing'], cz=sz * 0.062))
    sb = flat('_shbk', G.rounded_rect(0.012, 0.03, 0.002, 2), 0.0166, 0.0186, M['steel_dark'], cz=sz * 0.062)
    G.boolean(sb, [flat('_shbks', G.rounded_rect(0.004, 0.022, 0.0012, 2), 0.0, 0.03, None, cz=sz * 0.062)])
    parts.append(sb)
# the drag handle: a webbing loop standing up from the middle, between the shoulders
arch = [(0.0, 0.0125 + 0.016 * math.sin(math.pi * k / 16), -0.022 + 0.044 * k / 16) for k in range(17)]
cy = 0.0125


def arch_n(p, t):
    q = Vector(p); c = ub(0, cy - 0.01, 0)
    n = q - c; n.x = 0
    return n


parts.append(G.band_path('_handle', [ub(*p) for p in arch], 0.02, 0.0018, arch_n, M['webbing'], closed=False))
parts.append(flat('_fill', G.rounded_rect(0.15, 0.19, 0.014, 6), 0.0149, 0.019, M['canvas_pad'], cx=-0.085))   # under the front plate
bp = flat('_back_plate', PLATE, 0.0151, 0.0189, M['salvage'], cx=0.085)
G.bevel(bp, 0.0004, 1, 30)
parts.append(bp)
for x, z in RIVETS:
    parts.append(ulathe('_head', [(0.0, 0.0), (0.0, 0.0034), (0.0005, 0.0031), (0.0012, 0.0022), (0.0016, 0.0)], 12,
                        (0.085 + x, 0.0189, z), (0, 1, 0), M['steel']))
for x in (0.043, 0.127):       # the back webbing, stitched along the plate
    parts.append(flat('_web', G.rounded_rect(0.024, 0.2, 0.002, 2), 0.0189, 0.0204, M['webbing'], cx=x))
put(G.join('whole', parts), 'whole', angle=45)

# The front plate of the finished vest is SOUND: the same node is the vest job's new plate (v7, v8) and the plate the
# repair job strips (f0). Its crack and the proof shot's dent are a separate mesh, `vest_cracked_plate_crack`, a child
# of the plate node that is not a part: VestBenchPass20261122 switches it off in the vest job's prefab and leaves it on in
# the repair's (the crack belongs to the repair only; phase3/art/fix/README.md).
cp = flat('cracked_plate', PLATE, -0.0019, 0.0019, M['salvage'])
put(cp, 'cracked_plate', 0.0004)
for k, (x, z) in enumerate([(-0.065, -0.08), (0.065, -0.08), (-0.065, -0.027), (0.065, -0.027)], 1):
    put(rivet('old_rivet_%d' % k, M['steel'], drop=0.002, peened=True), 'old_rivet_%d' % k, angle=50)
M['crack'] = MT.make('crack', (0.018, 0.016, 0.015), 0.0, 0.9, var=0.05, dirt=((0.25, 0.12, 0.05), 0.9, 0.6))
CRACK = [(0.08, -0.052), (0.071, -0.049), (0.066, -0.047), (0.058, -0.051), (0.05, -0.055), (0.043, -0.051), (0.036, -0.049),
         (0.03, -0.051), (0.024, -0.053)]
TOP = 0.0019


def strip(name, pts, half, y0, y1, mat):
    """A thin raised strip along a polyline (the crack and its bright torn lips), lying on the plate's top face."""
    secs = []
    out = []
    for i, (x, z) in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        w = half * (1.0 if 0 < i < len(pts) - 1 else 0.35)          # the crack closes at both ends
        out.append(((x + nx * w, z + nz * w), (x - nx * w, z - nz * w)))
    verts, faces = [], []
    for (l, r) in out:
        verts += [ub(l[0], y0, l[1]), ub(r[0], y0, r[1]), ub(r[0], y1, r[1]), ub(l[0], y1, l[1])]
    n = len(out)
    for i in range(n - 1):
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + k2, (i + 1) * 4 + k2, (i + 1) * 4 + k))
    faces.append((3, 2, 1, 0)); faces.append(tuple(range((n - 1) * 4, n * 4)))
    return G.mesh_obj(name, verts, faces, mat)


lips = strip('_lips', CRACK, 0.0011, TOP - 0.0001, TOP + 0.00012, M['steel_bright'])
gap = strip('_gap', CRACK, 0.00045, TOP - 0.0001, TOP + 0.00028, M['crack'])
ring = G.ring('_dent', ub(0.052, TOP, -0.046), K.UY, 0.0062, 0.00055, 20, 6, M['steel_bright'])
scuff = flat('_scuff', G.circle(0.0058, 20), TOP - 0.0001, TOP + 0.00008, M['steel_bright'], cx=0.052, cz=-0.046)
crack = G.join('vest_cracked_plate_crack', [lips, gap, ring, scuff])
G.shade(crack, 40, weighted=False)
crack.matrix_world = cp.matrix_world.copy()          # authored in the plate's frame, like the plate
crack.data.name = crack.name
K.CT._parent_keep(crack, cp)
_kit_export = F.export_objects
F.export_objects = lambda: (lambda P, h, a: (P + [crack], h, a))(*_kit_export())     # exported, unwrapped and baked with the parts

pp = flat('patch_plate', PLATE, -0.002, 0.002, M['alloy_sheet'])
G.boolean(pp, holes([(-0.065, -0.08), (0.065, -0.08), (-0.065, -0.027), (0.065, -0.027)], 0.0018))
put(pp, 'patch_plate', 0.0004)
for k in range(1, 5):
    put(rivet('new_rivet_%d' % k, M['steel_bright'], drop=0.002), 'new_rivet_%d' % k, angle=50)

# every greybox part has its art
missing = [i for i in E if i.startswith('vest.') and i not in CT.parts('vest')]
if missing:
    raise SystemExit('vest parts not built: %s' % missing)
F.review_hero = ('vest_whole', 'vest_stock_a', 'vest_rivet_01')
F.finish()
if not F.nobake or os.path.exists(os.path.join(F.out, 'parts.json')):
    K.write_parts(F, 'vest')
