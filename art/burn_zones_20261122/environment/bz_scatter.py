"""Ground dressing for each pocket: drifts, rubble, fragments, pole silhouettes and the dressing of the ground hazards."""
from bz_kit import *


def band(z, x, zz):
    """The nanite band under a point: 0 none, 1 glitter, 2 amber, 3 glass."""
    for h in z['hazards']:
        if h['kind'] != 'nanite':
            continue
        d = math.dist((x, zz), h['at'])
        rs = sorted((r for r, _ in h['rings']), reverse=True)
        n = sum(d < r for r in rs)
        if len(rs) == 2 and n == 2:
            return 3
        if n:
            return n
    return 0


def burnt_pole(p, C, ctx, x, z, h, lean, key):
    m = ctx.steel(key=key)
    b = ctx.on(x, z, -.5)
    t = b + UP * (h + .5) + V(lean)
    mid = b.lerp(t, .5) - V(lean) * .18
    p.beam([b, mid, t], .16, .2, m, 'i', up=X)
    q = b.lerp(t, .92)
    p.beam([q - Z * .8 + UP * .06, q + Z * .55 - UP * .12], .07, .09, m, 'c')
    for dz in (-.65, .4):
        c = q + Z * dz + UP * (.12 if dz < 0 else -.02)
        p.tube([c, c + UP * .16], .05, 'Slag', sides=6)
    cable(p, catmull([q - Z * .65 + UP * .25, q - Z * .9 - UP * 1.2, b.lerp(t, .35) - Z * .7, ctx.on(x + .2, z - 1.1, .03)], 3), .02)
    rubble(p, ctx, x, z, .5, .4, .16, 5, key, bar=False)
    cseg(C, ctx.on(x, z, -.1), mid, .22, .22, hint=X)


# Where the wreckage gathered, in zone offsets: x, z, half length along yaw, half width, yaw (0 = along Z), kind, ruin.
# Wall feet, under collapses, along the wreck of the line: never the middle of a way through.
# kinds: wall (blocks, slab, bar), steel (beams, sheet, cable), pipe (line and lagging), char (burnt out).
PILES = {
    'cinderline': [
        (10.8, -11.15, 1.7, .55, 90, 'wall', None), (7.4, -11.3, 1.3, .5, 85, 'pipe', None), (3.6, -7.6, 1.6, .6, 0, 'steel', None),
        (3.7, -4.6, 1.1, .5, 10, 'wall', None), (6.2, -2.8, 1.3, .55, 90, 'wall', None), (13.0, -2.7, 1.4, .6, 75, 'steel', 2),
        (14.4, -5.6, 1.0, .5, 0, 'wall', None), (14.5, -9.9, 1.1, .55, 5, 'char', None),
        (-14.8, -7.6, 1.6, .55, 0, 'wall', None), (-14.7, -4.2, 1.5, .6, 8, 'steel', None), (-12.2, -10.8, 1.6, .55, 90, 'pipe', 1),
        (-12.9, -1.3, 1.5, .6, 95, 'steel', None), (-4.2, -11.0, 1.4, .6, 60, 'steel', None), (-4.3, -1.2, 1.1, .5, 120, 'wall', None),
        (-11.0, -4.0, 1.2, .6, 70, 'steel', None), (-9.6, -2.2, 1.0, .45, 90, 'char', None),
        (-15.4, -16.6, 1.6, .55, 90, 'pipe', None), (-7.6, -16.9, 1.7, .6, 95, 'pipe', 1), (-2.4, -16.9, 1.3, .55, 80, 'char', None),
        (10.0, -16.3, 1.4, .5, 92, 'pipe', None), (-1.2, -11.9, 1.5, .55, 88, 'pipe', None), (3.0, -12.2, 1.2, .5, 96, 'char', None),
        (-14.6, -11.8, 1.2, .5, 90, 'steel', None), (16.4, -17.3, 1.0, .5, 80, 'pipe', None),
        (-12.2, 10.7, 1.4, .6, 95, 'steel', None), (-9.8, 14.6, 1.3, .55, 130, 'pipe', 2), (-14.3, 14.2, 1.0, .5, 20, 'char', None),
        (-5.8, 6.2, 1.6, .55, 90, 'steel', None), (2.4, 9.9, 1.7, .6, 90, 'steel', None), (2.0, 6.0, 1.4, .55, 100, 'char', None),
        (9.9, 6.1, 1.2, .55, 70, 'wall', 4), (-2.4, 9.8, 1.1, .5, 85, 'pipe', None), (6.8, 10.0, 1.0, .45, 90, 'steel', None),
        (11.2, 16.9, 1.2, .6, 60, 'char', None), (-18.6, 4.2, 1.0, .5, 20, 'char', None), (18.4, -0.4, 1.3, .6, 25, 'steel', 0),
    ],
    'bloomworks': [
        (4.0, 14.5, 1.4, .6, 80, 'wall', None), (10.4, 14.4, 1.6, .6, 95, 'wall', None), (2.9, 19.4, 1.6, .55, 0, 'wall', 0),
        (13.2, 18.6, 1.6, .6, 10, 'wall', None), (8.4, 23.7, 1.5, .55, 90, 'steel', None), (5.6, 13.7, 1.2, .5, 100, 'wall', None),
        (4.2, 7.4, 1.6, .6, 90, 'wall', None), (-2.8, 7.4, 1.6, .55, 92, 'wall', None), (7.2, 7.5, 1.2, .55, 80, 'steel', None),
        (-8.7, -4.8, 1.5, .55, 0, 'wall', None), (-6.6, -7.2, 1.3, .55, 90, 'steel', 1), (5.6, -7.2, 1.4, .55, 88, 'wall', None),
        (8.7, 5.0, 1.3, .55, 0, 'steel', None), (8.8, -3.4, 1.4, .55, 8, 'pipe', 2), (0.6, -7.0, 1.1, .5, 95, 'pipe', None),
        (-10.4, -13.6, 1.5, .55, 90, 'steel', None), (-1.4, -13.5, 1.8, .6, 92, 'steel', None), (4.9, -14.0, 1.4, .55, 85, 'wall', None),
        (-6.4, -10.3, 1.3, .5, 88, 'pipe', None), (2.6, -10.4, 1.2, .5, 90, 'char', None),
        (14.2, -11.7, 1.4, .55, 90, 'steel', None), (19.0, -11.6, 1.4, .6, 80, 'char', None), (20.7, -15.2, 1.2, .5, 5, 'char', None),
        (12.8, -13.8, 1.1, .5, 20, 'pipe', None), (-18.4, 16.8, 1.5, .55, 90, 'steel', None), (-21.2, 14.6, 1.1, .5, 0, 'steel', 4),
        (16.2, 3.6, 1.3, .6, 30, 'pipe', 1), (-17.4, -8.6, 1.2, .55, 60, 'steel', None),
    ],
}


def pile(p, C, ctx, x, z, hl, hw, yaw, kind, i):
    """One heap: a low mound, the big pieces leaning into it, small stuff down its skirt, ash banked on the lee side."""
    R = p.el('pile', i)
    R = rng('pile', ctx.z['id'], i)
    d, s = hdir(yaw), hdir(yaw + 90)
    m = ctx.steel(key=i * 1.0)
    f0 = len(p.f)
    h = R.uniform(.22, .32)
    p.drift((x, 0, z), hl * .95, hw * 1.15, h, 'Char' if kind == 'char' else 'Rubble', ctx.g, yaw=yaw - 90, crest=.1, key=i * 1.7)
    if R.random() < .45:
        lee = V((x, 0, z)) + WIND * hw * R.uniform(.6, 1.2)
        p.drift((lee.x, 0, lee.z), hl * R.uniform(.4, .8), hw * R.uniform(.5, .9), R.uniform(.06, .13), 'Ash', ctx.g,
                yaw=yaw - 90 + R.uniform(-35, 35), crest=.2, key=i * 2.3)
    top = mound_top(p, f0, ctx)

    def q(a, b, up=0.0):
        e = V((x, 0, z)) + d * a + s * b
        e.y = top(e.x, e.z) + up
        return e

    def lean(a0, b0, a1, b1, up=.0):
        a, b = q(a0, b0, -.07), q(a1, b1, up)
        mid = a.lerp(b, .5)
        mid.y = max(mid.y, top(mid.x, mid.z) + .04)
        return [a, mid, b]

    beams = dict(wall=1, steel=3, pipe=1, char=2)[kind]
    for j in range(beams if p.d1 else 1):
        side = R.choice((-1, 1))
        pts = lean(-hl * R.uniform(.7, 1.05), side * hw * R.uniform(.3, .9), hl * R.uniform(.2, .8), -side * hw * R.uniform(0, .4), R.uniform(-.02, .07))
        if kind == 'char':
            p.beam(pts, .11, .13, 'Char', 'r', roll=[0, 14, 30])
        else:
            p.beam(pts, .12, .18, m, 'i' if j % 2 == 0 else 'c', roll=[0, R.uniform(10, 25), R.uniform(30, 70)])
    if kind in ('pipe', 'steel'):
        for j in range(2 if kind == 'pipe' else 1):
            rr = R.choice((.07, .1, .13))
            pts = lean(-hl * R.uniform(.5, 1.0), hw * R.uniform(-.8, .8), hl * R.uniform(.5, .95), hw * R.uniform(-.5, .5), rr * .3)
            p.tube(pts, rr, m, cap_mat='Char')
            if j == 0 and p.d0:
                flange(p, pts[1], pts[2] - pts[0], rr, m)
    if kind in ('steel', 'pipe', 'char') and p.d1:
        w, l = R.uniform(.7, 1.1), R.uniform(.6, .9)
        o = V((x, 0, z)) + d * R.uniform(-.5, .1) * hl - s * l * .5

        def lie(u, v):
            e = o + d * u * w + s * v * l
            e.y = top(e.x, e.z) + .015 + .02 * math.sin(u * 3.0) * v
            return e

        corrugated(p, o, d, s, w, l, key=200 + i, torn=.6, surf=lie)
    if kind in ('wall', 'char', 'steel') and p.d1:
        for j in range(2 if kind == 'wall' else 1):      # slab pieces bedded in it
            c = q(R.uniform(-.6, .6) * hl, R.uniform(-.4, .4) * hw, -.07)
            a, b = R.uniform(.18, .55), R.uniform(.14, .4)
            nk = R.randint(4, 8)
            ol = [(math.cos(k_ / nk * TAU) * a * R.uniform(.5, 1.15), math.sin(k_ / nk * TAU) * b * R.uniform(.5, 1.15)) for k_ in range(nk)]
            A = frame(R.uniform(0, 360), R.uniform(-22, 22), R.uniform(-18, 18))
            p.prism(ol, c, A[2], A[0], .12, 'Concrete', edge='Rubble', rough=.07)
            rebar(p, c + A[1] * .06 + A[2] * a * .5, A[2] + A[1] * .4, 2, .4, (i, j), spread=.03)
    # the small stuff, thick at the top and thinning down the skirt: blocks, spalls, clinker
    n = int(34 * hl * (1.2 if kind == 'wall' else 1.0))
    for j in range(n):
        u, v = clamp(R.gauss(0, .5), -1.25, 1.25), clamp(R.gauss(0, .55), -1.5, 1.5)
        e = abs(u) * .5 + abs(v) * .5
        sz = R.uniform(.05, .16) * (1.25 - .5 * e)
        if (p.lod == 1 and sz < .12) or (p.lod == 2 and sz < .18):
            continue
        c = q(u * hl, v * hw, 0)
        c.y += sz * .12
        if kind == 'wall' and j % 3 == 0:
            p.box(c, (sz * 2.1, sz * 1.0, sz * 1.2), 'Masonry' if j % 2 else 'Concrete',
                  ax=frame(R.uniform(0, 360), R.uniform(-20, 20), R.uniform(-20, 20)), cham=.018)
        else:
            p.chunk(c, (sz * R.uniform(1, 1.5), sz * R.uniform(.5, .8), sz), ('Rubble', 'Char', 'Rubble', 'Slag', 'Concrete')[j % 5], (i, j), n=6)
    if kind in ('pipe', 'steel') and p.d0:
        pts = [q(hl * (-.9 + .3 * j), hw * .7 * math.sin(j * 1.7 + i), .012) for j in range(7)]
        cable(p, pts, .022, 'Copper' if i % 3 == 0 else 'Char')


def ruin(p, C, ctx, x, z, i, R):
    m = ctx.steel(key=50.0 + i)
    yaw = R.uniform(0, 180)
    A = frame(yaw)
    r, f = A[0], A[2]
    kind = i % 5
    q = lambda a, b, h=0.0: ctx.on(x + r.x * a + f.x * b, z + r.z * a + f.z * b, h)
    if kind == 0:       # wall corner, burnt back to a stub
        a, b, c = q(-.8, -.5), q(.75, -.5), q(.75, .7)
        h = R.uniform(.7, 1.3)
        wall(p, C, ctx, (a.x, a.z), (b.x, b.z), lambda s: .4 + h * s / 1.55, .26, key=90 + i)
        wall(p, C, ctx, (b.x, b.z), (c.x, c.z), lambda s: h + .3 - .6 * s, .26, key=110 + i, mat='Concrete', course=0, bar=True)
        rubble(p, ctx, x, z, .6, .5, .18, 9, ('ru', i))
    elif kind == 1:     # spool of line on broken saddles
        a, b = q(0, -.8, .52), q(0, .75, .42)
        rr = R.uniform(.17, .24)
        pipe(p, [a, a.lerp(b, .5) - UP * .03, b], rr, m, cap_mat='Char', sides=14)
        flange(p, a + f * .08, f, rr, m)
        for t in (.2, .75):
            c = a.lerp(b, t)
            p.box(V((c.x, ctx.g(c.x, c.z) + .03, c.z)), (.62, .46, .2), 'Concrete', ax=frame(yaw + 5), cham=.04)
            rebar(p, V((c.x, ctx.g(c.x, c.z) + .2, c.z)) + r * .26, r + UP, 2, .3, (i, t))
        corrugated(p, q(.45, -.5, .03), f, unit(r + UP * .12), .9, .8, key=130 + i, torn=.7)
        cseg(C, a - UP * .15, b - UP * .15, rr * 2, .6)
    elif kind == 2:     # burst drums
        for j, (a, b) in enumerate(((-.4, -.2), (.3, .1), (-.05, .55))):
            lying = j == 2
            c = q(a, b, .26 if lying else .4)
            drum(p, c, .27, .78, m if j != 1 else 'SteelRust', ax=f if lying else UP + r * .12 * (j - .5), dent=.28, key=(i, j))
            if not lying:
                p.tube([c + UP * .36, c + UP * .385], .24, 'Char', sides=12)
            cbox(C, c, (.48, .55 if lying else .75, .48 if not lying else .7), ax=A)
        tongue(p, [q(-.1, -.2, .05), q(.1, -.6, .03), q(.3, -1.0, 0)], [.2, .3, .25], [.05, .06, .03], 'Slag', key=i, nu=7, ground=ctx.g)
    elif kind == 3:     # bent frame, one end driven into the ash
        pts = [q(-.9, 0, -.3), q(-.8, .02, .9), q(-.3, .05, 1.15), q(.5, .1, .7), q(1.0, .05, -.05)]
        p.beam(pts, .16, .22, m, 'i', roll=[0, 5, 20, 35, 60])
        ash_cap(p, [pts[2] + UP * .12, pts[3] + UP * .1], .15, .03, i)
        rebar(p, pts[2], f + UP * .4, 3, .4, i)
        plate(p, q(-.2, -.55, .02), r, unit(f + UP * .5), .8, .7, m, key=150 + i, torn=.5, rivets=True)
        for a, b in zip(pts[:-1], pts[1:]):
            cseg(C, a, b, .2, .24)
        rubble(p, ctx, x, z, .5, .4, .12, 7, ('rf', i), bar=False)
    else:               # cable reel, half burnt through
        c = q(0, 0, .5)
        for s in (-.3, .3):
            o = c + r * s
            p.tube([o - r * .035, o + r * .035], .56, 'Char' if s < 0 else m, sides=16)
        p.tube([c - r * .28, c - r * .1, c + r * .1, c + r * .28], .3, 'Copper', scale=[1, 1.15, .95, 1.05])
        for j in range(4):
            cable(p, catmull([c + r * (j - 1.5) * .12 + f * .28, q((j - 1.5) * .2, .6, .06), q((j - 1.5) * .35 + .2, 1.0 + .1 * j, .02)], 3), .025,
                  'Copper' if j % 2 else 'Char')
        cbox(C, c, (.7, .9, .85), ax=A)


def bloom_growth(p, ctx, x, z, b, R, i):
    if b == 1:
        for j in range(3):
            q = ctx.on(x + R.uniform(-.35, .35), z + R.uniform(-.35, .35), -.02)
            crystals(p, q, UP, 4, R.uniform(.09, .17), (i, j), mats=('Crystal',))
    elif b == 2:
        c = ctx.on(x, z, 0)
        kind = i % 5
        if kind in (0, 3):      # broken slab, bedded, the crust grown over one edge
            A = frame(R.uniform(0, 360), R.uniform(-9, 9), R.uniform(-9, 9))
            n = R.randint(4, 7)
            a0, sx, sz = R.uniform(0, TAU), R.uniform(.18, .5), R.uniform(.14, .34)
            ol = [(math.cos(a0 + j / n * TAU) * sx * R.uniform(.55, 1.2), math.sin(a0 + j / n * TAU) * sz * R.uniform(.55, 1.2)) for j in range(n)]
            p.prism(ol, c - UP * .06, A[2], A[0], R.uniform(.07, .11), 'Concrete', edge='Rubble', rough=.05)
            for j in range(3 if p.d0 else 1):
                e = c + A[2] * sx * R.uniform(.2, .9) + A[0] * sz * R.uniform(-.8, .8)
                w = R.uniform(.05, .13)
                p.chunk(ctx.on(e.x, e.z, .02), (w * 1.5, w * .6, w), 'BloomCrust', (i, j), n=6)
        elif kind in (1, 4):    # nodules of every size, crowded to one side
            a0 = R.uniform(0, TAU)
            for j in range(R.randint(4, 8) if p.d0 else 3):
                d, w = R.random() ** 2 * .55, R.uniform(.04, .17)
                a = a0 + R.uniform(-.8, .8)
                p.chunk(ctx.on(x + math.cos(a) * d, z + math.sin(a) * d, 0), (w * R.uniform(.8, 1.8), w * R.uniform(.4, .9), w),
                        'BloomCrust' if j % 4 else 'Rubble', (i, j), n=6)
        else:                   # a wandering seam of crust
            a = R.uniform(0, TAU)
            pts, ex, ez = [c], x, z
            for j in range(4):
                a += R.uniform(-1.0, 1.0)
                d = R.uniform(.15, .3)
                ex, ez = ex + math.cos(a) * d, ez + math.sin(a) * d
                pts.append(ctx.on(ex, ez, 0))
            tongue(p, pts, [R.uniform(.05, .16) for _ in pts], [R.uniform(.03, .07) for _ in pts], 'BloomCrust', key=i, nu=6,
                   ground=ctx.g, per=.18, lobes=.6)
            if i % 3 == 0:
                crystals(p, pts[2], UP + X * R.uniform(-.4, .4), 5, .18, i, mats=('BloomCrust', 'Crystal'))
    else:
        c = ctx.on(x, z, 0)
        for j in range(R.randint(2, 5)):
            w = R.uniform(.07, .2)
            p.chunk(ctx.on(x + R.uniform(-.3, .3), z + R.uniform(-.3, .3), 0), (w * 1.6, w * .6, w), 'BloomGlass', (i, j), n=6)
        crystals(p, c, UP + V((R.uniform(-.5, .5), 0, R.uniform(-.5, .5))), 7, R.uniform(.25, .55), i)


def hazard_dressing(p, C, ctx):
    for h in ctx.z['hazards']:
        x, z = h['at']
        hid = h['id']
        r = p.el('haz', hid)
        if h['kind'] == 'gas':
            rad = 1.05 if hid == 'c_sump' else 1.5
            g = ctx.g(x, z)
            m = ctx.steel(key=40.0)
            for i in range(10):
                a, b = i / 10 * TAU, (i + 1) / 10 * TAU
                q0, q1 = ctx.on(x + math.cos(a) * rad, z + math.sin(a) * rad, .03), ctx.on(x + math.cos(b) * rad, z + math.sin(b) * rad, .03 + .02 * (i % 2))
                p.beam([q0, q1], .26, .12 if i in (3, 7) and hid == 'b_pit' else .2, 'Concrete', 'r')
                if p.d0 and i % 3 == 0:
                    p.chunk(q0 + UP * .01, (.15, .09, .12), 'Rubble', i)
            p.sweep([ctx.on(x, z, -.02), ctx.on(x, z, .045)], circle(12, rad * .92), 'Char', up=Z)
            for i in range(int(rad * 2 / .17)):
                o = -rad + .12 + i * .17
                half = math.sqrt(max(0, (rad + .06) ** 2 - o * o))
                if half < .1 or (hid == 'b_pit' and i % 7 in (2, 3)):
                    continue
                if p.d1:
                    p.beam([ctx.on(x + o, z - half, .1), ctx.on(x + o + .05 * nz((o, x, 1)), z, .13 if hid == 'b_pit' else .105), ctx.on(x + o, z + half, .1)],
                           .035, .05, m, 'r')
            for i, (dx, dz, s) in enumerate(((.2, .1, 2.2), (-1.4, .8, 1.2), (1.3, -1.1, 1.1), (.6, 1.6, .8), (-1.0, -1.3, 1.0), (2.2, .6, .8))):
                cx, cz = x + dx * rad, z + dz * rad
                p.decal_on('sulphur', lambda u, v, cx=cx, cz=cz, s=s, i=i: ctx.on(cx + (.5 - u) * s * 1.3, cz + (v - .5) * s * 1.3, .028 + .004 * i), 6, 6)
            for i in range(3):
                a = i * 2.2 + .5
                q = ctx.on(x + math.cos(a) * (rad + .1), z + math.sin(a) * (rad + .1), -.1)
                p.tube([q, q + UP * .3, q + UP * .36 + V((math.cos(a), 0, math.sin(a))) * .15], .07, m, cap_mat='Char', sides=8)
        elif h['kind'] == 'fire':
            rad = h['radius']
            fuel = hid in ('c_rupture_fire', 'b_tank_fire')
            for i in range(11 if fuel else 8):      # coals: a few heaps sunk in their own ash, and broken lumps
                a = i * 2.39 + r.uniform(-.4, .4)
                d = rad * .8 * r.random() ** .6
                q = ctx.on(x + math.cos(a) * d, z + math.sin(a) * d, -.03)
                s = r.uniform(.12, .5) * (1 - d / rad * .45)
                p.lump(q, (s * r.uniform(.6, 1.4), s * r.uniform(.2, .45), s * r.uniform(.5, 1.0)), 'Ember' if i % 4 != 3 else 'Char',
                       amp=.95, rings=5, segs=11, key=i * 3.7, flat=0.0, f=2.9)
            for i in range(26 if p.d0 else 8 if p.d1 else 0):
                a, d = r.uniform(0, TAU), rad * r.uniform(.15, 1.05)
                w = r.uniform(.04, .14)
                p.chunk(ctx.on(x + math.cos(a) * d, z + math.sin(a) * d, 0), (w * 1.4, w * .7, w), 'Ember' if d < rad * .7 and i % 2 else 'Char', (hid, 'coal', i), n=6)
            if fuel:
                for i in range(4):      # a few frozen runs of slag, no two alike
                    a = i * 1.5 + r.uniform(0, .9)
                    pts = []
                    for j in range(4):
                        a += r.uniform(-.3, .3)
                        d = rad * (.4 + .22 * j * r.uniform(.7, 1.1))
                        pts.append(ctx.on(x + math.cos(a) * d, z + math.sin(a) * d, -.01))
                    w = r.uniform(.07, .22)
                    tongue(p, pts, [w, w * .8, w * r.uniform(.5, 1.5), w * .4], [.05, .04, .04, .01], 'Slag', key=i, nu=6, ground=ctx.g, per=.2, lobes=.8)
            else:
                y = r.uniform(20, 80)
                d = hdir(y)
                a, b = ctx.on(x - d.x * rad * 1.1, z - d.z * rad * 1.1, .03), ctx.on(x + d.x * rad * .8, z + d.z * rad * .8, .27)
                m = lambda c, n, o=V((x, 0, z)): 'HotMetal' if math.dist((c.x, c.z), (o.x, o.z)) < rad * .6 + nz(c, 2) * .2 else 'SteelHeat'
                p.beam([a, a.lerp(b, .35) + UP * .03, a.lerp(b, .7) + UP * .02, b], .14, .22, m, 'i', roll=[0, 12, 22, 30])
                for i in range(5):
                    p.chunk(ctx.on(x + r.uniform(-.7, .7), z + r.uniform(-.7, .7), .06), (.13, .09, .12), 'Char', i)
                for i in range(16 if p.d0 else 4 if p.d1 else 0):
                    s = r.uniform(.05, .13)
                    p.chunk(ctx.on(x + r.gauss(0, rad * .5), z + r.gauss(0, rad * .5), s * .15), (s * 1.3, s * .5, s),
                            ('Ash', 'Char', 'Slag')[i % 3], (hid, i), n=6)
        elif hid == 'b_jet':
            m = ctx.steel(key=41.0)
            # the installer fires from the west end of the box, 0.85 m up, along +X
            xn = x - max(h['size']) / 2
            f = V((xn, h['ground'] + .85 - ctx.base, z))
            a = f - X * .34
            pipe(p, [ctx.on(xn - 1.2, z + .7, -.2), ctx.on(xn - .7, z + .35, .12), V((a.x, ctx.g(a.x, z) + .25, z)), a, f - X * .07], .11, m,
                 joints=(1, 3))
            p.beam([ctx.on(a.x, z - .14, -.2), a - Z * .14], .09, .09, m, 'c', up=X)
            p.box(ctx.on(a.x, z, .05), (.55, .4, .6), 'Concrete', ax=frame(6), cham=.05)
            p.chunk(ctx.on(a.x + .1, z - .35, .2), (.16, .11, .14), 'Rubble', 'headwall')
            cseg(C, ctx.on(a.x, z), a + UP * .15, .4, .4)
            flange(p, f - X * .06, X, .12, 'SteelHeat', th=.035, gap=.04, skew=.4)
            p.tube([f - X * .02, f + X * .03], .07, 'HotMetal', sides=6)
            p.decal_on('fan', lambda u, v: ctx.on(xn + v * 3.6, z + (u - .5) * 1.7, .045), 8, 5)
            for dz in (-.8, .8):
                p.beam([ctx.on(xn + .3, z + dz, .02), ctx.on(xn + 2.0, z + dz, .02)], .12, .1, 'Concrete', 'r')
            ctx.anchors['Jet'] = f


def scatter(p, C, ctx):
    z = ctx.z
    hazard_dressing(p, C, ctx)
    R = rng('scatter', z['id'])
    rad = z['radius']
    bloom = z['id'] == 'bloomworks'
    placed = []

    def clash(x, y, r):
        for x0, z0, x1, z1 in ctx.standing:
            if max(x1 - x0, z1 - z0) > .5 and x0 - r < x < x1 + r and z0 - r < y < z1 + r:
                return True
        for h in z['hazards']:
            if h['kind'] == 'gas' and math.dist((x, y), h['at']) < r + 1.8:
                return True
            if h['kind'] == 'fire' and math.dist((x, y), h['at']) < r + h['radius'] * .7:
                return True
            if h['kind'] == 'jet' and abs(x - h['at'][0]) < h['size'][0] / 2 + r and abs(y - h['at'][1]) < h['size'][1] / 2 + r:
                return True
        for k, b in z['structures'].items():        # piles lean on solid footprints, never stand inside one
            if not b['openings'] and abs(x - b['at'][0]) < b['size'][0] / 2 - .3 and abs(y - b['at'][1]) < b['size'][1] / 2 - .3:
                return True
        return False

    # broken poles at the edge give the pocket a ragged skyline, each in its own heap
    n = 0
    for a, h, lean in ((.25, 5.5, (.9, 0, .4)), (1.75, 4.2, (-.5, 0, .8)), (3.3, 6.2, (.4, 0, -.9)), (4.6, 4.8, (1.0, 0, .2)), (5.5, 3.2, (.7, 0, -.4))):
        for k in range(40):
            b = a + (k // 2) * .06 * (1 if k % 2 else -1)
            x, y = math.cos(b) * (rad - 1.2), math.sin(b) * (rad - 1.2)
            if ctx.free(x, y, 1.1) and min(math.dist((x, y), e) for e in z['entries'].values()) > 6.5 and all(math.dist((x, y), q[:2]) > 2 for q in placed):
                placed.append((x, y, .7))
                p.el('pole', n)
                burnt_pole(p, C, ctx, x, y, h, lean, n)
                n += 1
                break
    # the wreckage, gathered where it fell
    for i, (x, y, hl, hw, yaw, kind, extra) in enumerate(PILES[z['id']]):
        d = hdir(yaw)
        fit = None
        for shrink in (1.0, .8, .62):       # every part of a heap keeps off the ways, stands and spawns
            L_ = hl * shrink
            ok = all(ctx.free(x + d.x * t * L_, y + d.z * t * L_, hw * .8, nodes=.75, boxes=False, route=.55)
                     and not clash(x + d.x * t * L_, y + d.z * t * L_, hw * .5) for t in (-1, -.5, 0, .5, 1))
            if ok:
                fit = L_
                break
        if not fit:
            continue
        placed.append((x, y, fit))
        pile(p, C, ctx, x, y, fit, hw, yaw, kind, i)
        if extra is not None:
            side = hdir(yaw + 90)
            for sg in (1, -1):
                rx, ry = x + side.x * sg * 1.0, y + side.z * sg * 1.0
                if ctx.free(rx, ry, 1.05, route=.5) and not clash(rx, ry, .8):
                    p.el('ruin', i)
                    ruin(p, C, ctx, rx, ry, extra, rng('ruin', z['id'], i))
                    placed.append((rx, ry, 1.0))
                    break
    # ash banks strung downwind off the heaps
    yaw = math.degrees(math.atan2(WIND.x, WIND.z)) - 90
    for i, (x, y, r) in enumerate(list(placed)):
        q = (x + WIND.x * (r + .8), y + WIND.z * (r + .8))
        if i % 3 == 0 and ctx.free(*q, .6, boxes=True, route=.5) and not clash(*q, .5):
            p.el('ash', i)
            p.drift((q[0], 0, q[1]), R.uniform(.9, 1.5), R.uniform(.3, .45), R.uniform(.07, .12), 'Ash', ctx.g, yaw=yaw, key=i)
    # bloom read by shape as well as colour
    for b, count, lo, hi in ((1, 90 if bloom else 16, 0, 18.5 if bloom else 24), (2, 85 if bloom else 0, 0, 11.5),
                             (3, 48 if bloom else 9, 0, 6 if bloom else 22)):
        got = tries = 0
        while got < count and tries < count * 30:
            tries += 1
            h = next(h for h in z['hazards'] if h['kind'] == 'nanite')
            a = R.uniform(0, TAU)
            d = math.sqrt(R.random()) * max(r for r, _ in h['rings'])
            x, y = h['at'][0] + math.cos(a) * d, h['at'][1] + math.sin(a) * d
            if band(z, x, y) != b or not ctx.free(x, y, .3, nodes=.5, boxes=False, route=.4):
                continue
            if b == 1 and bloom and R.random() < ((math.dist((x, y), h['at']) - 11.0) / 7.0) ** .5 - .1:
                continue        # sparse at the edge, thickening inward
            solid = False
            for k, s in z['structures'].items():
                if not s['openings'] and abs(x - s['at'][0]) < s['size'][0] / 2 and abs(y - s['at'][1]) < s['size'][1] / 2:
                    solid = True
            if solid or any(math.dist((x, y), q[:2]) < .7 for q in placed):
                continue
            if p.lod == 2 and b == 1:
                got += 1
                continue
            placed.append((x, y, .25))
            p.el('bloom', b, got)
            if p.lod < 2 or got % 3 == 0:
                bloom_growth(p, ctx, x, y, b, rng('growth', z['id'], b, got), got)
            got += 1
