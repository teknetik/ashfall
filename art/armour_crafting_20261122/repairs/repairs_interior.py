"""Walk-in Repairs: Torr's armoury (armour crafting phase 1, 22 Nov 2026; ../PLAN.md section 3).

The room shell (inner skin, linings, floor, ceiling, wall colliders) is Salvage's (art/salvage_shop_20261001/
salvage_interior.py), loaded as a private copy with this shop's openings so Salvage itself is untouched. The fit-out
is here: forge and quench tank under the existing flue, plate roller, armour bench facing the bay, strap table,
fitting stand with six pegs, and the wall of holed plates.

Shop-local Unity metres, as Salvage: origin at the facade centre at paving level, +Z to the avenue, Y up. The root
is at world (18.1, 0, 9), yaw -90.
"""
import importlib.util
import math
import pathlib

_SRC = pathlib.Path(__file__).resolve().parents[2] / 'salvage_shop_20261001/salvage_interior.py'
_spec = importlib.util.spec_from_file_location('repairs_room_shell', _SRC)
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

BASE, XI, ZF, ZR, CEIL = R.BASE, R.XI, R.ZF, R.ZR, R.CEIL
box, stone, drng, lerp = R.box, R.stone, R.drng, R.lerp

# openings, from author_north_shops.py repairs(). The rear face runs along -X, so its u 0.925..1.875 is x -1.875..-0.925
R.BAY = (-3.05, 0.35, 3.99)
R.DOOR_F = (1.45, 2.45, 3.57)
R.DOOR_R = (-1.875, -0.925, 3.15)
R.LAMPS = [('Pendant over the armour bench', (-0.6, 3.35, -5.3)), ('Pendant over the strap table', (2.3, 3.15, -3.4)),
           ('Pendant by the quench', (-1.9, 3.4, -3.0))]

FORGE = dict(x0=-XI, x1=-2.55, z0=-2.2, z1=-1.3, top=BASE + 0.85)   # under the flue on the -X wall (z -1.75)
QUENCH = dict(x0=-XI + 0.05, x1=-2.75, z0=-3.15, z1=-2.4, top=BASE + 0.7)
ROLLER = dict(x0=-XI + 0.08, x1=-2.7, z0=-4.75, z1=-3.75, top=BASE + 0.95)
BENCH = dict(x0=-1.7, x1=0.5, z0=-5.8, z1=-5.0, top=BASE + 0.92)
STRAP = dict(x0=2.65, x1=XI - 0.04, z0=-2.8, z1=-1.2, top=BASE + 0.9)
RACK = dict(x0=-XI + 0.06, x1=-2.75, z0=-6.35, z1=-5.2, top=BASE + 1.2)
STAND = dict(x=1.5, z=-5.85)
TORR = (-0.6, BASE, -6.15)          # behind the bench, facing the bay
USE = (-0.6, BASE, -4.35)           # where the player works
# the six pegs, one for each armour slot: offsets from the stand's foot
PEGS = [('armour_head', (0.0, 1.72)), ('armour_chest', (0.0, 1.32)), ('armour_arms', (-0.34, 1.22)),
        ('armour_hands', (0.34, 1.0)), ('armour_legs', (0.0, 0.62)), ('armour_feet', (0.0, 0.16))]


def prepare(s):
    R.prepare(s)
    s.colliders = lambda: colliders(s)


def add(s):
    s.later.append(lambda: build(s))


def build(s):
    R.walls(s)
    linings(s)
    R.floor(s)
    underlay(s)
    R.ceiling(s)
    R.lamps(s)
    forge(s)
    quench(s)
    roller(s)
    bench(s)
    strap_table(s)
    stand(s)
    plate_wall(s)
    tool_board(s)
    stock_rack(s)
    plate_board(s)
    light_seal(s)
    s.rec['interior'] = {
        'note': 'walk-in armoury (art/armour_crafting_20261122/repairs/repairs_interior.py); shop-local metres',
        'bounds': [[-XI, BASE, ZR], [XI, CEIL, ZF]],
        'bay': {'x': [R.BAY[0], R.BAY[1]], 'top': R.BAY[2], 'z': [ZF, 0.0]},
        'ceiling': CEIL,
        'bench': BENCH, 'forge': FORGE, 'torr': list(TORR), 'use': list(USE),
        'pegs': [{'slot': k, 'pos': [STAND['x'] + dx, BASE + y, STAND['z'] + 0.12]} for k, (dx, y) in PEGS],
        'lamps': [{'name': n, 'pos': list(p)} for n, p in R.LAMPS],
        'forge_light': [FORGE['x1'] - 0.25, FORGE['top'] + 0.35, (FORGE['z0'] + FORGE['z1']) / 2],
    }


def linings(s):
    """As Salvage, but this bay runs up to 3.99, so its channel sits in the course above."""
    zi = ZF - 0.005
    bay = R.BAY
    for (x0, x1) in ((bay[0], bay[0] + R.BAY_REVEAL), (bay[1] - R.BAY_REVEAL, bay[1])):
        ys = [c for c in R.COURSES if c <= bay[2]]
        for (a, b) in zip(ys, ys[1:]):
            stone(s, s.imas, (x0 + 0.003, a + 0.004, zi), (x1 - 0.003, b - 0.004, -0.345))
    m = s.imetal
    box(m, (bay[0] - 0.2, bay[2], ZF - 0.03), (bay[1] + 0.2, 4.29, -0.33), 'VH_PaintedSteel')
    for (x0, x1, top), (za, zb), lz in ((R.DOOR_F, (ZF - 0.005, -0.385), (ZF - 0.04, -0.38)),
                                       (R.DOOR_R, (-6.515, ZR + 0.005), (-6.52, ZR + 0.04))):
        lo, hi = min(za, zb), max(za, zb)
        for (a, b) in ((x0 - 0.1, x0), (x1, x1 + 0.1)):
            ys = [c for c in R.COURSES if c < top] + [top]
            for (y0, y1) in zip(ys, ys[1:]):
                stone(s, s.imas, (a + 0.003, y0 + 0.004, lo), (b - 0.003, y1 - 0.004, hi), bevel=0.008)
        stone(s, s.imas, (x0 - 0.136, top + 0.004, min(lz)), (x1 + 0.136, top + 0.416, max(lz)), bevel=0.014)
        stone(s, s.ifloor, (x0, BASE - 0.1, lo), (x1, BASE + 0.012, hi), 'VH_PodiumSlab', bevel=0.006, rough=True)


def underlay(s):
    """A dark bed under the flags out into the wall void, and fillets in the corners: no daylight through the joints."""
    m = s.imetal
    box(m, (-R.HW + 0.08, BASE - 0.11, -R.D + 0.08), (R.HW - 0.08, BASE - 0.02, -0.35), 'VH_Dark')
    for x in (-XI, XI):
        for z in (ZR, ZF):
            a, b = sorted((x, x + (0.05 if x < 0 else -0.05)))
            c, d = sorted((z, z + (0.05 if z == ZR else -0.05)))
            stone(s, s.imas, (a, BASE, c), (b, CEIL, d), bevel=0.006)


def light_seal(s):
    """In the wall void, on the exterior metal so it casts shadows (the room's own renderers don't): no sun through the
    block joints. The front is sealed round its two openings; the other walls only above their doors and windows."""
    m = s.metal
    X, top = R.HW - 0.08, CEIL + 0.075
    za, zb = -0.356, -0.346
    bay, door = R.BAY, R.DOOR_F
    for a, b, low in ((-X, bay[0], BASE), (bay[0], bay[1], bay[2] + 0.002), (bay[1], door[0], BASE),
                      (door[0], door[1], door[2] + 0.002), (door[1], X, BASE)):
        box(m, (a, low, za), (b, top, zb), 'VH_Dark')
    for x in (-XI - 0.078, XI + 0.068):
        box(m, (x, 3.2, ZR - 0.085), (x + 0.01, top, za), 'VH_Dark')
    box(m, (-X, 3.2, ZR - 0.085), (X, top, ZR - 0.075), 'VH_Dark')
    box(m, (-X, CEIL + 0.045, ZR - 0.085), (X, top, zb), 'VH_Dark')


def legs(m, c, inset=0.06, r=0.035):
    for x in (c['x0'] + inset, c['x1'] - inset):
        for z in (c['z0'] + inset, c['z1'] - inset):
            box(m, (x - r, BASE, z - r), (x + r, c['top'] - 0.06, z + r), 'VH_Steel')


def forge(s):
    m, f = s.imetal, FORGE
    x0, x1, z0, z1, top = f['x0'], f['x1'], f['z0'], f['z1'], f['top']
    # hearth of coursed rough blocks, joints staggered, with a cap course
    ys = (BASE, BASE + 0.28, BASE + 0.55, top - 0.07)
    for k, (a, b) in enumerate(zip(ys, ys[1:])):
        cuts = [z0, lerp(z0, z1, 0.4 if k % 2 else 0.62), z1]
        for (c, d) in zip(cuts, cuts[1:]):
            stone(s, s.imas, (x0, a + 0.004, c + 0.004), (x1 - 0.004, b - 0.004, d - 0.004), 'VH_AshlarRough', rough=True)
    stone(s, s.imas, (x0, top - 0.066, z0 - 0.03), (x1 + 0.03, top, z1 + 0.03), 'VH_PodiumSlab', bevel=0.01, rough=True)
    box(m, (x0 + 0.12, top, z0 + 0.14), (x1 - 0.1, top + 0.03, z1 - 0.1), 'VH_Dark')
    for (a, b, c, d) in ((x0 + 0.1, x1 - 0.08, z0 + 0.1, z0 + 0.16), (x0 + 0.1, x1 - 0.08, z1 - 0.12, z1 - 0.08),
                         (x1 - 0.14, x1 - 0.08, z0 + 0.16, z1 - 0.12)):
        box(m, (a, top, c), (b, top + 0.09, d), 'VH_Steel')
    rr = drng('coals')
    for i in range(110 if s.lod == 0 else 14):
        p = (rr.uniform(x0 + 0.17, x1 - 0.17), top + 0.035 + rr.uniform(0, 0.03), rr.uniform(z0 + 0.2, z1 - 0.16))
        hot = i % 5 < 2
        (s.iglow if hot else m).sphere(p, rr.uniform(0.022, 0.04), 'WS_Ember' if hot else 'VH_Dark', 5)
    # sheet hood standing on the wall, riveted band round its mouth, throat into the thimble of the outside flue
    zc = (z0 + z1) / 2
    yb, yt = top + 0.72, top + 1.28
    xb, xt = x0 + 0.74, x0 + 0.28
    m.hexa([(x0, yb, z0), (xb, yb, z0), (xb, yb, z1), (x0, yb, z1),
            (x0, yt, zc - 0.16), (xt, yt, zc - 0.16), (xt, yt, zc + 0.16), (x0, yt, zc + 0.16)], 'VH_Steel')
    for (a, b, c, d) in ((x0, xb + 0.015, z0 - 0.015, z0 + 0.01), (x0, xb + 0.015, z1 - 0.01, z1 + 0.015), (xb - 0.01, xb + 0.015, z0, z1)):
        box(m, (a, yb - 0.07, c), (b, yb + 0.01, d), 'VH_Steel')
    if s.lod == 0:
        for k in range(7):
            m.sphere((xb + 0.016, yb - 0.03, lerp(z0 + 0.05, z1 - 0.05, k / 6)), 0.011, 'VH_Steel', 6, hemi_axis=(1, 0, 0))
    m.tube([(x0 + 0.14, yt - 0.02, zc), (x0 + 0.14, top + 1.75, zc), (x0, top + 1.75, zc)], 0.12, 'VH_Steel', 12)
    # tongs on a rail along the front edge, bellows pedal at the foot
    m.cyl((x1 + 0.04, top - 0.12, z0 + 0.1), (x1 + 0.04, top - 0.12, z1 - 0.1), 0.012, 'VH_Steel', 8)
    if s.lod == 0:
        for k in range(3):
            z = lerp(z0 + 0.22, z1 - 0.22, k / 2)
            for dz in (-0.018, 0.018):
                m.cyl((x1 + 0.06, top - 0.12, z + dz), (x1 + 0.07, top - 0.64, z - dz), 0.008, 'VH_Steel', 6)
        box(m, (x1, BASE + 0.02, zc - 0.1), (x1 + 0.2, BASE + 0.05, zc + 0.1), 'VH_Dark')


def quench(s):
    m, q = s.imetal, QUENCH
    x0, x1, z0, z1, top = q['x0'], q['x1'], q['z0'], q['z1'], q['top']
    for (a, b, c, d) in ((x0, x0 + 0.03, z0, z1), (x1 - 0.03, x1, z0, z1), (x0 + 0.03, x1 - 0.03, z0, z0 + 0.03), (x0 + 0.03, x1 - 0.03, z1 - 0.03, z1)):
        box(m, (a, BASE, c), (b, top, d), 'WS_ContainerRust')
    box(m, (x0 + 0.03, top - 0.12, z0 + 0.03), (x1 - 0.03, top - 0.1, z1 - 0.03), 'VH_Dark')     # still, black oil


def roller(s):
    m, r = s.imetal, ROLLER
    x0, x1, z0, z1, top = r['x0'], r['x1'], r['z0'], r['z1'], r['top']
    xc = (x0 + x1) / 2
    for z in (z0, z1 - 0.1):
        box(m, (x0, BASE, z), (x1, BASE + 0.1, z + 0.1), 'VH_Steel')
        box(m, (xc - 0.14, BASE + 0.1, z), (xc + 0.14, top + 0.18, z + 0.1), 'WS_PaintOchre')
    sides = 18 if s.lod == 0 else 8
    for dx, y in ((-0.09, top - 0.06), (0.09, top - 0.06), (0.0, top + 0.1)):
        m.cyl((xc + dx, y, z0 + 0.1), (xc + dx, y, z1 - 0.1), 0.075, 'VH_Steel', sides)
    hub = (xc, top + 0.1, z1 + 0.03)
    m.cyl((xc, top + 0.1, z1), hub, 0.05, 'VH_Dark', sides)
    for k in range(4):
        a = math.pi * k / 2 + 0.4
        end = (xc + 0.24 * math.cos(a), top + 0.1 + 0.24 * math.sin(a), hub[2])
        m.cyl(hub, end, 0.014, 'VH_Steel', 6)
        m.sphere(end, 0.03, 'VH_Dark', 6)


def bench(s):
    m, d, b = s.imetal, s.ideck, BENCH
    x0, x1, z0, z1, top = b['x0'], b['x1'], b['z0'], b['z1'], b['top']
    legs(m, b)
    box(d, (x0, top - 0.06, z0), (x1, top, z1), 'SS_Timber')
    box(m, (x0, top - 0.065, z1), (x1, top + 0.004, z1 + 0.025), 'VH_Steel')       # worn nosing on the working side
    box(m, (x0 + 0.1, BASE + 0.22, z0 + 0.1), (x1 - 0.1, BASE + 0.25, z1 - 0.1), 'VH_Steel')
    rr = drng('stock')
    for k in range(5):                                                             # plate stock on the shelf
        y = BASE + 0.25 + k * 0.022
        box(m, (x0 + 0.2 + rr.uniform(0, 0.08), y, z0 + 0.16), (x0 + 0.85 + rr.uniform(0, 0.1), y + 0.016, z1 - 0.16),
            ('WS_ContainerRust', 'VH_Steel', 'WS_PaintOlive')[k % 3])
    if s.lod == 0:
        # vise on the working edge, hammers, punches in a block, a pattern with the plate cut to it
        vx = x0 + 0.28
        box(m, (vx - 0.09, top, z1 - 0.26), (vx + 0.09, top + 0.06, z1 - 0.04), 'VH_Dark')
        box(m, (vx - 0.11, top + 0.06, z1 - 0.12), (vx + 0.11, top + 0.2, z1 - 0.07), 'WS_PaintOlive')
        box(m, (vx - 0.11, top + 0.06, z1 - 0.03), (vx + 0.11, top + 0.2, z1 + 0.02), 'WS_PaintOlive')
        m.cyl((vx, top + 0.1, z1 + 0.02), (vx, top + 0.1, z1 + 0.14), 0.016, 'VH_Steel', 8)
        m.cyl((vx - 0.11, top + 0.1, z1 + 0.13), (vx + 0.11, top + 0.1, z1 + 0.13), 0.009, 'VH_Steel', 6)
        for k, (hx, hl) in enumerate(((-0.95, 0.3), (-0.8, 0.26))):
            hz = z0 + 0.2 + k * 0.05
            m.cyl((hx, top + 0.03, hz), (hx + 0.03, top + 0.03, hz + hl), 0.016, 'WS_Hide', 8)
            box(m, (hx - 0.06, top, hz - 0.025), (hx + 0.06, top + 0.06, hz + 0.025), 'VH_Dark')
        box(d, (-0.62, top, z0 + 0.06), (-0.36, top + 0.07, z0 + 0.16), 'SS_Timber')
        for k in range(6):
            px = -0.6 + k * 0.044
            m.cyl((px, top + 0.07, z0 + 0.11), (px, top + 0.15 + (k % 3) * 0.015, z0 + 0.11), 0.009, 'VH_Steel', 6)
        box(m, (-0.5, top, z1 - 0.4), (-0.12, top + 0.004, z1 - 0.06), 'WS_ClothBone')
        box(m, (-0.45, top + 0.004, z1 - 0.36), (-0.17, top + 0.014, z1 - 0.1), 'WS_ContainerRust')
    # stake block at the end, clear of the working middle
    box(d, (x1 - 0.36, top, z0 + 0.12), (x1 - 0.1, top + 0.14, z0 + 0.38), 'SS_Timber')
    m.cyl((x1 - 0.23, top + 0.14, z0 + 0.25), (x1 - 0.23, top + 0.3, z0 + 0.25), 0.035, 'VH_Steel', 10)
    m.sphere((x1 - 0.23, top + 0.32, z0 + 0.25), 0.07, 'VH_Steel', 12)


def strap_table(s):
    m, d, t = s.imetal, s.ideck, STRAP
    x0, x1, z0, z1, top = t['x0'], t['x1'], t['z0'], t['z1'], t['top']
    legs(m, t)
    box(d, (x0, top - 0.05, z0), (x1, top, z1), 'SS_Timber')
    # clamp frame with straps under tension
    for z in (z0 + 0.2, z1 - 0.2):
        box(m, (x0 + 0.08, top, z - 0.025), (x1 - 0.08, top + 0.09, z + 0.025), 'VH_PaintedSteel')
    for k, mat in enumerate(('WS_Hide', 'WS_ClothBone', 'WS_Hide', 'WS_ClothOchre')):
        x = lerp(x0 + 0.16, x1 - 0.16, k / 3)
        box(m, (x - 0.03, top + 0.07, z0 + 0.2), (x + 0.03, top + 0.078, z1 - 0.2), mat)


def stand(s):
    """An armourer's form: hoops for chest and waist, shoulder bar, head block; a peg for each slot, empty until made."""
    m, x, z = s.imetal, STAND['x'], STAND['z']
    sides = 12 if s.lod == 0 else 6
    box(m, (x - 0.3, BASE, z - 0.25), (x + 0.3, BASE + 0.05, z + 0.25), 'VH_Steel')
    m.cyl((x, BASE + 0.05, z - 0.1), (x, BASE + 1.62, z - 0.1), 0.035, 'VH_Steel', 10)
    rings = []
    for y, rx, rz in ((0.86, 0.17, 0.12), (1.05, 0.155, 0.115), (1.3, 0.2, 0.13), (1.44, 0.19, 0.11)):
        ring = [(x + rx * math.cos(2 * math.pi * i / sides), BASE + y, z + rz * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            m.cyl(a, b, 0.012, 'VH_Steel', 5)
        rings.append(ring)
    for i in range(0, sides, 3 if s.lod == 0 else 2):
        for a, b in zip(rings, rings[1:]):
            m.cyl(a[i], b[i], 0.01, 'VH_Steel', 5)
    m.cyl((x - 0.27, BASE + 1.47, z - 0.04), (x + 0.27, BASE + 1.47, z - 0.04), 0.03, 'WS_Hide', 8)
    for sx in (-1, 1):
        m.cyl((x + sx * 0.27, BASE + 1.45, z - 0.04), (x + sx * 0.36, BASE + 0.95, z), 0.015, 'VH_Steel', 6)
        m.cyl((x + sx * 0.1, BASE + 0.86, z), (x + sx * 0.14, BASE + 0.08, z), 0.015, 'VH_Steel', 6)
    m.sphere((x, BASE + 1.7, z - 0.08), 0.105, 'WS_Hide', sides)
    for _, (dx, y) in PEGS:
        m.cyl((x + dx, BASE + y, z + 0.03), (x + dx, BASE + y, z + 0.14), 0.012, 'WS_PaintOchre', 8)


def plate_wall(s):
    """Failed plates hung crooked on the +X wall: small hole from the front, or turned round to show the torn back."""
    m = s.imetal
    x = XI - 0.075
    for y in (1.75, 2.45):
        box(m, (x, y + 0.24, -5.2), (x + 0.07, y + 0.28, -3.1), 'VH_Steel')
    rr = drng('holed')
    for k in range(8 if s.lod == 0 else 4):
        z = -4.95 + (k % 4) * 0.56 + rr.uniform(-0.05, 0.05)
        y = (1.75, 2.45)[k // 4] + rr.uniform(-0.05, 0.03)
        w, h, a = rr.uniform(0.14, 0.23), rr.uniform(0.17, 0.26), rr.uniform(-0.16, 0.16)
        ca, sa = math.cos(a), math.sin(a)
        taper = rr.uniform(0.65, 1.0)

        def corner(xx, u, v):
            return (xx, y + v * ca + u * sa, z + u * ca - v * sa)
        m.hexa([corner(x - 0.014, -w, -h), corner(x, -w, -h), corner(x, w, -h), corner(x - 0.014, w, -h),
                corner(x - 0.014, -w * taper, h), corner(x, -w * taper, h), corner(x, w * taper, h), corner(x - 0.014, w * taper, h)],
               ('WS_ContainerRust', 'VH_Steel', 'WS_PaintOchre', 'VH_Steel', 'WS_ClothBone')[k % 5])
        m.cyl((x, y + 0.26, z), (x - 0.01, y + h * 0.8, z), 0.005, 'VH_Dark', 4)        # the wire it hangs on
        back = k % 3 == 1
        hy, hz = y + rr.uniform(-0.06, 0.06), z + rr.uniform(-0.05, 0.05)
        r = 0.06 if back else 0.017
        m.cyl((x - 0.014, hy, hz), (x - 0.018, hy, hz), r, 'VH_Dark', 14)
        if back and s.lod == 0:
            for q in range(9):
                t = 2 * math.pi * q / 9
                c, si = math.cos(t), math.sin(t)
                out = rr.uniform(1.15, 1.55)
                m.cyl((x - 0.014, hy + r * c, hz + r * si), (x - rr.uniform(0.035, 0.06), hy + r * out * c, hz + r * out * si),
                      0.02, 'VH_Steel', 4, r2=0.003)


def tool_board(s):
    """Behind Torr: hammers, snips and the cloth patterns on a board, between the rear door and the fitting stand."""
    m, d = s.imetal, s.ideck
    x0, x1, y0, y1, z = -0.4, 0.95, 1.65, 2.6, ZR + 0.035
    box(d, (x0, y0, ZR), (x1, y1, z), 'SS_Boards')
    box(m, (x0, y1, ZR), (x1, y1 + 0.03, z + 0.03), 'VH_Steel')
    for x, mat, w in ((x0 + 0.25, 'WS_ClothOchre', 0.16), (x0 + 0.63, 'WS_Hide', 0.14)):         # vest front and back
        pattern(m, x, y1 - 0.64, z, w, mat, s.lod == 0)
    if s.lod > 0:
        return
    for k in range(6):
        x = x0 + 0.85 + (k % 3) * 0.17
        y = y1 - 0.14 - (k // 3) * 0.42
        m.cyl((x, y + 0.04, z), (x, y + 0.04, z + 0.06), 0.008, 'VH_Steel', 6)
        if k % 2:
            for sx in (-0.03, 0.03):
                m.cyl((x, y - 0.06, z + 0.03), (x + sx, y - 0.28, z + 0.03), 0.009, 'WS_PaintOchre', 6)
            m.cyl((x, y - 0.06, z + 0.03), (x, y + 0.06, z + 0.03), 0.016, 'VH_Steel', 4, r2=0.004)
        else:
            m.cyl((x, y + 0.02, z + 0.03), (x, y - 0.28, z + 0.03), 0.014, 'WS_Hide', 8)
            box(m, (x - 0.06, y, z + 0.005), (x + 0.06, y + 0.05, z + 0.06), 'VH_Dark')


def pattern(m, x, y, z, w, mat, detail):
    """A flat vest pattern hung on the board: body, two straps round the neck, dark seam, chalked rivet marks."""
    t = z + 0.008

    def piece(a0, a1, b0, b1, ya, yb, material, za=z, zb=t):
        m.hexa([(x + a0, y + ya, za), (x + a1, y + ya, za), (x + a1, y + ya, zb), (x + a0, y + ya, zb),
                (x + b0, y + yb, za), (x + b1, y + yb, za), (x + b1, y + yb, zb), (x + b0, y + yb, zb)], material)
    piece(-w * 0.9, w * 0.9, -w, w, 0.0, 0.24, mat)
    piece(-w, w, -w * 0.72, w * 0.72, 0.24, 0.36, mat)
    for sx in (-1, 1):
        a = sorted((sx * w * 0.72, sx * w * 0.3))
        b = sorted((sx * w * 0.66, sx * w * 0.36))
        piece(a[0], a[1], b[0], b[1], 0.36, 0.55, mat)
    m.cyl((x, y + 0.55, t), (x, y + 0.6, t), 0.006, 'VH_Dark', 5)                   # nail it hangs from
    if not detail:
        return
    f = t + 0.002
    edge = [(-0.78, 0.03), (0.78, 0.03), (0.86, 0.24), (0.6, 0.35), (-0.6, 0.35), (-0.86, 0.24)]
    for (a, b), (c, d) in zip(edge, edge[1:] + edge[:1]):
        m.cyl((x + a * w, y + b, f), (x + c * w, y + d, f), 0.0035, 'VH_Dark', 4)
    for a in (-0.45, 0.45):
        for b in (0.1, 0.18, 0.28):
            m.sphere((x + a * w, y + b, f), 0.009, 'WS_ClothBone', 5)


# strokes on a 0..1 grid, read left to right
LETTERS = {'P': (((0, 0), (0, 1)), ((0, 1), (0.9, 0.97)), ((0.9, 0.97), (0.9, 0.5)), ((0.9, 0.5), (0, 0.46))),
           'L': (((0, 1), (0.03, 0)), ((0.03, 0), (0.85, 0.03))),
           'A': (((0, 0), (0.45, 1)), ((0.45, 1), (0.92, 0)), ((0.2, 0.36), (0.72, 0.38))),
           'T': (((0, 0.97), (0.95, 1)), ((0.48, 0.98), (0.45, 0))),
           'E': (((0, 0), (0, 1)), ((0, 1), (0.85, 0.98)), ((0, 0.52), (0.7, 0.5)), ((0, 0.02), (0.88, 0)))}


def plate_board(s):
    """PLATE, hand-painted on an offcut hung under the canopy's fascia (exterior metal, so it shows from the avenue)."""
    m = s.metal
    xc, y0, y1, z = -1.35, 3.64, 4.02, 1.45
    box(m, (xc - 0.78, y0, z - 0.02), (xc + 0.78, y1, z), 'VH_Dark')
    box(m, (xc - 0.74, y0 + 0.035, z), (xc + 0.74, y1 - 0.035, z + 0.006), 'WS_ContainerRust')
    for x in (xc - 0.65, xc + 0.65):
        m.cyl((x, y1, z - 0.01), (x, 4.2, z - 0.01), 0.011, 'VH_Steel', 6)
    if s.lod > 0:
        return
    rr = drng('plate board')
    cw, gap, ch = 0.19, 0.075, 0.22
    left = xc + (5 * cw + 4 * gap) / 2          # seen from the avenue, reading runs towards -x
    for k, letter in enumerate('PLATE'):
        x = left - k * (cw + gap)
        yb = y0 + 0.08 + rr.uniform(-0.012, 0.012)
        for a, b in LETTERS[letter]:
            p = [(x - a[0] * cw, yb + a[1] * ch, z + 0.012), (x - b[0] * cw, yb + b[1] * ch, z + 0.012)]
            m.cyl(p[0], p[1], rr.uniform(0.015, 0.019), 'WS_ClothBone', 5)


def stock_rack(s):
    """Sheet offcuts on edge in the corner past the roller."""
    m = s.imetal
    x0, x1, z0, z1 = RACK['x0'], RACK['x1'], RACK['z0'], RACK['z1']
    box(m, (x0, BASE, z0), (x1, BASE + 0.08, z1), 'VH_Steel')
    for z in (z0 + 0.03, z1 - 0.03):
        m.cyl((x1 - 0.03, BASE + 0.08, z), (x1 - 0.03, BASE + 0.7, z), 0.02, 'VH_Steel', 6)
    rr = drng('rack')
    mats = ('WS_ContainerRust', 'VH_Steel', 'WS_CladTeal', 'VH_PaintedSteel', 'WS_PaintOlive', 'WS_ContainerRust')
    for k, mat in enumerate(mats if s.lod == 0 else mats[:2]):
        x = x0 + 0.04 + k * 0.07
        h, lean = rr.uniform(0.65, 1.3), rr.uniform(0.03, 0.09)
        a, b = z0 + rr.uniform(0.04, 0.16), z1 - rr.uniform(0.04, 0.2)
        m.hexa([(x, BASE + 0.08, a), (x + 0.015, BASE + 0.08, a), (x + 0.015, BASE + 0.08, b), (x, BASE + 0.08, b),
                (x - lean, BASE + h, a), (x - lean + 0.015, BASE + h, a), (x - lean + 0.015, BASE + h, b), (x - lean, BASE + h, b)], mat)


def colliders(s):
    c = s.rec['colliders']
    X, Z0, Z1 = R.HW + 0.09, -R.D - 0.09, 0.09
    bay, door = R.BAY, R.DOOR_F

    def col(name, lo, hi):
        c.append({'name': name, 'center': [round((a + b) / 2, 4) for a, b in zip(lo, hi)],
                  'size': [round(b - a, 4) for a, b in zip(lo, hi)]})
    col('COL_WallSouth', (-X, BASE, Z0), (-XI, CEIL, Z1))
    col('COL_WallNorth', (XI, BASE, Z0), (X, CEIL, Z1))
    col('COL_WallRear', (-XI, BASE, Z0), (XI, CEIL, ZR))
    col('COL_FrontPier_0', (-XI, BASE, ZF), (bay[0], CEIL, Z1))
    col('COL_FrontPier_1', (bay[1], BASE, ZF), (door[0], CEIL, Z1))
    col('COL_FrontPier_2', (door[1], BASE, ZF), (XI, CEIL, Z1))
    col('COL_OverDoor_-3.05', (bay[0], bay[2], ZF), (bay[1], CEIL, Z1))
    col('COL_ShutterBox', (bay[0], bay[2] - 0.44, -0.31), (bay[1], bay[2], -0.05))
    col('COL_OverDoor_1.45', (door[0], door[2], ZF), (door[1], CEIL, Z1))
    col('COL_Door_1.45', (door[0], BASE, ZF), (door[1], door[2], -0.34))
    col('COL_Upper', (-X, CEIL, Z0), (X, s.top_y, Z1))
    col('COL_Floor', (-XI, BASE - 0.12, ZR), (XI, BASE, -0.34))
    for name, t in (('Forge', FORGE), ('Quench', QUENCH), ('Roller', ROLLER), ('Bench', BENCH), ('StrapTable', STRAP), ('Rack', RACK)):
        col('COL_' + name, (t['x0'], BASE, t['z0']), (t['x1'], t['top'] + (0.2 if name == 'Roller' else 0.0), t['z1']))
    col('COL_Stand', (STAND['x'] - 0.3, BASE, STAND['z'] - 0.25), (STAND['x'] + 0.3, BASE + 1.85, STAND['z'] + 0.25))
