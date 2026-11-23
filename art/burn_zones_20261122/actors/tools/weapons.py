"""The two scavenger weapons, modelled here (numpy): a welded-together scrap long gun and a pry-bar cleaver.

Visual props only. Weapon space is glTF: +Z along the weapon, +Y up, +X its left; the origin is the rear (right) hand.
Both share one 2048 x 1024 atlas of eight painted materials; chamfers take the worn-steel tile, which gives edge wear.
Returns parts for actor.write; `maps()` writes the atlas."""
import numpy as np
from pathlib import Path
from anim import norm
import texlib as T

STEEL, RUST, RAG, RUBBER, WORN, HEAT, PLATE, WRAP = range(8)
GUN = dict(fore=.275, length=1.10, muzzle=(0, .062, .758), low=-.16)
BAR = dict(second=.185, length=.94, muzzle=None, low=-.12)


class Build:
    def __init__(self, seed):
        self.P, self.N, self.Q, self.UV = [], [], [], []
        self.rng = np.random.default_rng(seed)

    def poly(self, pts, tile, normals=None, u_dir=None):
        p = np.asarray(pts, float)
        n = norm(sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1)))      # concave faces too
        u = np.asarray(u_dir, float) if u_dir is not None else np.array([0., 0, 1]) if abs(n[2]) < .9 else np.array([1., 0, 0])
        u = norm(u - n * (u @ n))
        v = np.cross(u, n)          # image v runs down: B = cross(N, T) points up the image
        uv = np.stack([p @ u, p @ v], 1)
        uv -= uv.min(0)
        k = min(2.4, .96 / max(uv.max(), 1e-6))
        uv *= k
        uv += self.rng.random(2) * np.maximum(.96 - uv.max(0), 0) + .02
        uv = (uv + [tile % 4, tile // 4]) / [4, 2]
        ns = np.asarray(normals, float) if normals is not None else np.repeat(n[None], len(p), 0)
        for a in range(1, len(p) - 1):
            for i in (0, a, a + 1):
                self.P.append(p[i]); self.N.append(ns[i]); self.Q.append(np.r_[norm(u - ns[i] * (u @ ns[i])), 1.]); self.UV.append(uv[i])

    def box(self, c, size, tile, ch=.004, R=None, edge=WORN):
        """Chamfered box."""
        c, h = np.asarray(c, float), np.asarray(size, float) / 2
        R = np.eye(3) if R is None else R
        ch = min(ch, .45 * h.min())
        w = lambda p: c + R @ np.asarray(p, float)

        def add(pts, t, out):
            p = [w(x) for x in pts]
            if np.cross(p[1] - p[0], p[2] - p[0]) @ (R @ np.asarray(out, float)) < 0:
                p.reverse()
            self.poly(p, t)
        E = np.eye(3)
        for a in range(3):
            b, d = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                m = E[a] * h[a] * s
                add([m + E[b] * (h[b] - ch) * i + E[d] * (h[d] - ch) * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], tile, E[a] * s)
                for r in (-1, 1):
                    A, B = E[a] * s, E[b] * r
                    p0, p1 = A * h[a] + B * (h[b] - ch), A * (h[a] - ch) + B * h[b]
                    e = E[d] * (h[d] - ch)
                    add([p0 - e, p0 + e, p1 + e, p1 - e], edge, A + B)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    s = np.array([sx, sy, sz]); k = h - ch
                    add([s * [h[0], k[1], k[2]], s * [k[0], h[1], k[2]], s * [k[0], k[1], h[2]]], edge, s)

    def tube(self, path, radii, tile, n=10, caps=True, flat=False, cap_tile=None, phase=0.):
        p = np.asarray(path, float)
        r = np.broadcast_to(np.asarray(radii, float), (len(p),))
        t = np.gradient(p, axis=0); t = norm(t)
        up = np.array([0., 1, 0]) if abs(t[0][1]) < .9 else np.array([1., 0, 0])
        rings, ns = [], []
        for i in range(len(p)):
            a = norm(np.cross(up, t[i])); b = np.cross(t[i], a); up = b
            ang = phase + np.arange(n) / n * 2 * np.pi
            d = np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b
            rings.append(p[i] + d * r[i]); ns.append(d)
        for i in range(len(p) - 1):
            for k in range(n):
                l = (k + 1) % n
                self.poly([rings[i][k], rings[i][l], rings[i + 1][l], rings[i + 1][k]], tile,
                          None if flat else [ns[i][k], ns[i][l], ns[i + 1][l], ns[i + 1][k]], p[i + 1] - p[i])
        if caps:
            ct = tile if cap_tile is None else cap_tile
            self.poly(rings[-1], ct); self.poly(rings[0][::-1], ct)

    def wrap(self, a, b, r, tile, turns, n=9, squash=.13):
        a, b = np.asarray(a, float), np.asarray(b, float)
        s = np.linspace(0, 1, turns * 2 + 1)
        self.tube(a + (b - a) * s[:, None], r * (1 + squash * np.where(np.arange(len(s)) % 2, .7, -.4) + self.rng.normal(0, .025, len(s))), tile, n, flat=True)

    def plate(self, outline, x0, x1, tile, edge=WORN, ch=.004, spans=None):
        """An extruded (z, y) outline: convex, or strips given by `spans` (lists of indices)."""
        o = np.asarray(outline, float)
        for x, s in ((x0, -1), (x1, 1)):
            for idx in spans or [range(len(o))]:
                p = [np.array([x, o[i][1], o[i][0]]) for i in idx]
                if sum(np.cross(p[i] - p[0], p[i + 1] - p[0])[0] for i in range(1, len(p) - 1)) * s < 0:
                    p.reverse()
                self.poly(p, tile)
        mid = o.mean(0)
        area = sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o)))
        for i in range(len(o)):
            a, b = o[i], o[(i + 1) % len(o)]
            p = [np.array([x0, a[1], a[0]]), np.array([x0, b[1], b[0]]), np.array([x1, b[1], b[0]]), np.array([x1, a[1], a[0]])]
            d = (b - a) if area > 0 else (a - b)
            out = np.array([0, -d[0], d[1]])
            if np.cross(p[1] - p[0], p[2] - p[0]) @ out < 0:
                p.reverse()
            self.poly(p, edge)

    def rivet(self, x, y, z, side, r=.0055, tile=WORN):
        self.tube([(x, y, z), (x + .003 * side, y, z), (x + .005 * side, y, z)], [r, r, r * .5], tile, 6)

    def part(self):
        P = np.array(self.P, np.float32)
        return dict(P=P, N=np.array(self.N, np.float32), T=np.array(self.Q, np.float32), UV=np.array(self.UV, np.float32),
                    I=np.arange(len(P), dtype=np.uint32).reshape(-1, 3))


def Rx(deg):
    a = np.radians(deg)
    return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])


def Rz(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def gun():
    b = Build(7)
    # body: mismatched boxes and patches
    b.box((0, .048, .03), (.056, .085, .25), STEEL, .007)
    b.box((.004, .066, .155), (.05, .05, .09), PLATE, .005, Rz(4))
    b.plate([(-.085, .012), (.04, .006), (.055, .035), (.11, .04), (.10, .082), (-.02, .088), (-.09, .07)], .028, .035, RUST)
    b.plate([(-.04, .02), (.12, .025), (.125, .06), (.02, .074), (-.05, .06)], -.034, -.028, PLATE)
    for z, y in ((-.07, .025), (-.07, .062), (.025, .078), (.09, .05), (.03, .018)):
        b.rivet(.035, y, z, 1)
    for z, y in ((-.025, .032), (.1, .04), (.03, .062), (-.035, .052)):
        b.rivet(-.034, y, z, -1)
    b.tube([(0, .062, .12), (0, .062, .30), (0, .062, .45)], .0205, STEEL, 12)
    b.tube([(0, .062, .44), (0, .062, .56), (0, .062, .69)], [.016, .0155, .015], HEAT, 12)
    b.tube([(0, .062, .67), (0, .062, .752)], .025, RUST, 8, cap_tile=STEEL, flat=True)
    b.tube([(0, .062, .70), (0, .062, .712)], .0275, WORN, 8, flat=True)
    b.tube([(0, .062, .751), (0, .062, .7535)], .012, RUBBER, 8)
    for a in range(4):
        d = Rz(90 * a + 45) @ np.array([0, .023, 0])
        b.box(np.array([0, .062, .735]) + d, (.012, .008, .026), RUBBER, .001, Rz(90 * a + 45), RUBBER)
    b.tube([(.004, .018, .15), (.004, .019, .33), (.002, .022, .52), (0, .03, .585), (0, .05, .60)], .0105, RUST, 8)
    for z, t, w in ((.19, STEEL, .05), (.395, RUST, .046), (.50, WORN, .04)):
        b.box((.002, .043, z), (w, .078, .018), t, .005, Rz(3 if z > .3 else -2))
        b.rivet(.002 + w / 2, .05, z, 1, .007)
    b.box((.019, .085, .31), (.018, .02, .19), PLATE, .004, Rx(-1))
    for z in (.25, .28, .31, .34, .37):
        b.box((.019, .097, z), (.022, .008, .009), RUST, .002)
    b.tube([(-.026, .03, .11), (-.045, .025, .14), (-.044, .02, .2), (-.022, .022, .24)], .0045, RUBBER, 6)
    # magazine, guard, grips
    b.box((0, -.055, .10), (.034, .13, .062), STEEL, .005, Rx(9))
    b.box((0, -.02, .093), (.039, .022, .07), STEEL, .004, Rx(9))
    b.tube([(0, .005, .066), (0, -.035, .06), (0, -.046, .03), (0, -.04, .0), (0, -.012, -.01)], .0042, WORN, 6)
    b.tube([(0, .0, .03), (0, -.026, .022)], .0035, STEEL, 5)
    b.wrap((0, .004, -.008), (0, -.116, -.045), .0215, RAG, 6)
    b.box((0, -.119, -.046), (.04, .012, .044), STEEL, .004, Rx(17))
    z = GUN['fore']
    b.wrap((.002, .028, z - .075), (.002, .028, z + .075), .031, WRAP, 7)
    for d in (-.05, .035):
        b.tube([(.002, .028, z + d - .003), (.002, .028, z + d + .003)], .0355, WORN, 8, flat=True)
    # bolt, sights
    b.tube([(-.03, .07, .0), (-.068, .074, -.005)], .006, WORN, 6)
    b.tube([(-.064, .074, -.005), (-.078, .075, -.006)], [.011, .009], RUBBER, 7)
    b.box((0, .095, -.02), (.034, .012, .13), PLATE, .003)
    b.box((.011, .107, -.06), (.008, .016, .012), STEEL, .002)
    b.box((-.011, .107, -.06), (.008, .016, .012), STEEL, .002)
    b.tube([(0, .075, .655), (0, .104, .66), (0, .108, .648)], .004, WORN, 5)
    # skeletal shoulder stock
    b.tube([(0, .07, -.085), (0, .068, -.18), (0, .045, -.31)], .011, STEEL, 8)
    b.tube([(0, .02, -.085), (0, -.02, -.17), (.004, -.062, -.30)], .0095, RUST, 8)
    b.wrap((0, .066, -.17), (0, .052, -.27), .0185, RAG, 4)
    b.tube([(0, .05, -.2), (.003, -.02, -.22)], .006, WORN, 6)
    b.box((0, -.012, -.318), (.044, .15, .03), RUBBER, .009, Rx(6))
    b.box((0, -.012, -.301), (.034, .14, .008), WORN, .002, Rx(6))
    return b.part()


def bar():
    b = Build(11)
    b.tube([(0, 0, -.16), (0, 0, .1), (0, .002, .38), (0, 0, .70)], [.017, .017, .0165, .015], STEEL, 6, flat=True)
    b.tube([(0, 0, .70), (0, .012, .735), (0, .04, .76), (0, .075, .768)], [.016, .015, .012, .006], HEAT, 6, flat=True, cap_tile=WORN)
    b.tube([(0, 0, -.16), (0, -.004, -.19), (0, -.03, -.205), (0, -.062, -.195)], [.018, .017, .013, .007], RUST, 6, flat=True, cap_tile=WORN)
    b.wrap((0, 0, -.11), (0, 0, .07), .0235, RAG, 7)
    b.wrap((0, 0, .115), (0, 0, .255), .0225, WRAP, 6)
    blade = [(.27, -.005), (.31, -.085), (.34, -.11), (.40, -.128), (.435, -.117), (.45, -.138), (.52, -.146), (.545, -.13), (.56, -.15),
             (.625, -.15), (.668, -.118), (.65, -.07), (.672, -.005)]
    spans = [[8, 11, 10, 9], [12, 11, 8], [12, 8, 7, 6, 5], [12, 5, 4, 3, 0], [0, 3, 2, 1]]
    b.plate(blade, -.005, .005, STEEL, WORN, spans=spans)
    low = blade[1:11]
    for s in (-1, 1):      # ground bevel along the cutting edge
        for a, c in zip(low, low[1:]):
            p = [np.array([.0062 * s, a[1] + .026, a[0]]), np.array([.0062 * s, c[1] + .026, c[0]]),
                 np.array([.001 * s, c[1] - .006, c[0]]), np.array([.001 * s, a[1] - .006, a[0]])]
            if np.cross(p[1] - p[0], p[2] - p[0])[0] * s < 0:
                p.reverse()
            b.poly(p, WORN)
    b.plate([(.30, -.015), (.50, -.015), (.48, -.055), (.40, -.07), (.31, -.05)], .0062, .012, PLATE)
    b.plate([(.52, -.012), (.64, -.012), (.63, -.06), (.53, -.05)], -.012, -.0062, STEEL)
    for z, y in ((.335, -.04), (.40, -.052), (.465, -.04)):
        b.rivet(.012, y, z, 1, .0075)
    for z, y in ((.55, -.032), (.61, -.035)):
        b.rivet(-.012, y, z, -1, .0075)
    zs = np.linspace(.275, .665, 14)
    b.tube([(.011, -.014 + .002 * np.sin(i * 2.1), z) for i, z in enumerate(zs)], .007 + .002 * np.sin(np.arange(14) * 1.7), HEAT, 5, flat=True)
    b.tube([(-.011, -.014 + .002 * np.cos(i * 1.9), z) for i, z in enumerate(zs)], .007 + .002 * np.cos(np.arange(14) * 1.3), HEAT, 5, flat=True)
    for z in (.30, .50):
        b.tube([(0, 0, z - .008), (0, 0, z + .008)], .023, RUST, 6, flat=True)
    return b.part()


def maps(out):
    S = 512
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S
    P = np.stack([x, y, np.zeros_like(x)], -1)
    base, rough, metal, hgt = [np.zeros((2 * S, 4 * S) + s, np.float32) for s in ((3,), (), (), ())]
    for t in range(8):
        n, m, f = T.fbm(P + t, 5, 4, t * 7), T.fbm(P + t, 22, 3, t * 11), T.fbm(P + t, 90, 2, t * 13)
        scratch = T.step(T.noise(P * np.array([4., 140., 1.]) + t, 1, t + 40), .78, .9) * T.step(m, .45, .65)
        one = np.ones_like(n)
        if t in (STEEL, PLATE, HEAT, RUBBER, WORN):
            hexa, r, me = {STEEL: ('3A3836', .55, .7), PLATE: ('57544F', .6, .6), HEAT: ('44403C', .42, .8), RUBBER: ('1E1C1B', .9, 0.), WORN: ('77736D', .4, .85)}[t]
            c = T.rgb(hexa) * (one * .78 + .45 * n)[..., None]
            rr, mm = one * r + (f - .5) * .18, one * me
            if t == HEAT:
                h = T.step(y + (n - .5) * .5, .1, .9)[..., None]
                c = c * .5 + .5 * np.where(h < .5, T.mix(c, T.rgb('8A6A3A'), h[..., 0] * 2), T.mix(T.rgb('6A4A55') * np.ones_like(c), T.rgb('3C4C63'), (h[..., 0] - .5) * 2))
            rust = T.step(n * .5 + m * .5, .56, .68) * {STEEL: .75, PLATE: .85, HEAT: .25, RUBBER: 0, WORN: .4}[t]
            c = T.mix(c, T.rgb('6E3B22') * (.7 + .6 * f.mean()), rust)
            c = T.mix(c, T.rgb('8F8A82'), scratch * (0 if t == RUBBER else .55))
            rr = rr + rust * .3; mm = mm * (1 - rust)
            z = m * .4 - scratch * .5 + rust * .4 + f * .2
        elif t == RUST:
            c = T.mix(T.rgb('6E3B22') * np.ones(n.shape + (3,), np.float32), T.rgb('34302D'), T.step(n, .42, .62))
            c = T.mix(c, T.rgb('7A5638'), T.step(m, .58, .72) * .5)
            c = T.mix(c, T.rgb('85807A'), scratch * .5)
            c = c * (.8 + .4 * f)[..., None]
            rr, mm = .85 - scratch * .35, .15 + scratch * .6
            z = m + f * .4
        else:
            weave = (np.sin(x * 2 * np.pi * 70) * np.sin(y * 2 * np.pi * 70)) * .5 + .5
            fold = np.sin((y + n * .12) * 2 * np.pi * 7) * .5 + .5
            c = T.rgb('4B4038' if t == RAG else '8C8272') * ((.62 + .3 * fold + .1 * weave) * (.8 + .4 * n))[..., None]
            c = T.mix(c, T.rgb('252220'), T.step(m, .55, .75) * .6)
            rr, mm = one * .93, one * 0
            z = fold * .8 + weave * .35
        c = T.mix(c, T.rgb('8C8A86'), T.step(n * .4 + f * .6, .62, .8) * .3)     # ash in the pits
        k = (slice((t // 4) * S, (t // 4 + 1) * S), slice((t % 4) * S, (t % 4 + 1) * S))
        base[k], rough[k], metal[k], hgt[k] = c, rr, mm, z
    dy, dx = np.gradient(hgt)
    nrm = np.stack([-dx * 2.2, dy * 2.2, np.ones_like(dx)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    T.save(out, 'ScavengerWeapons', base, nrm * .5 + .5, np.clip(rough, .2, 1), np.clip(metal, 0, 1))
