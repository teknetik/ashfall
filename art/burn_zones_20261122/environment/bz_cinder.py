"""The Cinderline: flare stack, pump house, processing hall, fuel line, gantry, warning post."""
from bz_kit import *
import bz_shared

# ------------------------------------------------------------------ flare stack
STACK_KEYS = [(-.6, 1.06), (.5, .98), (1.4, .78), (6.0, .70), (13.2, .60), (14.2, .58), (19.6, .53), (20.4, .58), (21.6, .60)]
LEAN = unit(V((.62, 0, -.78)))   # toward the yard and its fires
SIDE = UP.cross(LEAN)


def stack_c(h):
    a = .074 * h + max(0.0, h - 13.4) * .115
    return LEAN * a + SIDE * .06 * math.sin(h * .5) + UP * h


def stack_r(h):
    for (a, ra), (b, rb) in zip(STACK_KEYS[:-1], STACK_KEYS[1:]):
        if h <= b:
            return lerp(ra, rb, clamp((h - a) / (b - a)))
    return STACK_KEYS[-1][1]


def stack_p(a, h, out=0.0):
    o = X * math.cos(a) + Z * math.sin(a)
    d = .045 * fbm((math.cos(a) * 1.1, h * .42, math.sin(a) * 1.1), 1.0, 2, 4)
    d -= .13 * math.exp(-((h - 13.5) / .55) ** 2) * max(0.0, o.dot(LEAN))   # crumpled on the compression side
    d += .05 * math.sin((h - 13.5) * 11) * math.exp(-((h - 13.5) / .6) ** 2)
    return stack_c(h) + o * (stack_r(h) + d + out)


def flare_stack(p, C, ctx):
    m = ctx.steel(key=1.0)
    mi = ctx.steel(paint=False, key=2.0, bias=.1)
    p.el('shell')
    bands = [-.4, 1.4, 3.5, 5.7, 7.9, 10.0, 12.1, 14.3, 16.3, 18.2, 19.8]
    hot = lambda c, n: 'HotMetal' if c.y > 19.2 + nz(c, 1.3) * .5 else 'SteelHeat' if c.y > 17.2 + nz(c, .9) else mi(c, n)
    ns = 22
    for k, (h0, h1) in enumerate(zip(bands[:-1], bands[1:])):
        p.el('band', k)
        lap = .014 * (k % 2)

        def F(u, v, h0=h0, h1=h1, lap=lap):
            return stack_p(-u * TAU, lerp(h0, h1 + .05, v), lap)

        def keep(u, v, h0=h0, h1=h1):
            h = lerp(h0, h1, v)
            a = -u * TAU
            g = []
            for hc, ac, rh, ra in ((13.9, -1.0, .9, .55), (4.3, 2.2, .5, .3), (17.5, 2.6, .75, .6)):
                da = (a - ac + math.pi) % TAU - math.pi
                q = ((h - hc) / rh) ** 2 + (da / ra) ** 2
                g.append(q - 1 + .5 * fbm((h, math.cos(a), math.sin(a)), 1.6, 2))
            return min(g)

        holed = any(h0 - .9 < x < h1 + .9 for x in (4.3, 13.9, 17.5))
        p.shell(ns, max(3, int((h1 - h0) / .33)), F, .03 if holed else 0, m if h1 < 18.5 else hot, back='Char',
                edge='SteelHeat', keep=keep if holed else None, wrap=True, smooth=True)
        if p.lod < 2:
            q = [stack_c(h1 - .045), stack_c(h1 + .045)]
            p.tube(q, stack_r(h1) + .035, m, sides=ns, caps=True)
        if p.d0:
            for dh in ((-.11, .12) if k < len(bands) - 2 else (-.11,)):
                for i in range(22):
                    a = (i + .5) / 22 * TAU
                    if any(min(((h1 + dh - hc) / rh) ** 2 + (((a - ac + math.pi) % TAU - math.pi) / ra) ** 2, 99) < 2.6
                           for hc, ac, rh, ra in ((13.9, -1.0, .9, .55), (4.3, 2.2, .5, .3), (17.5, 2.6, .75, .6))):
                        continue        # torn away
                    q = stack_p(a, h1 + dh, lap)
                    p.bolts([q], q - stack_c(h1 + dh), .026, .017, 'SteelRust')
            a = k * 2.1
            pts = [stack_p(a, lerp(h0, h1, i / 3), .006 + lap) for i in range(4)]
            p.sweep(pts, sec_rect(.09, .016), m, up=(pts[0] - stack_c(h0)).cross(UP))
            p.bolts([stack_p(a + .05, lerp(h0, h1, (i + .5) / 9), lap) for i in range(9)], X * math.cos(a) + Z * math.sin(a), .022, .014, 'SteelRust')
    # dark throat seen through the tears
    for h0, h1 in ((3.6, 5.0), (12.8, 15.0), (16.6, 18.4)):
        p.tube([stack_c(h0), stack_c(h1)], stack_r(h1) - .09, 'Ember' if h0 > 15 else 'Char', sides=10)

    # tip: shredded windshield, burner crown, hot lip
    p.el('tip')

    def W(u, v):
        a = -u * TAU
        h = lerp(19.9, 21.95, v)
        o = X * math.cos(a) + Z * math.sin(a)
        curl = max(0, v - .55) ** 2 * (1.1 * max(0.0, nz((math.cos(a) * 1.6, math.sin(a) * 1.6, 2), 1.0) + .25))
        return stack_c(h) + o * (stack_r(h) + .22 + curl + .03 * nz((math.cos(a) * 3, h, math.sin(a) * 3)))

    def Wk(u, v):
        a = -u * TAU
        top = .74 + .36 * nz((math.cos(a) * 2.3, math.sin(a) * 2.3, 7.0), 1.0)
        hole = fbm((math.cos(a) * 1.4, v * 2.2, math.sin(a) * 1.4), 1.5, 2) + .5
        return min(top - v, hole)

    p.shell(28, 9, W, .025, lambda c, n: 'HotMetal' if c.y > 20.6 + nz(c, 2.0) * .4 else 'SteelHeat', back='HotMetal',
            edge='HotMetal', keep=Wk, wrap=True)
    tc = stack_c(21.6)
    for i in range(8):      # the windshield's stand-off brackets
        a = i / 8 * TAU + .2
        p.beam([stack_p(a, 20.0, -.04), stack_p(a, 20.1, .3)], .06, .12, 'SteelHeat', 'r')
    p.tube([stack_c(19.6), stack_c(21.2)], .34, 'HotMetal', sides=10)
    for i in range(7):
        a = i / 7 * TAU
        o = X * math.cos(a) + Z * math.sin(a)
        p.tube([stack_c(20.6) + o * .3, stack_c(21.2) + o * .4, tc + o * .33 + UP * .12 * nz((i, 2, 3))], .05, 'HotMetal', sides=6)
    ctx.anchors['FlareTip'] = stack_c(21.5)

    # pedestal
    p.el('pedestal')
    g = ctx.g(0, 0)
    ring = circle(8, 1.3, phase=math.pi / 8)
    p.prism([(a * (1 + .05 * nz((a, b, 1), 1.0)), b * (1 + .06 * nz((b, a, 2), 1.0))) for a, b in ring], V((0, g - .6, 0)), Z, X, 1.0,
            'Concrete', edge='Concrete', rough=.1)
    ccyl(C, (0, 0, 0), 1.3, g - .2, g + .4)
    ccyl(C, (0, 0, 0), 1.0, g + .4, 3.2)
    p.tube([stack_c(g + .4), stack_c(g + .48)], 1.16, m, sides=20)
    for i in range(12):
        a = (i + .5) / 12 * TAU
        o = X * math.cos(a) + Z * math.sin(a)
        t = unit(stack_c(g + .48) - stack_c(g + .4))     # the base ring is square to the leaning shell
        p.bolts([stack_c(g + .48) + o * 1.08 - UP * 1.08 * (o.dot(t) / t.y)], t, .045, .07, 'SteelRust', frustum=True)
        if p.d0 and i % 2:
            gusset(p, stack_p(a, g + .48, 0), o * .17, UP * .5, .025, 'Steel')
    for i, (x, z) in enumerate(((1.2, .5), (-.4, -1.3), (.3, 1.3))):
        p.chunk(ctx.on(x, z, .12), (.22, .16, .2), 'Rubble', i)
        rebar(p, ctx.on(x, z, .1), V((x * .3, 1, z * .3)), 3, .5, i, spread=.04)

    # buckled three-leg derrick
    legs = []
    for i, deg in enumerate((80, 200, 320)):
        p.el('leg', i)
        a = math.radians(deg)
        o = X * math.cos(a) + Z * math.sin(a)
        b = o * 1.45
        top_h = (11.6, 11.2, 8.4)[i]
        y = footing(p, C, ctx, b.x, b.z, .5, .28, i)
        t = stack_c(top_h) + o * (stack_r(top_h) + .16)
        b.y = y
        bow = (o * .12, o * .25 + SIDE * .12, o * .75 + SIDE * .3)[i]
        pts = column(p, C, ctx, b, t, .15, m, bow=bow, up=SIDE if abs(o.dot(SIDE)) < .8 else LEAN, key=i, n=8)
        legs.append(pts)
        if i < 2:
            p.beam([t, stack_c(top_h)], .1, .12, m, 'c')
        else:
            rebar(p, t, -o + UP, 3, .5, 'legtear')
    for i in range(3):
        A, B = legs[i], legs[(i + 1) % 3]
        for j in (1, 3, 5, 7):
            if (i, j) in ((1, 7), (2, 5), (0, 3)):
                q = A[j].lerp(B[j], .4) - UP * .7
                p.beam([A[j], A[j].lerp(q, .5) - UP * .12, q], .07, .07, 'SteelHeat', 'l')
                continue
            p.beam([A[j], B[j]], .07, .07, m, 'l')
            if j < 7 and p.d1 and not (i == 2 and j == 3):
                mid = A[j].lerp(B[j + 2], .5) + SIDE * .05 * nz((i, j, 0.5))
                p.beam([A[j], mid, B[j + 2]], .055, .055, m, 'l')
                if p.d0:
                    p.box(mid, (.16, .16, .015), 'SteelRust', ax=along(A[j], B[j + 2]))

    # secondary riser and knock-out pot
    p.el('riser')
    a0 = 2.35
    o = X * math.cos(a0) + Z * math.sin(a0)
    pts = [ctx.on(o.x * 1.38, o.z * 1.38, .2)] + [stack_p(a0, h, .2) for h in (2.0, 4, 7, 10, 12.5, 14.6)]
    sw = stack_p(a0, 15.4, .38)
    pts += [sw, sw + o * .35 + UP * .1, sw + o * .6 - UP * .5]
    pipe(p, pts, .085, m, joints=(1, 3, 5))
    for h in (2.6, 5.2, 8.4, 11.2, 14.2):
        if p.d1:
            p.beam([stack_p(a0, h, -.02), stack_p(a0, h, .28)], .06, .1, 'Steel', 'r')
    pot = V((-.95, ctx.g(-.95, -1.05), -1.05))
    drum(p, pot + UP * 1.05, .33, 1.3, m, dent=.1, key='pot')
    for a, b in ((-.2, -.18), (.22, -.12), (0, .24)):
        p.beam([pot + X * a + Z * b - UP * .1, pot + X * a * .9 + Z * b * .9 + UP * .5], .07, .07, m, 'l')
    valve(p, pot + UP * 1.85, UP, .09, m, up=-X)
    pipe(p, [pot + UP * 2.0, pot + UP * 2.35 + X * .1, stack_p(-2.1, 2.7, .02)], .09, m, joints=(1,))
    pipe(p, [pot + UP * .45 + X * .3, pot + V((.75, .25, -.2)), ctx.on(.25, -1.45, .1), ctx.on(.7, -2.0, -.3)], .11, m, joints=(1,))
    ccyl(C, pot, .36, ctx.g(-.95, -1.05) - .2, 2.0)

    # ladder: caged, torn away from the shell at the top
    p.el('ladder')
    al = math.radians(8)
    o = X * math.cos(al) + Z * math.sin(al)
    s = UP.cross(o)

    def rail(h, side):
        peel = max(0.0, h - 11.0) ** 1.6 * .13
        return stack_p(al, h, .26) + o * peel + s * (side * .22 + peel * .25)

    hs = [2.4 + i * 1.05 for i in range(12)]
    for side in (-1, 1):
        p.beam([rail(h, side) for h in hs], .035, .07, m, 'r', up=o)
    if p.d1:
        for i in range(int((hs[-1] - 2.5) / (.3 if p.d0 else .9))):
            h = 2.55 + i * (.3 if p.d0 else .9)
            p.tube([rail(h, -1), rail(h, 1)], .016, 'SteelRust', sides=4)
        for i, h in enumerate(hs[1:-1]):
            if i in (3, 6):
                continue
            c = (rail(h, -1) + rail(h, 1)) / 2
            pts = [rail(h, -1)] + [c + o * (.05 + .55 * math.sin(t)) - s * .36 * math.cos(t) for t in (.35, 1.0, math.pi / 2, math.pi - 1.0, math.pi - .35)] + [rail(h, 1)]
            p.sweep(pts if p.d0 else pts[::3], sec_rect(.012, .05), m, up=UP)
            if h < 11:
                for side in (-1, 1):
                    p.beam([stack_p(al, h, -.01) + s * side * .22, rail(h, side)], .03, .04, 'Steel', 'r')

    # platform at 15 m, half gone
    p.el('platform')
    h = 15.4
    c = stack_c(h)
    R0 = stack_r(h) + .03
    for i in range(10):
        a, b = i / 10 * TAU, (i + 1) / 10 * TAU
        oa, ob = X * math.cos(a) + Z * math.sin(a), X * math.cos(b) + Z * math.sin(b)
        drop = {3: .25, 4: .85, 5: 9, 6: 9}.get(i, 0.0)
        if drop > 5:
            p.beam([c + oa * R0, c + oa * (R0 + .5) - UP * .35], .06, .08, 'SteelHeat', 'l')
            continue
        o0, o1 = c + oa * (R0 + .85) - UP * drop, c + ob * (R0 + .85) - UP * drop * 1.2
        i0, i1 = c + oa * R0, c + ob * R0
        mid = (o0 + o1 + i0 + i1) / 4
        ax = along(i0.lerp(i1, .5), o0.lerp(o1, .5))
        p.box(mid, ((o0 - o1).length * .86, .035, .8), m, ax=ax)
        p.beam([i0 - UP * .05, o0 - UP * .05], .06, .08, m, 'l')
        if p.d1:
            p.beam([c + oa * R0 - UP * .75, o0 - UP * .06], .05, .05, m, 'l')
            p.tube([o0, o0 + UP * .9], .022, m, sides=4)
            if i not in (4,):
                t1 = o1 + UP * .9
                p.tube([o0 + UP * .9, (o0 + t1 + UP * .9) / 2 - UP * .05 * (i == 3), t1], .025, m, sides=4)
    # snapped guys
    for i, (h, deg, reach) in enumerate(((14.8, 120, 1.3), (12.4, 250, .9), (18.3, 30, .7))):
        a = math.radians(deg)
        o = X * math.cos(a) + Z * math.sin(a)
        t = stack_p(a, h, .04)
        cable(p, catmull([t, t + o * .28 - UP * 1.4, t + o * reach * .6 - UP * 4.2, t + o * reach * .75 - UP * (6.0 + i)], 3 if p.d0 else 1), .025)
    for i, (h, a) in enumerate(((4.8, 4.0), (9.0, 1.2), (11.0, 5.2), (16.8, .3), (7.0, 2.9))):
        p.decal_on('streak' if i % 2 else 'soot', lambda u, v, h=h, a=a: stack_p(a + (.5 - u) * 1.5, h + v * 2.4, .03), 5, 4)
    for i, (x, z, rr) in enumerate(((-1.4, .4, .9), (.9, 1.2, .7), (1.2, -.9, .7))):
        p.drift((x, 0, z), rr, rr * .7, .22, 'Ash' if i else 'Sand', ctx.g, yaw=70, key=i)
    rubble(p, ctx, .2, 1.45, .7, .5, .18, 8, 'stackfoot')


# ------------------------------------------------------------------ pump house
def pump_house(p, C, ctx):
    m = ctx.steel(key=3.0)
    mi = ctx.steel(paint=False, key=4.0)
    x0, x1, z0, z1 = -4.3, 4.35, -3.32, 3.3

    def south(s):
        return 4.5 - 1.2 * ss(1.0, 4.5, s) + .9 * ss(6.2, 8.4, s) - .7 * math.exp(-((s - 3.2) / .7) ** 2)

    # heat side: masonry with blown windows, soot climbing out of them
    wall(p, C, ctx, (x0, z0), (x1, z0), south, .3, holes=((1.2, 2.3, 1.45, 2.35), (4.9, 5.9, 1.5, 2.4)), key=11)
    wall(p, C, ctx, (x0 + 2.4, z1), (x0, z1), lambda s: 2.2 + 1.5 * ss(.8, 2.2, s), .3, key=12)
    wall(p, C, ctx, (x1, z1), (x1 - 3.2, z1), lambda s: 3.9 - 2.6 * ss(.9, 2.9, s), .3, key=13)
    wall(p, C, ctx, (x1, z0), (x1, z0 + 1.1), lambda s: 4.4 - s * .5, .32, key=14)
    wall(p, C, ctx, (x1, z1 - .9), (x1, z1), lambda s: 3.5 + .3 * s, .32, key=15)
    p.el('lintels')
    a, b = V((x1, 3.45, z0 + .9)), V((x1, 3.3, z1 - .7))
    p.beam([a, a.lerp(b, .4) - UP * .2, a.lerp(b, .7) - UP * .22 - X * .05, b], .18, .3, m, 'i')
    corrugated(p, a - UP * .95 + X * .1, Z, UP, 2.3, .8, 'Sheet', key=3, torn=.45, deform=lambda u, v, q: q + X * .18 * (1 - v) ** 2 - UP * .2 * u)
    for u in (.2, .5, .78):     # straps it still hangs on
        q = a + Z * 2.3 * u
        q.y = along_z([a, a.lerp(b, .4) - UP * .2, a.lerp(b, .7) - UP * .22 - X * .05, b], q.z).y
        p.beam([q + X * .07, q + X * .1 - UP * .3, V((a.x + .13, a.y - .5 - .2 * u, q.z))], .05, .025, 'SteelRust', 'r')
    for z in (z0 + 1.15, z1 - .95):
        p.beam([ctx.on(x1 - .18, z), V((x1 - .2, 3.3, z))], .07, .12, m, 'c', up=Z)

    # south face: piers, a torn down-pipe, runs under the sills
    p.el('south face')
    for x, f_ in ((-.35, .92), (3.9, .7)):
        g, t = ctx.g(x, z0 - .2), south(x - x0) * f_
        p.box((x, (g - .6 + t) / 2, z0 - .23), (.42, t - g + .6, .2), 'Concrete', cham=.05)
        p.chunk((x + .08, t, z0 - .22), (.2, .12, .12), 'Rubble', x)
        rebar(p, (x, t, z0 - .22), UP, 3, .5, x, spread=.05)
        cbox(C, (x, (g + t) / 2, z0 - .23), (.42, t - g, .2))
    pipe(p, [ctx.on(1.9, z0 - .23, -.1), V((1.92, 1.3, z0 - .23)), V((1.85, 2.2, z0 - .22)), V((2.2, 2.7, z0 - .1))], .07, m, joints=(1, 2),
         collar='SteelRust', cap_mat='Char')
    for x in (x0 + 1.75, x0 + 5.4):
        p.box((x, ctx.g(x, z0) + 1.42, z0 - .17), (1.2, .09, .16), 'Concrete', cham=.02)
        p.decal('streak', (x, ctx.g(x, z0) + .86, z0 - .152), X * .5, UP * .5, off=.012)

    # west wall: burnt to the studs
    p.el('studs')
    zs = [z0 + .25 + i * .62 for i in range(11)]
    tops = []
    for i, z in enumerate(zs):
        if abs(z - .2) < .9 or z > z1 - .2:
            continue
        r = p.el('stud', i)
        h = r.uniform(1.6, 3.9) if i % 3 else r.uniform(3.6, 4.2)
        b = ctx.on(x0, z, -.1)
        t = V((x0 + r.uniform(-.15, .2), h, z + r.uniform(-.1, .1)))
        pts = column(p, C, ctx, b, t, .085, m, bow=V((r.uniform(-.1, .18), 0, r.uniform(-.05, .05))), kind='c', up=Z, key=i, n=4, caps=False)
        tops.append(pts)
        if p.d0 and i % 2:
            rebar(p, t, UP + X * .2, 1, .3, i, spread=.02)
    for (A, B) in zip(tops[:-1], tops[1:]):
        if abs((A[0].z + B[0].z) / 2 - .2) < 1.0:
            continue
        if p.d1:
            p.beam([A[1], B[1] + UP * .03], .05, .07, m, 'c')
    g = ctx.g(x0, 0)
    for a, b in ((z0 + .15, -.75), (1.15, z1 - .15)):
        p.beam([V((x0, g + .06, a)), V((x0 + .03, g + .07, b))], .16, .14, m, 'c')
        cbox(C, (x0, g + .5, (a + b) / 2), (.14, 1.2, b - a))
    h_ = min(3.7, south(.1) - .3)
    p.beam([V((x0, h_, z0 + .05)), V((x0 + .05, h_ - .05, z0 + 1.0)), V((x0 + .15, h_ - .3, z0 + 1.7))], .14, .18, m, 'c')    # a snapped stub
    corrugated(p, ctx.on(x0 - .12, -.8, -.05), -Z, UP, 1.9, 1.7, key=5, torn=.8)
    corrugated(p, ctx.on(x0 - .14, 2.9, -.05), -Z, UP, 1.2, 2.4, key=6, torn=.95)

    # roof: east half hangs on, west half is on the floor
    p.el('roof')
    frames = []
    za, zb = z0 + .24, z1 - .24
    for i, x in enumerate((-2.2, 1.2, 4.0)):
        y = (4.0, 4.55, 4.6)[i]
        a_, b_ = V((x, y, za)), V((x + .08, y - .15, zb))
        top, bot = truss(p, a_, b_, .55, 7, m, drop=(.7, .22, .12)[i], missing=(2,) if i != 1 else (4,),
                         broken=5 if i == 0 else None)
        frames.append(top)
        # the trusses stand on their own steel, against the walls
        column(p, C, ctx, ctx.on(x, za - .04, .02), a_ + UP * .04, .17, m, bow=V((.05, 0, .04)), up=Z, key=i * 2)
        if i:
            column(p, C, ctx, ctx.on(x + .08, zb + .03, .02), b_ + UP * .04, .17, m, bow=V((-.04, 0, -.05)), up=Z, key=i * 2 + 1)
    e = frames[0][4]
    p.beam([e + UP * .03, e.lerp(ctx.on(-3.5, e.z + .9), .5) + X * .1, ctx.on(-3.5, e.z + .9, -.05)], .1, .14, m, 'c')     # the broken truss leans on what fell
    lines = []
    for j in range(0, 8):
        if j in (2, 6):
            continue
        A, B = frames[1][j], frames[2][j]
        ln = [A + UP * .1 - X * (.5 if j < 3 else .1), A + UP * .1, (A + B) / 2 - UP * .06, B + UP * .1, B + UP * .1 + X * .3]
        p.beam(ln, .07, .13, m, 'c')
        lines.append(ln)
    for j, (i0, i1) in enumerate(((0, 3), (2, 4), (3, 5))):
        ls = lines[i0:i1 + 1]
        w = (ls[-1][0] - ls[0][0]).length
        corrugated(p, ls[0][0], Z, X, w, 3.3, key=20 + j, torn=(.35, .55, .8)[j],
                   surf=on_lines([ln for ln in reversed(ls)], .08))
    e0, e1 = frames[0][1], frames[0][3]
    f0, f1 = ctx.on(-3.0, e0.z + .1, .02), ctx.on(-3.05, e1.z + .2, .02)
    corrugated(p, e1, -Z, UP, (e1 - e0).length, 4.0, key=27, torn=.55, surf=on_lines([[f1, e1 + UP * .02], [f0, e0 + UP * .02]]))
    corrugated(p, ctx.on(-3.6, 2.1, .12), -Z, unit(V((1, .22, 0))), 1.2, 1.8, key=28, torn=.6)
    p.beam([frames[0][2] + UP * .02, V((-2.7, 2.0, frames[0][2].z - .3)), ctx.on(-3.4, -1.8, .05)], .08, .13, m, 'c')

    # two pump sets, slumped on cracked plinths
    for i, (x, z, roll) in enumerate(((-2.6, -1.65, -8), (.3, -1.95, 13))):
        r = p.el('pump', i)
        g = ctx.g(x, z)
        A = frame(6 - 11 * i, 0, 0)
        p.box((x, g - .05, z), (2.0, .62, .95), 'Concrete', ax=A, cham=.05, skip_bottom=True)
        cbox(C, (x, g + .4, z), (2.1, 1.2, .95), ax=A)
        B = frame(96 - 11 * i, roll * .4, roll)
        c = V((x, g + .68 - .06 * i, z))
        p.box(c - B[1] * .32, (.62, .09, 1.8), m, ax=B, cham=.01)
        motor(p, c + B[2] * .5, B[2], .3, .62, mi if i else m)
        v = c - B[2] * .5
        p.tube([v - B[0] * .19, v - B[0] * .1, v + B[0] * .12, v + B[0] * .2], .36, mi, scale=[.7, 1, 1, .6], sides=16)
        flange(p, v + B[0] * .24, B[0], .13, mi)
        p.tube([v + B[2] * .05, c + B[2] * .12], .07, 'SteelHeat')
        top = v + B[1] * .34
        flange(p, top + B[1] * .05, B[1], .12, mi)
        knee = top + B[1] * .8
        pipe(p, catmull([top, knee, V((x + .1, 2.55, z0 + .7)), V((x + .3, 2.6, z0 + .42))], 4), .12, m, joints=(4, 9))
        valve(p, top.lerp(knee, .62), knee - top, .11, mi, up=Z)
        ash_patch(p, c + B[2] * .5 + B[1] * .3, .3, .16, .05, i)
        tongue(p, [c - B[2] * .2 - B[1] * .3, c - B[2] * .3 + Z * .5 - UP * .35, ctx.on(x - .3, z + .85, .02), ctx.on(x - .2, z + 1.25)],
               [.14, .16, .34, .3], [.08, .07, .07, .03], 'Slag', key=i, nu=7)
    pts = [V((x0 + .1, 2.75, z0 + .42)), V((-2.4, 2.62, z0 + .42)), V((.4, 2.5, z0 + .45)), V((2.2, 2.58, z0 + .4)), V((3.0, 2.2, z0 + .5))]
    pipe(p, pts, .16, m, joints=(1, 2, 3), cap_mat='Char')
    small = [V((x0, 2.1, z0 + .3)), V((-1, 2.0, z0 + .3)), V((1.5, 1.8, z0 + .34)), V((1.9, .6, z0 + .5))]
    pipe(p, small, .05, mi, joints=(1, 2), collar='SteelRust')
    for line, rr, sx in ((pts, .16, (-3.5, -.9, 1.7, 2.7)), (small, .05, (-3.3, -.4, 1.3))):
        for x in sx:        # brackets off the wall
            q = along_x(line, x)
            p.beam([V((x, q.y - rr - .03, z0 + .02)), V((x, q.y - rr - .03, q.z + rr + .05))], .08, .1, m, 'c')
            if p.d1:
                p.beam([V((x, q.y - rr - .45, z0 + .1)), V((x, q.y - rr - .05, q.z))], .04, .05, m, 'l')
    # switchgear against the south wall
    r = p.el('switch')
    for i in range(2):
        c = ctx.on(2.0 + i * .68, z0 + .42, .82)
        A = frame(180, 0, (3, -7)[i])
        p.box(c, (.62, 1.62, .4), m, ax=A, cham=.02)
        if p.d0:
            for j in range(3):
                q = c + Z * .205 + UP * (.45 - j * .28) + X * .03
                p.box(q, (.4, .16, .012), 'Char' if j != 1 else 'SteelHeat')
            p.box(c + Z * .33 + X * .3, (.03, 1.5, .5), 'Steel', ax=frame(30 + 25 * i))
        loom(p, c + UP * .8, V((1.0 + i, 2.5, z0 + .4)), .2, 3, key=('sw', i), mat='Copper' if i else 'Char')
        cbox(C, c, (.64, 1.64, .45))
    # flush broken floor slabs
    p.el('floor')
    for i in range(5):
        for j in range(4):
            if (i, j) in ((0, 3), (4, 3), (2, 1), (1, 2)) or not p.d1:
                continue
            xa, xb = x0 + .2 + i * 1.65, x0 + .2 + (i + .97) * 1.65
            za, zb = z0 + .2 + j * 1.58, z0 + .2 + (j + .97) * 1.58
            xc, zc = (xa + xb) / 2, (za + zb) / 2
            hx, hz = (xb - xa) / 2, (zb - za) / 2
            o = [(-hx, -hz), (hx, -hz), (hx, hz * .4), (hx * .6, hz), (-hx, hz)]
            k = (i * 3 + j) % 4
            o = [(b * (1, -1)[k // 2], a * (1, -1)[k % 2]) for a, b in o]
            gx = (ctx.g(xb, zc) - ctx.g(xa, zc)) / (xb - xa)
            gz = (ctx.g(xc, zb) - ctx.g(xc, za)) / (zb - za)
            ax, az = V((1, gx, 0)), V((0, gz, 1))
            p.prism(o, ctx.on(xc, zc, -.04), az, ax, .07, 'Concrete', edge='Rubble')
            if p.d0 and (i + j) % 3 == 0:
                p.decal('scorch', ctx.on(xc, zc, .045), V((.75, .75 * gx, 0)), V((0, .75 * gz, .75)), off=.006)
    rubble(p, ctx, -3.4, 2.5, .8, .6, .3, 16, 'ph1')
    rubble(p, ctx, 1.7, 3.0, .7, .35, .22, 10, 'ph2')
    rubble(p, ctx, 3.7, -2.5, .5, .5, .3, 9, 'ph3')
    p.drift((2.4, 0, z1 + .3), 1.3, .45, .12, 'Sand', ctx.g, yaw=0, key=3)
    p.drift((-1.5, 0, z0 - .4), 1.7, .4, .2, 'Ash', ctx.g, yaw=0, key=4)
    p.drift((x1 + .2, 0, z0 + .2), .6, .4, .07, 'Ash', ctx.g, yaw=30, key=5)      # inside the burnt field: ash, not sand
    p.decal('pump', V((x1 + .165, 2.3, z0 + .55)), Z * .5, UP * .19)
    p.decal('pump', V((x1 - 1.0, 2.2, z1 + .155)), -X * .55, UP * .2)


# ------------------------------------------------------------------ processing hall
def processing_hall(p, C, ctx):
    m = ctx.steel(key=6.0)
    mi = ctx.steel(paint=False, key=7.0)
    xs = (-4.65, -2.3, 2.3, 4.7)
    rafters = []
    posts = {}
    for i, x in enumerate(xs):
        r = p.el('portal', i)
        inward = (.15, .45, .55, .3)[i]
        lo = (5.9, 6.2, 6.0, 5.2)[i]
        tops = []
        for s in (-1, 1):
            z = s * 3.68
            y = footing(p, C, ctx, x, z, .48, .16, (i, s))
            t = V((x + r.uniform(-.15, .15), lo + r.uniform(-.2, .2), s * (3.55 - inward * .5)))
            posts[i, s] = column(p, C, ctx, V((x, y, z)), t, .22, m, bow=V((.06 * s, 0, -s * inward)), up=Z, key=i * 2 + s, n=8)
            gusset(p, t - UP * .05, -Z * s * .6, -UP * .6, .025, m)
            tops.append(t)
        a, b = tops
        pts = []
        dip = (.15, .25, .4, .8)[i]
        for k in range(11):
            u = k / 10
            rise = .85 * (1 - abs(2 * u - 1)) - dip * 1.9 * math.sin(u * math.pi) ** 4
            pts.append(a.lerp(b, u) + UP * rise + X * .12 * math.sin(u * math.pi) * (1 if i % 2 else -1))
        if i == 3:      # snapped at the ridge
            p.beam(pts[:6], .18, .3, m, 'i', roll=[k * 2 for k in range(6)])
            q = [pts[10], pts[9], pts[8], pts[7] - UP * .4, pts[6] - UP * 1.2 + X * .2]
            p.beam(q, .18, .3, m, 'i')
            pts[7], pts[6] = q[3].copy(), q[4].copy()
            rebar(p, q[-1], -UP + X * .4, 3, .4, i)
            plate(p, pts[5] - UP * .2 + X * .06, Z, -UP, .4, .6, 'SteelHeat', key=i, torn=.4)
        else:
            p.beam(pts, .18, .3, m, 'i')
            if p.d0:
                p.box(pts[5], (.03, .5, .6), m)
                p.bolts([pts[5] + X * .02 + Z * a + UP * b for a in (-.2, 0, .2) for b in (-.15, .15)], X, .03, .02, frustum=True)
                ash_cap(p, [q + UP * .155 for q in pts[1:5]], .16, .035, i)
                ash_cap(p, [q + UP * .155 for q in pts[6:10]], .16, .035, i + 5)
        rafters.append(pts)
    # purlins round the hole over the middle
    p.el('purlins')
    for k in (3, 4, 6, 7):     # ties holding the snapped frame to the next
        a_, b_ = rafters[2][k] + UP * .2, rafters[3][k] + UP * .2
        p.beam([a_, (a_ + b_) / 2 - UP * .12, b_], .07, .15, m, 'c')
    for k in (0, 1, 2, 8, 9, 10):
        A, B, C_, D = [r[k] + UP * .22 for r in rafters]
        mid = (B + C_) / 2 - UP * (.35 if k in (2, 8) else .12)
        if k == 8:
            p.beam([A, B, B.lerp(mid, .22) - UP * .2], .07, .15, m, 'c')
            p.beam([C_, D], .07, .15, m, 'c')
        else:
            p.beam([A, B, mid, C_, D] if k not in (9,) else [A, B, mid, C_], .07, .15, m, 'c')
    for j, (k0, k1, i0, i1, torn) in enumerate(((0, 3, 0, 1, .5), (7, 10, 0, 1, .7), (0, 2, 1, 2, .75), (8, 10, 2, 3, .8), (3, 5, 0, 1, .9))):
        lines = [rafters[i0][k0:k1 + 1], rafters[i1][k0:k1 + 1]]
        corrugated(p, lines[0][0], lines[1][0] - lines[0][0], lines[0][-1] - lines[0][0], (lines[1][0] - lines[0][0]).length,
                   (lines[0][-1] - lines[0][0]).length, key=40 + j, torn=min(torn, .65),
                   surf=on_lines(lines, .24))
        for ln in lines:        # battens the sheets are fixed to
            p.beam([q + UP * .19 for q in ln], .08, .1, m, 'r')
    e0, e1 = rafters[2][1], rafters[2][3]
    corrugated(p, e0, e1 - e0, -UP, (e1 - e0).length, 1.7, key=47, torn=.6,
               surf=on_lines([[e0 + X * .06, e0 + V((.45, -1.5, .1))], [e1 + X * .06, e1 + V((.35, -1.6, .05))]]))

    # west wall: burnt blockwork with torn cladding over
    wall(p, C, ctx, (-4.85, 3.5), (-4.85, -3.5), lambda s: 3.4 - 1.5 * ss(1.2, 3.0, s) + 1.7 * ss(4.4, 6.4, s), .3,
         holes=((4.9, 5.7, 1.5, 2.3),), key=21)
    # girts between the corner post and two studs standing on the wall, the cladding fixed to them
    girts = []
    for y in (4.2, 5.2):
        e = along_y(posts[0, -1], y)
        girts.append([V((e.x, y, e.z)), V((-4.8, y - .06, -2.4)), V((-4.78, y - .15, -.8)), V((-4.76, y - .3, 1.2))])
        p.beam(girts[-1], .08, .14, m, 'c')
    for z in (-.85, 1.15):
        p.beam([ctx.on(-4.66, z, -.2), V((-4.68, 3.0, z)), V((-4.74, 5.3 if z < 0 else 5.1, z + .04))], .11, .12, m, 'c', up=Z)
    for j, (za_, zb_, torn) in enumerate(((.9, -.9, .5), (-1.3, -3.0, .35))):
        ls = []
        for z in (za_, zb_):
            lo, hi = along_z(girts[0], z) - X * .075, along_z(girts[1], z) - X * .075
            ls.append([lo - UP * .7, hi + UP * .4])
        corrugated(p, ls[0][0], -Z, UP, abs(zb_ - za_), 2.1, key=51 + j, torn=torn, surf=on_lines(ls))
    for a, b, h, k in (((-4.7, -3.8), (-2.7, -3.8), 1.5, 22), ((-3.1, 3.8), (-4.7, 3.8), 1.9, 23)):
        wall(p, C, ctx, a, b, lambda s, h=h: h - .35 * s, .26, key=k)

    # crane rail, hook and chain
    p.el('crane')
    rail = [V((-4.6, 5.0, 3.15)), V((-2.3, 4.95, 3.1)), V((0, 4.55, 3.05)), V((2.3, 4.85, 3.1)), V((4.7, 4.4, 3.15))]
    p.beam(rail, .16, .26, m, 'i')
    for i, x in enumerate(xs):       # corbels off the columns
        e = along_x(rail, x)
        c_ = along_y(posts[i, 1], e.y - .2)
        p.beam([c_, V((x, e.y - .2, e.z - .1))], .14, .18, m, 'c')
        gusset(p, c_ - UP * .1, -UP * .3, -Z * .3, .02, m)
    q = rail[1].lerp(rail[2], .4)
    p.box(q - UP * .22, (.5, .25, .34), m, cham=.03)
    if p.d1:
        for i in range(12):
            c = q - UP * (.4 + i * .13)
            p.tube([c, c - UP * .11], .02, 'SteelRust', sides=4) if not p.d0 else p.sweep(
                [c + (X if i % 2 else Z) * dx - UP * dy for dx, dy in ((-.03, 0), (.03, 0), (.03, .16), (-.03, .16), (-.03, 0))], circle(4, .012), 'SteelRust')
        h = q - UP * 1.98
        p.tube([h, h - UP * .16, h - UP * .28 + X * .12, h - UP * .2 + X * .22], .04, 'SteelRust', sides=6)

    # press: cracked C-frame
    r = p.el('press')
    c = ctx.on(-3.35, -1.9)
    A = frame(90, 0, 0)
    p.box(c + UP * .02, (1.5, .55, 1.7), 'Concrete', ax=A, cham=.05, skip_bottom=True)
    p.box(c + UP * 1.25 - X * .55, (1.2, 2.2, .5), m, ax=A, cham=.07)
    p.box(c + UP * .62 + X * .1, (1.15, .5, .95), mi, ax=A, cham=.06)
    H = frame(90, -7, 3)
    p.box(c + UP * 2.55 - X * .12, (1.2, .6, 1.4), m, ax=H, cham=.08)
    for s in (-.3, .3):
        p.tube([c + V((.2, 2.3, s)), c + V((.24, 1.72, s))], .07, 'SteelHeat')
    p.box(c + V((.24, 1.62, 0)), (.9, .2, .5), mi, ax=H, cham=.03)
    wheel(p, c + V((-.4, 2.9, .68)), Z + X * .2, .42, 'SteelRust', 6, .035)
    p.bolts([c + V((.575, .7, z)) for z in (-.4, -.13, .13, .4)], X, .035, .03, frustum=True)
    p.decal('hall', c + V((-.1, 2.5, -.63)), X * .45, UP * .21, off=.05)
    loom(p, c + V((-.5, 2.8, -.2)), along_z(girts[0], -2.8), .7, 4, key='press')
    ash_patch(p, c + UP * 2.88 - X * .1, .4, .45, .06, 2)
    cbox(C, c + UP * 1.3 - X * .1, (1.5, 2.9, 1.7), ax=A)

    # collapsed conveyor on the dead side
    p.el('conveyor')
    a, b = ctx.on(-3.9, 2.6, 1.1), ctx.on(-1.6, 2.75, .15)
    for s in (-.27, .27):
        p.beam([a + Z * s, (a + b) / 2 + Z * s - UP * .15, b + Z * s], .06, .16, m, 'c')
        for q in (a, (a + b) / 2):
            p.beam([ctx.on(q.x, q.z + s, -.1), q + Z * s], .06, .06, m, 'l')
    for i in range(6 if p.d0 else 3 if p.d1 else 0):
        q = a.lerp(b, i / 6)
        p.tube([q - Z * .25, q + Z * .25], .06, 'SteelRust', sides=6)
    cseg(C, a - UP * .3, b, .65, .9)
    # roof fallen at the edges, kept off the middle
    corrugated(p, ctx.on(3.1, 2.4, .05), X, unit(V((.15, .12, 1))), 1.4, 1.5, key=55, torn=.85)
    p.beam([ctx.on(4.2, -1.4, .05), ctx.on(3.4, -2.6, .12), ctx.on(2.7, -3.4, .22)], .16, .24, m, 'i', roll=[70, 85, 100])
    cseg(C, ctx.on(3.4, -2.6, .05), ctx.on(2.7, -3.4, .1), .24, .25)
    # carriers the hung roof slab depends from
    o, tops = hang_local(ctx, 'c_roof')
    for x in (-2.3, 2.3):
        a_, b_ = V((o.x + x, o.y + 1.5, o.z - 2.1)), V((o.x + x, o.y + 1.5, o.z + 2.1))
        p.beam([a_, b_], .12, .16, m, 'i')
        for e in (a_, b_, (a_ + b_) / 2):
            t = along_z(rafters[1 if x < 0 else 2], e.z)
            p.beam([e, t], .07, .08, m, 'l', up=X)
            if p.d0:
                p.box(e + UP * .09, (.2, .03, .22), 'Steel')
    rubble(p, ctx, -4.1, .5, .6, 1.4, .4, 18, 'ha')
    rubble(p, ctx, -1.6, 3.3, .8, .5, .25, 10, 'hb')
    rubble(p, ctx, 3.9, -3.2, .7, .6, .22, 10, 'hc')
    p.drift((-5.25, 0, -1), .6, 2.4, .18, 'Sand', ctx.g, yaw=0, key=6)
    p.drift((1.0, 0, 3.6), 1.4, .6, .16, 'Ash', ctx.g, yaw=0, key=7)
    p.drift((4.8, 0, 3.0), .5, 1.0, .2, 'Ash', ctx.g, yaw=0, key=8)


# ------------------------------------------------------------------ fuel line
RX = 1.0


def line_y(x):
    return 3.58 + .06 * math.sin(x * .55) - .78 * math.exp(-((x - RX) / 5.2) ** 2) - .12 * ss(15, 18, abs(x))


def fuel_line(p, C, ctx):
    m = ctx.steel(key=8.0)
    mi = ctx.steel(paint=False, key=9.0, bias=.05)
    rad = .27
    P = lambda x: V((x, line_y(x), .06 * math.sin(x * .7) + .05 * nz((x, 1, 1), .4)))
    # main pipe, in spools, with an expansion loop and the rupture
    p.el('main')
    spools = [(-17.9, -14.0), (-14.0, -10.2), (-8.0, -4.2), (-4.2, RX - .85), (RX + .85, 4.6), (4.6, 9.0), (9.0, 13.2), (13.2, 17.9)]
    for k, (a, b) in enumerate(spools):
        p.el('spool', k)
        n = max(3, int((b - a) / .7))
        pts = [P(lerp(a, b, i / n)) for i in range(n + 1)]
        pipe(p, pts, rad, m, sides=16, cap_mat='Char')
        for e in (pts[0], pts[-1]):
            if abs(e.x - RX) > 1.2:
                flange(p, e, X, rad, m)
    p.el('loop')
    a, b = P(-10.2), P(-8.0)
    pipe(p, catmull([a, a + V((.4, .12, 0)), a + V((.5, .72, .1)), a.lerp(b, .5) + UP * .82 + Z * .12, b + V((-.5, .74, .06)), b + V((-.4, .1, 0)), b], 3),
         rad * .92, m, joints=(6, 12), collar='SteelRust', sides=14)

    # the rupture: plate burst open toward the ground and the south
    p.el('rupture')
    a, b = RX - .9, RX + .9
    burst = unit(V((0, -.55, -.83)))
    side = X.cross(burst)

    def R(u, v):
        x = lerp(a, b, v)
        t = u * TAU
        c, s = math.cos(t), math.sin(t)
        mid = math.sin(v * math.pi)
        open_ = max(0.0, c) ** 1.5 * mid
        o = burst * c + side * s
        r = rad * (1 + .55 * mid + .05 * nz((x * 3, c * 2, s * 2)))
        return P(x) + o * (r + open_ * .22) + side * (1 if s > 0 else -1) * open_ * .28

    def Rk(u, v):
        c = math.cos(u * TAU)
        mid = math.sin(v * math.pi)
        x = v * 5.0
        return 1.02 - max(0.0, c) * mid * (1.5 + .5 * nz((x, u * 9, 3), 1.2))

    p.shell(30, 14, R, .035, lambda c, n: 'HotMetal' if (c - P(RX)).dot(burst) > .02 + nz(c, 3) * .1 else 'SteelHeat',
            back='HotMetal', edge='HotMetal', keep=Rk, wrap=True)
    p.tube([P(a + .1), P(RX), P(b - .1)], rad * .55, 'Ember', sides=9)
    for i, x in enumerate((RX - .55, RX - .1, RX + .4)):
        q = P(x) + burst * rad * .4
        p.tube([q, q - UP * .28 + burst * .1, q - UP * (.5 + .1 * i) + burst * .12], .07, 'HotMetal' if i == 1 else 'Slag',
               scale=[1, .5, .7], sides=7)
    ctx.anchors['Rupture'] = P(RX) + burst * .4
    for i, x in enumerate((-1.6, 3.4)):
        p.decal_on('scorch', lambda u, v, x=x: P(x + (u - .5) * 1.6) + (Z * math.sin((v - .5) * 2.6) + UP * -math.cos((v - .5) * 2.6)) * (rad + .02), 4, 4)

    # secondary lines
    p.el('second')
    S = lambda x, z=-.55, h=-.04: V((x, line_y(x) * .55 + 3.6 * .45 + h, z + .05 * nz((x, z, 2), .5)))
    xs = [-17.9, -15.5, -12.5, -9.5, -7.6, -5, -2.8, -.6]
    sec_w = [S(x) for x in xs] + [V((.2, 2.65, -.75)), V((.5, 2.35, -.95))]
    sec_e = [S(x) for x in (17.9, 15, 13, 10.5, 8.6, 6, 3.4, 2.2)] + [V((1.9, 2.5, -.85))]
    sm_a = [S(x, .52, -.1) for x in [-17.9 + i * 2.4 for i in range(16)]]
    sm_b = [S(x, .68, -.13) for x in (-17.9, -14, -11, -8, -5.5, -2.8)] + [V((-2.5, 2.55, .8)), V((-2.3, 2.3, .85))]
    pipe(p, sec_w, .13, m, joints=(2, 5, 7), collar='SteelRust', cap_mat='Char')
    pipe(p, sec_e, .13, m, joints=(2, 4, 6), cap_mat='Char')
    pipe(p, sm_a, .06, mi, joints=(3, 7, 11), collar='SteelRust')
    pipe(p, sm_b, .045, mi)
    for line, x in ((sec_w, -.9), (sec_e, 2.5)):     # the burst ends hang from the main
        q = along_x(line, x)
        t = P(x)
        p.beam([t - Z * rad * .8, V((x, q.y + .16, q.z + .02)), q - UP * .15, q - UP * .15 - Z * .12], .05, .03, 'SteelHeat', 'r')
    loom(p, S(-17.4, .35, .0), S(-12.4, .35, 0), .3, 5, key='tray1')
    loom(p, S(-12.4, .35, 0), S(-7.6, .35, 0), .38, 5, key='tray2')
    loom(p, S(8.6, .35, 0), S(13.2, .35, 0), .33, 5, key='tray3')
    cable(p, catmull([S(8.6, .4, 0), V((7.9, 3.0, .5)), V((7.8, 2.3, .62))], 3), .03)

    # torn lagging
    for k, (a, b) in enumerate(((-16.5, -14.5), (-6.6, -4.8), (10.0, 12.6), (15.0, 16.9), (3.0, 4.2))):
        p.el('lag', k)

        def L(u, v, a=a, b=b, k=k):
            t = lerp(-1.6, 1.9, u) + .4 * k
            x = lerp(a, b, v)
            peel = max(0.0, u - .72) * .7 + .02 * nz((x * 3, t, k))
            return P(x) + (UP * math.cos(t) + Z * math.sin(t)) * (rad + .07 + peel)

        p.shell(10, 7, L, .01, 'Sheet', back='Char', keep=lambda u, v, k=k: min(v + .02, 1.02 - v, 1.02 - u, u + .02) - .22 * max(0, fbm((u * 3, v * 3, k), 1.4, 2) + .2))
        if p.d0:
            for v in (.2, .8):
                x = lerp(a, b, v)
                p.tube([P(x) - X * .02, P(x) + X * .02], rad + .1, 'SteelRust', sides=14, caps=False)

    # trestles; a leg is dropped (cantilever, snapped stub) wherever a route or stand needs the room
    at = ctx.at
    for k, x in enumerate((-17.4, -12.4, -7.6, -2.8, 3.6, 8.6, 13.2, 17.4)):
        r = p.el('trestle', k)
        yb = min(line_y(x) - rad, S(x).y - .13) - .09
        legs = {}
        for s in (-1, 1):
            zb, zt = s * 1.13, s * 1.06
            reach = [(x + dx, zb * (1 - f) + zt * f) for dx in (-.3, 0, .3) for f in (0, .5)]    # bow and lean, up to head height
            if all(ctx.free(at[0] + a, at[1] + b, .125, nodes=.4, boxes=False, route=.38) for a, b in reach):
                fs = .34
                if ctx.free(at[0] + x, at[1] + zb, fs * .72, nodes=.4, boxes=False, route=.36):
                    y = footing(p, C, ctx, x, zb, fs, .14, (k, s))
                else:
                    y = ctx.g(x, zb) - .1
                b = V((x + r.uniform(-.08, .08), y, zb))
                t = V((x + r.uniform(-.06, .06), yb, zt))
                toward = clamp((RX - x) / 8, -1, 1) * math.exp(-abs(x - RX) / 8)
                legs[s] = column(p, C, ctx, b, t, .15, m, bow=V((toward * .35, 0, s * r.uniform(.0, .03))), up=X, key=k * 2 + s)
            elif p.d1:
                t = V((x, yb, zt))
                p.beam([t, t - UP * .35 + X * .05, t - UP * .5 + X * .2 + Z * s * .05], .13, .14, 'SteelHeat', 'i')
        A, B = V((x, yb, -1.14)), V((x, yb + r.uniform(-.04, .04), 1.1))
        p.beam([A, (A + B) / 2 - UP * .04, B], .16, .2, m, 'i')
        ash_cap(p, [A + UP * .105, B + UP * .105], .15, .025, k)
        for s, leg in legs.items():
            if p.d1:
                p.beam([leg[-2], V((x, yb - .08, s * .2))], .07, .07, m, 'l')
            gusset(p, leg[-1] - UP * .1 + Z * s * .08, -UP * .3, -Z * s * .3)
        if 1 not in legs and -1 in legs:
            p.beam([legs[-1][3], V((x, yb - .1, .5))], .1, .1, m, 'c')
        q = P(x)
        p.box(V((x, (yb + .08 + q.y - rad + .03) / 2, q.z)), (.3, max(.06, q.y - rad + .03 - yb - .08), .22), 'Steel', cham=.02)
        for line, rr in ((sec_w, .13), (sec_e, .13), (sm_a, .06), (sm_b, .045), ([S(-17.9, .35), S(17.9, .35)], .06)):
            if not min(e.x for e in line) - .05 <= x <= max(e.x for e in line) + .05:
                continue
            e = along_x(line, x) if len(line) > 2 else S(x, .35, .0)
            lo, hi = yb + .06, e.y - rr + .025
            if hi - lo > .04:       # a stand under every line
                p.beam([V((x, lo, e.z)), V((x, hi, e.z))], .07, .09, 'Steel', 'r', up=X)
                if p.d0:
                    p.box(V((x, hi - .01, e.z)), (.16, .03, rr * 2 + .06), 'SteelRust')
        if p.d0:
            p.tube([V((x, yb + .1, q.z - rad - .02)), q + UP * rad * .8 - Z * rad * .8, q + UP * (rad + .02), q + UP * rad * .8 + Z * rad * .8,
                    V((x, yb + .1, q.z + rad + .02))], .02, 'SteelRust', sides=4)
    # longitudinal ties, broken near the fire
    for s in (-1, 1):
        for a, b in ((-17.4, -12.4), (-12.4, -7.6), (8.6, 13.2), (13.2, 17.4)):
            if p.d1 and (a + s) % 3 > .7:
                p.beam([V((a, line_y(a) - rad - .2, s * 1.06)), V(((a + b) / 2, (line_y(a) + line_y(b)) / 2 - rad - .3, s * 1.07)),
                        V((b, line_y(b) - rad - .2, s * 1.06))], .08, .1, m, 'c')

    for i, (x, s) in enumerate(((-14.8, 1), (11.0, 1), (-3.6, -1), (5.4, 1))):
        p.el('valve', i)
        valve(p, P(x), X, rad * .85 if i < 2 else rad * .7, m, up=UP + Z * .5 * s)

    # jets: riser from the line to a split flange lying in the path
    ctx.anchors['Jets'] = []
    for i, hid in enumerate(('c_jet_w', 'c_jet_e')):
        p.el('jet', i)
        hz = next(h for h in ctx.z['hazards'] if h['id'] == hid)
        x = hz['at'][0] - at[0]
        # the installer fires the jet from the south end of the hazard box, 0.85 m up, along +Z
        zn = hz['at'][1] - at[1] - max(hz['size']) / 2
        hn = hz['ground'] + .85 - ctx.base
        f = V((x, hn, zn))
        sx = x + (.5 if i else -.5)
        top = P(sx) - Z * rad
        pts = [top, top - Z * .6, V((sx, 2.6, -1.3)), V((sx, 1.5, -1.5)), V((sx, hn + .1, zn - .3)), V((x, hn, zn - .34)), f - Z * .07]
        pipe(p, pts, .085, m, joints=(2, 3, 4), sides=8)
        valve(p, V((sx, 1.9, -1.43)), UP, .075, mi, up=-Z)
        p.beam([ctx.on(sx, zn - .3, -.3), V((sx, hn + .02, zn - .3))], .1, .1, m, 'c', up=X)
        cseg(C, ctx.on(sx, zn - .3, -.1), V((sx, hn + .2, zn - .3)), .22, .22)
        cseg(C, V((sx, hn + .1, zn - .3)), V((sx, 2.2, -1.36)), .2, .2)
        flange(p, f - Z * .06, Z, .09, 'SteelHeat', th=.035, gap=.04, skew=.4)
        p.tube([f - Z * .02, f + Z * .03], .06, 'HotMetal', sides=6)
        p.decal_on('fan', lambda u, v, x=x: ctx.on(x + (.5 - u) * 1.7, -1.75 + v * 3.6, .035), 5, 8)
        ctx.anchors['Jets'].append(f)

    for x, yaw in ((-17.5, 70), (16.6, 80), (12.6, 90)):
        if ctx.free(at[0] + x, at[1] - 1.1, .3, boxes=False):
            p.drift((x, 0, -1.1), 1.35, .5, .13, 'Sand', ctx.g, yaw=0, key=x)
    p.el('label')
    for x in (-15.9, 14.2):
        p.decal_on('line4', lambda u, v, x=x: P(x + (u - .5) * 2.0) + (Z * math.cos((v - .5) * 1.3) + UP * math.sin((v - .5) * 1.3)) * (rad + .012), 6, 4)


def gantry(p, C, ctx):
    R, Y, nx = bz_shared.walkway(p, C, ctx)
    m = ctx.steel(key=12.0)
    p.el('island-dress')
    i0, i1 = R['island']
    c = V((i1 - .12, Y(i1), -.5))
    p.beam([c, c + UP * 1.7 + X * .08, c + UP * 2.1 - X * .35], .07, .07, m, 'c')
    p.tube([c + UP * 2.1 - X * .35, c + UP * 1.95 - X * .4], .12, 'SteelRust', scale=[.5, 1.1])
    loom(p, c + UP * 1.5, V((nx, Y(nx) + .05, -.75)), .25, 3, key='island')
    x = R['deck'][0] + .3
    pipe(p, [ctx.on(x, -.95, -.1), V((x, 2.2, -.98)), V((x + .5, 2.5, -.98)), V((R['deck'][1] - .2, 2.45, -.98)), V((R['deck'][1] + .2, 2.0, -1.0))],
         .07, m, joints=(1, 3), collar='SteelRust')
    cpost(C, x, -.95, ctx.g(x, -.95), 2.2, .16)


def post(p, C, ctx):
    bz_shared.warning_post(p, C, ctx, 'c')


STRUCTURES = dict(flare_stack=flare_stack, pump_house=pump_house, processing_hall=processing_hall, fuel_line=fuel_line,
                  gantry=gantry, warning_post=post)
