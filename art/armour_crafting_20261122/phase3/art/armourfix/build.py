# phase3/art/armourfix/build.py: Torr's armour bench fixtures (armour phase 3 DESIGN.md 1.4), a drop-in for the
# greybox family `armourfix` (phase3/data/armourfix.parts.json): forge with coals and bellows, slip roller and its
# crank, quench tub, riveting stake, fitting form, rivet tin. Same nodes, poses, helpers and the `heat` param (its glow
# is drawn on the coals' emissive material); only the meshes are real.
#   SH/blender.sh art/armour_crafting_20261122/phase3/art/armourfix/build.py -- --nobake
#   SH/blender.sh art/armour_crafting_20261122/phase3/art/armourfix/build.py -- --size 2048 --spp 16
import sys, os, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import common as K
from common import G, MT, CT, MM, ub, flat, ucyl, ulathe, ubox
import bpy
from mathutils import Vector, Matrix

F = K.Family('armourfix', __file__, budget=45000)
M = F.mats
DIRT = ((0.16, 0.12, 0.09), 0.85, 0.75)
M['cast_green'] = MT.make('cast_green', (0.11, 0.16, 0.12), 0.0, 0.55, var=0.08, edge=((0.5, 0.49, 0.46), 1.0, 0.3, 1.0), dirt=DIRT,
                          bumps=[('stipple', 2000, 0.3), ('noise', 600, 0.25)], edge_width=0.001, flake=((0.3, 0.29, 0.27), 0.9, 0.5, 0.15))
M['firebrick'] = MT.make('firebrick', (0.46, 0.25, 0.15), 0.0, 0.9, var=0.14, dirt=((0.08, 0.06, 0.05), 0.95, 0.9),
                         bumps=[('stipple', 1400, 0.5), ('noise', 300, 0.4)], grime=0.9)
M['forge_iron'] = MT.make('forge_iron', (0.13, 0.12, 0.115), 0.8, 0.6, var=0.1, edge=((0.45, 0.42, 0.38), 1.0, 0.35, 0.8), dirt=DIRT,
                          rust=((0.36, 0.17, 0.07), 0.5, 0.8, 30), heat=None, bumps=[('noise', 500, 0.35)])
M['coals'] = MT.make('coals', (0.045, 0.042, 0.04), 0.0, 0.92, var=0.2, dirt=((0.3, 0.28, 0.26), 0.95, 0.4),
                     bumps=[('stipple', 900, 0.6)], emit=((1.0, 0.42, 0.12), 8.0, 'cavity'))
# The ember map only: the coals' own material (M_armourfix_emissive) is drawn cold, and the `heat` param lights it
# through _BenchEmission (phase3/art/fix: AssemblyParam glow, VestBenchPass `surfaces` sets the material's emission to black).
M['ash'] = MT.make('ash', (0.07, 0.066, 0.062), 0.0, 0.95, var=0.2, bumps=[('stipple', 1200, 0.5)])
M['galv'] = MT.make('galv', (0.52, 0.53, 0.52), 1.0, 0.45, var=0.08, edge=((0.7, 0.7, 0.68), 1.0, 0.25, 0.6), dirt=DIRT,
                    tone2=((0.38, 0.4, 0.4), 90, 0.5, 0.8, 0.5), bumps=[('noise', 900, 0.2)])
M['water'] = MT.make('water', (0.02, 0.03, 0.03), 0.0, 0.05, var=0.03)
M['form'] = MT.make('form', (0.55, 0.49, 0.38), 0.0, 0.82, var=0.08, dirt=((0.3, 0.25, 0.18), 0.9, 0.7),
                    bumps=[('weave', 2600, 0.4)], grime=0.6, tone2=((0.42, 0.36, 0.27), 80, 0.5, 0.8, 0.35))
E = K.grey_entries()
rnd = random.Random(7)


def put(o, pid, bevel=None, angle=40):
    K.finish_part(o, bevel, angle)
    return K.place(o, 'armourfix', E['armourfix.' + pid], E)


def ring_poly(w, d, r, seg=4):
    return G.rounded_rect(w, d, r, seg)


# ---------------------------------------------------------------- forge, coals, bellows
body = flat('forge', ring_poly(0.2, 0.16, 0.012), 0.008, 0.078, M['forge_iron'])
G.boolean(body, [flat('_pan', ring_poly(0.17, 0.13, 0.008), 0.058, 0.1, None)])
G.bevel(body, 0.0012, 2, 30, clamp=False)
lip = flat('_lip', ring_poly(0.206, 0.166, 0.014), 0.074, 0.08, M['forge_iron'])
G.boolean(lip, [flat('_lipin', ring_poly(0.17, 0.13, 0.008), 0.0, 0.1, None)])
G.bevel(lip, 0.0008, 1, 30, clamp=False)
lining = flat('_lining', ring_poly(0.17, 0.13, 0.008), 0.058, 0.0745, M['firebrick'])
G.boolean(lining, [flat('_linin', ring_poly(0.148, 0.108, 0.006), 0.064, 0.1, None)])
feet = [ucyl('_foot', (sx * 0.085, 0.0, sz * 0.065), (sx * 0.085, 0.0085, sz * 0.065), 0.008, 12, M['forge_iron'])
        for sx in (-1, 1) for sz in (-1, 1)]
# the tuyere: the air pipe in from the bellows, through the right-hand wall
pipe = ucyl('_tuyere', (0.096, 0.036, -0.02), (0.128, 0.036, -0.02), 0.007, 12, M['forge_iron'])
flange = ucyl('_flange', (0.1, 0.036, -0.02), (0.104, 0.036, -0.02), 0.012, 14, M['forge_iron'])
# one carrying handle, on the front (the back of the forge stands to the wall: nothing may poke out there)
handles = [G.ring('_hdl', ub(0, 0.062, 0.086), K.UZ, 0.022, 0.0035, 16, 6, M['forge_iron'], ref=K.UX, arc=(0.0, math.pi))]
put(G.join('forge', [body, lip, lining, pipe, flange] + feet + handles), 'forge')

lumps = []
for i in range(95):
    x, z = rnd.uniform(-0.068, 0.068), rnd.uniform(-0.048, 0.048)
    r = rnd.uniform(0.005, 0.0095)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=ub(x, -0.016 + r * 0.55 + rnd.uniform(0, 0.006), z))
    o = bpy.context.active_object
    o.scale = (rnd.uniform(0.8, 1.2), rnd.uniform(0.8, 1.2), rnd.uniform(0.55, 0.8)); o.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.data.materials.append(M['coals'])
    lumps.append(o)
bed = flat('_bed', ring_poly(0.146, 0.106, 0.006), -0.019, -0.012, M['ash'])
put(G.join('coals', [bed] + lumps), 'coals', angle=60)

# bellows: two teardrop boards and a pleated leather middle; the nozzle points back to the tuyere
def tear(n=20, a=0.034, L=0.112):
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        z = (L / 2) * math.cos(t)
        x = a * math.sin(t) * (0.55 + 0.45 * (z / (L / 2) + 1) / 2)
        pts.append((x, z + 0.004))
    return pts[::-1] if sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) < 0 else pts


T = tear()
boards = [flat('_board', T, y0, y0 + 0.005, M['wood']) for y0 in (-0.02, 0.015)]
for b in boards:
    G.bevel(b, 0.0008, 1, 30, clamp=False)
secs = []
for k, y in enumerate([-0.015 + 0.03 * j / 8 for j in range(9)]):
    s = 0.94 if k % 2 == 0 else 0.74
    secs.append([ub(x * s, y, z * (0.95 if k % 2 == 0 else 0.86) + (1 - (0.95 if k % 2 == 0 else 0.86)) * 0.004) for x, z in T])
leather = G.loft('_leather', secs, M['leather'], caps=(False, False), closed=True)
nozzle = ucyl('_nozzle', (0.0, 0.0, -0.052), (0.0, 0.0, -0.064), 0.006, 12, M['brass_dull'], r1=0.004)
grips = [ucyl('_grip', (0.0, y, 0.06), (0.0, y, 0.072), 0.005, 10, M['wood']) for y in (-0.0175, 0.0175)]
hose = G.tube_path('_hose', [ub(*p) for p in ((0.0, 0.0, -0.062), (-0.004, 0.003, -0.07), (-0.012, 0.006, -0.071))], 0.004, 10, M['leather'])
put(G.join('bellows', boards + [leather, nozzle, hose] + grips), 'bellows', angle=50)

# ---------------------------------------------------------------- slip roller and crank
base = flat('roller', ring_poly(0.26, 0.12, 0.01), 0.0, 0.012, M['cast_green'])
G.bevel(base, 0.001, 1, 30, clamp=False)
frames = []
for sx in (-1, 1):
    fr = G.prism('_frame', [(-0.055, 0.012), (-0.05, 0.07), (-0.034, 0.1), (0.034, 0.1), (0.05, 0.07), (0.055, 0.012)],
                 0.016, ub(sx * 0.114, 0, 0), K.UZ, K.UY, K.UX, M['cast_green'])
    G.boolean(fr, [ucyl('_win', (sx * 0.114 - 0.02, 0.045, 0.0), (sx * 0.114 + 0.02, 0.045, 0.0), 0.012, 16)])
    G.bevel(fr, 0.0012, 2, 30, clamp=False)
    frames.append(fr)
    for z in (-0.04, 0.04):     # the frame bolts into the base
        frames.append(ulathe('_bolt', [(0.0, 0.0), (0.0, 0.006), (0.004, 0.0055), (0.004, 0.0)], 6, (sx * 0.114, 0.012, z), (0, 1, 0), M['steel_dark']))
    frames.append(ucyl('_adj', (sx * 0.114, 0.1, 0.0), (sx * 0.114, 0.112, 0.0), 0.006, 12, M['steel_dark']))   # roll gap screws
    frames.append(ucyl('_adjk', (sx * 0.114, 0.112, 0.0), (sx * 0.114, 0.118, 0.0), 0.011, 6, M['steel_dark']))
rolls = [ucyl('_roll_top', (-0.106, 0.075, 0.0), (0.106, 0.075, 0.0), 0.022, 28, M['steel_bright'], chamfer=0.001),
         ucyl('_roll_lo', (-0.106, 0.031, -0.021), (0.106, 0.031, -0.021), 0.017, 24, M['steel_bright'], chamfer=0.001),
         ucyl('_roll_bk', (-0.106, 0.034, 0.03), (0.106, 0.034, 0.03), 0.014, 20, M['steel_bright'], chamfer=0.001)]
axles = [ucyl('_axle', (-0.125, y, z), (0.125, y, z), 0.006, 12, M['steel']) for y, z in ((0.075, 0.0), (0.031, -0.021), (0.034, 0.03))]
gears = [G.prism('_gear', [(r_ * math.cos(2 * math.pi * k / 48), r_ * math.sin(2 * math.pi * k / 48))
                           for k in range(48) for r_ in [rad if k % 2 == 0 else rad - 0.003]][::1],
                 0.005, ub(-0.127, y, z), K.UZ, K.UY, K.UX, M['steel_dark']) for y, z, rad in ((0.075, 0.0, 0.019), (0.031, -0.021, 0.015))]
put(G.join('roller', [base] + frames + rolls + axles + gears), 'roller', angle=35)

shaft = ucyl('roller_crank', (-0.025, 0.0, 0.0), (0.02, 0.0, 0.0), 0.006, 12, M['steel'])
hub = ucyl('_hub', (0.016, 0.0, 0.0), (0.03, 0.0, 0.0), 0.011, 16, M['steel_dark'])
arm = G.prism('_arm', [(-0.006, -0.006), (0.006, -0.006), (0.0045, 0.058), (-0.0045, 0.058)], 0.006, ub(0.025, 0, 0), K.UZ, K.UY, K.UX, M['steel_dark'])
G.bevel(arm, 0.0008, 1, 30, clamp=False)
knob = ucyl('_knob', (0.028, 0.054, 0.0), (0.06, 0.054, 0.0), 0.0065, 14, M['wood'], r1=0.0055, chamfer=0.0015)
put(G.join('roller_crank', [shaft, hub, arm, knob]), 'roller_crank', angle=40)

# ---------------------------------------------------------------- quench tub
shell = ulathe('quench', [(0.0, 0.0), (0.0, 0.064), (0.002, 0.066), (0.03, 0.0672), (0.0325, 0.0688), (0.035, 0.0674),
                          (0.06, 0.0685), (0.0625, 0.0702), (0.065, 0.0688), (0.096, 0.0695), (0.096, 0.068), (0.004, 0.0655), (0.004, 0.0)],
               40, (0, 0, 0), (0, 1, 0), M['galv'])
rim = G.ring('_rim', ub(0, 0.0965, 0), K.UY, 0.0695, 0.0028, 40, 8, M['galv'])
water = flat('_water', G.circle(0.067, 40), 0.07, 0.0715, M['water'])
lugs = []
for sx in (-1, 1):
    lugs.append(G.ring('_bail', ub(sx * 0.074, 0.08, 0), K.UZ, 0.011, 0.0022, 14, 6, M['steel_dark'], ref=K.UY, arc=(-math.pi / 2, math.pi / 2) if sx > 0 else (math.pi / 2, 3 * math.pi / 2)))
    lugs.append(ubox('_lug', (sx * 0.0705, 0.08, 0), (0.006, 0.016, 0.012), M['galv'], bevel=0.0008))
put(G.join('quench', [shell, rim, water] + lugs), 'quench', angle=35)

# ---------------------------------------------------------------- riveting stake in its block
blk = ulathe('stake', [(0.0, 0.0), (0.0, 0.0245), (0.002, 0.025), (0.032, 0.0248), (0.035, 0.0225), (0.036, 0.0)], 20, (0, 0, 0), (0, 1, 0), M['wood'])
post = ucyl('_post', (0, 0.035, 0), (0, 0.062, 0), 0.0105, 16, M['steel_dark'])
head = ulathe('_head', [(0.0, 0.0), (0.0, 0.011), (0.004, 0.022), (0.0135, 0.0245), (0.0175, 0.0225), (0.0182, 0.0)], 24, (0, 0.062, 0), (0, 1, 0), M['steel_bright'])
put(G.join('stake', [blk, post, head]), 'stake', angle=35)

# ---------------------------------------------------------------- the fitting form
board = flat('stand', ring_poly(0.16, 0.12, 0.012), 0.0, 0.018, M['wood'])
G.bevel(board, 0.002, 2, 30, clamp=False)
pole = ucyl('_pole', (0, 0.016, 0), (0, 0.24, 0), 0.0085, 16, M['steel_dark'])
collar = ucyl('_collar', (0, 0.016, 0), (0, 0.026, 0), 0.016, 16, M['steel_dark'], chamfer=0.002)
secs = []
prof = [(0.2, 0.072, 0.03), (0.215, 0.075, 0.033), (0.25, 0.082, 0.036), (0.29, 0.092, 0.039), (0.33, 0.096, 0.038),
        (0.36, 0.094, 0.034), (0.38, 0.08, 0.03), (0.392, 0.05, 0.026), (0.398, 0.028, 0.02)]
for y, a, b in prof:
    secs.append([ub(a * math.cos(t) * (1 - 0.08 * max(0, math.sin(t))), y, b * math.sin(t) + 0.004 * math.cos(2 * t))
                 for t in [2 * math.pi * k / 28 for k in range(28)]])
torso = G.loft('_torso', secs, M['form'], caps=(True, True), closed=True)
neck = ulathe('_neck', [(0.0, 0.0), (0.0, 0.016), (0.004, 0.0145), (0.008, 0.009), (0.0095, 0.0)], 16, (0, 0.392, 0), (0, 1, 0), M['wood'])
put(G.join('stand', [board, pole, collar, torso, neck]), 'stand', angle=35)

# ---------------------------------------------------------------- rivet tin: a block tray with a pocket for each rivet
tin = flat('tin', ring_poly(0.1, 0.1, 0.008), 0.0, 0.012, M['paint_grey'])
cut = []
for i in range(4):
    for j in range(4):
        x, z = -0.036 + 0.024 * j, -0.036 + 0.024 * i
        cut.append(flat('_cb', G.circle(0.0045, 14), 0.010, 0.02, None, cx=x, cz=z))     # a new rivet's head rests in this
        cut.append(flat('_th', G.circle(0.0021, 10), 0.002, 0.011, None, cx=x, cz=z))     # its shank drops into this
G.boolean(tin, cut)
G.bevel(tin, 0.0006, 1, 30, clamp=False)
put(tin, 'tin', angle=35)

missing = [i for i in E if i.startswith('armourfix.') and i not in CT.parts('armourfix')]
if missing:
    raise SystemExit('armourfix parts not built: %s' % missing)
F.finish()
K.write_parts(F, 'armourfix')
