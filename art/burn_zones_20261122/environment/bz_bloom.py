"""The Bloomworks: cooling tower, vat hall, burst vat, tank row, catwalk, scavenger camp, warning post."""
from bz_kit import *
import bz_shared

# ------------------------------------------------------------------ cooling tower
SPLIT = math.atan2(-1.0, -.42)      # the gap faces the north cut
TX, TZ = 4.05, 3.55


def tw_k(h):
    if h < 12.2:
        return .67 + .36 * ((12.2 - h) / 9.8) ** 1.7
    return .67 + .11 * ((h - 12.2) / 5.0) ** 2


def wrap_a(a):
    return (a + math.pi) % TAU - math.pi


def tower_p(a, h, out=0.0):
    k = tw_k(h)
    ca, sa = math.cos(a), math.sin(a)
    o = V((ca * TZ, 0, sa * TX)).normalized()
    q = V((ca * TX * k, h, sa * TZ * k)) + o * out
    q += o * .12 * fbm((ca * 1.3, h * .3, sa * 1.3), 1.0, 2, 3)
    up = max(0.0, h - 7.5)
    q += V((.25, 0, -1)) * .022 * up ** 1.6                   # the whole shell slumps toward the cut
    da = wrap_a(a - SPLIT)
    near = math.exp(-((abs(da) - .75) / .55) ** 2) * ss(6.0, 15.0, h)
    q += o * near * (1.25 if da > 0 else .7)                  # the torn petals lean out
    q.y -= near * (1.1 if da > 0 else .4)
    return q


def tower_top(a):
    da = wrap_a(a - SPLIT)
    return (17.2 - 5.2 * math.exp(-((da + 1.25) / .75) ** 2) - 2.0 * math.exp(-((da - 2.3) / .5) ** 2)
            + .9 * fbm((math.cos(a) * 2, math.sin(a) * 2, 1), 1.3, 3))


def tower_keep(a, h):
    da = wrap_a(a - SPLIT)
    w = .10 + .62 * ss(3.2, 16.0, h) ** 1.2 + .13 * fbm((h * .8, 2.0, 0.0), 1.3, 3) + .04 * nz((h * 3, da > 0, 1), 1.0)
    d = (abs(da) - w) * 2.6
    hole = min(((h - hc) / rh) ** 2 + (wrap_a(a - ac) / ra) ** 2 - 1 + 1.3 * fbm((h * 1.3, a * 4, 3), 1.2, 3)
               for hc, ac, rh, ra in ((9.2, SPLIT + 1.7, 1.9, .22), (5.2, SPLIT - 1.9, .9, .16)))
    return min(d, tower_top(a) - h, hole)


def cooling_tower(p, C, ctx):
    m = ctx.steel(key=21.0)
    p.el('shell')
    h0, h1 = 2.5, 17.9
    cm = ctx.sooted('Concrete', bias=-.1)

    def F(u, v):
        return tower_p(-u * TAU, lerp(h0, h1, v))

    def edge(c, n):
        a = math.atan2(c.z / TZ, c.x / TX)
        da = wrap_a(a - SPLIT)
        if 0 < da < 1.6 and c.y > 3.5:
            return 'HotMetal' if nz(c, 1.7) > -.05 else 'Ember'
        return 'Rubble'

    p.shell(64, 32, F, .22, cm, back='Char', edge=edge, keep=lambda u, v: tower_keep(-u * TAU, lerp(h0, h1, v)), wrap=True, smooth=True)
    # meridian ribs
    if p.d1:
        for i in range(20 if p.d0 else 10):
            a = i / (20 if p.d0 else 10) * TAU
            run = []
            for j in range(16):
                h = lerp(2.6, 17.2, j / 15)
                if tower_keep(a, h) > .12:
                    run.append(h)
                else:
                    if len(run) > 1:
                        pts = [tower_p(a, q, .05) for q in run]
                        p.beam(pts, .12, .16, cm, 'r', up=pts[0].cross(UP))
                    run = []
            if len(run) > 1:
                pts = [tower_p(a, q, .05) for q in run]
                p.beam(pts, .12, .16, cm, 'r', up=pts[0].cross(UP))
    # bottom ring beam and torn bands
    for k, (h, w, hh) in enumerate(((2.6, .4, .45), (6.0, .1, .16), (11.0, .1, .16))):
        p.el('ring', k)
        run = []
        n = 30 if p.d0 else 18 if p.d1 else 10
        for i in range(n + 1):
            a = i / n * TAU + SPLIT
            if tower_keep(a, max(h, 2.9)) > .05:
                run.append(a)
            if len(run) > 1 and (tower_keep(a, max(h, 2.9)) <= .05 or i == n):
                pts = [tower_p(b, h, .06) for b in run]
                p.sweep(pts, sec_rect(w, hh), 'Concrete' if k == 0 else m)
                if p.d0:
                    for e, s in ((0, -1), (-1, 1)):
                        d = unit(pts[e] - pts[1 if e == 0 else -2])
                        rebar(p, pts[e], d, 4 if k == 0 else 1, .6, (k, e))
                run = []
            elif tower_keep(a, max(h, 2.9)) <= .05:
                run = []
    # rebar out of the break
    p.el('rebar')
    for side in (-1, 1):
        for j in range(22):
            h = 3.2 + j * .62
            a = SPLIT
            for s in range(1, 70):
                a = SPLIT + side * s * .025
                if tower_keep(a, h) > .02:
                    break
            else:
                continue
            q = tower_p(a, h, -.1)
            t = unit(tower_p(a - side * .05, h, -.1) - q)
            if p.d0:
                rebar(p, q, t + V((0, -.2, 0)), 3, .7 + .5 * abs(nz((h, side, 1))), j * side, spread=.14)
            if p.d0 and j in (6, 12, 15):
                e = q + t * (1.5 + .4 * side)
                cable(p, [q, q.lerp(e, .5) - UP * .35, e - UP * 1.2, e - UP * 1.9 + t * .1], .014, 'SteelRust', 4)
    for i in range(24 if p.d0 else 0):
        a = i / 24 * TAU
        h = tower_top(a) - .1
        if tower_keep(a, h - .3) > .12 and tower_keep(a + .04, h - .3) > .05 and tower_keep(a - .04, h - .3) > .05:
            rebar(p, tower_p(a, h - .2, -.1), UP + V((math.cos(a), 0, math.sin(a))) * .3, 2, .8, i)

    # raker columns standing in the basin
    p.el('legs')
    n = 14
    for i in range(n):
        a = i / n * TAU
        b = tower_p(a, 2.4)
        q = V((b.x * 1.06, 0, b.z * 1.06))
        q.x, q.z = clamp(q.x, -4.35, 4.35), clamp(q.z, -3.8, 3.8)
        q.y = ctx.g(q.x, q.z) - .6
        for s in (-1, 1):
            if (i, s) in ((3, 1), (10, -1)):
                t = q.lerp(tower_p(a + s * TAU / n / 2, 2.55), .4)
                p.beam([q, t], .26, .24, 'Concrete', 'r')
                rebar(p, t, t - q, 3, .6, i)
                continue
            t = tower_p(a + s * TAU / n / 2, 2.62)
            p.beam([q, q.lerp(t, .55) + V((nz(q), 0, nz(q, 1, 3))) * .06, t], .24, .22, 'Concrete', 'r')
            if p.d0 and (i * 3 + s) % 4 == 0:
                c = q.lerp(t, .6)
                rebar(p, c, (t - q), 3, .5, (i, s), spread=.05)
                p.chunk(c, (.15, .18, .15), 'Rubble', (i, s))
    # basin kerb and collider
    cn = 14
    for i in range(cn):
        a, b = i / cn * TAU, (i + 1) / cn * TAU
        A, B = [V((math.cos(t) * 4.3, 0, math.sin(t) * 3.75)) for t in (a, b)]
        ga, gb = ctx.g(A.x, A.z), ctx.g(B.x, B.z)
        A.y, B.y = ga - .05, gb - .05
        if i not in (4, 9):
            p.beam([A - UP * .1, B - UP * .1], .3, .75, 'Concrete', 'r')
        d = B - A
        cbox(C, (A + B) / 2 + UP * 1.5, (.34, 3.2, d.length + .1), ax=(unit(UP.cross(d)), UP, unit(V((d.x, 0, d.z)))))
    # what fell in: baffles, packing, shell slabs
    p.el('fill')
    rubble(p, ctx, -.6, -.4, 2.6, 2.2, 1.1, 34, 'tw')
    for i in range(9):
        r = p.el('baffle', i)
        a = r.uniform(0, TAU)
        c = ctx.on(math.cos(a) * r.uniform(.4, 2.6), math.sin(a) * r.uniform(.4, 2.2), r.uniform(.7, 1.8))
        d = V((r.uniform(-1, 1), r.uniform(.2, .9), r.uniform(-1, 1)))
        o_ = unit(V((d.x, 0, d.z)), X)
        lo = ctx.on(clamp(c.x - o_.x, -3.2, 3.2), clamp(c.z - o_.z, -2.8, 2.8), -.05)
        hi = lo + o_ * 1.5 + UP * (.5 + d.y)
        p.beam([lo, lo.lerp(hi, .5), hi], .12, .25, 'Concrete' if i % 3 else m, 'r', roll=[0, 8, 20])
    for i in range(4):
        r = p.el('slab', i)
        a = SPLIT + (i - 1.4) * .42
        c = ctx.on(math.cos(a) * 3.3, math.sin(a) * 2.9, .18)
        rubble(p, ctx, c.x, c.z, .7, .55, .3, 4, ('seat', i), bar=False)
        ax = frame(math.degrees(math.atan2(math.cos(a), math.sin(a))) + r.uniform(-15, 15), r.uniform(20, 50), r.uniform(-20, 20))
        p.prism([(-.8, -.6), (-.1, -.75), (.75, -.5), (.6, .2), (.85, .6), (0, .72), (-.65, .4), (-.9, 0)], c, ax[2], ax[0], .2, 'Concrete',
                edge='Rubble', rough=.12)
    # the ledge the cracked lip hangs from
    p.el('ledge')
    hz = next(h for h in ctx.z['hazards'] if h['id'] == 'b_lip')
    ly = hz['ground'] + hz['y'] - ctx.base
    lx, lz = hz['at'][0] - ctx.at[0], hz['at'][1] - ctx.at[1]
    def jamb(h, side):
        for k in range(1, 120):
            a = SPLIT + side * k * .02
            if tower_keep(a, h) > .1 and tower_keep(a + side * .1, h) > .05:
                return tower_p(a + side * .08, h, -.1)
        return tower_p(SPLIT + side * .8, h, -.1)

    chords = []
    by = ly + 1.6
    for h in (by, by - 1.9):        # chords bolted across the split, jamb to jamb
        j0, j1 = jamb(h, -1), jamb(h, 1)
        if j0.x > j1.x:
            j0, j1 = j1, j0
        ex = unit(j1 - j0)
        ln = [j0 - ex * .25, j0, (j0 + j1) / 2 + V((0, -.03, -.05)), j1, j1 + ex * .25]
        p.beam(ln, .16, .26, m, 'i')
        chords.append(ln)
    ends = []
    for i, dx in enumerate((-1.5, 0, 1.5)):
        f = lerp(.12, .88, i / 2)
        r0, r1 = polyline_at(chords[0], f), polyline_at(chords[1], f)
        t = V((lx + dx, by, lz + .2))
        r0 = r0 + (r0 - t).normalized() * .3         # runs back into the shell
        p.beam([r0, r0.lerp(t, .5) + UP * .03, t], .16, .26, m, 'i')
        q = r0.lerp(t, .62)
        p.beam([r1, r1.lerp(q, .5) + X * .03, q], .09, .1, m, 'l')
        rebar(p, t, t - r0, 3, .5, i, spread=.045)
        ends.append((r0, t))
    for i, side in ((0, -1), (2, 1)):      # tension rods back up to the shell
        e = ends[i][1].lerp(ends[i][0], .15)
        j = jamb(by + 2.3, side)
        if j.x > (ends[0][1].x + ends[2][1].x) / 2 and i == 0 or j.x < (ends[0][1].x + ends[2][1].x) / 2 and i == 2:
            j = jamb(by + 2.3, -side)
        p.tube([j + (j - e).normalized() * .2, j.lerp(e, .5) - UP * .05, e], .04, m, sides=6)
        if p.d0:
            p.box(e + UP * .13, (.22, .06, .22), 'SteelRust')
    for i in (0, 2):                # raking struts from low on the shell carry the outer cantilevers
        r0, t = ends[i]
        side = -1 if i == 0 else 1
        foot = jamb(by - 4.0, side)
        o = unit(V((foot.x, 0, foot.z)))
        foot = foot + o * .12
        top_ = r0.lerp(t, .72) - UP * .14
        p.beam([foot, foot.lerp(top_, .5) + o * .05, top_], .18, .22, m, 'i')
        p.box(foot, (.42, .5, .06), 'Steel', ax=along(foot - o, foot + o, hint=UP), cham=.01)
        if p.d0:
            for a_, b_ in ((-.14, -.18), (.14, -.18), (-.14, .18), (.14, .18)):
                A_ = along(foot - o, foot + o, hint=UP)
                p.bolts([foot + A_[0] * a_ + A_[1] * b_ + o * .03], o, .025, .03, 'SteelRust', frustum=True)
        gusset(p, top_ + UP * .1, (r0 - t).normalized() * .45, -UP * .3, .02, m)
        for k_ in range(1, 4):      # lacing to the chord, so the pair reads as one frame
            q = foot.lerp(top_, k_ / 4)
            if p.d1:
                p.beam([q, polyline_at(chords[1], .12 if i == 0 else .88)], .06, .06, m, 'l') if k_ == 3 else None
    for dz in (.5, 1.1):            # cross members the cracked lip hangs from
        p.beam([V((lx - 1.95, ly + 1.45, lz + dz)), V((lx + 1.95, ly + 1.45, lz + dz))], .1, .16, m, 'c')
    p.prism([(-2.0, .55), (-.6, .7), (.5, .6), (1.9, .75), (2.0, 1.2), (1.6, 2.2), (.2, 2.5), (-1.5, 2.1), (-1.8, 1.1)],
            V((lx, ly + 1.895, lz)), X, Z, .18, 'Concrete', edge='Rubble', rough=.12)
    for i in range(9):      # torn mesh hangs from the cross member
        q = V((lx - 1.8 + i * .44, ly + 1.43, lz + .5))
        if p.d1:
            p.tube([q, q - UP * .3 - Z * .1 + X * .05 * nz(q, 2), q - UP * (.45 + .3 * abs(nz(q, 1.1))) - Z * .3], .018, 'SteelRust', sides=4)
    # dead riser and ladder on the dark side
    p.el('riser')
    a = SPLIT + math.pi * .85
    pts = [tower_p(a, h, .32) for h in (2.6, 5, 7.5, 10, 12.4, 13.2)]
    b = ctx.on(clamp(pts[0].x * 1.1, -4.3, 4.3), clamp(pts[0].z * 1.1, -3.8, 3.8), -.2)
    pipe(p, [b] + pts + [tower_p(a, 13.4, -.4)], .2, m, joints=(2, 4))
    for i, (h, a2) in enumerate(((4.2, SPLIT + .5), (8.0, SPLIT - 1.0), (6.5, SPLIT + 2.0), (11, SPLIT + 2.8), (5.0, SPLIT - 2.6), (10, SPLIT - .95))):
        p.decal_on(('soot', 'streak', 'crack')[i % 3], lambda u, v, h=h, a2=a2: tower_p(a2 + (.5 - u) * .75, h + v * 3.2, .03), 6, 5, off=.03)
    p.decal_on('works', lambda u, v: tower_p(SPLIT + 2.75 + (.5 - u) * .8, 7.2 + v * 1.7, .04), 6, 4, off=.025)
    for i, (x, z) in enumerate(((-3.7, 2.6), (3.6, 2.7), (4.2, -1.6))):
        p.drift((x, 0, z), 1.0, .6, .14, 'Sand' if i else 'Ash', ctx.g, yaw=20 * i, key=i)


# ------------------------------------------------------------------ vat hall
def bloom_mat(centre, glass=2.6, crust=5.5):
    def pick(c, n):
        d = math.hypot(c.x - centre[0], c.z - centre[1]) + nz(c, 1.1) * 1.3
        return 'BloomGlass' if d < glass else 'BloomCrust' if d < crust or nz(c, 2.0, 4) > .1 else 'Slag'

    return pick


def arch(za, zb, y0, rise, i, x):
    dip = (.2, .5, .6, .45, .9)[i]
    pts = []
    for k in range(17):
        u = k / 16
        z = lerp(za, zb, u)
        s = math.sin(u * math.pi)
        pts.append(V((x + .16 * math.sin(u * TAU) * (1 if i % 2 else -1) + .15 * s * (i - 2) * .4,
                      y0 + rise * s ** .8 - dip * math.exp(-((u - (.38 if i % 2 else .6)) / .14) ** 2), z)))
    return pts


def vat_hall(p, C, ctx):
    m = ctx.steel(key=23.0)
    mi = ctx.steel(paint=False, key=24.0)
    bm = bloom_mat((0, 2.8))
    arches = {}
    for i, x in enumerate((-7.5, -5.2, -1.95, 2.4, 7.35)):
        p.el('bent', i)
        y0 = (4.6, 5.0, 5.3, 4.9, 4.2)[i]
        for s in (-1, 1):
            z = s * 6.1
            g = ctx.g(x, z)
            if i == 4 and s < 0:
                h = 2.2
            elif i == 2 and s < 0:
                h = 3.4
            else:
                h = y0
            if h < y0:
                h += g      # a broken stub stands this tall over its own ground
            b, t = V((x, g - .6, z)), V((x + .06 * s, h, z - s * .08))
            A = along(b, t, hint=X)
            p.beam([b, b.lerp(t, .5) + X * .03 * s, t], .5, .46, 'Concrete', 'r', up=X)
            cseg(C, V((x, g - .2, z)), t, .52, .48, hint=X)
            if p.d1:
                p.box((x, g + .25, z), (.72, .6, .66), 'Concrete', ax=frame(3 * s + i), cham=.06)
            p.chunk(t - UP * .1, (.3, .16, .28), 'Rubble', (i, s))
            rebar(p, t, UP - Z * s * .2, 5, .7, (i, s), spread=.15)
            q = b.lerp(t, .62)
            rebar(p, q - Z * s * .2, UP - Z * s * .15, 3, .6, (i, s, 2), spread=.1)
            if p.d0:
                p.chunk(q - Z * s * .22, (.16, .3, .1), 'Rubble', (i, s, 3))
        pts = arch(-5.95, 5.95, y0, (3.9, 3.8, 3.4, 3.5, 3.0)[i], i, x)
        pts = [q + V((nz(q, .8, 2) * .1, nz(q, .7, 5) * .16, 0)) if 0 < k_ < 16 else q for k_, q in enumerate(pts)]
        arches[i] = pts
        if i == 2:
            segs = [pts[7:]]
        elif i == 4:
            segs = [pts[9:]]
        elif i == 3:
            segs = [pts[:8], pts[10:]]
        else:
            segs = [pts]
        for seg in segs:
            p.beam(seg, .26, .48, m, 'i')
            if i in (0, 1, 3) and len(seg) > 4 and p.d1:
                lo = []
                for k in range(len(seg)):
                    t = unit(seg[min(k + 1, len(seg) - 1)] - seg[max(k - 1, 0)])
                    down = t.cross(X) if t.cross(X).y < 0 else -t.cross(X)
                    lo.append(seg[k] + down * (.35 + .4 * math.sin(math.pi * k / (len(seg) - 1))) + X * .06 * nz(seg[k], 1.2))
                gap = (9, 5, 99)[(0, 1, 3).index(i)]
                for part in (lo[1:gap], lo[gap + 1:-1]):
                    if len(part) > 1:
                        p.beam(part, .1, .12, m, 'c')
                        if p.d0:
                            rebar(p, part[-1], unit(part[-1] - part[-2]) - UP * .3, 2, .35, ('ch', i, len(part)), spread=.025)
                for k in range(1, len(seg) - 2):
                    if k in (gap - 1, gap):
                        continue
                    a_, b_ = (seg[k], lo[k + 1]) if k % 2 else (lo[k], seg[k + 1])
                    p.beam([a_, b_], .055, .055, m, 'l')
            if p.d0:
                ash_cap(p, [q + UP * .245 for q in seg[2:-2]], .2, .04, i)
                for q0, q1 in zip(seg[1::2], seg[2::2]):
                    d = unit(q1 - q0)
                    u = d.cross(X)
                    p.box(q0, (.23, .4, .016), m, ax=(X, unit(d.cross(X)) if u.y > 0 else -unit(u), d))
            for e, o in ((seg[0], seg[1]), (seg[-1], seg[-2])):
                if abs(abs(e.z) - 5.95) > .05:
                    d = unit(e - o)
                    p.beam([e - d * .05, e + d * .25 - UP * .05, e + d * .4 - UP * .25], .2, .03, 'SteelHeat', 'r')
                    rebar(p, e, d - UP * .3, 4, .7, (i, e.z))
                else:
                    p.box(e, (.5, .1, .5), m, cham=.02)
    p.el('ties')
    arches[2] = arches[2]
    for (i0, k0, i1, k1) in ((1, 7, 2, 7), (2, 8, 3, 10), (3, 11, 4, 11), (0, 5, 1, 5), (3, 6, 4, 10), (3, 10, 4, 9), (2, 7, 3, 7)):
        a_, b_ = arches[i0][k0], arches[i1][k1]       # ties: each broken rib is held by its neighbour
        p.beam([a_, (a_ + b_) / 2 - UP * .1, b_], .1, .16, m, 'c')
    o, tops = hang_local(ctx, 'b_rib')
    for k, x in enumerate((-1.6, 1.65)):               # carriers the cracked rib hangs from
        a_, b_ = V((o.x + x, o.y + 1.45, o.z - 1.55)), V((o.x + x, o.y + 1.45, o.z + 1.55))
        p.beam([a_, b_], .12, .16, m, 'i')
        for e in (a_, b_):
            t = along_z(arches[1 + k], e.z)
            p.beam([e, t], .09, .1, m, 'l', up=X)
            if p.d0:
                p.box(e + UP * .09, (.22, .03, .24), 'Steel')
    p.el('purlins')
    for k, (a, b) in ((2, (0, 1)), (4, (0, 1)), (5, (0, 1)), (13, (0, 2)), (14, (2, 4)), (3, (1, 1)), (12, (0, 1)), (14, (0, 2))):
        if a == b:
            q = arches[a][k]
            p.beam([q, q + X * .9 - UP * .25, q + X * 1.3 - UP * .75], .08, .15, m, 'c')
            continue
        A, B = arches[a][k] + UP * .3, arches[b][k] + UP * .3
        mid = (A + B) / 2 - UP * (.14 + .2 * abs(nz((k, a, b), .9)))
        p.beam([A - X * .2, A, mid, B, B + X * .15], .08, .16, m, 'c')
    for j, (k0, k1, torn) in enumerate(((1, 4, .6), (12, 15, .75))):
        lines = [arches[0][k0:k1 + 1], arches[1][k0:k1 + 1]]
        a, b, c = lines[0][0], lines[1][0], lines[0][-1]
        corrugated(p, a, b - a, c - a, (b - a).length, (c - a).length, key=60 + j, torn=torn, surf=on_lines(lines, .36))
        for ln in lines:
            p.beam([q + UP * .28 for q in ln], .09, .14, m, 'r')
    e0, e1 = arches[3][7], arches[3][5]
    corrugated(p, e0, e1 - e0, -UP, (e1 - e0).length, 2.0, key=63, torn=.6,
               surf=on_lines([[e0 + X * .12, e0 + V((.4, -1.8, .2))], [e1 + X * .12, e1 + V((.3, -1.9, .15))]]))

    # walls
    wall(p, C, ctx, (7.6, 6.3), (-7.6, 6.3), lambda s: 4.4 - 2.3 * math.exp(-((s - 4.5) / 1.4) ** 2) + 1.2 * math.exp(-((s - 12.5) / 1.5) ** 2),
         .34, holes=((1.6, 2.9, 1.5, 2.7), (8.3, 9.5, 1.6, 2.9), (11.2, 12.3, 1.5, 2.8)), key=31)
    wall(p, C, ctx, (-7.85, 6.2), (-7.85, 2.5), lambda s: 4.1 - .5 * s, .32, key=32)
    wall(p, C, ctx, (-7.85, -2.3), (-7.85, -6.2), lambda s: 1.5 + .62 * s, .32, holes=((2.0, 3.0, 1.2, 2.0),), key=33)
    wall(p, C, ctx, (7.75, 3.6), (7.75, 6.2), lambda s: 1.4 + .9 * s, .32, mat='Concrete', key=34, course=0)
    wall(p, C, ctx, (-7.6, -6.3), (-5.8, -6.3), lambda s: 2.6 - .9 * s, .32, key=35)
    wall(p, C, ctx, (4.6, -6.3), (7.2, -6.3), lambda s: .9 + .5 * s, .32, mat='Concrete', key=36, course=0)
    p.decal('works', V((.8, ctx.g(.8, 6.3) + 2.2, 6.3 - .175)), X * .8, UP * .42, off=.012)

    # feed mains overhead, broken toward the vat
    p.el('mains')
    a = [V((-7.4, 4.1, 5.5)), V((-5.2, 4.0, 5.5)), V((-3.0, 3.85, 5.45)), V((-.8, 4.1, 5.2)), V((-.5, 4.4, 4.6))]
    pipe(p, catmull(a, 3), .17, m, joints=(3, 6, 9), cap_mat='Char')
    b = [V((7.2, 3.6, 5.6)), V((4.4, 3.5, 5.6)), V((2.6, 3.4, 5.3)), V((1.9, 3.0, 4.6)), V((1.6, 2.5, 4.1))]
    pipe(p, catmull(b, 3), .14, m, joints=(3, 6), cap_mat='Char')
    valve(p, V((4.4, 3.5, 5.6)), X, .14, mi)
    pipe(p, [V((-7.6, 3.3, -5.6)), V((-5.2, 3.2, -5.6)), V((-3.6, 2.7, -5.7)), ctx.on(-2.9, -5.8, -.1)], .12, m, joints=(1, 2), collar='SteelRust')
    c_ = [V((-7.6, 3.3, -5.6)), V((-5.2, 3.2, -5.6)), V((-3.6, 2.7, -5.7))]
    for line, rr, sx in ((catmull(a, 3), .17, (-7.3, -5.2, -1.95)), (catmull(b, 3), .14, (7.2, 4.6, 2.4)), (c_, .12, (-7.5, -5.2))):
        for x in sx:        # brackets off the piers and the wall
            q = along_x(line, x)
            s_ = 1 if q.z > 0 else -1
            p.beam([V((x, q.y - rr - .04, q.z - s_ * (rr + .05))), V((x, q.y - rr - .04, s_ * 6.2))], .09, .12, m, 'c')
            if p.d1:
                p.beam([V((x, q.y - rr - .55, s_ * 6.0)), V((x, q.y - rr - .06, q.z))], .05, .06, m, 'l')
    loom(p, arches[0][12], arches[1][11], .7, 5, key='vh1')
    loom(p, arches[1][12] - UP * .2, arches[2][13], 1.1, 4, key='vh2')

    # dead process skids along the east and south
    for i, (x, z, yaw) in enumerate(((6.6, 1.4, 8), (5.9, 3.6, -12), (-4.2, -5.3, 95))):
        r = p.el('skid', i)
        g = ctx.g(x, z)
        A = frame(yaw)
        if not ctx.free(ctx.at[0] + x, ctx.at[1] + z, .7, boxes=False):
            continue
        c = V((x, g, z))
        p.box(c + UP * .12, (1.0, .24, 1.5), m, ax=A, cham=.03)
        drum(p, c + UP * .85 - A[2] * .2, .4, 1.15, mi if i else m, ax=UP + A[0] * .15 * (i - 1), dent=.14, key=i)
        motor(p, c + UP * .45 + A[2] * .55, A[2], .17, .3, mi)
        pipe(p, [c + UP * 1.4 - A[2] * .2, c + UP * 1.9 - A[2] * .15 + A[0] * .2, c + UP * 1.75 + A[0] * .6], .07, m, joints=(1,))
        cbox(C, c + UP * .7, (1.0, 1.5, 1.5), ax=A)

    # bloom: creeping over the floor and up the north wall and columns
    p.el('bloom')
    flows = (([(.9, 3.5), (1.7, 4.8), (2.6, 5.7), (2.7, 6.05)], .55, .22), ([(-.6, 4.2), (-1.2, 5.3), (-1.9, 5.8)], .5, .22),
             ([(1.3, 1.6), (2.2, .2), (2.9, -1.2), (3.6, -1.7)], .5, .13), ([(-.9, 1.5), (-1.5, .2), (-1.4, -1.5)], .5, .12),
             ([(1.7, 2.9), (3.6, 3.0), (4.9, 4.4)], .45, .14), ([(0, 1.2), (.4, -.6), (.1, -2.2)], .42, .1))
    for i, (path, w, h) in enumerate(flows):
        pts = catmull([ctx.on(x, z) for x, z in path], 3)
        n = len(pts)
        tongue(p, pts, [w * (1.2 - .7 * k / (n - 1)) for k in range(n)], [h * (1.2 - .6 * k / (n - 1)) for k in range(n)], bm, key=i, nu=10,
               ground=ctx.g, per=.3)
        if p.d1:
            for k in range(1, n, 2):
                if abs(nz(pts[k], 1.1)) > .12:
                    crystals(p, pts[k] + UP * h * .4, UP + V((nz(pts[k]), 0, nz(pts[k], 1, 4))), 5, .22 + h, (i, k))
    for i, (x, top, w) in enumerate(((2.7, 2.9, .65), (-1.9, 3.8, .5), (4.5, 1.7, .5), (.4, 2.1, .7))):
        zf = 6.3 - .17
        g0 = ctx.g(x, zf)
        pts = [ctx.on(x, zf - .35), V((x + .1, .35 + g0, zf - .05)), V((x - .05, g0 + top * .5, zf)), V((x + .15, g0 + top, zf + .02))]
        tongue(p, catmull(pts, 3), [w * (1 - .07 * k) for k in range(10)], [.22 - .015 * k for k in range(10)], bm,
               ups=[unit(UP * max(0, 1 - k / 3) - Z) for k in range(10)], key=10 + i, nu=10, per=.28)
        crystals(p, pts[1] - Z * .1, UP * .5 - Z, 7, .42, i)
        crystals(p, pts[2] - Z * .1, UP * .3 - Z, 5, .3, i + 9)
    for i, (x, s, h) in enumerate(((-1.95, 1, 2.6), (2.4, 1, 1.8))):
        g0 = ctx.g(x, 5.6)
        pts = [V((x, g0, 5.6)), V((x, g0 + h * .5, 5.78)), V((x + .05, g0 + h, 5.86))]
        tongue(p, catmull(pts, 3), [.36 - .025 * k for k in range(7)], [.2 - .015 * k for k in range(7)], bm,
               ups=[unit(UP * max(0, 1 - k / 2) - Z) for k in range(7)], key=20 + i, nu=9)
    for i, (x, z) in enumerate(((-6.9, -3.9), (6.8, -5.4), (-6.5, 5.3), (6.9, 5.4), (1.2, -5.7))):
        rubble(p, ctx, x, z, .7, .55, .22, 10, ('vh', i))
    for i, (x, z, rx, rz) in enumerate(((-8.2, -4.4, .5, 1.6), (8.1, 4.7, .5, 1.3), (3.0, 6.75, 1.8, .4), (-3.5, 6.75, 1.5, .4))):
        p.drift((x, 0, z), rx, rz, .14, 'Ash', ctx.g, key=i)      # inside the bloom: no clean sand


# ------------------------------------------------------------------ the burst vat
BURST = math.atan2(-.62, -.78)


def vat_c(h):
    return V((.05 * h + .03 * math.sin(h * 2), h, -.035 * h))


def vat_r(h):
    if h < .9:
        return lerp(1.0, 1.5, ss(.2, .9, h))
    return 1.5 + .05 * math.sin((h - .9) * 1.1) - .1 * ss(3.4, 4.6, h)


def vat_p(a, h, out=0.0):
    o = X * math.cos(a) + Z * math.sin(a)
    near = math.exp(-(wrap_a(a - BURST) / .8) ** 2)
    r = vat_r(h) + .07 * fbm((math.cos(a) * 1.5, h * .8, math.sin(a) * 1.5), 1.1, 3)
    r += .035 * math.sin(a * 9 + h * 2.2) * ss(3.0, 4.6, h)                  # softened, wrinkled plate
    r += near * .3 * math.sin(clamp((h - .6) / 3.6) * math.pi)               # blown outward
    q = vat_c(h) + o * (r + out)
    mel = ss(3.5, 4.9, h)
    lobe = max(0.0, nz((math.cos(a) * 2, math.sin(a) * 2, 3), 1.0) + .3)
    q += o * mel * mel * lobe * .4
    q.y -= mel * mel * lobe * .75 + near * mel * .5
    return q


def vat_keep(a, h):
    da = wrap_a(a - BURST)
    w = .15 + .5 * math.sin(clamp((h - .3) / 5.2) * math.pi) ** .8 + .12 * fbm((h * 1.1, 4.0, 1.0), 1.5, 3) + .25 * ss(3.6, 4.9, h)
    top = 4.75 + .35 * fbm((math.cos(a) * 2.5, math.sin(a) * 2.5, 6), 1.2, 3) - .7 * math.exp(-(wrap_a(a - BURST - 2.3) / .5) ** 2)
    return min((abs(da) - w) * 1.4, top - h)


def vat(p, C, ctx):
    m = ctx.steel(key=27.0, bias=-.12)
    g = ctx.g(0, 0)
    h0, h1 = .3, 5.05
    p.el('body')

    def skin(c, n):
        a = math.atan2(c.z, c.x)
        da = abs(wrap_a(a - BURST)) + nz(c, 1.2) * .3
        if c.y > 4.2 + nz(c, 2.0) * .3:
            return 'Slag'
        if da < .85:
            return 'SteelHeat'
        return m(c, n)

    p.shell(52, 26, lambda u, v: vat_p(-u * TAU, lerp(h0, h1, v)), .06, skin, back='BloomCrust',
            edge=lambda c, n: 'Crystal' if nz(c, 2.5) > .1 else 'SteelHeat', keep=lambda u, v: vat_keep(-u * TAU, lerp(h0, h1, v)), wrap=True)
    # hoops, seams, rivets
    for k, h in enumerate((.95, 1.9, 2.85, 3.7)):
        n = 36 if p.d0 else 16 if p.d1 else 0
        run = []
        for i in range(n + 1 if n else 0):
            a = BURST + i / n * TAU
            ok = vat_keep(a, h) > .05
            if ok:
                run.append(vat_p(a, h, .05))
            if run and (not ok or i == n):
                if len(run) > 1:
                    d0, d1 = unit(run[0] - run[1]), unit(run[-1] - run[-2])
                    run = [run[0] + d0 * .18 + unit(V((run[0].x, 0, run[0].z))) * .1] + run + [run[-1] + d1 * .12 + unit(V((run[-1].x, 0, run[-1].z))) * .2]
                    p.sweep(run, sec_rect(.09, .16) if p.d0 else sec_rect(.09, .14), m)
                run = []
        if p.d0:
            for i in range(38):
                a = (i + .5) / 38 * TAU
                for dh in (-.15, .15):
                    if vat_keep(a, h + dh) > .08:
                        p.bolts([vat_p(a, h + dh, .004)], V((math.cos(a), 0, math.sin(a))), .032, .022, 'SteelRust')
    if p.d0:
        for k, a in enumerate((BURST + 1.5, BURST + 3.1, BURST + 4.6)):
            for i in range(22):
                h = .5 + i * .18
                if vat_keep(a, h) > .08:
                    p.bolts([vat_p(a, h, .004)], V((math.cos(a), 0, math.sin(a))), .026, .018, 'SteelRust')
    # petals peeled back from the burst
    for i, (side, h, w, L, curl) in enumerate(((1, 1.5, .9, 1.0, 1.5), (1, 2.7, 1.2, 1.35, 1.0), (-1, 2.0, 1.0, .95, 1.6), (-1, 3.3, .85, 1.05, .9), (1, 3.8, .6, .8, 2.0))):
        a = BURST
        for s in range(1, 80):
            a = BURST + side * s * .02
            if vat_keep(a, h) > .03:
                break
        q = vat_p(a, h, .01)
        o = V((math.cos(a), 0, math.sin(a)))
        t = unit(vat_p(a - side * .06, h) - q)
        n = unit(o * .9 + t * .1)

        def P(u, v, q=q, t=t, n=n, w=w, L=L, curl=curl, side=side, i=i):
            c = v * curl
            rr = L / curl
            s = (u - .5) * w * (1 - .65 * v * v) * (1 + .3 * nz((u * 3, v * 3, i), 1.3)) * -side
            return q + t * math.sin(c) * rr + n * (1 - math.cos(c)) * rr + UP * (s + .1 * v * nz((v, i, 2), 2.0))

        p.shell(6, 6, P, .045, 'SteelHeat', back='BloomCrust', edge='Slag')
    # drips off the melted lip
    for i in range(15):
        a = i / 15 * TAU + .2
        for h in (4.7, 4.45, 4.2):
            if vat_keep(a, h) > .02:
                q = vat_p(a, h, .05)
                L = .25 + .7 * abs(nz((i, 3, 1), .73))
                o = V((math.cos(a), 0, math.sin(a)))
                p.tube([q + UP * .06, q - UP * L * .4 + o * .05, q - UP * L + o * .06, q - UP * (L + .1) + o * .05], .075, 'Slag',
                       scale=[1.4, .6, .85, .2], sides=7)
                break
    # saddle legs
    for i in range(6):
        a = i / 6 * TAU + .35
        o = V((math.cos(a), 0, math.sin(a)))
        q = o * 1.5
        b = ctx.on(q.x, q.z, -.5)
        t = vat_p(a, 1.25, .02)
        buckle = abs(wrap_a(a - BURST)) < .9
        p.beam([b, b.lerp(t, .55) + o * (.22 if buckle else .02), t], .22, .2, m, 'i', up=o.cross(UP))
        base_plate(p, ctx.on(q.x, q.z, .02), .42, 'SteelRust', ax=frame(math.degrees(a)))
        gusset(p, t + UP * .1, -UP * .45, o * .22)
    ccyl(C, V((.05, 0, 0)), 1.68, min(ctx.g(1.6 * a, 1.6 * b) for a, b in circle(8)) - .2, 4.4, 10)
    # what is left of the agitator and head
    p.el('top')
    a, b = vat_c(2.6) + X * .2, V((1.0, 5.55, .55))
    p.tube([a, b], .11, 'SteelHeat', sides=10)
    p.box(b + UP * .1, (.5, .4, .5), m, ax=frame(30, 18, -12), cham=.05)
    motor(p, b + UP * .35, V((.4, 1, .25)), .18, .3, m)
    d = unit(b - a)
    ax = along(a, b)
    for k_, a_ in enumerate((BURST + 2.0, BURST + 3.2, BURST + 4.4)):      # what is left of its spider, on the rim
        e = vat_p(a_, 4.3, -.02)
        p.beam([e, e.lerp(b, .5) + UP * .1, b - d * .15], .07, .12, 'SteelHeat', 'r')
    for i in range(3):
        q = a.lerp(b, .55 + .15 * i)
        o = ax[0] * math.cos(i * 2.1) + ax[1] * math.sin(i * 2.1)
        p.beam([q, q + o * .5, q + o * .8 - d * .2], .03, .2, 'SteelHeat', 'r')
    a = BURST + math.pi
    q = vat_p(a, 2.3)
    o = V((math.cos(a), 0, math.sin(a)))
    flange(p, q + o * .22, o, .22, m, skew=.3)
    p.tube([q - o * .1, q + o * .2], .22, m, sides=12)
    pipe(p, [vat_p(a + .8, 3.6), vat_p(a + .8, 3.8, .5), V((1.5, 4.5, 1.3))], .14, m, joints=(1,), cap_mat='Char')
    # dead side: torn jacket, ladder, gauge glass, buckled stiffeners
    p.el('dead side')
    for k, (a0, span, h0_, h1_) in enumerate(((BURST + 2.2, .9, 1.1, 2.7), (BURST + 3.9, .7, 2.9, 4.0), (BURST + 4.7, .55, .9, 1.8))):
        def J(u, v, a0=a0, span=span, h0_=h0_, h1_=h1_):
            return vat_p(a0 + (.5 - u) * span, lerp(h0_, h1_, v), .13 + .3 * max(0, u - .75) + .16 * max(0, v - .8))
        p.shell(8, 6, J, .02, 'Sheet', back='Char', edge='SteelRust',
                keep=lambda u, v, k=k: min(u + .03, 1.03 - u, v + .03, 1.03 - v) - .2 * max(0, fbm((u * 4, v * 4, k), 1.3, 3) + .3))
    al = BURST + 3.3
    t_ = V((-math.sin(al), 0, math.cos(al)))
    for side in (-.2, .2):
        p.beam([vat_p(al, h, .24 + .1 * max(0, h - 3.5)) + t_ * side for h in (.6, .85, 1.15, 1.6, 2.6, 3.6, 4.3, 4.8)], .035, .07, m, 'r', up=t_)
    if p.d1:
        for i in range(13 if p.d0 else 5):
            h = .8 + i * (.28 if p.d0 else .7)
            o_ = .24 + .1 * max(0, h - 3.5)
            p.tube([vat_p(al, h, o_) - t_ * .24, vat_p(al, h, o_) + t_ * .24], .022, 'SteelRust', sides=4)
        for a in (BURST + 1.2, BURST + 2.8, BURST + 4.2, BURST + 5.1):
            pts = [vat_p(a, h, .07) + V((nz((a, h, 1)), 0, nz((h, a, 2)))) * .05 for h in (.7, 1.5, 2.3, 3.2, 4.2)]
            p.beam(pts, .08, .12, m, 'c', up=unit(pts[0].cross(UP)))
        g_ = BURST + 2.95
        p.tube([vat_p(g_, 1.2, .05), vat_p(g_, 1.2, .3), vat_p(g_, 2.1, .3), vat_p(g_, 2.1, .05)], .04, 'SteelRust')
    # the bloom: swollen inside, pouring out of the burst
    bo = V((math.cos(BURST), 0, math.sin(BURST)))
    bs = UP.cross(bo)
    bm = lambda c, n: 'Crystal' if nz(c, 1.7, 8) > .3 else 'BloomGlass' if nz(c, 1.1, 5) > -.05 else 'BloomCrust'
    p.lump(V((.05, 2.1, 0)), (1.22, 2.1, 1.22), 'BloomGlass', amp=.3, rings=12, segs=20, key=2.0, f=1.9, flat=-1)
    p.lump(bo * .15 + UP * 3.7, (.95, .8, .95), 'BloomGlass', amp=.3, rings=7, segs=14, key=7.0, f=1.9, flat=-1)
    spill = [bo * .5 + UP * 3.5, bo * 1.25 + UP * 2.9, bo * 1.72 + UP * 1.7, bo * 1.95 + UP * .6]
    e0, e1 = bo * 2.3 + bs * .2, bo * 3.0 + bs * .5
    spill += [ctx.on(e0.x, e0.z, .12), ctx.on(e1.x, e1.z, .02)]
    spill_f = tongue(p, catmull(spill, 4), [.24 + .012 * k + .045 * max(0, k - 12) for k in range(21)],
           [.4 - .014 * k for k in range(21)], bm, ups=[unit(UP * (1 - ss(1, 7, k)) + bo + UP * ss(13, 18, k) * 3) for k in range(21)],
           key=3.0, nu=18, per=.13, lobes=.4)
    for j, (side, w) in enumerate(((.75, .3), (-.7, .26))):
        path = [bo * .7 + bs * side * .5 + UP * 2.4, bo * 1.55 + bs * side * .7 + UP * 1.6, bo * 1.7 + bs * side * .95 + UP * .7]
        e = bo * 2.1 + bs * side * 1.5
        path.append(ctx.on(e.x, e.z, .03))
        tongue(p, catmull(path, 4), [w + .01 * k for k in range(13)], [.3 - .017 * k for k in range(13)], bm,
               ups=[unit(bo + UP * (.4 + ss(8, 12, k) * 3)) for k in range(13)], key=5.0 + j, nu=11, per=.16)
    R_ = rng('vat-nodules')
    for i in range(54 if p.d0 else 16 if p.d1 else 0):
        t = R_.random()
        q = spill_f(R_.uniform(.2, .8), min(.96, t)) - bo * .07
        if i % 3 == 0:
            p.lump(q, (.17, .15, .17), bm, amp=.5, rings=4, segs=8, key=i, flat=-1)
        else:
            crystals(p, q, bo + UP * R_.uniform(.1, .9) + bs * R_.uniform(-.5, .5), 5, R_.uniform(.16, .4), i)
    crystals(p, bo * .2 + UP * 3.95, UP + bo * .5, 18, .95, 'crown', spread=.9)
    crystals(p, bo * .85 + bs * .2 + UP * 3.2, bo + UP * .7, 10, .6, 'crown2')
    crystals(p, -bo * .1 - bs * .3 + UP * 3.85, UP - bs * .4, 9, .7, 'crown3')
    e = bo * 2.2 - bs * .4
    crystals(p, ctx.on(e.x, e.z, .05), UP + bo * .4, 10, .6, 'foot')


# ------------------------------------------------------------------ tank row
def tank_side(ctx, u, v):
    """A patch on the standing tank's cool face, for paint."""
    a = math.pi / 2 + (.5 - u) * .6
    t = unit(V((-3.9 - 1.85, 0, -2.1 - .15)))
    o = X * math.cos(a) + Z * math.sin(a)
    g = min(ctx.g(1.85 + i, .15 + j) for i, j in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)))
    h = lerp(1.22, 1.4, v)
    r = 1.45 + .08 * fbm((math.cos(a) * 1.4, (h + .3) / 5.4 * 3, math.sin(a) * 1.4), 1.0, 3, 1) + .045
    return V((1.85, g + h, .15)) + o * r


def tank_row(p, C, ctx):
    m = ctx.steel(key=29.0, bias=.1)
    fire = V((-3.9, 0, -2.1))
    for k, (cx, cz, H, R0) in enumerate(((-1.8, -.05, 4.3, 1.5), (1.85, .15, 5.4, 1.45))):
        p.el('tank', k)
        toward = unit(fire - V((cx, 0, cz)))
        g = min(ctx.g(cx + a, cz + b) for a, b in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)))
        base = V((cx, g, cz))

        def T(a, v, out=0.0, base=base, toward=toward, H=H, R0=R0, k=k):
            o = X * math.cos(a) + Z * math.sin(a)
            f = o.dot(toward)
            h = v * H - .3
            melt = ss(.35, 1.0, v)
            y = h - (f * .5 + .5) ** 2 * melt * melt * (2.0 if k == 0 else 1.5)
            r = R0 * (1 + .14 * math.sin(clamp(v * 1.9) * math.pi) * max(0.0, f) - .18 * melt ** 2)
            r += .09 * math.sin(v * 24 + a * 2 + 2 * nz((a, k, 1), .5)) * max(0.0, f) * ss(.1, .5, v)      # wax folds
            r += .07 * math.sin(a * 7 + v * 3) * melt + .08 * fbm((math.cos(a) * 1.4, v * 3, math.sin(a) * 1.4), 1.0, 3, k)
            return base + UP * y + toward * (melt ** 1.6 * (.75 if k == 0 else .55)) + o * (r + out)

        at = math.atan2(toward.z, toward.x)

        def keep(a, v, k=k, at=at):
            q = min(((v - vc) / rv) ** 2 + (wrap_a(a - at - ac) / ra) ** 2 - 1 + .55 * fbm((v * 4, a, k), 1.3, 3)
                    for vc, ac, rv, ra in (((.5, .25, .17, .38), (.82, -.5, .12, .3)) if k == 0 else ((.62, 0, .12, .3), (.3, .6, .06, .25))))
            return min(q, .97 + .06 * nz((math.cos(a) * 2, math.sin(a) * 2, k), 1.0) - v)

        def skin(c, n, base=base, toward=toward, H=H):
            f = unit(V((c.x - base.x, 0, c.z - base.z))).dot(toward)
            h = (c.y - base.y) / H
            w = nz(c, 1.3) * .3
            if f + w > .74 and .1 < h + w * .3 < .55:
                return 'HotMetal'
            return 'SteelHeat' if f + w > .35 else m(c, n)

        p.shell(38, 22, lambda u, v: T(-u * TAU, v), .04, skin, back='Char', edge='SteelHeat', keep=lambda u, v: keep(-u * TAU, v), wrap=True)
        p.tube([base + UP * .2, base + UP * H * .35 + toward * .2], R0 * .78, 'Ember', sides=10)
        for v in (.22, .48, .75):
            if not p.d1:
                continue
            n = 28 if p.d0 else 14
            run = []
            for i in range(n + 1):
                a = at + i / n * TAU
                ok = keep(a, v) > .08
                if ok:
                    run.append(T(a, v, .035))
                    if p.d0 and i % 2:
                        p.bolts([T(a, v + .035, .003), T(a, v - .035, .003)], V((math.cos(a), 0, math.sin(a))), .028, .018, 'SteelRust')
                if run and (not ok or i == n):
                    if len(run) > 1:
                        p.sweep(run, sec_rect(.05, .12), skin)
                    run = []
        # the caved roof
        p.shell(20, 4, lambda u, v, T=T: T(-u * TAU, .965).lerp(T(0, .9) * .5 + T(math.pi, .9) * .5 - UP * .7, v) - UP * .12 * math.sin(v * math.pi),
                0, 'Char', wrap=True)
        for i in range(5):
            a = at + (i - 2) * .42
            q = T(a, .9, .05)
            if keep(a, .9) > 0:
                p.tube([q + UP * .05, q - UP * .3, q - UP * (.55 + .2 * (i % 2))], .07, 'Slag', scale=[1.3, .6, .8], sides=6)
        o = V((math.cos(at + .2), 0, math.sin(at + .2)))
        s = UP.cross(o)
        e0, e1 = base + o * 1.9 + s * .2, base + o * 2.7 - s * .2
        tongue(p, [T(at + .25, .4, .04), T(at + .25, .15, .1), ctx.on(e0.x, e0.z, .05), ctx.on(e1.x, e1.z, .02)],
               [.16, .28, .5, .4], [.09, .12, .12, .04], lambda c, n: 'Ember' if nz(c, 1.6) > .25 else 'Slag',
               ups=[o, unit(o + UP * .5), UP, UP], key=k, nu=9)
        ccyl(C, V((cx, 0, cz)) + toward * .12, 1.62, ctx.g(cx, cz) - .4, 3.6, 10)
        for i in range(6):
            a = i / 6 * TAU + k
            q = base + V((math.cos(a) * 1.55, 0, math.sin(a) * 1.55))
            p.box(ctx.on(q.x, q.z, -.1), (.4, .5, .4), 'Concrete', ax=frame(math.degrees(a)), cham=.05)
    p.el('manifold')
    z = 1.75
    pts = [ctx.on(-3.2, z, .5), ctx.on(-.9, z, .55), ctx.on(.9, z, .4), ctx.on(2.6, z, .5), ctx.on(3.3, z - .1, -.2)]
    pipe(p, pts, .12, m, joints=(1, 2, 3))
    valve(p, pts[1], X, .11, m)
    for x in (-2.4, .2, 2.2):
        q = ctx.on(x, z, 0)
        p.box(q + UP * .12, (.22, .5, .3), 'Concrete', cham=.03)
    cseg(C, pts[0], pts[3], .3, .5)
    # stair spiralling into nothing, on a torn stringer
    S_ = [V((1.85 + math.cos(.9 + i * .14) * 1.94, .25 + i * .3 - max(0, i - 8) ** 2 * .07, .15 + math.sin(.9 + i * .14) * 1.94)) for i in range(12)]
    for seg in (S_[:6], S_[8:]):
        p.beam(seg, .05, .16, m, 'r')
        for q in seg[::2]:
            if p.d1:
                i_ = unit(V((q.x - 1.85, 0, q.z - .15)))
                p.beam([q, q - i_ * .5], .05, .06, 'Steel', 'r')
    for i in range(12):
        a = .9 + i * .14
        q = V((1.85 + math.cos(a) * 1.78, .35 + i * .3, .15 + math.sin(a) * 1.78))
        d = V((math.cos(a), 0, math.sin(a)))
        if i in (6, 7):
            continue
        drop = max(0, i - 8) ** 2 * .07
        if p.d1:
            p.box(q - UP * drop, (.34, .035, .2), m, ax=frame(math.degrees(math.atan2(d.x, d.z)) + 90, 0, drop * 60))
        if p.d0 and i % 3 == 0:
            p.tube([q + d * .12 - UP * (drop + .02), q + d * .2 + UP * .85 - UP * drop], .022, 'SteelRust')
    p.decal_on('bars', lambda u, v: tank_side(ctx, u, v), 6, 2, off=.02)
    rubble(p, ctx, 0, -1.4, .7, .6, .3, 12, 'tr', mat='Char')
    p.drift((2.5, 0, 1.6), .85, .5, .13, 'Sand', ctx.g, yaw=0, key=4)
    p.drift((-.2, 0, 1.3), .8, .5, .22, 'Ash', ctx.g, yaw=0, key=5)


# ------------------------------------------------------------------ catwalk over the furnace
def catwalk(p, C, ctx):
    R, Y, nx = bz_shared.walkway(p, C, ctx, style='furnace')
    m = ctx.steel(key=31.0)
    i0, i1 = R['island']
    a, b = i0 + 1.5, i1 - .02
    p.el('furnace')
    gmin = min(ctx.g(x, z) for x in (a, b) for z in (-.8, .8))
    top = Y(a) - .2
    hz = .74
    mouth = (a + .95, a + 1.85)
    for x0, x1 in ((a, mouth[0]), (mouth[1], b)):
        ol = [(x0, gmin - .6), (x1, gmin - .6), (x1, top - .05 + .1 * nz((x1, 1, 1))), ((x0 + x1) / 2, top), (x0, top - .06)]
        p.prism(ol, V((0, 0, -hz)), X, UP, hz * 2, 'Masonry', edge='Masonry', rough=.06)
    ma, mb = mouth
    g = ctx.g((ma + mb) / 2, 0)
    p.prism([(ma, g + 1.3), (ma + .2, g + 1.58), ((ma + mb) / 2, g + 1.68), (mb - .2, g + 1.56), (mb, g + 1.3), (mb, top - .05), (ma, top - .05)],
            V((0, 0, -hz)), X, UP, hz * 2, 'Masonry')
    p.box(((ma + mb) / 2, g + .75, .1), (mb - ma + .1, 1.7, 1.0), 'Char')
    p.drift(((ma + mb) / 2, 0, -hz), .5, .45, .32, 'Ember', ctx.g, key=3)
    p.drift(((ma + mb) / 2, 0, hz), .5, .45, .25, 'Ember', ctx.g, key=4)
    cbox(C, ((a + b) / 2, (gmin - .3 + top) / 2, 0), (b - a, top - gmin + .3, hz * 2))
    for x in (a + .25, b - .25):
        for z in (-hz - .04, hz + .04):
            p.beam([ctx.on(x, z, -.2), V((x + .03, top + .05, z))], .08, .1, m, 'c', up=X)
    for y in (g + 1.9, top - .35):
        for z in (-hz - .04, hz + .04):
            if p.d1:
                p.beam([V((a - .03, y, z)), V((b + .03, y + .05, z))], .04, .12, m, 'r')
    sh = min(.8, (top - g - 1.72) / 2)
    p.decal('soot', V(((ma + mb) / 2, g + 1.67 + sh, -hz)), X * .55, UP * sh, off=.012)
    p.decal('soot', V(((ma + mb) / 2, g + 1.67 + sh, hz)), -X * .55, UP * sh, off=.012)
    for i, x in enumerate((a + .4, b - .3)):
        rubble(p, ctx, x, hz + .25, .4, .25, .2, 8, ('fr', i))
    c = V((b - .15, Y(b), -.55))
    pipe(p, [c - UP * 1.0, c + UP * .9, c + UP * 1.25 + X * .15], .14, m, joints=(1,), cap_mat='Char')


# ------------------------------------------------------------------ scavenger camp
def scav_camp(p, C, ctx):
    m = ctx.steel(key=33.0, bias=-.2)
    x0, x1 = -2.2, 1.7
    posts = []
    for i, x in enumerate((x0, -.3, x1)):
        r = p.el('post', i)
        for z, h in ((1.15, 1.45), (-.85, 2.2)):
            b = ctx.on(x, z, -.4)
            t = V((x + r.uniform(-.1, .1), h + r.uniform(-.06, .08), z + r.uniform(-.06, .06)))
            p.beam([b, b.lerp(t, .5) + X * r.uniform(-.06, .06), t], .07, .08, m if i != 1 else 'Char', 'c', up=X)
            cseg(C, ctx.on(x, z), t, .1, .1, hint=X)
            posts.append(t)
    f = [posts[1], posts[3], posts[5]]
    k = [posts[0], posts[2], posts[4]]
    p.beam([f[0] - X * .2, f[1], f[2] + X * .15], .06, .08, m, 'c')
    p.beam([k[0] - X * .15, k[1], k[2] + X * .2], .06, .08, 'SteelRust', 'l')
    sl = unit(V((0, 1.45 - 2.2, 2.0)))
    bf, bk = [f[0] - X * .2, f[1], f[2] + X * .15], [k[0] - X * .15, k[1], k[2] + X * .2]

    def roofline(x):
        a_, b_ = along_x(bf, x), along_x(bk, x)
        d_ = b_ - a_
        return [a_ - d_ * .12 + UP * .075, a_ + UP * .075, b_ + UP * .075, b_ + d_ * .12 + UP * .075]

    for i, (x, w, t) in enumerate(((x0 - .15, 1.45, .4), (-.85, 1.4, .55), (.45, 1.4, .35))):
        ls = [roofline(x + w * j / 4) for j in range(4, -1, -1)]
        corrugated(p, ls[0][0], -X, sl, w, 2.5, key=70 + i, torn=t, surf=on_lines(ls, .012 * (i % 2)))
    ctx_g = ctx.g
    corrugated(p, ctx.on(x0 - .1, 1.22, -.05), X, UP, 1.6, 1.45, key=75, torn=.4)
    corrugated(p, ctx.on(-.45, 1.25, -.05), X, UP, 1.2, 1.2, key=76, torn=.6)
    plate(p, ctx.on(.7, 1.22, -.02), X, UP + Z * .06, 1.1, 1.3, 'SteelPaint', key=77, torn=.2, rivets=True)
    cbox(C, (-.2, ctx_g(-.2, 1.2) + .6, 1.22), (4.0, 1.5, .12))

    def cloth(u, v):
        z = lerp(-.8, 1.1, 1 - u)
        top = lerp(2.15, 1.45, 1 - u) - .18 * math.sin(u * math.pi)
        y = lerp(ctx_g(x0, z) + .1 + .25 * nz((u * 3, 1, 1), 1.0), top, v)
        return V((x0 - .07 + .1 * math.sin(u * 11) * (1 - v) + .12 * nz((u * 4, v * 2, 3), 1.0), y, z))

    p.shell(16, 8, cloth, .008, 'Cloth', keep=lambda u, v: min(v + .1, 1.02 - v, u + .02, 1.02 - u) - .3 * max(0, fbm((u * 3, v * 3, 2), 1.2, 3)))
    cbox(C, (x0 - .05, ctx_g(x0, .15) + .6, .15), (.1, 1.4, 1.9))
    # bedroll, scrap, cold hearth
    p.el('kit')
    c = ctx.on(-1.3, .55, .07)
    p.box(c, (1.6, .05, .75), 'SteelRust', ax=frame(5), cham=.01)
    p.lump(c + UP * .07, (.68, .09, .32), 'Cloth', amp=.3, rings=5, segs=12, key=4, flat=-.2)
    p.lump(c + UP * .16 - X * .55, (.16, .1, .26), 'Cloth', amp=.2, rings=5, segs=9, key=5, flat=-.4)
    drum(p, ctx.on(.95, .65, .36), .24, .72, m, dent=.2, key='camp')
    drum(p, ctx.on(1.35, .3, .2), .2, .5, 'SteelRust', ax=V((1, 0, .3)), dent=.25, key='camp2')
    cpost(C, 1.05, .6, ctx_g(1.05, .6), .8, .6)
    for i in range(6):
        q = ctx.on(.4 + .22 * (i % 3), .85, .06 + .05 * i)
        p.box(q, (.5, .03, .38), ('SteelRust', 'SteelPaint', 'Steel')[i % 3], ax=frame(i * 23, i * 2 - 5, 4), cham=.006)
    h = ctx.on(-.2, -.35)
    for i in range(8):
        a = i / 8 * TAU
        p.chunk(h + V((math.cos(a) * .32, .05, math.sin(a) * .3)), (.11, .09, .1), 'Rubble' if i % 3 else 'Char', i)
    ash_patch(p, h + UP * .02, .26, .24, .06, 3, 'Char')
    p.tube([h + UP * .1 - X * .1, h + UP * .34 - X * .1], .11, 'Steel', sides=10, cap_mat='Char')
    # drag sled
    p.el('sled')
    S = ctx.on(1.75, -.95, .1)
    A = frame(205)
    for s in (-.28, .28):
        a = S + A[0] * s
        p.beam([a - A[2] * .6, a + A[2] * .5, a + A[2] * .7 + UP * .17], .05, .06, 'SteelRust', 'r')
    for i in range(5):
        p.box(S + UP * .06 + A[2] * (-.5 + i * .25), (.68, .025, .17), 'Sheet' if i % 2 else 'SteelPaint', ax=A, cham=.005)
    p.chunk(S + UP * .2, (.22, .16, .3), 'Slag', 'load')
    cable(p, sag(S + A[2] * .72 + UP * .16, S + A[2] * 1.05 + A[0] * .4 - UP * .05, .06, 6), .015, 'Cloth')
    cable(p, [S + UP * .12 - A[0] * .34, S + UP * .4, S + UP * .12 + A[0] * .34], .014, 'Cloth')
    # cold lamp on a pole
    b = ctx.on(2.2, -1.2, -.4)
    t = V((2.05, 2.35, -1.25))
    p.beam([b, b.lerp(t, .5) + Z * .04, t], .06, .06, m, 'l', up=X)
    cseg(C, ctx.on(2.2, -1.2), t, .1, .1, hint=X)
    p.tube([t, t + V((-.25, .02, -.05))], .02, 'SteelRust')
    L = t + V((-.28, -.17, -.06))
    p.tube([L - UP * .1, L + UP * .08], .075, 'Char', sides=8)
    if p.d0:
        for x, y in circle(4):
            p.tube([L + V((x, 0, y)) * .09 - UP * .12, L + V((x, 0, y)) * .09 + UP * .1], .008, 'SteelRust', sides=4)
        p.tube([L + UP * .1, L + UP * .16], .1, 'SteelPaint', scale=[1, .4], sides=8)
        cable(p, sag(L + UP * .15, f[2], .3, 8), .009)
    p.el('loot')
    f_ = [V((x0 - .15, 2.3, -1.0)), V((-.5, 2.26, -1.02)), V((1.1, 2.3, -1.0))]

    def flap(u, v):
        x = lerp(-1.5, .9, u)
        sag_ = math.sin(u * math.pi) * .12
        a_, b_ = along_x(bf, x), along_x(bk, x)
        if v < .4:      # hanging over the front edge
            e = a_ - (b_ - a_) * .13
            return e + V((0, .11 - .55 * (.4 - v) - sag_ * (.4 - v), -.05 + .06 * math.sin(u * 14) * (.4 - v)))
        q_ = (a_ - (b_ - a_) * .13).lerp(b_, (v - .4) / .6 * .7)
        return q_ + UP * (.125 + .015 * nz((x * 2, v, 1)))

    p.shell(14, 7, flap, 0, 'Cloth', keep=lambda u, v: min(u + .03, 1.03 - u, v + .05, 1.03 - v) - .2 * max(0, fbm((u * 4, v * 2, 5), 1.2, 3) + .2))
    p.shell(14, 7, lambda u, v: flap(1 - u, v) - UP * .012, 0, 'Cloth')
    for x in (-1.0, .4):
        p.chunk(along_x(bf, x).lerp(along_x(bk, x), .3) + UP * .17, (.16, .1, .13), 'Rubble', x)
    for i, x in enumerate((-1.7, -1.1, .6)):
        q = along_x(bf, x) - UP * .03
        cable(p, [q, q - UP * .4], .012, 'Cloth')
        if p.d0:
            p.tube([q - UP * .62, q - UP * .4], (.08, .06, .1)[i], ('SteelPaint', 'Copper', 'SteelRust')[i], sides=8)
    for i in range(4):
        q = ctx.on(-.6 + i * .36, .95, .16 + .05 * (i % 2))
        p.box(q, (.26, .36, .2), ('SteelPaint', 'SteelRust', 'Sheet', 'Steel')[i], ax=frame(20 * i, 0, 5 * (i - 1)), cham=.03)
    p.decal('tally', ctx.on(1.25, 1.2, .72), X * .42, UP * .24, off=.035)
    p.drift((.0, 0, 1.4), 1.5, .35, .14, 'Sand', ctx_g, key=8)


def post(p, C, ctx):
    bz_shared.warning_post(p, C, ctx, 'b')


STRUCTURES = dict(cooling_tower=cooling_tower, vat_hall=vat_hall, vat=vat, tank_row=tank_row, catwalk=catwalk, scav_camp=scav_camp,
                  warning_post=post)
