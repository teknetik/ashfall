"""Structures both pockets share: the raised walkway (ramp, deck, gap, island) and the Warden warning post."""
from bz_kit import *


def walk_levels(ctx):
    """(local x ranges, deck height, ramp top, height function) of the pocket's walkway."""
    G = ctx.z['gantry']
    ax = ctx.at[0]
    R = {k: (G[k][0] - ax, G[k][1] - ax) for k in ('ramp', 'deck', 'span', 'island')}
    span = next(h for h in ctx.z['hazards'] if h['kind'] == 'span')
    node = next(s for s in ctx.z['salvage'] if s['id'] == span['needs'])
    yd = span['ground'] + span['y'] - ctx.base
    yi = node['ground'] + node['y'] - ctx.base
    foot = R['ramp'][0]
    gf = ctx.g(foot, 0)
    run = R['ramp'][1] - R['ramp'][0]
    top = min(yd, gf + run * math.tan(math.radians(24.7)))
    nx = node['at'][0] - ax

    def height(x):
        a, b = R['ramp']
        if x <= b:
            return lerp(gf, top, clamp((x - a) / run))
        if x <= R['deck'][1]:
            return lerp(top, yd, (x - b) / (R['deck'][1] - b))
        if x <= R['island'][0]:
            return yd
        return lerp(yd, yi, clamp((x - R['island'][0]) / max(nx - R['island'][0], .1)))

    return R, height, nx


def walkway(p, C, ctx, style='trestle'):
    R, Y, nx = walk_levels(ctx)
    m = ctx.steel(key=2.0)
    mp = ctx.steel(paint=False, key=5.0, bias=-.05)
    (r0, r1), (d0, d1), (i0, i1) = R['ramp'], R['deck'], R['island']
    W = ctx.z['gantry']['width']
    hw = W / 2
    pieces = [(r0, r1), (d0, d1), (i0, nx) if nx < i1 - .2 else (i0, i1)] + ([(nx, i1)] if nx < i1 - .2 else [])
    for k, (a, b) in enumerate(pieces):
        r = p.el('walk', k)
        A, B = V((a, Y(a), 0)), V((b, Y(b), 0))
        d = unit(B - A)
        n = V((-d.y, d.x, 0))
        L = (B - A).length
        for s in (-1, 1):
            o = Z * s * (hw + .03)
            e = [A + o - n * .14, (A + B) / 2 + o - n * .16 + Z * s * .02 + UP * nz((k, s, 1)) * .03, B + o - n * .14]
            p.beam(e, .1, .24, m, 'c', up=UP)
            if p.d0:
                p.bolts([A.lerp(B, (i + .5) / max(1, int(L / .45))) + o - Z * .052 - n * .14 for i in range(max(1, int(L / .45)))],
                        -Z, .024, .018)     # on the channel's web
                ash_cap(p, [A + o - n * .015, B + o - n * .015], .11, .02, k + s)
        cnt = max(1, round(L / 1.0))
        for i in range(cnt):
            c = A.lerp(B, (i + .5) / cnt) - n * .022
            tilt = nz(c, 2.0) * .02
            ax = (d, n, Z)
            p.off = (r.random(), r.random())
            p.box(c + n * tilt * .3, (L / cnt - .025, .035, W - .04 + tilt), mp, ax=ax, cham=.01)
            if p.d0:
                steps = 3 if a < r1 - .01 else 2
                for j in range(steps):
                    q = c + d * (j - (steps - 1) / 2) * L / cnt / steps + n * .025
                    p.box(q, (.04, .022, W - .2), 'SteelRust', ax=ax)
                p.bolts([c + n * .02 + d * .4 * u * L / cnt + Z * v * (hw - .07) for u in (-1, 1) for v in (-1, 1)], n, .022, .014)
                if nz(c, .9, 3) > .05:
                    ash_patch(p, c + n * .015 + Z * (hw - .22) * (1 if i % 2 else -1), .34, .14, .025, i)
            p.beam([c - n * .12 - Z * hw, c - n * .12 + Z * hw], .07, .12, m, 'c')
        cbox(C, (A + B) / 2 - n * .07, (L + .08, .14, W + .08), ax=(d, n, Z))
        if a >= r1 - .01:
            for j in range(max(1, int(L / 1.4))):   # cross bracing below
                q0 = A.lerp(B, j / max(1, int(L / 1.4))) - UP * .22
                q1 = A.lerp(B, (j + 1) / max(1, int(L / 1.4))) - UP * .22
                if p.d1:
                    p.beam([q0 - Z * hw, q1 + Z * hw], .06, .06, m, 'l')
    # rails: bent and gapped, none across the span
    for s in (-1, 1):
        z = s * (hw + .06)
        pts = [V((r0 + 1.4, Y(r0 + 1.4), z)), V(((r0 + r1) / 2 + .6, Y((r0 + r1) / 2 + .6), z)), V((r1, Y(r1), z)), V((d1, Y(d1), z))]
        railing(p, C, pts, m, key=('walk', s), missing=(0,) if s < 0 else (), bent=(1,) if s > 0 else (2,), posts=1.3)
        railing(p, C, [V((i0 + .05, Y(i0 + .05), z)), V((nx, Y(nx), z)), V((i1, Y(i1), z))], m, key=('isle', s), bent=(0,) if s < 0 else ())
        for q in ((r1, 1), (d1, -1)):
            if p.d0:
                p.tube([V((d1, Y(d1) + .92, z)), V((d1 + .2, Y(d1) + .86, z)), V((d1 + .38, Y(d1) + .62, z + s * .1))], .03, 'SteelHeat')
    railing(p, C, [V((i1, Y(i1), -hw)), V((i1, Y(i1), hw))], m, key='isle-end', bent=(0,))
    if p.d1:   # end plates either side of the gap
        for x, f in ((d1, 1), (i0, -1)):
            p.box((x - f * .01, Y(x) - .12, 0), (.03, .26, W + .06), m)
            for j, v in enumerate((-.5, 0, .55)):
                p.beam([(x, Y(x) - .05, v), (x + f * .16, Y(x) - .12, v + .05), (x + f * .22, Y(x) - .3, v + .1)], .05, .02, 'SteelHeat', 'r')
            rebar(p, (x, Y(x) - .16, 0), X * f, 4, .4, x, .5)
    xs = [lerp(r0, r1, .62), r1 - .06, d1 - .15]
    xs += [i0 + .2, i1 - .2] if style == 'trestle' else [i0 + .2]
    for k, x in enumerate(xs):
        r = p.el('leg', k)
        top = Y(x) - .2
        tops = []
        for s in (-1, 1):
            b = V((x + r.uniform(-.08, .08), 0, s * (hw + .02)))
            h = footing(p, C, ctx, b.x, b.z, .38, .14, (k, s))
            t = V((x, top, s * (hw - .02)))
            b.y = h
            column(p, C, ctx, b, t, .14, m, bow=V((r.uniform(-.07, .07), 0, s * r.uniform(.0, .04))), up=X, key=k * 3 + s)
            gusset(p, t + Z * s * .06, -UP * .35, X * .3)
            tops.append((b, t))
        (b0, t0), (b1, t1) = tops
        p.beam([t0, t1], .12, .16, m, 'i')
        if top - ctx.g(x, 0) > 1.9:
            mid = lambda b, t, f: b.lerp(t, f)
            a, b = mid(b0, t0, .35), mid(b1, t1, .93)
            p.beam([a, (a + b) / 2 + X * r.uniform(-.14, .14), b], .07, .07, m, 'l')
            if r.random() < .7:
                p.beam([mid(b1, t1, .35), mid(b0, t0, .93)], .07, .07, m, 'l')
            elif p.d0:
                p.beam([mid(b1, t1, .35), mid(b1, t1, .35).lerp(t0, .4) + X * .2 - UP * .3], .07, .07, 'SteelHeat', 'l')
    loom(p, (r1 + .3, Y(r1) - .25, -hw + .1), (d1 - .2, Y(d1) - .25, -hw + .15), .35, 5, key='deckloom')
    cable(p, [V((d1 - .1, Y(d1) - .3, .3)), V((d1 + .25, Y(d1) - .9, .34)), V((d1 + .2, Y(d1) - 1.7, .25))], .03)
    for x in (r0 + 1.0, i1 - .4):
        q = ctx.on(x, hw + .2)
        p.drift((x, 0, hw + .2), .9, .5, .18, 'Sand' if x < 0 else 'Ash', ctx.g, yaw=80, key=x)
    return R, Y, nx


def warning_post(p, C, ctx, kind):
    A = frame(-19 if kind == 'c' else -14)
    r, f = A[0], A[2]
    m = ctx.steel(key=1.0, bias=-.1)
    board = 'board_c' if kind == 'c' else 'board_b'
    for s in (-1, 1):
        p.el('post', s)
        q = r * s * .56
        g = ctx.g(q.x, q.z)
        b, t = V((q.x, g - .6, q.z)), V((q.x, 2.48 if s > 0 else 2.3, q.z)) + r * .06 * s + f * (.1 if s > 0 else .03)
        p.beam([b, b.lerp(t, .55) + f * .03, t], .1, .12, m, 'c', up=f)
        base = V((q.x, g, q.z))
        if p.d1:
            p.box(base + UP * .05, (.32, .22, .3), 'Concrete', ax=frame(-19 + s * 12), cham=.04)
            for i in range(5):
                a = i * 1.3 + s
                p.chunk(base + V((math.cos(a) * .24, .05, math.sin(a) * .2)), (.13, .09, .11), 'Rubble' if i % 2 else 'Char', (s, i))
        cpost(C, q.x, q.z, g - .1, 2.4, .14)
        for y in (1.62, 2.12):
            p.bolts([q + UP * y - f * .04], -f, .03, .03, 'SteelRust', frustum=True)
    c = V((0, 1.84, 0)) + f * .02
    p.el('board')
    p.box(c, (1.3, .74, .03), 'Steel', ax=(r, frame(-19, 2)[1], f), cham=.008)
    p.decal(board, c - f * .02, r * .63, UP * .354, off=.007)
    p.decal(board, c + f * .02, -r * .63, UP * .354, off=.007)
    cbox(C, c, (1.3, .74, .08), ax=(r, UP, f))
    p.box(V((0, 1.38, 0)), (1.18, .17, .025), 'SteelRust', ax=(r, UP, f))
    p.decal('bars', V((0, 1.38, 0)) - f * .014, r * .58, UP * .085)
    p.decal('bars', V((0, 1.38, 0)) + f * .014, -r * .58, UP * .085)
    e = r * .62      # narrow plate that faces the Ward trail (east)
    p.box(e + UP * 1.7, (.025, 1.0, .34), 'Steel', cham=.006)
    cell = 'bars' if kind == 'c' else 'bands'
    if kind == 'c':
        p.decal(cell, e + UP * 1.7 + X * .014, UP * .48, -Z * .16)
    else:
        p.decal(cell, e + UP * 1.7 + X * .014, Z * .16, UP * .3)
    # Warden lamp cowl, wired tags, cairn
    h = r * .4 + UP * 2.3
    p.tube([h, h + UP * .16 - f * .1, h + UP * .18 - f * .26], .022, 'SteelRust')
    p.tube([h + UP * .18 - f * .26, h + UP * .07 - f * .27], .1, 'SteelPaint', scale=[.5, 1.1])
    cable(p, sag(r * -.56 + UP * 2.25, r * .5 + UP * 2.4, .16, 8), .012)
    for i, x in enumerate((-.3, -.05, .22)):
        q = r * x + UP * (2.2 - .02 * i)
        if p.d0:
            p.box(q - UP * .07, (.07, .11, .008), ('SteelPaint', 'SteelHeat', 'SteelRust')[i], ax=frame(20 * i, 5, 14 * (i - 1)))
    p.drift((-.2, 0, .05), .8, .42, .13, 'Sand', ctx.g, yaw=-19, plain=True)     # out on clean sand
