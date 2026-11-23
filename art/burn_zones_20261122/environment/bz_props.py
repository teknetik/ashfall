"""Moving hazard pieces (three readable states plus fallen), salvage nodes (Body, Work, Spent) and the loose pieces."""
from bz_kit import *

# ==================================================================== loose pieces, also built into the Work meshes


def scrap_alloy(p, c, A):
    r, u, f = A
    p.prism([(-.19, -.1), (.05, -.12), (.2, -.04), (.12, .03), (.17, .12), (-.02, .08), (-.21, .12)], c - u * .05, f, r, .022, 'Steel',
            edge='SteelHeat')
    p.beam([c + f * -.16 + u * .02, c + u * .035, c + f * .15 + u * .015 + r * .05], .1, .07, 'SteelHeat', 'c', up=u)
    p.bolts([c + f * .1 + r * .09 - u * .027, c - f * .12 - r * .05 - u * .027], u, .02, .016)


def servo(p, c, A, mat='Steel'):
    r, u, f = A
    p.tube([c - f * .12, c + f * .06], .085, mat, sides=12)
    p.tube([c + f * .06, c + f * .1], .098, 'SteelHeat', sides=12)
    p.tube([c + f * .1, c + f * .17], .03, 'SteelHeat', sides=8)
    p.box(c + u * .09 - f * .03, (.1, .05, .11), 'SteelRust', ax=A, cham=.012)
    p.bolts([c + f * .1 + (r * a + u * b) * .075 for a, b in circle(5)], f, .014, .012)
    cable(p, [c - f * .12 + u * .03, c - f * .19 + u * .06, c - f * .2 + r * .09 - u * .03], .014, 'Copper')


def servo_cluster(p, c, A):
    r, u, f = A
    p.box(c - u * .05, (.36, .07, .34), 'Steel', ax=A, cham=.02)
    servo(p, c + r * .1 + u * .04, A, 'SteelHeat')
    servo(p, c - r * .1 + u * .03 + f * .02, (u * -1, r, f), 'Steel')
    p.tube([c - r * .16 - f * .06 + u * .12, c + r * .15 - f * .02 + u * .13], .03, 'SteelRust', sides=6)
    p.lump(c + f * .05 - u * .01, (.14, .07, .12), 'Slag', amp=.4, rings=4, segs=8, key=2, flat=-1)
    cable(p, [c - r * .12 - f * .16, c - f * .22 + u * .05, c + r * .12 - f * .15], .014, 'Copper')


def slag_billet(p, c, A):
    r, u, f = A

    def P(a, t):
        s = 1 - .25 * abs(t * 2 - 1) ** 3
        d = r * math.cos(a) * .12 * s + u * math.sin(a) * .075 * s
        q = f * (t - .5) * .4 + d
        return c + q + unit(d) * .03 * fbm(q * 3, 2.2, 2, 4)

    p.shell(10, 5, lambda a, t: P(-a * TAU, t), 0, 'Slag', wrap=True)
    for t, s in ((0, -1), (1, 1)):
        ids = [p.vert(P(-i / 10 * TAU, t)) for i in range(10)]
        hub = p.vert(c + f * s * .22)
        for i in range(10):
            p.out_face([ids[i], ids[(i + 1) % 10], hub], c, 'SteelHeat')
    for t in (-.07, .08):
        p.sweep([c + f * t, c + f * (t + .025)], circle(8, .11, .075), 'SteelHeat')


def cable_bundle(p, c, A):
    r, u, f = A
    for k in range(4):
        pts = []
        n = 15
        for i in range(n + 1):
            a = i / n * TAU + k * .5
            q = c + (r * math.cos(a) * .2 + f * math.sin(a) * .16) * (1 + .06 * k) + u * (k * .035 - .05 + .02 * math.sin(a * 3 + k))
            pts.append(q + V((nz(q, 6), nz(q, 6, 2), nz(q, 6, 4))) * .02)
        p.tube(pts, .024, 'Copper' if k != 1 else 'Char', sides=5, caps=False)
    p.box(c + r * .21, (.1, .17, .06), 'SteelRust', ax=A, cham=.01)
    for i in range(3):
        a = c - r * .18 + u * .04
        p.tube([a, a - r * .12 + f * (i - 1) * .07 + u * .03], .01, 'Copper', sides=4)


def filament(p, c, A):
    r, u, f = A
    for k in range(3):
        pts = [c + (r * math.cos(i / 10 * TAU) * .11 + f * math.sin(i / 10 * TAU) * .085) * (1 + k * .12)
               + u * (k * .022 - .02 + .012 * math.sin(i * 1.7 + k)) for i in range(11)]
        p.tube(pts, .012, 'Copper', sides=4, caps=False)
    p.tube([c - r * .07, c + r * .07], .022, 'Copper', sides=5)


def residue(p, c, A):
    r, u, f = A
    p.chunk(c, (.12, .06, .1), 'Ash', 'res', 11)
    p.chunk(c + r * .05 + u * .04, (.06, .05, .055), 'Slag', 'res2', 9)
    p.chunk(c - f * .06 + u * .03, (.04, .035, .05), 'Char', 'res3', 8)


def crust(p, c, A):
    r, u, f = A
    p.chunk(c, (.16, .07, .13), 'BloomCrust', 'cr', 12)
    p.chunk(c + r * .06 + u * .04, (.07, .05, .06), 'BloomGlass', 'cr2', 9)
    crystals(p, c + u * .05, u + r * .3, 5, .16, 'cr3')


def capacitor(p, c, A):
    r, u, f = A
    p.tube([c - u * .09, c + u * .07], .055, 'SteelPaint', sides=10)
    p.tube([c + u * .07, c + u * .085], .06, 'Steel', sides=10)
    for s in (-.025, .025):
        p.tube([c + u * .085 + r * s, c + u * .12 + r * s], .012, 'Copper', sides=5)
    p.tube([c - u * .02, c + u * .0], .058, 'SteelHeat', sides=10)


def tile(p, c, A):
    r, u, f = A
    p.box(c - u * .03, (.3, .075, .28), 'Masonry', ax=A, cham=.015)
    p.box(c + u * .03, (.26, .05, .24), 'Slag', ax=A, cham=.025)
    p.box(c + f * .14 - u * .02, (.12, .05, .03), 'Rubble', ax=A, cham=.008)
    p.chunk(c + r * .13 + f * .1 + u * .01, (.04, .05, .04), 'Rubble', 't', 8)


def fab_core(p, c, A):
    r, u, f = A
    p.tube([c - f * .22, c - f * .16, c + f * .16, c + f * .22], .13, 'SteelHeat', sides=14, scale=[.75, 1, 1, .75])
    for s in (-.15, 0, .15):
        p.tube([c + f * (s - .025), c + f * (s + .025)], .148, 'Steel', sides=14)
    for s in (-.075, .075):
        p.tube([c + f * (s - .02), c + f * (s + .02)], .134, 'Crystal', sides=14)
    for a, b in circle(4, phase=math.pi / 4):
        o = r * a + u * b
        p.beam([c - f * .18 + o * .16, c + f * .18 + o * .16], .035, .025, 'SteelPaint', 'r', up=o)
    p.tube([c + f * .22, c + f * .27], .04, 'Copper', sides=8)
    p.chunk(c - u * .12 - f * .1, (.07, .04, .09), 'BloomGlass', 'fc', 9)


PIECES = dict(scrap_alloy=scrap_alloy, droid_servo_damaged=servo, nanite_residue=residue, raw_cable_bundle=cable_bundle,
              raw_servo_cluster=servo_cluster, raw_slag_billet=slag_billet, copper_filament=filament, raw_nanite_crust=crust,
              micro_capacitor=capacitor, raw_refractory_tile=tile, raw_fab_core=fab_core)

# ==================================================================== arm's-length detail
STEELS = ('Steel', 'SteelRust', 'SteelPaint', 'SteelHeat', 'Sheet')


def nut(p, c, n, r=.02, worn=True):
    """Washer, hex nut and a stub of thread; the nut face is worn bright."""
    if not p.d0:
        return
    c, n = V(c), unit(V(n))
    a, b, _ = along(ZERO, n)
    B_ = [p.vert(c - n * .003 + (a * x + b * y) * r) for x, y in circle(6)]
    T_ = [p.vert(c + n * r * .8 + (a * x + b * y) * r * .97) for x, y in circle(6)]
    for i in range(6):
        p.out_face([B_[i], B_[(i + 1) % 6], T_[(i + 1) % 6], T_[i]], c, 'Worn' if worn else 'SteelRust')
    tip = p.vert(c + n * r * 1.35)
    for i in range(6):      # the domed end of the thread
        p.out_face([T_[i], T_[(i + 1) % 6], tip], c, 'SteelRust')


def frayed(p, c, d, r=.02, key=0):
    """A cut cable: burnt jacket stub, copper strands splaying out of it."""
    if not p.d0:
        return
    c, d = V(c), unit(V(d))
    a, b, _ = along(ZERO, d)
    p.tube([c, c + d * .05], r, 'Char', sides=6)
    R = rng('frayed', key, round(c.x, 3), round(c.z, 3))
    for i in range(6):
        o = (a * math.cos(i * 1.05) + b * math.sin(i * 1.05)) * r * .5
        e = c + d * .05 + o
        p.tube([e, e + d * R.uniform(.03, .06) + o * R.uniform(.6, 1.8), e + d * R.uniform(.05, .1) + o * R.uniform(1.5, 3.5) - UP * .01],
               .0035, 'Copper', sides=3)


def dress(p, key, level):
    """Bolt the panels round their edges, burn the paint on the big faces, wear the corners a hand or a bar would
    take, all on the geometry each salvage function made."""
    if not p.d0 or not p.f:
        return
    R = rng('dress', key, level)
    faces = []
    for fi, ids in enumerate(list(p.f)):
        if p.fm[fi] not in STEELS + ('Concrete',) or len(ids) != 4:
            continue
        P_ = [p.v[i] for i in ids]
        e1, e2 = P_[1] - P_[0], P_[3] - P_[0]
        area = e1.cross(e2).length
        if area < .012:
            continue
        faces.append((area, fi, P_, newell(P_)))
    faces.sort(key=lambda t: -t[0])
    bolts = 0
    for area, fi, P_, n in faces[:7]:
        if p.fm[fi] == 'Concrete' or bolts > (12 if level else 26):
            continue
        c = sum(P_, V((0, 0, 0))) / 4
        for k in range(4):          # a row along each longer edge, inset from it
            A, B = P_[k], P_[(k + 1) % 4]
            L = (B - A).length
            if L < .18:
                continue
            m = int(L / R.uniform(.12, .17))
            for j in range(1, m):
                q = A.lerp(B, j / m)
                q = q.lerp(c, .035 / max((c - q).length, .035))
                nut(p, q, n, .013 if level else .016)
                bolts += 1
    for area, fi, P_, n in faces[:6]:       # burnt paint and runs on the broad faces
        c = sum(P_, V((0, 0, 0))) / 4
        e = P_[1] - P_[0]
        if e.length < .1:
            continue
        ax = unit(e) * min(e.length * .45, .35)
        ay = unit(ax.cross(n)) * min((P_[3] - P_[0]).length * .45, .3)
        if ay.dot(UP) < 0:
            ax, ay = -ax, -ay
        p.decal(R.choice(('scorch', 'blast', 'streak', 'crack', 'seam')), c, ax, ay, off=.004)
    for area, fi, P_, n in faces[:4]:       # worn corners: where it was pulled, levered and stood on
        if p.fm[fi] == 'Concrete':
            continue
        k = R.randrange(4)
        A, B = P_[k], P_[(k + 1) % 4]
        c = sum(P_, V((0, 0, 0))) / 4
        q0, q1 = A.lerp(B, .15), A.lerp(B, .85)
        d0 = unit(c - A.lerp(B, .5)) * .025
        ids = [p.vert(x + n * .0025) for x in (q0, q1, q1 + d0, q0 + d0)]
        if newell([p.v[i] for i in ids]).dot(n) < 0:
            ids = ids[::-1]
        p.face(ids, 'Worn', n=n)


def handle(p, a, b, n, r=.014):
    """A grab handle off a face: two posts and a bar worn bright."""
    a, b, n = V(a), V(b), unit(V(n))
    p.tube([a, a + n * .05, b + n * .05, b], r, 'Worn', sides=6, caps=False)
    for q in (a, b):
        p.tube([q - n * .004, q + n * .008], r * 2.2, 'Steel', sides=6)


# ==================================================================== salvage: f(ctx, Body, Work, Spent) -> pivot
F0 = (X, UP, Z)


def c_girder(ctx, B, W, S):
    m = ctx.steel()
    a, b, c = ctx.on(-.75, -.3, .06), ctx.on(0, .05, .32), ctx.on(.65, .3, .12)
    B.beam(catmull([a, a.lerp(b, .5) + UP * .03, b, c], 3), .2, .32, m, 'i', roll=[i * 7 for i in range(10)])
    B.bolts([b + UP * .17 + X * d for d in (-.15, 0, .15)], UP, .025, .02)
    ash_cap(B, [a + UP * .15, a.lerp(b, .7) + UP * .16], .16, .04)
    ash_patch(B, ctx.on(-.5, -.2), .5, .35, .12, 2)
    rebar(B, c, X + UP, 3, .3, 'g')
    for k in range(4):
        B.tube([a + V((-.02, .05 - .06 * k, .04 * (k - 1.5))), a + V((-.05, -.04 - .06 * k, .04 * (k - 1.5)))], .012, 'Slag', scale=[1, .4], sides=5)
    B.decal('scorch', a.lerp(b, .3) + UP * .02 + Z * .16, X * .35, UP * .12, off=.006)
    piv = b + UP * .14
    for i in range(4):
        scrap_alloy(W, b + V(((i - 1.5) * .22, .22 + .06 * (i % 2), .06 * (i - 1.5))), frame(60 + 25 * i, 12 * (i % 3) - 10, 15 * (i % 2)))
    for i in range(3):
        S.prism([(-.1, 0), (.1, 0), (.04, .06), (.0, .03), (-.06, .1)], b + UP * .13 + X * (i - 1) * .22, X, UP, .02, 'SteelHeat')
        S.chunk(ctx.on(.2 + i * .15, -.3, .02), (.07, .03, .05), 'Steel', i)
    return piv


def droid(ctx, B, W, S, big):
    m = ctx.steel(key=4.0)
    sh, T = carcass(B, None, ctx, 0, 0, 25 if big else 200, m, big=big)
    ash_patch(B, ctx.on(-.4, -.3), .45, .3, .08, 7)
    r, u, f = T
    k_ = 1.25 if big else 1.0
    c0 = sh + (r * .4 - u * .14) * k_       # the torso centre, back from the shoulder
    for k, (o, d) in enumerate(((u * .3 + f * .05, u + f * .4), (-u * .22 + r * .2, -u + r * .5), (u * .3 - r * .25, u - r * .6))):
        frayed(B, c0 + o * k_, d, .018, (big, k))
    handle(B, c0 - f * .22 + u * .12 - r * .18, c0 - f * .22 + u * .12 + r * .18, -f, .013)
    for k in range(6):
        a = k / 6 * TAU
        nut(B, c0 + u * .27 + (r * math.cos(a) + f * math.sin(a)) * .085, u, .014)
    B.decal('scorch', c0 + f * .215, r * .2, u * .16, off=.004)
    B.decal('crack', c0 - r * .315, f * .17, u * .16, off=.004)
    out = -r
    W.box(sh + out * .1 + u * .08, (.06, .3, .3), m, ax=T, cham=.025)
    W.bolts([sh + out * .14 + u * .08 + f * a + u * b for a in (-.1, .1) for b in (-.1, .1)], out, .02, .016)
    if big:
        servo_cluster(W, sh + out * .28 - u * .02, T)
    else:
        servo(W, sh + out * .2 - u * .04, (f, u, out))
    S.tube([sh + out * .02, sh + out * .08], .13, 'SteelHeat', sides=12)
    S.tube([sh + out * .08, sh + out * .085], .095, 'Char', sides=12)
    for i in range(4):
        cable(S, [sh + out * .08, sh + out * .2 + u * (.05 * (i - 1.5)), sh + out * .22 - u * .2 + f * .07 * (i - 1.5)], .012, 'Copper' if i % 2 else 'Char')
    S.box(ctx.on(-.65, .4, .025), (.3, .03, .3), m, ax=frame(30, 5), cham=.01)
    return sh + u * .22


def c_carcass(ctx, B, W, S):
    return droid(ctx, B, W, S, False)


def b_carcass(ctx, B, W, S):
    return droid(ctx, B, W, S, True)


def c_residue(ctx, B, W, S):
    g = ctx.g(0, 0)
    m = ctx.steel(key=2.0)

    def P(u, v):
        a = .75 - u * (math.pi + 1.5)
        return V((lerp(-.6, .6, v), g + .3 + math.sin(a) * .36, math.cos(a) * .36 + .03 * nz((v * 3, a, 1))))

    B.shell(14, 7, P, .035, m, back='Char', edge='SteelHeat',
            keep=lambda u, v: min(v + .05, 1.05 - v, u - .04 - .1 * max(0, nz((v * 4, 1, 1), 1.0)), .99 - u + .05 * nz((v * 3, 2, 0))))
    for x in (-.6, .25):
        B.tube([V((x, g + .3, 0)), V((x + .05, g + .3, 0))], .37, 'Steel', sides=14, caps=False)
    for x in (-.4, .4):
        B.box((x, g + .02, 0), (.16, .14, .6), 'SteelRust', cham=.02)
    W.lump(V((0, g + .14, 0)), (.46, .2, .24), 'Ash', amp=.45, rings=5, segs=12, key=3, flat=-.9)
    for i in range(4):
        residue(W, V((-.33 + i * .22, g + .31 + .02 * (i % 2), .03 * (i % 3))), frame(i * 50, 10))
    S.lump(V((0, g + .04, 0)), (.44, .1, .22), 'Char', amp=.3, rings=4, segs=10, key=4, flat=-.9)
    for i in range(4):
        S.chunk(ctx.on(-.3 + .2 * i, .48, .02), (.05, .025, .04), 'Ash', i)
    return V((-.45, g + .3, 0))


def c_pump(ctx, B, W, S):
    g = ctx.g(0, 0)
    m = ctx.steel(key=3.0)
    B.box((0, g + .02, 0), (1.15, .3, .62), 'Concrete', cham=.04)
    B.box((0, g + .2, 0), (1.05, .08, .5), m, cham=.015)
    c = V((-.28, g + .52, 0))
    tb = c + UP * .33 - X * .1
    B.box(tb, (.2, .1, .16), 'SteelPaint', cham=.012)
    for k, z in enumerate((-.05, .05)):
        B.tube([tb + V((.0, .05, z)), tb + V((0, .09, z))], .018, 'Worn', sides=6)
        frayed(B, tb + V((0, .09, z)), UP + X * (.4 if k else -.3), .014, ('pump', k))
    for x in (-.48, -.2, .2, .48):
        for z in (-.22, .22):
            nut(B, V((x, g + .24, z)), UP, .015)
    B.decal('scorch', V((0, g + .175, .312)), X * .4, UP * .11, off=.003)
    motor(B, c - X * .05, -X, .26, .34, m)

    def P(u, v):
        a = -u * TAU
        return c + X * lerp(.14, .62, v) + (Z * math.cos(a) + UP * math.sin(a)) * (.29 + .05 * max(0, math.sin(a)) * v)

    B.shell(14, 4, P, .025, m, back='Char', edge='SteelHeat', wrap=True,
            keep=lambda u, v: abs((u - .75 + .5) % 1 - .5) - .24 * (.5 + v) + .04 * nz((u * 8, v * 3, 2), 1.0))
    piv = c + X * .2
    for k in range(6):
        a = k / 6 * TAU
        o = Z * math.cos(a) + UP * math.sin(a)
        W.tube([piv + o * .12, piv + X * .2 + o * .22, piv + X * .42 + o * .2, piv + X * .5 + o.lerp(UP, .5) * .12, piv + X * .4 + o * .06],
               .035, 'Copper', sides=6)
    cable_bundle(W, c + X * .68 + UP * .02, frame(90, 10, 90))
    W.tube([piv, piv + X * .45], .07, 'Steel', sides=8)
    for k in range(6):
        a = k / 6 * TAU
        o = Z * math.cos(a) + UP * math.sin(a)
        S.tube([piv + o * .12, piv + X * .12 + o * .18], .035, 'Copper', sides=6)
    cable(S, [piv + X * .1 - UP * .15, piv + X * .5 - UP * .28, ctx.on(.7, .3, .03)], .025)
    return piv


def arm(ctx, B, W, S, cluster, h=.85):
    g = ctx.g(0, 0)
    m = ctx.steel(key=5.0)
    B.box((-.25, g + .04, 0), (.62, .24, .62), 'Concrete', cham=.04)
    B.tube([V((-.25, g + .16, 0)), V((-.25, g + .3, 0))], .24, m, sides=12)
    sh = V((-.25, g + h * .62, 0))
    B.box(sh - UP * .1, (.22, .4, .3), m, ax=frame(90, 10), cham=.04)
    B.tube([sh - Z * .2, sh + Z * .2], .14, 'Steel', sides=12)
    el = sh + V((.12, h * .62, .02))
    B.beam([sh, el], .16, .2, m, 'i', up=Z)
    B.tube([sh + V((-.05, .05, .16)), el + V((-.03, -.1, .14))], .045, 'SteelHeat', sides=8)
    B.tube([el - Z * .16, el + Z * .16], .11, 'SteelHeat', sides=12)
    end = el + V((.55, -.38, .05))
    W.beam([el, el.lerp(end, .5) + UP * .04, end], .13, .16, m, 'i', up=Z)
    W.tube([end - Z * .1, end + Z * .1], .09, 'Steel', sides=10)
    for s in (-1, 1):
        W.beam([end, end + V((.17, -.1, s * .12)), end + V((.22, -.28, s * .06))], .04, .06, 'SteelRust', 'r', up=Z)
    if cluster:
        servo_cluster(W, el.lerp(end, .3) + Z * .22, along(el, end))
        servo_cluster(W, el.lerp(end, .7) - Z * .22, along(el, end))
    else:
        servo(W, el.lerp(end, .3) + Z * .16, along(el, end))
        servo(W, el.lerp(end, .75) - Z * .16, along(el, end))
    loom(B, sh - Z * .2, el - Z * .18, .14, 3, .014, key='arm')
    for s_ in (-1, 1):
        B.tube([sh + Z * s_ * .21, sh + Z * s_ * .25], .05, 'Worn', sides=8)
        B.tube([el + Z * s_ * .17, el + Z * s_ * .2], .04, 'Worn', sides=8)
    hose = [sh + V((-.1, -.15, .17)), sh + V((-.12, .25, .2)), el + V((-.18, -.1, .17)), el + V((-.08, 0, .17))]
    B.tube(catmull(hose, 3), .018, 'Char', sides=6)
    for k in range(6):
        a = k / 6 * TAU
        nut(B, V((-.25, g + .165, 0)) + V((math.cos(a) * .2, 0, math.sin(a) * .2)), UP, .016)
    frayed(B, el + V((-.04, .1, -.16)), UP - Z * .3, .014, 'arm')
    S.tube([el - Z * .1, el + Z * .1], .115, 'SteelHeat', sides=10)
    S.beam([el, el + V((.17, -.12, 0)), el + V((.24, -.25, .05))], .1, .12, 'SteelHeat', 'c', up=Z)
    S.box(ctx.on(.5, -.3, .04), (.34, .06, .1), 'Steel', ax=frame(40))
    for i in range(3):
        cable(S, [el, el + V((.1, -.2, .07 * (i - 1))), el + V((.05, -.5, .1 * (i - 1)))], .012, 'Copper')
    return el


def c_servo_hall(ctx, B, W, S):
    return arm(ctx, B, W, S, True, 1.05)


def b_arm(ctx, B, W, S):
    return arm(ctx, B, W, S, False)


def slag_node(ctx, B, W, S, d, pitch):
    d = unit(V(d))
    s = UP.cross(d)
    q = lambda a, b, h=0.0: ctx.on(d.x * a + s.x * b, d.z * a + s.z * b, h)
    tongue(B, catmull([q(-.85, .1), q(-.35, 0), q(.2, .05), q(.7, -.05)], 3), [.36 - .012 * k for k in range(10)],
           [.17 - .012 * k for k in range(10)], lambda c, n: 'Ember' if nz(c, 1.8) > .3 else 'Slag', key=d.x, ground=ctx.g, nu=10, per=.16)
    ash_patch(B, q(.55, .3), .3, .22, .06, 3)
    piv = q(-.3, 0, .12)
    for i, b in enumerate((-.15, .17)):
        slag_billet(W, q(-.1 + .12 * i, b, .24 + .03 * i), frame(math.degrees(math.atan2(d.x, d.z)) + (14 if i else -10), pitch, 8 * i))
    W.lump(q(-.12, 0, .15), (.26, .12, .3), 'Slag', amp=.4, rings=5, segs=10, key=6, flat=-.3)
    for i in range(6):
        S.chunk(q(-.35 + .15 * i, .25 * math.sin(i * 2.1), .07), (.09, .05, .08), 'Rubble' if i % 3 else 'Ember', i)
    S.lump(q(-.1, 0, .1), (.22, .05, .25), 'Char', amp=.3, rings=4, segs=8, key=7)
    return piv


def c_slag(ctx, B, W, S):
    return slag_node(ctx, B, W, S, (1, 0, -.3), 8)


def b_slag(ctx, B, W, S):
    return slag_node(ctx, B, W, S, (.4, 0, -1), -6)


def c_valve(ctx, B, W, S):
    g = ctx.g(0, 0)
    m = ctx.steel(key=6.0)
    c = V((0, g + .42, 0))
    pipe(B, [c - X * .8 - UP * .3, c - X * .55, c, c + X * .55, c + X * .85 - UP * .12], .14, m, joints=(1, 3), cap_mat='Char')
    for x in (-.42, .45):
        B.box((x, g + .08, 0), (.14, .42, .34), 'Concrete', cham=.03)
    B.tube([c - X * .17, c, c + X * .17], .2, 'SteelHeat', scale=[.7, 1.1, .7], sides=12)
    B.tube([c, c + UP * .22], .1, 'SteelHeat', sides=10)
    tongue(B, [c + UP * .1 + Z * .12, c + Z * .22 - UP * .12, V((.05, g + .03, .4)), V((.1, g, .6))], [.1, .12, .22, .18],
           [.06, .07, .07, .03], 'Slag', ups=[Z, Z, UP, UP], key=3, nu=8)
    piv = c + UP * .24
    W.tube([piv, piv + UP * .12], .13, 'Steel', sides=10)
    W.box(piv + UP * .22, (.3, .2, .24), m, ax=frame(15, 0, 8), cham=.03)
    servo_cluster(W, piv + UP * .42, frame(15, 4, 10))
    wheel(W, piv + UP * .22 + Z * .2, Z, .16, 'Worn')
    W.tube([piv + UP * .22 + Z * .12, piv + UP * .22 + Z * .2], .016, 'Worn', sides=6)
    S.tube([piv, piv + UP * .03], .13, 'SteelHeat', sides=10)
    S.bolts([piv + UP * .03 + X * a * .1 + Z * b * .1 for a, b in circle(6)], UP, .018, .05, frustum=True)
    S.tube([piv, piv + UP * .14 + X * .03], .03, 'SteelHeat')
    return piv


def c_wire(ctx, B, W, S):
    # the fast route runs under the arm: pole north of it, loom off the walking line
    m = ctx.steel(key=7.0)
    b = ctx.on(.2, .92, -.5)
    t = V((.1, ctx.g(.2, .92) + 2.7, .98))
    B.beam([b, b.lerp(t, .55) + X * .05, t], .13, .15, m, 'i', up=X)
    base_plate(B, ctx.on(.2, .92, .01), .3, 'Steel')
    a = V((.02, ctx.g(0, 0) + 2.55, .3))
    B.beam([t - UP * .1, a, a - Z * .25 - UP * .08], .07, .1, m, 'c')
    B.beam([t - UP * .7, a.lerp(t, .4)], .05, .05, m, 'l')
    for dz in (0, .28):
        B.tube([a + Z * dz - X * .08, a + Z * dz + X * .08], .05, 'SteelRust', sides=8)
    piv = a + Z * .1
    for i in range(7):
        x = (i - 3) * .06
        low = a + V((x * 2.2, -1.1 - .1 * abs(math.sin(i * 1.7)), .25 + .05 * math.sin(i * 2.3)))
        W.tube(catmull([a + V((x, .02, -.05)), a.lerp(low, .6) - Z * .12, low, a.lerp(low, .6) + Z * .22, a + V((x, .02, .3))], 2),
               .016, 'Copper' if i % 3 else 'Char', sides=4)
    for i in range(3):
        c = a + V(((i - 1) * .17, -1.18 - .07 * i, .3))
        filament(W, c, frame(25 * i, 70, 10))
        W.tube([a + V(((i - 1) * .06, .03, .28)), a.lerp(c, .6) + Z * .03, c + UP * .06, c], .016, 'Copper', sides=4)
    for i in range(6):
        x = (i - 2.5) * .06
        S.tube([a + V((x, .03, 0)), a + V((x * 1.5, -.18 - .04 * (i % 3), .04))], .016, 'Copper', sides=4)
    return piv


def crust_node(ctx, B, W, S, n, size, live=True):
    bm = (lambda c, nn: 'BloomGlass' if nz(c, 2.2) > 0 else 'BloomCrust') if live else (lambda c, nn: 'Slag' if nz(c, 2.2) > 0 else 'Ash')
    B.lump(ctx.on(0, 0, .02), (size, .17, size * .85), bm, amp=.5, rings=7, segs=16, key=size, flat=0.0, f=1.9)
    for i in range(5 if live else 7):
        a = i * 2.2
        c = ctx.on(math.cos(a) * size * .6, math.sin(a) * size * .55, .06)
        if live:
            crystals(B, c, V((math.cos(a) * .5, 1, math.sin(a) * .5)), 7, .22 + .05 * (i % 3), i)
        else:
            B.crystal(c, V((math.cos(a) * .5, 1, math.sin(a) * .5)), .2 + .06 * (i % 3), .06, 'Ash', tip='Slag')
    piv = ctx.on(-.15, 0, .16)
    for i in range(n):
        a = i / n * TAU + .4
        c = ctx.on(math.cos(a) * .17, math.sin(a) * .17, .24 + .03 * (i % 2))
        (crust if live else residue)(W, c, frame(math.degrees(a), 12, 8))
    if live:
        W.lump(ctx.on(0, 0, .17), (.3, .12, .28), 'BloomCrust', amp=.5, rings=5, segs=11, key=9, flat=-.3)
        crystals(W, ctx.on(0, 0, .24), UP + X * .2, 9, size * .6, 'w')
    else:
        W.lump(ctx.on(0, 0, .15), (.28, .12, .26), 'Ash', amp=.5, rings=5, segs=11, key=9, flat=-.3)
    S.lump(ctx.on(0, 0, .13), (.27, .05, .25), 'Slag', amp=.3, rings=4, segs=10, key=10, flat=-.2)
    for i in range(6):
        a = i * 1.05
        S.chunk(ctx.on(math.cos(a) * .3, math.sin(a) * .3, .16), (.045, .03, .04), 'Char' if i % 2 else 'Ash', i)
    return piv


def c_crust(ctx, B, W, S):
    return crust_node(ctx, B, W, S, 2, .6)


def b_crust_a(ctx, B, W, S):
    return crust_node(ctx, B, W, S, 3, .7)


def b_residue(ctx, B, W, S):
    return crust_node(ctx, B, W, S, 5, .65, live=False)


def c_bank(ctx, B, W, S):
    m = ctx.steel(key=8.0)
    for x in (-.36, .36):
        for z in (-.16, .16):
            B.beam([V((x, 0, z)), V((x + .02 * z, .95, z))], .05, .05, m, 'l', up=Z)
    for y in (.2, .88):
        for z in (-.16, .16):
            B.beam([V((-.38, y, z)), V((.38, y + .02, z))], .04, .05, m, 'c')
    B.box((0, .24, 0), (.7, .03, .34), 'Steel')
    B.box((0, .55, .17), (.72, .6, .02), m, ax=frame(0, 3), cham=.006)
    B.box((.2, .99, .05), (.3, .14, .22), 'SteelRust', ax=frame(8, 4, 6), cham=.02)
    loom(B, (-.3, .9, .15), (.3, .06, .25), .1, 3, .018, key='bank')
    piv = V((-.3, .3, -.1))
    for i in range(3):
        c = V((-.22 + .22 * i, .4, -.04))
        capacitor(W, c, frame(0, 0, 3 * (i - 1)))
        W.tube([c + UP * .12, c + UP * .24 + X * .1], .012, 'Copper', sides=4)
    W.beam([V((-.3, .56, -.11)), V((.3, .57, -.11))], .02, .05, 'SteelRust', 'r')
    for i in range(3):
        c = V((-.22 + .22 * i, .27, -.04))
        S.tube([c, c + UP * .025], .062, 'Char', sides=10)
        S.bolts([c + UP * .025 + X * .05, c + UP * .025 - X * .05], UP, .014, .05, frustum=True)
        S.tube([V((c.x, .88, -.16)), V((c.x + .03, .72, -.1)), V((c.x + .07, .6, -.06))], .012, 'Copper', sides=4)
    return piv


def locker(ctx, B, W, S, yaw, cage):
    A = frame(yaw)
    r, u, f = A
    g = ctx.g(0, 0)
    c = V((0, g, 0))
    m = ctx.steel(key=9.0)
    L = lambda a, b, d: c + r * a + u * b + f * d
    H, Wd, D = 1.65, .78, .46
    for a in (-Wd / 2, Wd / 2):
        B.box(L(a, H / 2 + .03, 0), (.035, H, D), m, ax=A, cham=.008)
    B.box(L(0, H / 2 + .03, -D / 2 + .02), (Wd, H, .03), 'Steel', ax=A)
    B.box(L(0, H + .03, 0), (Wd + .07, .05, D + .06), m, ax=frame(yaw, 0, 3), cham=.01)
    B.box(L(0, .07, 0), (Wd, .12, D), 'Steel', ax=A, cham=.01)
    B.box(L(0, H / 2, -D / 2 + .05), (Wd - .08, H - .15, .012), 'Char', ax=A)
    B.box(L(.05, .62, 0), (Wd - .1, .03, D - .08), 'SteelRust', ax=frame(yaw, 0, 7))
    B.box(L(-.02, 1.15, 0), (Wd - .1, .03, D - .08), 'SteelRust', ax=frame(yaw, 0, -4))
    ash_patch(B, L(.05, H + .07, 0), .3, .18, .04, 4)
    piv = L(-Wd / 2 + .02, .9, D / 2)
    fr = L(0, H / 2 + .03, D / 2 + .02)
    if cage:
        for i in range(8):
            a = -Wd / 2 + .06 + i * (Wd - .12) / 7
            W.tube([L(a, .14, D / 2 + .03), L(a + .03 * nz((i, 1, 1), .7), .9, D / 2 + .05), L(a, H - .03, D / 2 + .03)], .016, 'SteelRust', sides=5)
        for h in (.16, .7, 1.2, H - .05):
            W.beam([L(-Wd / 2 + .03, h, D / 2 + .03), L(Wd / 2 - .03, h, D / 2 + .03)], .025, .06, m, 'r')
    else:
        W.box(fr, (Wd - .06, H - .12, .03), m, ax=frame(yaw + 2, 1, 0), cham=.01)
        for i in range(4):
            W.box(fr + f * .02 + u * (.5 - .06 * i), (.4, .02, .02), 'Char', ax=A)
    W.box(L(Wd / 2 - .12, .9, D / 2 + .07), (.1, .16, .06), 'Steel', ax=A, cham=.015)
    W.tube([L(Wd / 2 - .1, .82, D / 2 + .1), L(Wd / 2 - .1, .98, D / 2 + .1)], .013, 'Worn', sides=6)
    for h in (.3, 1.0, 1.5):
        B.tube([L(-Wd / 2 - .005, h - .05, D / 2 + .02), L(-Wd / 2 - .005, h + .05, D / 2 + .02)], .018, 'Worn', sides=6)
    for j in range(5):
        B.box(L(Wd / 2 + .02, 1.25 + j * .05, 0), (.01, .018, .22), 'Char', ax=A)
    B.decal('bars', L(0, 1.55, -D / 2 - .016), -r * .3, u * .045, off=.003)
    B.decal('scorch', L(-Wd / 2 - .018, .55, 0), f * .18, u * .3, off=.003)
    W.beam([L(Wd / 2 - .22, .9, D / 2 + .09), L(Wd / 2 + .05, .93, D / 2 + .06)], .025, .05, 'SteelHeat', 'r')
    dA = frame(yaw + 112, 4, 8)
    dc = piv + dA[0] * (Wd / 2 - .02) - u * .05
    if cage:
        for i in range(8):
            q = dc + dA[0] * (i - 3.5) * .093
            S.tube([q - dA[1] * .74, q + dA[2] * .05, q + dA[1] * .74], .016, 'SteelRust', sides=5)
        for h in (-.74, 0, .74):
            S.beam([dc - dA[0] * .35 + dA[1] * h, dc + dA[0] * .35 + dA[1] * h], .025, .06, m, 'r')
    else:
        S.box(dc, (Wd - .06, H - .14, .03), m, ax=dA, cham=.01)
    S.box(L(Wd / 2 - .02, .9, D / 2 + .02), (.04, .18, .05), 'SteelHeat', ax=frame(yaw + 20))
    S.box(L(.1, .65, 0), (.22, .04, .16), 'Cloth', ax=frame(yaw + 30))
    return piv


def c_locker(ctx, B, W, S):
    return locker(ctx, B, W, S, 0, False)


def b_locker(ctx, B, W, S):
    return locker(ctx, B, W, S, 270, True)


def b_plate(ctx, B, W, S):
    m = ctx.steel(key=10.0, bias=-.1)
    tops = []
    for x in (-.5, .55):
        b, t = ctx.on(x, .12, -.3), V((x + .06, ctx.g(x, 0) + (1.45 if x < 0 else 1.0), .3))
        B.beam([b, b.lerp(t, .5) + Z * .04, t], .09, .12, m, 'c', up=X)
        tops.append(t)
    B.beam([tops[0] - UP * .25, tops[1] - UP * .05], .07, .09, m, 'l')
    ash_patch(B, ctx.on(.1, .3), .6, .3, .1, 6, 'Sand')
    o = ctx.on(-.6, -.03, -.02)
    corrugated(W, o, X, unit(V((0, 1, .16))), 1.2, 1.15, key=81, torn=.55)
    for i in range(3):
        h_ = .5 + .13 * (i % 2)
        scrap_alloy(W, o + V((.25 + .35 * i, h_, .16 * h_ - .02)), frame(0, 82, 20 * i))
    S.prism([(-.15, 0), (.1, 0), (.05, .12), (-.02, .06), (-.1, .16)], tops[0] - UP * .5 - Z * .08, X, UP, .012, 'Sheet')
    for i in range(3):
        S.box(ctx.on(-.4 + .4 * i, -.35, .02), (.2, .014, .13), 'Sheet', ax=frame(40 * i, 8))
    return ctx.on(0, -.03, .02)


def b_loom(ctx, B, W, S):
    m = ctx.steel(key=11.0)
    a, b = ctx.on(-.8, .05, .75), ctx.on(.8, -.05, .5)
    for q in (a.lerp(b, .15), a.lerp(b, .85)):
        B.beam([ctx.on(q.x, q.z, -.3), q + X * .03], .08, .09, m, 'c', up=X)
        B.beam([q - Z * .24, q + Z * .24], .05, .06, m, 'l')
    for s in (-.2, .2):
        B.beam([a + Z * s, a.lerp(b, .55) + Z * s - UP * .06, b + Z * s], .03, .11, m, 'c')
    for i in range(7):
        q = a.lerp(b, (i + .5) / 7) - UP * (.03 + .05 * math.sin((i + .5) / 7 * math.pi))
        B.beam([q - Z * .2, q + Z * .2], .04, .02, 'Steel', 'r')
    for i, z in enumerate((-.12, -.04, .05, .13)):
        pts = sag(a + Z * z + UP * .04, b + Z * z + UP * .05, .07, 6)
        W.tube(pts, .04, 'Copper' if i % 2 else 'Char', sides=6)
    cable_bundle(W, a.lerp(b, .35) + UP * .14, frame(20, 5))
    cable_bundle(W, a.lerp(b, .7) + UP * .1, frame(-30, -6))
    for i, z in enumerate((-.12, -.04, .05, .13)):
        for q, d in ((a, b - a), (b, a - b)):
            q0 = q + Z * z + UP * .04
            S.tube([q0, q0 + unit(d) * (.16 + .03 * i) - UP * .02], .04, 'Copper', sides=6)
    return a


def b_capacitors(ctx, B, W, S):
    g = ctx.g(0, 0)
    m = ctx.steel(key=12.0, bias=.1)
    A = frame(198)
    r, u, f = A
    c = V((0, g, 0))
    L = lambda a, b, d: c + r * a + u * b + f * d
    B.box(L(0, .06, 0), (.8, .25, .5), 'Concrete', ax=A, cham=.03)
    for a in (-.34, .34):
        B.box(L(a, .72, 0), (.04, 1.1, .4), m, ax=A, cham=.01)
    B.box(L(0, .72, -.19), (.68, 1.1, .03), m, ax=A)
    B.box(L(0, 1.28, 0), (.78, .06, .46), m, ax=frame(198, 4, -3), cham=.012)
    B.box(L(0, 1.02, .05), (.64, .34, .26), 'Steel', ax=A, cham=.02)
    B.lump(L(.1, 1.24, .1), (.22, .07, .16), 'Slag', amp=.4, rings=4, segs=9, key=1)
    for a in (-.36, .36):
        handle(B, L(a * 1.02, .62, -.06), L(a * 1.02, .82, -.06), r * (1 if a > 0 else -1), .012)
    for i in range(3):
        cable(B, [L(-.25 + .2 * i, .9, .12), L(-.2 + .2 * i, .55, .22), L(-.35 + .2 * i, .2, .12)], .02)
    piv = L(-.32, .5, .2)

    def P(a, b):
        q = L(lerp(-.32, .32, a), lerp(.22, .85, b), .22)
        return q + f * .05 * math.sin(b * 5 + a * 2) - u * max(0, a - .5) * (1 - b) * .2

    W.shell(6, 6, P, .02, 'Slag', back='Char', edge='SteelHeat', keep=lambda a, b: .5 - abs(a - .5) + .05 - .25 * max(0, nz((a * 4, b * 4, 1), 1.0)))
    for i in (-1, 1):
        capacitor(W, L(.14 * i, .45, .12), frame(198, 0, 4 * i))
    for i in (-1, 1):
        S.tube([L(.14 * i, .3, .08), L(.14 * i, .34, .08)], .06, 'Char', sides=10)
        S.tube([L(.14 * i, .87, .05), L(.14 * i + .02, .72, .07), L(.14 * i + .05, .62, .12)], .014, 'Copper', sides=4)
    S.beam([L(-.33, .25, .2), L(-.33, .8, .22)], .03, .04, 'SteelHeat', 'r')
    return piv


def b_tiles(ctx, B, W, S):
    m = ctx.steel(paint=False, key=13.0)
    B.box((0, .05, .08), (.95, .1, .6), 'Masonry', cham=.02)
    B.box((0, .5, .34), (.95, .85, .12), 'Masonry', cham=.03)
    B.box((-.44, .38, .07), (.12, .6, .48), 'Masonry', cham=.03)
    B.box((.44, .3, .1), (.12, .45, .4), 'Masonry', ax=frame(6), cham=.03)
    for x in (-.5, .5):
        B.beam([V((x, 0, .4)), V((x * 1.02, 1.02, .42))], .06, .07, m, 'l', up=X)
    B.beam([V((-.5, .86, .42)), V((.5, .8, .42))], .05, .07, m, 'c')
    B.lump(V((0, .13, .08)), (.3, .07, .17), 'Ember', amp=.4, rings=4, segs=10, key=2)
    piv = V((0, .22, .27))
    tile(W, V((-.17, .5, .24)), frame(0, 80, 4))
    tile(W, V((.17, .46, .24)), frame(0, 78, -7))
    for x in (-.17, .17):
        S.box((x, .47, .275), (.26, .3, .012), 'Rubble', ax=frame(0, 2, 5 * (1 if x > 0 else -1)))
        S.chunk(V((x * 2, .13, -.12)), (.06, .035, .05), 'Masonry', x)
    return piv


def b_core(ctx, B, W, S):
    g = ctx.g(0, 0)
    m = ctx.steel(key=14.0, bias=.15)
    A = frame(20)
    r, u, f = A
    c = V((0, g, 0))
    L = lambda a, b, d: c + r * a + u * b + f * d
    B.box(L(0, .1, 0), (.66, .3, .7), 'Slag', ax=A, cham=.06)
    for d in (-.2, .2):
        B.beam([L(-.22, .5, d), L(-.14, .32, d), L(.14, .32, d), L(.22, .5, d)], .05, .07, m, 'r', up=f)
    for a in (-.3, .3):
        B.beam([L(a, .1, -.33), L(a * 1.2, .75, -.36), L(a * .5, 1.0, -.3)], .07, .09, m, 'c', up=f)
    for i, (a, d, s) in enumerate(((-.3, .25, .35), (.3, -.1, .4), (-.1, -.35, .5), (.28, .3, .25))):
        crystals(B, L(a, .15, d), u + r * a + f * d, 8, s, ('core', i))
    for i in range(3):
        cable(B, [L(.1 * (i - 1), .95, -.32), L(.1 * (i - 1), .8, -.42), L(.15 * (i - 1), .2, -.4)], .025)
    for k in range(3):
        frayed(B, L(.1 * (k - 1), 1.0, -.3), UP + f * .3, .02, ('core', k))
    for a in (-.3, .3):
        for d in (-.33, .33):
            nut(B, L(a, .255, d), u, .018)
    piv = L(0, .5, -.28)
    fab_core(W, L(0, .55, .02), frame(20, 4, 10))
    for i in range(3):
        cable(W, [piv, L(.12 * (i - 1), .68, -.22), L(.06 * (i - 1), .57, -.14)], .022, 'Copper' if i == 1 else 'Char')
    S.lump(L(0, .36, 0), (.14, .05, .2), 'Char', amp=.2, rings=4, segs=8, key=3)
    for i in range(3):
        cable(S, [piv, L(.12 * (i - 1), .55, -.18), L(.16 * (i - 1), .4, -.15)], .022, 'Copper')
    crystals(S, L(.1, .38, .05), u - r * .5, 4, .12, 'sp')
    return piv


SALVAGE = {k: v for k, v in list(globals().items()) if (k.startswith('c_') or k.startswith('b_')) and callable(v)}

# ==================================================================== moving hazards


def span(ctx, hz):
    W_ = hz['size'][1]
    L_ = hz['size'][0]
    hw = W_ / 2
    out = {}
    m = ctx.steel(key=15.0)
    mp = ctx.steel(paint=False, key=16.0)
    for k, state in enumerate(('Sound', 'Weak', 'Failing')):
        p = Part(state, seed=hz['id'] + state)
        sagd = (0.015, .22, .34)[k]

        def y(x, z=0.0, k=k, sagd=sagd):
            t = 1 - abs(x) / (L_ / 2)
            d = sagd * (t if k else math.sin(t * math.pi / 2))
            if k == 2:
                d += max(0.0, z / hw) * .35 * t
            return -d

        for s in (-1, 1):
            z = s * (hw + .03)
            pts = [V((x, y(x, z) - .14, z + (.1 * k * (1 - abs(x) / 2.5) if s > 0 else 0))) for x in (-2.5, -1.4, -.5, 0, .5, 1.4, 2.5)]
            if k == 2 and s > 0:
                p.beam(pts[:3] + [pts[3] + V((-.15, -.5, .1))], .1, .24, m, 'c')
                p.beam([pts[6], pts[5], pts[4] + V((.2, -.25, .1))], .1, .24, m, 'c')
                for e, d in ((pts[3] + V((-.15, -.5, .1)), X - UP), (pts[4] + V((.2, -.25, .1)), -X - UP)):
                    rebar(p, e, d, 6, .7, ('sh', d.x), spread=.1, r=.014, mat='SteelHeat')
            else:
                p.beam(pts, .1, .24 if k == 0 else .22, m, 'c')
                for x in (-2, -1, 1, 2):
                    p.bolts([V((x, y(x, z) - .14, z - .05))], -Z, .025, .02, frustum=True)
            if k == 1 and s > 0:
                q = pts[3]
                p.beam([q + UP * .12 + X * .02, q - UP * .12 - X * .07], .115, .03, 'Char', 'r', up=Z)
                rebar(p, q, -UP + X * .4, 3, .4, 'wk', mat='SteelHeat')
        for i in range(5):
            x = -2 + i
            a = math.degrees(math.atan2(y(x + .45) - y(x - .45), .9))
            c = V((x, y(x) - .02, 0))
            ax = frame(90, a, 0)
            ax = (Z, unit(V((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))), unit(V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))))
            width = W_ - .04
            off = ZERO
            if k == 1:
                if i == 3:
                    c += Z * .02
                    ax = frame(90, a + 6, 0)
                    ax = (ax[0], ax[1], ax[2])
                if i == 2:
                    # the split plate: two shards with a dark gap and torn lips
                    for side, o in ((-1, -.27), (1, .27)):
                        A = (Z, unit(V((-side * .17, 1, 0))), unit(V((1, side * .17, 0))))
                        q = V((o, y(o) - .03 - .03, side * .05))
                        p.box(q, (width * (.92 if side < 0 else .6), .035, .38), 'SteelHeat', ax=A, cham=.01)
                        for j in range(4):
                            e = q - V((o * .8, 0, 0)) + Z * (j - 1.5) * .32
                            p.beam([e, e + V((-side * .1, -.14, .03))], .12, .015, 'SteelHeat', 'r')
                    continue
            if k == 2:
                if i in (2, 3):
                    hinge = V((x, y(x) - .05, -hw * .75))
                    hd = unit(V((.1 * (i - 2.5), -1, .22 + .2 * (i - 2))))
                    h = .85 if i == 2 else 1.15
                    A = (hd, unit(hd.cross(X)), unit(X + Z * .1))
                    p.box(hinge + hd * h / 2, (h, .035, .8), 'SteelHeat' if i == 2 else 'Steel', ax=A, cham=.01)
                    for j in range(3):
                        p.box(hinge + hd * (.2 + .3 * j) + A[1] * .025, (.04, .025, .7), 'SteelRust', ax=A)
                    p.box(hinge + V((0, .04, -.07)), (.45, .03, .9), mp, ax=(Z, UP, X), cham=.01)
                    continue
                if i in (1, 4):
                    ax = (unit(Z - UP * .22), unit(UP + Z * .22), X)
            p.box(c + off, (width, .035, .96), mp, ax=ax, cham=.01)
            for j in (-.28, 0, .28):
                p.box(c + ax[2] * j + ax[1] * .025, (width - .2, .022, .04), 'SteelRust', ax=ax)
            p.bolts([c + ax[2] * u * .4 + ax[0] * v * (hw - .09) + ax[1] * .017 for u in (-1, 1) for v in (-1, 1)], ax[1], .02, .014)
        for x in (-2.2, -1.1, 0, 1.1, 2.2):
            if k == 2 and abs(x) < .5:
                continue
            p.beam([V((x, y(x) - .16, -hw)), V((x, y(x, hw) - .16, hw))], .07, .1, m, 'c')
        if k == 0:
            for a, b in ((-2.4, 0), (0, 2.4)):
                p.beam([V((a, -.22, -hw)), V((b, -.22, hw))], .06, .06, m, 'l')
                p.beam([V((a, -.22, hw)), V((b, -.22, -hw))], .06, .06, m, 'l')
        else:
            p.beam([V((-2.4, -.22, -hw)), V((-1.4, -.3, -.1)), V((-1.1, -.75 - .3 * k, .15))], .06, .06, m, 'l')
            p.beam([V((2.4, -.22, hw)), V((1.6, -.35, .2)), V((1.5, -.6 - .2 * k, 0))], .06, .06, m, 'l')
        for s in (-1, 1):
            z = s * (hw + .07)
            P = lambda x, h: V((x, y(x, z) + h, z))
            if k == 2 and s < 0:
                for a, sg in ((-2.45, 1), (2.45, -1)):
                    p.beam([P(a, 0), P(a, .92)], .05, .05, m, 'l')
                    p.tube([P(a, .92), P(a + sg * .9, .75) - Z * .2, P(a + sg * 1.2, -.2) - Z * .4], .032, m, sides=6)
                continue
            if k == 0:
                railing(p, None, [P(-2.45, 0), P(0, 0), P(2.45, 0)], m, key=('sp', s), hit=False)
            elif s < 0:
                for a, b in ((-2.45, -1.2), (-1.2, 0), (0, 1.2), (1.2, 2.45)):
                    drop = lambda x: .3 * k * (1 - abs(x) / 2.5)
                    tilt = lambda x: Z * -.28 * k * (1 - abs(x) / 2.5)
                    p.tube([P(a, .92 - drop(a)) + tilt(a), P(b, .92 - drop(b)) + tilt(b)], .032, m, sides=6)
                    if not (k == 2 and a == 0):
                        p.beam([P(a, 0), P(a, .92 - drop(a)) + tilt(a)], .05, .05, m, 'l')
            else:
                for a, sg in ((-2.45, 1), (2.45, -1)):
                    p.beam([P(a, 0), P(a, .92)], .05, .05, m, 'l')
                    if k == 1:
                        p.tube([P(a, .92), P(a + sg * 1.2, .7) + Z * .15, P(a + sg * 2.1, .1) + Z * .4], .032, m, sides=6)
                    else:
                        p.tube([P(a, .92), P(a + sg * .5, .5) + Z * .1, P(a + sg * .7, -.8) + Z * .3], .032, m, sides=6)
        if k:
            cable(p, catmull([V((-2.4, -.15, -.6)), V((-1.2, -.7 - .2 * k, -.65)), V((-.4, -1.0 - .6 * k, -.6))], 3), .022)
            cable(p, catmull([V((2.4, -.15, .5)), V((1.4, -.6, .6)), V((.9, -.9 - .7 * k, .62))], 3), .018)
        out[state] = p
    f = Part('Fallen', seed=hz['id'] + 'fallen')
    cols = Part('COL_Fallen', col=True)
    for i, (x, z, yaw, ln) in enumerate(((-1.5, -.1, 92, 2.0), (.5, .15, 84, 1.9), (1.8, -.3, 101, 1.0))):
        g = ctx.g(x, z)
        A = frame(yaw, (4, -3, 2)[i], (3, -5, 6)[i])
        c = V((x, g + .06, z))
        for s in (-1, 1):
            f.beam([c + A[0] * s * .6 - A[2] * ln / 2, c + A[0] * s * .65 + A[1] * .04, c + A[0] * s * .6 + A[2] * ln / 2], .1, .16, m, 'c', up=A[1])
        for j in range(max(1, int(ln / .7))):
            q = c + A[2] * (j * .7 - ln / 2 + .35) + A[1] * .04
            f.box(q, (1.2 - .2 * (j % 2), .035, .6), mp, ax=frame(yaw + 5 * (j - 1), 3 * j, (-1) ** j * 5), cham=.01)
        cbox(cols, c - UP * .02, (1.2, .18, ln * .85), ax=frame(yaw))
    f.tube([ctx.on(-2.2, 1.0, .05), ctx.on(-.6, .9, .14), ctx.on(.7, 1.15, .05)], .032, m, sides=6)
    f.tube([ctx.on(.2, -1.0, .04), ctx.on(1.9, -.8, .06)], .03, m, sides=6)
    for i in range(10):
        f.chunk(ctx.on(math.sin(i * 2.4) * 2, math.cos(i * 1.7) * .9, .04), (.1, .05, .08), 'Rubble' if i % 3 else 'Char', i)
    out['Fallen'] = f
    c = Part('COL_Span', col=True)
    c.box((0, -.07, 0), (L_, .14, W_ + .08), None)
    out['COL_Span'] = c
    out['COL_Fallen'] = cols
    return out


def slab_outline(sx, sz, key, bite=.18):
    R = rng('slab', key)
    pts = []
    corners = [(-sx / 2, -sz / 2), (sx / 2, -sz / 2), (sx / 2, sz / 2), (-sx / 2, sz / 2)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        n = int(math.dist(a, b) / .5)
        dx, dz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        L = math.hypot(dx, dz)
        for j in range(n):
            d = R.uniform(0, bite)
            pts.append((a[0] + dx * j - dz / L * d, a[1] + dz * j + dx / L * d))
    return pts


def split_outline(outline, key):
    """Cut a slab outline along a jagged line x = about 0."""
    sx = [x for x, _ in outline]
    zs = [z for _, z in outline]
    z0, z1 = min(zs), max(zs)
    cut = [(.16 * nz((i * .9, key, 1), 1.0) + .05, lerp(z0, z1, i / 6)) for i in range(7)]
    left = [p for p in outline if p[0] < -.15]
    right = [p for p in outline if p[0] > .25]
    o = lambda pts, cx: sorted(pts, key=lambda q: math.atan2(q[1], q[0] - cx))
    return o(left + cut, min(sx) / 2), o(right + cut, max(sx) / 2)


def overhead(ctx, hz):
    sx, sz = hz['size']
    hid = hz['id']
    kind = dict(c_roof='roof', b_rib='rib', b_lip='lip')[hid]
    m = ctx.steel(key=17.0)
    skin = dict(roof='Concrete', rib='Concrete', lip='Concrete')[kind]
    out = {}
    key = dict(c_roof=1.0, b_rib=2.0, b_lip=3.0)[hid]
    hang = HANG[hid]
    lip_bend = .16 if kind == 'lip' else 0.0

    for k, state in enumerate(('Sound', 'Weak', 'Failing')):
        p = Part(state, seed=hid + state)
        A0 = (X, UP, Z)
        ol = slab_outline(sx, sz, key, .2 if kind != 'rib' else .12)
        if k == 0:
            parts = [(ol, ZERO, frame(0, 2 if kind == 'lip' else 0, 0))]
        elif k == 1:
            l, r = split_outline(ol, key)
            parts = [(l, V((0, -.05, 0)), frame(0, 0, -11)), (r, V((.07, -.1, 0)), frame(0, 0, 10))]
        else:
            l, r = split_outline(ol, key)
            parts = [(l, V((0, 0, .0)), frame(0, 5, -8)), (r, V((.05, -.55, -.1)), frame(8, 6, -33))]
        Ts = []
        for idx, (poly, shift, A) in enumerate(parts):
            xs = [q[0] for q in poly]
            hinge = 0.0 if len(parts) == 1 else (min(xs) if idx == 0 else (max(xs) if k == 1 else min(xs)))
            h = V((hinge, 0, 0))
            T = lambda q, shift=shift, A=A, h=h: h + shift + A[0] * (q.x - h.x) + A[1] * q.y + A[2] * q.z
            Ts.append((T, poly, A))
            th = .2 if kind == 'roof' else .28
            p.prism([(b, a - h.x) for a, b in poly], h + shift, A[2], A[0], th, skin, edge='Rubble', rough=.12)
            x0, x1 = min(xs) + .12, max(xs) - .12
            if kind == 'rib':
                for x in ((x0 + .1, 0, x1 - .1) if len(parts) == 1 else ((x0 + .08, x1 - .08))):
                    pts = [T(V((x, -.12 - .34 * abs(i / 4 - 1) ** 1.8, lerp(-sz / 2, sz / 2, i / 8)))) for i in range(9)]
                    p.beam(pts, .2, .34, 'Concrete', 'r', up=A[1])
                    for q0 in (pts[0], pts[-1]):
                        rebar(p, q0, (q0 - pts[4]) * .5 - A[1] * .3, 3, .5, (k, idx, q0.x), spread=.08)
                    for i in (1, 3, 5):
                        rebar(p, pts[i] - A[1] * .16, A[2] - A[1] * .2, 2, .4, (k, idx, i), spread=.08)
            else:
                for z in (-sz * .32, 0, sz * .32):
                    p.beam([T(V((x0, -.1, z))), T(V(((x0 + x1) / 2, -.11 - .03 * k, z))), T(V((x1, -.1, z)))], .09, .18, m, 'c', up=A[1])
            if kind == 'lip':
                for z in (-sz / 2 + .2,):
                    p.beam([T(V((x0, .33, z))), T(V((x1, .34 - lip_bend, z)))], .2, .22, 'Concrete', 'r', up=A[1])
            ash_cap(p, [T(V((x0 + .1, th + .004, -sz * .2))), T(V((x1 - .1, th + .004, -sz * .15)))], .4, .07, idx)
            n = 4
            for j in range(n):
                z = lerp(-sz / 2 + .2, sz / 2 - .2, (j + .5) / n)
                rebar(p, T(V((x1 if idx == 0 else x0, .1, z))), A[0] * (1 if idx == 0 else -1) - UP * .2 * k, 2,
                      (.16, .5, .9)[k], (k, idx, j), spread=.1, r=.014)
        for j, (hx, hz_, hy) in enumerate(hang):
            idx = 0 if len(Ts) == 1 or hx < 0 else 1
            T, poly, A = Ts[idx]
            lo = T(V((clamp(hx, -sx / 2 + .2, sx / 2 - .2), .2, clamp(hz_, -sz / 2 + .2, sz / 2 - .2))))
            hi = V((hx, hy, hz_))
            if k == 0:
                p.beam([lo, hi], .085, .085, m, 'l')
                p.box(lo, (.2, .05, .2), 'Steel')
                p.bolts([lo + UP * .03 + X * .06, lo + UP * .03 - X * .06], UP, .025, .03, frustum=True)
            elif k == 1 and j != 1:
                p.beam([lo, (lo + hi) / 2 + V((.09 * (j - 1.5), 0, .06)), hi], .06, .06, m, 'l')
            elif k == 2 and j in (0, 2):
                p.beam([lo, (lo + hi) / 2 + Z * .12, hi], .05, .05, 'SteelHeat', 'l')
            else:
                p.beam([hi, hi - UP * .4 + X * .08, hi - UP * .65 + X * .25], .055, .055, 'SteelHeat', 'l')
                rebar(p, lo, UP + X * .3, 3, .5, (k, j))
        if k == 0:
            p.beam([V((-sx / 2 + .25, .26, -sz / 2 + .25)), V((sx / 2 - .25, .29, sz / 2 - .25))], .07, .07, m, 'l')
            p.beam([V((-sx / 2 + .25, .27, sz / 2 - .25)), V((sx / 2 - .25, .27, -sz / 2 + .25))], .07, .07, m, 'l')
        if k == 1:
            # a black crack and rubble on the fold
            for j in range(6):
                q = V((.06 + .12 * nz((j, key, 2), .9), -.36 if kind != 'rib' else -.45, lerp(-sz / 2 + .2, sz / 2 - .2, j / 5)))
                p.chunk(q + UP * .08, (.11, .1, .14), 'Char', j)
                rebar(p, q + UP * .12, -UP + X * .2, 1, .25, j)
        if k == 2:
            T, poly, A = Ts[1]
            xs = [q[0] for q in poly]
            for j in range(9):
                z = lerp(-sz / 2 + .1, sz / 2 - .1, j / 8)
                q = T(V((max(xs) - .42, .06, z)))
                L = .55 + .65 * abs(nz((j, key, 5), .7))
                p.tube([q, q - UP * L * .45 + X * .12, q - UP * L + X * .06 * math.sin(j)], .016, 'SteelRust', sides=4)
                if j % 3 == 1:
                    p.chunk(q - UP * L * .8 + X * lerp(.12, .06 * math.sin(j), .64), (.14, .16, .12), 'Rubble', j)
            a, b = Ts[0][0](V((-.15, .1, 0))), T(V((.3, .1, 0)))
            for j in range(5):
                o = Z * (j - 2) * sz * .18
                p.tube([a + o, (a + b) / 2 + o - UP * .25, b + o], .016, 'SteelRust', sides=4)
        out[state] = p
    f = Part('Fallen', seed=hid + 'fallen')
    cols = Part('COL_Fallen', col=True)
    R = rng(hid, 'fallen')
    for i, (fx, fz, w, d) in enumerate(((-.24, -.12, .5, .6), (.26, .2, .42, .5), (.2, -.32, .3, .28), (-.22, .33, .32, .26))):
        x, z = fx * sx, fz * sz
        w, d = w * sx, d * sz
        A = frame(R.uniform(-18, 18), R.uniform(-4, 4), R.uniform(-5, 5))
        c = ctx.on(x, z, .02)
        ol = [(b, a) for a, b in slab_outline(w, d, key * 7 + i, .12)]
        f.prism(ol, c, A[2], A[0], .14, skin, edge='Rubble', rough=.08)
        cbox(cols, c + UP * .06, (w * .75, .14, d * .75), ax=frame(0))
    for i in range(18):
        s = R.uniform(.07, .17)
        f.chunk(ctx.on(R.uniform(-.5, .5) * sx, R.uniform(-.5, .5) * sz, s * .25), (s * 1.3, s * .5, s), 'Rubble' if i % 4 else 'Char', i)
    for i in range(5):
        rebar(f, ctx.on(R.uniform(-.4, .4) * sx, R.uniform(-.4, .4) * sz, .05), V((R.uniform(-1, 1), .2, R.uniform(-1, 1))), 3, .7, i)
    f.beam([ctx.on(-.4 * sx, .1, .1), ctx.on(0, .2, .2), ctx.on(.4 * sx, .05, .1)], .09, .15, m, 'c')
    out['Fallen'] = f
    c = Part('COL_Slab', col=True)
    c.box((0, .1, 0), (sx, .22, sz), None)
    out['COL_Slab'] = c
    out['COL_Fallen'] = cols
    return out
