"""Burn zones: context (ground, heat exposure, clearances) and the library of damaged modules."""
import json, math, sys
from pathlib import Path

from bz_mesh import *
import bz_mesh

HERE = Path(__file__).resolve().parent
BURN = HERE.parent
ROOT = HERE.parents[2]
ART = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones'
sys.path.insert(0, str(ROOT / 'art/berms_variety_20261120'))
import bv_common as bv

LAYOUT = json.loads((BURN / 'layout.json').read_text())
SURVEY = json.loads((BURN / 'survey.json').read_text())['solids']   # what stands in the bowl now
ZONES = {z['id']: z for z in LAYOUT['zones']}
FIELD = bv.Field()
WIND = unit(V((1, 0, .4)))  # ash streams toward ENE
bz_mesh.DECALS.update(json.loads((HERE / 'decals.json').read_text()))

# burn intensity sources in zone offsets: x, height, z, radius, strength
SOURCES = {
    'cinderline': [(1, 2.6, -15.0, 8.0, 1.25), (-5, 1.2, -14.5, 2.6, .8), (7, 1.2, -14.5, 2.6, .8), (9, .3, 15.2, 2.5, .6),
                   (-15.5, .3, 5.2, 2.5, .6), (-12, 21, 13, 5.0, 1.2), (-1, .4, 1, 3.5, .45)],
    'bloomworks': [(16.5, 2.0, -14.5, 7.0, 1.2), (12.6, .6, -16.6, 3.0, .9), (9, .6, -20.5, 2.6, .7), (0, 2.5, 2.8, 8.0, .7),
                   (4.5, 5, 15, 6.0, .6)],
}


CACHE = {}


# hanger tops of the overhead pieces, from the hazard's `at` and `y`; the carriers are built into the structures
HANG = dict(c_roof=[(-2.3, -1.7, 1.5), (2.3, -1.7, 1.5), (-2.3, 1.7, 1.5), (2.3, 1.7, 1.5)],
            b_rib=[(-1.6, -1.2, 1.45), (1.65, -1.2, 1.45), (-1.6, 1.2, 1.45), (1.65, 1.2, 1.45)],
            b_lip=[(-1.5, .5, 1.45), (1.5, .5, 1.45), (-.6, 1.1, 1.45), (1.5, 1.1, 1.45)])


def hang_local(ctx, hid):
    """(origin of the hazard, hanger tops) in the structure's own axes."""
    h = next(h for h in ctx.z['hazards'] if h['id'] == hid)
    o = V((h['at'][0] - ctx.at[0], h['ground'] + h['y'] - ctx.base, h['at'][1] - ctx.at[1]))
    return o, [o + V((x, y, z)) for x, z, y in HANG[hid]]


def polyline_at(pts, v):
    """Point at share v along a polyline, by index."""
    f = clamp(v) * (len(pts) - 1)
    i = min(int(f), len(pts) - 2)
    return pts[i].lerp(pts[i + 1], f - i)


def on_lines(lines, lift=0.0):
    """Surface lying on two or more members: u steps across them, v runs along."""
    L_ = [[V(q) for q in ln] for ln in lines]

    def P(u, v):
        f = clamp(u) * (len(L_) - 1)
        i = min(int(f), len(L_) - 2)
        return polyline_at(L_[i], v).lerp(polyline_at(L_[i + 1], v), f - i) + UP * lift

    return P


def along_x(pts, x):
    for a, b in zip(pts[:-1], pts[1:]):
        if min(a.x, b.x) - 1e-6 <= x <= max(a.x, b.x) + 1e-6:
            return a.lerp(b, (x - a.x) / (b.x - a.x) if abs(b.x - a.x) > 1e-6 else 0)
    return pts[0] if abs(x - pts[0].x) < abs(x - pts[-1].x) else pts[-1]


def along_z(pts, z):
    for a, b in zip(pts[:-1], pts[1:]):
        if min(a.z, b.z) - 1e-6 <= z <= max(a.z, b.z) + 1e-6:
            return a.lerp(b, (z - a.z) / (b.z - a.z) if abs(b.z - a.z) > 1e-6 else 0)
    return pts[0] if abs(z - pts[0].z) < abs(z - pts[-1].z) else pts[-1]


def along_y(pts, y):
    for a, b in zip(pts[:-1], pts[1:]):
        if a.y <= y <= b.y:
            return a.lerp(b, (y - a.y) / max(b.y - a.y, 1e-6))
    return pts[-1]


def seg_d(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / max(dx * dx + dz * dz, 1e-9))
    return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dz * t)


class Ctx:
    """A piece's origin in a zone. Local (0, 0, 0) is `at` at world height `base`."""

    def __init__(self, zone, at, base):
        self.z, self.at, self.base = zone, at, base
        self.cx, self.cz = zone['centre']
        self.src = []
        for x, h, z, r, k in SOURCES[zone['id']]:
            g = float(FIELD.ground(self.cx + x, self.cz + z))
            self.src.append((V((x - at[0], g + h - base, z - at[1])), r, k))
        self._g = {}
        self.col = None
        self.anchors = {}
        self.seed = zone['id']
        if 'standing' not in CACHE.setdefault(zone['id'], {}):
            R = zone['radius'] + 10
            CACHE[zone['id']]['standing'] = list({
                (o['min'][0] - self.cx, o['min'][2] - self.cz, o['max'][0] - self.cx, o['max'][2] - self.cz)
                for o in SURVEY if o['max'][0] > self.cx - R and o['min'][0] < self.cx + R
                and o['max'][2] > self.cz - R and o['min'][2] < self.cz + R})
        self.standing = CACHE[zone['id']]['standing']

    def g(self, x, z):
        k = (round(x, 3), round(z, 3))
        if k not in self._g:
            self._g[k] = float(FIELD.ground(self.cx + self.at[0] + x, self.cz + self.at[1] + z)) - self.base
        return self._g[k]

    def on(self, x, z, h=0.0):
        return V((x, self.g(x, z) + h, z))

    def local(self, p):
        return p[0] - self.at[0], p[1] - self.at[1]

    def exposure(self, c):
        best, way = 0.0, UP
        for s, r, k in self.src:
            d = s - c
            L = d.length
            e = k * max(0.0, 1 - L / (r * 1.9))
            if e > best:
                best, way = e, d / max(L, 1e-6)
        return best, way

    def steel(self, paint=True, bias=0.0, key=0.0):
        """Wear radiates from the sources: bare heat-tinted toward them, scale nearby, rust and paint turned away."""

        def pick(c, n):
            e, d = self.exposure(c)
            f = n.dot(d)
            w = nz(c, .37, key) * .3 + nz(c, 1.4, key + 3) * .06
            e += bias
            if e + w * .5 + .22 * f > .55 and f > -.05:
                return 'SteelHeat'
            if paint and f < w and e < .62 + w and nz(c, .22, key + 9) > -.42 and n.y < .8:
                return 'SteelPaint'
            return 'SteelRust' if e + w < .2 and nz(c, .55, key + 5) > .16 else 'Steel'

        return pick

    def sooted(self, clean, dark='Char', bias=0.0):
        def pick(c, n):
            e, d = self.exposure(c)
            w = nz(c, .7) * .2
            return dark if e + bias + w + .15 * n.dot(d) > .78 else clean

        return pick

    def free(self, x, z, r, nodes=.9, boxes=True, route=.45):
        """Dressing at zone offset (x, z), radius r: clear of routes, stands, spawns, entries and solid footprints."""
        Z_ = self.z
        for rt in Z_['routes'].values():
            for a, b in zip(rt['points'][:-1], rt['points'][1:]):
                if seg_d((x, z), a, b) < r + route:
                    return False
        for s in Z_['salvage']:
            if math.dist((x, z), s['at']) < r + nodes:
                return False
        for t in Z_['threats']:
            for _, p, _ in t['spawns']:
                if math.dist((x, z), p) < r + .8:
                    return False
        for p in Z_['entries'].values():
            if math.dist((x, z), p) < r + 1.4:
                return False
        if boxes:
            for x0, z0, x1, z1 in self.standing:    # leave existing rocks, scrub and props alone
                if x0 - r < x < x1 + r and z0 - r < z < z1 + r:
                    return False
            for b in Z_['structures'].values():
                if abs(x - b['at'][0]) < b['size'][0] / 2 + r and abs(z - b['at'][1]) < b['size'][1] / 2 + r:
                    return False
        return True


# ------------------------------------------------------------------ colliders (skipped unless LOD0 passes a collider part)
def cbox(C, c, s, ax=None):
    if C is not None:
        C.box(c, s, None, ax=ax)


def cseg(C, a, b, w, h, hint=UP):
    if C is not None:
        a, b = V(a), V(b)
        C.box((a + b) / 2, (w, h, (b - a).length), None, ax=along(a, b, hint=hint))


def cpost(C, x, z, y0, y1, w, d=None):
    cbox(C, ((x), (y0 + y1) / 2, z), (w, y1 - y0, d or w))


def ccyl(C, c, r, y0, y1, sides=8):
    if C is not None:
        C.sweep([V((c[0], y0, c[2])), V((c[0], y1, c[2]))], circle(sides, r, phase=math.pi / sides), None)


# ------------------------------------------------------------------ small parts
def ash_cap(p, pts, w=.14, h=.025, key=0):
    """Ash lying along a top surface: a low uneven ridge with tapered ends."""
    key = num(key)
    if not p.d1:
        return
    P = catmull(pts, 1)
    L = sum((b - a).length for a, b in zip(P[:-1], P[1:]))
    if L < .15:
        return
    n = max(2, int(L / (.22 if p.d0 else .8)))
    out = []
    for i in range(n + 1):
        d = L * i / n
        for a, b in zip(P[:-1], P[1:]):
            s = (b - a).length
            if d <= s + 1e-5:
                out.append((a.lerp(b, d / max(s, 1e-6)), unit(b - a)))
                break
            d -= s
    last = None
    for i, (q, t) in enumerate(out):
        side = unit(t.cross(UP), X) * w * .5
        e = min(1.0, .15 + min(i, len(out) - 1 - i) * .9)
        k = e * (.8 + .6 * nz(q, 3.1, key))
        ring = [p.vert(q - side * k + UP * .002), p.vert(q + UP * max(.004, h * k * (1 + nz(q, 5.0, key + 2)))),
                p.vert(q + side * k * .9 + UP * .002)]
        if last:
            for j in range(2):
                p.out_face([last[j], ring[j], ring[j + 1], last[j + 1]], q - UP * .3, 'Ash', True)
        last = ring


def ash_patch(p, c, rx, rz, h=.05, key=0, mat='Ash'):
    if p.d1:
        p.lump(c, (rx * .85, h * .8, rz * .8), mat, amp=.85, rings=5, segs=13, key=key, f=2.4, flat=0.0)


def gusset(p, o, a, b, th=.02, mat='Steel'):
    """Triangular plate with legs a and b from o."""
    if not p.d0:
        return
    o, a, b = V(o), V(a), V(b)
    ax, ay = unit(a), unit(b)
    p.prism([(0, 0), (a.length, 0), (a.length * .12, b.length), (0, b.length)], o - unit(ax.cross(ay)) * th / 2, ax, ay, th, mat)


def footing(p, C, ctx, x, z, size=.55, top=.22, key=0, yaw=0.0, broken=True):
    g = ctx.g(x, z)
    r = p.el('footing', key, x, z)
    A = frame(yaw + r.uniform(-4, 4))
    y0, y1 = g - .6, g + top
    p.box((x, (y0 + y1) / 2, z), (size, y1 - y0, size), 'Concrete', ax=A, cham=.035, skip_bottom=True)
    if p.d0:
        ash_patch(p, (x - size * .15, y1, z + size * .1), size * .3, size * .22, .03, key)
        if broken and r.random() < .7:
            q = A[0] * size * .5 * r.choice((-1, 1)) + A[2] * size * .5 * r.choice((-1, 1))
            p.chunk(V((x, y1 - .04, z)) + q, (.13, .1, .12), 'Rubble', key)
            rebar(p, V((x, y1 - .06, z)) + q * .8, unit(q) + UP * .3, 2, .25, key)
    cbox(C, (x, (g - .2 + y1) / 2, z), (size, y1 - g + .2, size), ax=A)
    return y1


def base_plate(p, c, w, mat, ax=None, bolts=True):
    A = ax or (X, UP, Z)
    c = V(c)
    if p.d1:
        p.box(c + UP * .015, (w, .03, w), mat, ax=A)
    if bolts:
        p.bolts([c + UP * .03 + A[0] * a * w * .36 + A[2] * b * w * .36 for a in (-1, 1) for b in (-1, 1)], UP, .03, .035,
                'Steel', frustum=True)


def column(p, C, ctx, base, top, w=.22, mat=None, bow=ZERO, kind='i', up=X, key=0, n=6, caps=True, hit=True):
    """Standing steel: never plumb, bowed, on a bolted plate."""
    base, top = V(base), V(top)
    m = mat or ctx.steel(key=key * 1.0 if isinstance(key, (int, float)) else 0.0)
    pts = []
    for i in range(n + 1):
        t = i / n
        q = base.lerp(top, t) + V(bow) * math.sin(t * math.pi) ** 1.3
        q += V((nz(q, .9, 4), 0, nz(q, .9, 8))) * .035 * math.sin(t * math.pi)
        pts.append(q)
    p.beam(pts, w, w * 1.15 if kind == 'i' else w, m, kind, up=up)
    if caps:
        base_plate(p, base, w * 1.9, m)
        a = unit(V(up) - UP * V(up).dot(UP), X)
        for s in (-1, 1):
            gusset(p, base + UP * .03 + a * s * w * .5, a * s * w * .4, UP * w * .8, .018, 'Steel')
    if hit and C is not None:
        hi = min(1.0, 2.6 / max(top.y - base.y, .1))
        q = pts[max(1, round(hi * n))]
        cseg(C, pts[0], q, w + .03, w + .05, hint=V(up))
    return pts


def truss(p, a, b, depth, n, mat, drop=0.0, missing=(), w=.11, broken=None):
    a, b = V(a), V(b)
    top = [a.lerp(b, i / n) - UP * drop * math.sin(i / n * math.pi) ** 2 for i in range(n + 1)]
    bot = [q - UP * depth * (.35 + .65 * math.sin(i / n * math.pi) ** .4) + V((nz(q, .8), 0, nz(q, .8, 5))) * drop * .15
           for i, q in enumerate(top)]
    end = n + 1 if broken is None else broken
    p.beam(top[:end], w * 1.3, w * 1.3, mat, 'c')
    p.beam(bot[1:max(3, end - 1)], w, w, mat, 'l')
    if p.d1:
        for i in range(0, min(n, end - 1)):
            if i in missing or (p.lod == 1 and i % 2):
                continue
            q0, q1 = (bot[i], top[i + 1]) if i % 2 else (top[i], bot[i + 1])
            m = (q0 + q1) / 2 + V((nz(q0, 1.3), nz(q0, 1.3, 2), 0)) * drop * .12
            p.beam([q0, m, q1] if p.d0 else [q0, q1], w * .65, w * .65, mat, 'l')
            if p.d0:
                p.bolts([q1 + V((0, 0, .05))], (b - a).cross(UP), .025, .02)
    return top, bot


def flange(p, c, axis, r, mat='Steel', th=.05, bolts=8, gap=0.0, skew=0.0):
    c, d = V(c), unit(V(axis))
    a, b, _ = along(ZERO, d)
    d2 = unit(d + a * skew)
    for s, dd in ((-1, d), (1, d2)):
        o = c + dd * s * (th / 2 + gap / 2)
        p.tube([o - dd * th / 2, o + dd * th / 2], r * 1.45, mat, sides=12 if r > .12 else 8)
        if p.d0 and bolts:
            a, b, _ = along(ZERO, dd)
            p.bolts([o + dd * s * th / 2 + (a * x + b * y) * r * 1.24 for x, y in circle(bolts)], dd * s, max(.016, r * .13),
                    max(.015, r * .12), 'SteelRust', frustum=True)


def wheel(p, c, axis, r, mat='SteelRust', spokes=4, t=.018):
    c = V(c)
    a, b, _ = along(ZERO, V(axis))
    s = 14 if p.d0 else 6
    ring = [c + (a * x + b * y) * r for x, y in circle(s)]
    p.tube(ring + [ring[0]], t, mat, sides=5, caps=False)
    if p.d1:
        for x, y in circle(spokes, phase=.4):
            p.tube([c, c + (a * x + b * y) * r], t * .7, mat, sides=4)
        p.tube([c - unit(V(axis)) * .05, c + unit(V(axis)) * .03], t * 1.8, mat, sides=6)


def valve(p, c, axis, r, mat, up=UP, tilt=0.15):
    c, d = V(c), unit(V(axis))
    u = unit(V(up) + d.cross(V(up)) * tilt)
    p.tube([c - d * r * 1.5, c - d * r * .6, c, c + d * r * .6, c + d * r * 1.5], r, mat, scale=[1, 1.25, 1.5, 1.25, 1])
    for s in (-1, 1):
        flange(p, c + d * s * r * 1.75, d, r, mat)
    p.tube([c, c + u * r * 2.2], r * .55, mat)
    if p.d1:
        p.tube([c + u * r * 2.2, c + u * r * 3.5], r * .16, 'Steel')
        wheel(p, c + u * r * 3.4, u, max(.14, r * 1.2))


def pipe(p, pts, r, mat, joints=(), collar=None, cap_mat=None, sides=None):
    P = [V(q) for q in pts]
    p.tube(P, r, mat, cap_mat=cap_mat, sides=sides)
    if not p.d1:
        return
    for i in joints:
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        if collar:
            d = unit(b - a)
            p.tube([P[i] - d * .05, P[i] + d * .05], r * 1.12, collar)
        else:
            flange(p, P[i], b - a, r, mat)


def corrugated(p, o, ax, ay, w, h, mat='Sheet', key=0, torn=.5, deform=None, period=.25, th=.007, res=.34, surf=None):
    """Profiled sheet from corner o: ax spans w (ribs run along ay), front = ax x ay; torn and buckled."""
    o, ax, ay = V(o), unit(V(ax)), unit(V(ay))
    n = unit(ax.cross(ay))
    s = key * 3.17 if isinstance(key, (int, float)) else rng(key).random() * 40
    p.off = (s % 1.0, (s * .37) % 1.0)

    def P(u, v):
        a, b = u * w, v * h
        q = surf(u, v) if surf else o + ax * a + ay * b
        slack = .18 if surf else 1.0        # a sheet resting on members keeps to them
        d = fbm((a * .7 + s, b * .7, s), 1.0, 2) * .12 * torn * slack
        curl = max(0.0, abs(u - .5) * 2 - .55) ** 2 * torn * .35 * slack * nz((s, b * .5, u > .5), 1.3)
        rib = (.024 * math.sin(a / period * TAU)) if p.d0 else 0.0
        q += n * (rib + d + curl)
        if deform:
            q = deform(u, v, q)
        return q

    def keep(u, v):
        e = min(u * w, (1 - u) * w, v * h, (1 - v) * h)
        e2 = min((1 - v) * h * .8, e + .1)
        a = e2 - torn * (.12 + .5 * max(0.0, fbm((u * w * 1.1 + s, v * h * 1.1, 2.0), 1.1, 3, s) + .12))
        hole = fbm((u * w * .8 - s, v * h * .8, 7.0), 1.6, 2, s) + .62 - torn * .33
        return min(a + .02, hole)

    nu = max(2, int(round(w / period * 4))) if p.d0 else max(2, int(w / .7))
    nv = max(2, int(round(h / res)))
    p.shell(nu, nv, P, th if p.d1 else 0, mat, keep=keep if (torn > 0 and p.d1) else None, uvm=(w, h), smooth=True)
    if p.lod == 2:  # seen from both sides at distance
        p.shell(nu, nv, lambda u, v: P(1 - u, v), 0, mat, uvm=(w, h))


def plate(p, o, ax, ay, w, h, mat, key=0, torn=.3, bend=None, th=.012, res=.25, rivets=False, warp=.05, surf=None):
    o, ax, ay = V(o), unit(V(ax)), unit(V(ay))
    n = unit(ax.cross(ay))
    s = rng('plate', key).random() * 30
    p.off = (s % 1.0, (s * .41) % 1.0)

    def P(u, v):
        q = (surf(u, v) if surf else o + ax * u * w + ay * v * h) + n * fbm((u * w + s, v * h, s), .9, 2) * warp
        return bend(u, v, q) if bend else q

    def keep(u, v):
        e = min(u * w + .06, (1 - u) * w + .02, v * h + .06, (1 - v) * h + .02)
        return e - torn * (.5 * max(0.0, fbm((u * w * 1.3 + s, v * h * 1.3, 0), 1.2, 3, s) + .25))

    p.shell(max(1, round(w / res)), max(1, round(h / res)), P, th, mat, keep=keep if (torn and p.d1) else None,
            uvm=(w, h), smooth=True)
    if rivets and p.d0:
        pts = []
        for v in (.08, .92):
            for i in range(int(w / .18) + 1):
                u = clamp((i + .5) * .18 / w)
                if not torn or keep(u, v) > .02:
                    pts.append(P(u, v))
        p.bolts(pts, n, .022, .014, 'Steel')


def rebar(p, c, d, n=3, L=.45, key=0, spread=.12, r=.012, mat='SteelRust'):
    if not p.d0:
        return
    c, d = V(c), unit(V(d))
    R = rng('rebar', key, round(c.x, 2), round(c.y, 2), round(c.z, 2))
    a, b, _ = along(ZERO, d)
    for _ in range(n):
        k_ = min(spread, .16)
        q = c + a * R.uniform(-spread, spread) + b * R.uniform(-k_, k_) * .5
        l = L * R.uniform(.5, 1.2)
        m = q + d * l * .55 + a * R.uniform(-.06, .06)
        e = m + (d * l * .45 + (a * R.uniform(-1, 1) - UP * R.uniform(-.2, .8)) * l * .3)
        p.tube([q - d * .05, m, e], r, mat, sides=4)


def cable(p, pts, r=.022, mat='Char', sides=5):
    if p.lod == 2 and r < .04:
        return
    if p.lod == 1 and r < .015:
        return
    p.tube(pts, r, mat, sides=sides)


def loom(p, a, b, drop, n=4, r=.022, key=0, mat='Char'):
    R = rng('loom', key)
    for i in range(n if p.d0 else min(2, n)):
        o = V((R.uniform(-.07, .07), R.uniform(-.05, .05), R.uniform(-.07, .07)))
        cable(p, sag(V(a) + o, V(b) + o * .4, drop * R.uniform(.7, 1.25), 10), r * R.uniform(.7, 1.3),
              'Copper' if i % 4 == 2 else mat)


def railing(p, C, pts, mat, h=.92, key=0, missing=(), bent=(), hit=True, posts=1.2):
    P = [V(q) for q in pts]
    R = rng('rail', key)
    for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
        if i in missing:
            if p.d0:
                p.tube([a, a + UP * h * .4, a + UP * h * .5 + (b - a) * .12], .028, mat, sides=5)
            continue
        d = (b - a)
        side = unit(d.cross(UP))
        push = side * (R.uniform(.12, .3) if i in bent else R.uniform(-.03, .03))
        top_a, top_b = a + UP * h, b + UP * h
        mid = (top_a + top_b) / 2 + push - UP * (.2 if i in bent else .02)
        p.tube([top_a, top_a.lerp(mid, .6), mid, top_b.lerp(mid, .6), top_b] if p.d0 else [top_a, mid, top_b], .032, mat, sides=6)
        if p.d1:
            p.tube([a + UP * h * .5, (a + b) / 2 + UP * h * .5 + push * .5, b + UP * h * .5], .022, mat, sides=4)
            p.beam([a + UP * .06, b + UP * .06], .012, .1, mat, 'r')
        n = max(1, round(d.length / posts))
        for j in range(n + 1):
            if j == n and i < len(P) - 2:
                continue
            q = a + d * j / n
            t = q + UP * h + (push if 0 < j < n else ZERO)
            p.beam([q, t], .048, .048, mat, 'r')
            p.bolts([q + UP * .07 + side * .026], side, .018, .015)
        if hit:
            cseg(C, (a + UP * h * .5), (b + UP * h * .5), .06, h)


def mound_top(p, f0, ctx):
    """Height function over the faces made since f0 (a mound), falling back to the ground."""
    mound = []
    for f in p.f[f0:]:
        for j in range(1, len(f) - 1):
            T = (p.v[f[0]], p.v[f[j]], p.v[f[j + 1]])
            mound.append((min(q.x for q in T), max(q.x for q in T), min(q.z for q in T), max(q.z for q in T), T))

    def top(a, b):
        best = ctx.g(a, b)
        for x0, x1, z0, z1, (A, B, D) in mound:
            if not (x0 - .01 <= a <= x1 + .01 and z0 - .01 <= b <= z1 + .01):
                continue
            den = (B.z - D.z) * (A.x - D.x) + (D.x - B.x) * (A.z - D.z)
            if abs(den) < 1e-9:
                continue
            u = ((B.z - D.z) * (a - D.x) + (D.x - B.x) * (b - D.z)) / den
            v = ((D.z - A.z) * (a - D.x) + (A.x - D.x) * (b - D.z)) / den
            if u >= -.01 and v >= -.01 and u + v <= 1.01:
                best = max(best, u * A.y + v * B.y + (1 - u - v) * D.y)
        return best

    return top


def rubble(p, ctx, x, z, rx, rz, h=.3, n=14, key=0, bar=True, mat='Rubble'):
    r = p.el('rubble', key, x, z)
    f0 = len(p.f)
    p.drift((x, 0, z), rx, rz, h, mat, ctx.g, yaw=r.uniform(0, 180), crest=.05, key=r.random())
    top = mound_top(p, f0, ctx)
    for i in range(n):
        a, d = r.uniform(0, TAU), math.sqrt(r.random())
        sz = r.uniform(.07, .24) * (1.35 - .6 * d)
        if (p.lod == 1 and sz < .16) or (p.lod == 2 and sz < .24):
            continue
        q = V((x + math.cos(a) * rx * d, 0, z + math.sin(a) * rz * d))
        q.y = top(q.x, q.z) + sz * .1
        m = ('Rubble', 'Concrete', 'Masonry', 'Char', mat)[r.randrange(5)]
        if r.random() < .3:
            p.box(q, (sz * 2.2, sz * .9, sz * 1.1), m, ax=frame(r.uniform(0, 360), r.uniform(-35, 35), r.uniform(-30, 30)), cham=.015)
        else:
            p.chunk(q, (sz * r.uniform(.8, 1.4), sz * r.uniform(.5, .9), sz), m, (key, i))
    if bar:
        for i in range(3):
            a = r.uniform(0, TAU)
            c_ = (x + math.cos(a) * rx * .4, z + math.sin(a) * rz * .4)
            rebar(p, V((c_[0], top(*c_) - .02, c_[1])),
                  V((math.cos(a), .9, math.sin(a))), 2, .6, (key, i), spread=.05)


def wall(p, C, ctx, a, b, top, th=.3, mat='Masonry', holes=(), key=0, step=.5, course=.25, bar=None, hit_h=None):
    """Broken wall a -> b, outer face = right of travel. top(s) and holes (s0, s1, y0, y1) are heights over the ground there."""
    a, b = V((a[0], 0, a[1])), V((b[0], 0, b[1]))
    L = (b - a).length
    d = unit(b - a)
    out = UP.cross(d)
    p.el('wall', key)
    p.off = (p.off[0], 0)
    q = lambda s: a + d * s
    g = lambda s: ctx.g(q(s).x, q(s).z)
    over = top
    top = lambda s: over(s) + g(min(L, max(0.0, s)))
    holes = [(s0, s1, y0 + g((s0 + s1) / 2) if y0 > .05 else 0.0, y1 + g((s0 + s1) / 2)) for s0, s1, y0, y1 in holes]
    cuts = sorted({0.0, L, *[c for h in holes for c in h[:2]]})
    st = step if p.d0 else step * (2 if p.d1 else 4)
    core = 'Rubble'
    built = []      # (s0, s1, top) of what was really built, for whatever sits or is painted on it

    def crest(s0, s1):
        ys = [y for a_, b_, y in built if b_ > s0 and a_ < s1]
        return min(ys) if ys else g(clamp((s0 + s1) / 2, 0, L)) + .3

    def topline(s0, s1):
        pts, y_last = [], None
        s = s0
        while s < s1 - 1e-4:
            e = min(s1, (math.floor(s / st + 1e-4) + 1) * st)
            m = (s + e) / 2
            y = top(m) + fbm((m, key if isinstance(key, (int, float)) else 1.0, 2.2), .9, 2) * .35
            if course and p.d0:
                y = round(y / course) * course
            y = max(g(m) + .3, y)
            if y_last is None:
                pts.append((s, y + .02))
            elif abs(y - y_last) > .01:
                jit = .05 * nz((s * 3, y * 3, 1.0), 1.0) if p.d0 else 0
                pts += [(s + abs(jit) * .4, (y + y_last) / 2 + jit * .5), (s + abs(jit) * .7 + .01, y + .015)] if p.d0 else [(s, y_last), (s, y)]
            pts.append((e, y - .03 + .05 * nz((e * 2.3, y, 0), 1.0)))
            built.append((s, e, y))
            y_last = y
            s = e
        return pts

    for i, (s0, s1) in enumerate(zip(cuts[:-1], cuts[1:])):
        if s1 - s0 < .02:
            continue
        m = (s0 + s1) / 2
        g0 = min(g(s0), g(s1), g(m))
        hole = next((h for h in holes if h[0] <= m <= h[1]), None)
        spans = []
        if hole:
            if hole[2]:
                spans.append([(s0, g0 - .6), (s1, g0 - .6), (s1, hole[2] - .04 * nz((s1, 3, 0))), (m, hole[2] - .07), (s0, hole[2])])
            T = topline(s0, s1)
            if min(y for _, y in T) > hole[3] + .15:
                spans.append([(s0, hole[3]), (s1, hole[3])] + T[::-1])
                p.beam([q(s0 - .12) + UP * (hole[3] + .05), q(s1 + .12) + UP * (hole[3] + .02)], th * .95, .12, ctx.steel(), 'c')
                w = min((s1 - s0) * .85, (min(y for _, y in T) - hole[3]) / 1.44 + .05)
                if w > .3:
                    for side, r_dir in ((1, d), (-1, -d)):
                        p.decal('soot', q(m) + out * side * th / 2 + UP * (hole[3] + w * .68), r_dir * (w * .6), UP * w * .68)
        else:
            spans.append([(s0, g0 - .6), (s1, g0 - .6)] + topline(s0, s1)[::-1])
        for poly in spans:
            p.prism(poly, q(0) + out * th / 2, d, UP, th, mat, edge=core, rough=.05)
        if C is not None:
            lo = [(g0 - .1, hole[2])] if hole and hole[2] else [] if hole else [(g0 - .1, top(m))]
            for y0, y1 in lo:
                y1 = min(y1, hit_h) if hit_h else y1
                cbox(C, q(m) + UP * (y0 + y1) / 2, (th, y1 - y0, s1 - s0), ax=(out, UP, d))
    if p.d0:
        R = rng('walltop', key)
        for i in range(int(L * 1.1)):
            s = R.uniform(.1, L - .1)
            if any(h[0] - .1 < s < h[1] + .1 for h in holes):
                continue
            y = crest(s - .17, s + .17)
            c = q(s)
            if bar or mat == 'Concrete':
                rebar(p, c + UP * (y - .12), UP + d * R.uniform(-.4, .4), 2, .5, (key, i), spread=.035)
            elif R.random() < .4:
                p.box(c + UP * (y + .045) + out * R.uniform(-.06, .06), (th * .7, .14, .3), mat,
                      ax=(out, UP.lerp(d, R.uniform(-.1, .1)).normalized(), d), cham=.02)
            else:
                ash_patch(p, c + UP * (y - .012), .25, th * .4, .04, i)
        for i in range(int(L * 1.6)):        # what has fallen out of it lies at the foot
            s = R.uniform(.1, L - .1)
            o_ = out * R.choice((-1, 1)) * R.uniform(th / 2 + .02, th / 2 + .42)
            c = q(s) + o_
            c.y = ctx.g(c.x, c.z) + .03
            if i % 3:
                p.box(c, (.2, .13, R.uniform(.18, .36)), mat, ax=frame(R.uniform(0, 180), R.uniform(-14, 14), R.uniform(-20, 20)), cham=.02)
            else:
                p.chunk(c, (.13, .07, .11), 'Rubble', (key, i), n=7)
        for i in range(int(L / 2.2)):
            s = R.uniform(.4, L - .4)
            if any(h[0] - .6 < s < h[1] + .6 for h in holes) or not .56 < s < L - .56:
                continue
            side = R.choice((-1, 1))
            yc = min(crest(s - .56, s + .56) - .52, g(s) + 1.2)
            if yc < g(s) + .4:
                continue
            c = q(s) + out * side * th / 2 + UP * yc
            p.decal(R.choice(('crack', 'scorch', 'blast', 'streak')), c, d * side * .55, UP * .5, off=.007 + .003 * i)


def drum(p, c, r, h, mat, ax=UP, dent=.06, rings=True, key=0):
    c, ax = V(c), unit(V(ax))
    a, b, _ = along(ZERO, ax)
    pts = [c - ax * h / 2, c - ax * h / 6, c + ax * h / 6, c + ax * h / 2]
    R = rng('drum2', key)
    p.tube(pts, r, mat, sides=14, scale=[1, 1 - dent * R.random(), 1 - dent * 2 * R.random(), 1])
    if rings and p.d1:
        for q in (pts[0] + ax * .03, pts[1], pts[2], pts[3] - ax * .03):
            p.tube([q - ax * .025, q + ax * .025], r * 1.05, 'SteelRust', sides=14)


def motor(p, c, ax, r, L, mat, end='SteelRust', fins=True, copper=False):
    """Pump motor with cooling fins, end bells and junction box."""
    c, d = V(c), unit(V(ax))
    a, b, _ = along(ZERO, d)
    p.tube([c - d * L / 2, c + d * L / 2], r, mat, sides=14)
    p.tube([c + d * L / 2, c + d * (L / 2 + r * .25), c + d * (L / 2 + r * .45)], r * 1.04, end, sides=14, scale=[1, .95, .55])
    p.tube([c - d * (L / 2 + r * .4), c - d * L / 2], r * .75, end, sides=10)
    if fins and p.d0:
        for i, (x, y) in enumerate(circle(14, phase=.2)):
            if i % 5 == 3:
                continue
            o = a * x + b * y
            p.box(c + o * (r + .022), (.014, .05, L * .88), mat, ax=(d.cross(o), o, d))
    p.box(c + b * (r + .06), (r * .8, .16, r * .7), end, ax=(a, b, d), cham=.012)
    p.tube([c - d * (L / 2 + r * .8), c - d * L / 2], r * .16, 'Steel', sides=6)


def crystals(p, c, d, n=7, size=.4, key=0, spread=.8, mats=('Crystal', 'BloomGlass', 'BloomGlass', 'Crystal')):
    c, d = V(c), unit(V(d))
    R = rng('crystals', key, round(c.x, 2), round(c.z, 2))
    a, b, _ = along(ZERO, d)
    n = max(1, int(n * (1, .6, .3)[p.lod]))
    p.off = (R.random(), R.random())
    for i in range(n):
        t = R.uniform(0, TAU)
        k = R.random()
        o = a * math.cos(t) + b * math.sin(t)
        L = size * (1.1 if i == 0 else R.uniform(.28, .8))
        p.crystal(c + o * k * size * .3 - d * .05, d + o * (k * spread if i else .12), L, L * R.uniform(.12, .2),
                  mats[i % len(mats)], tip='Crystal' if i % 2 == 0 else None)


def tongue(p, pts, widths, heights, mat, ups=None, key=0.0, ground=None, nu=12, per=.22, lobes=.28):
    """Bloom or slag flow along a path: ropy, lobed, bulging cross-section."""
    key = num(key)
    P = [V(q) for q in pts]
    if len(P) < 2:
        return
    L = [0.0]
    for a, b in zip(P[:-1], P[1:]):
        L.append(L[-1] + (b - a).length)
    U_ = [V(u) for u in (ups or [UP] * len(P))]

    def at(v):
        d = v * L[-1]
        for i in range(len(P) - 1):
            if d <= L[i + 1] or i == len(P) - 2:
                t = clamp((d - L[i]) / max(L[i + 1] - L[i], 1e-6))
                return (P[i].lerp(P[i + 1], t), unit(P[i + 1] - P[i]), unit(U_[i].lerp(U_[i + 1], t)),
                        lerp(widths[i], widths[i + 1], t), lerp(heights[i], heights[i + 1], t))

    def tan(v):
        e = min(.04, .3 / L[-1])
        return unit(at(min(1, v + e))[0] - at(max(0, v - e))[0])

    def F(u, v):
        c, _, n, w, h = at(clamp(v))
        t = tan(clamp(v))
        s = unit(t.cross(n), X)
        n = s.cross(t)
        x = (u - .5) * 2
        w2 = w * (1 + lobes * fbm((c.x + x, c.y + c.z, key), 1.3, 2)) * min(1, .25 + (1 - v) * 7)
        q = c + s * x * w2
        bulge = max(0.0, 1 - x * x) ** .55
        rope = abs(nz((v * L[-1] * 1.2 + math.cos(x * 2) * .8, x * 2.2, key), 1.0))
        knob = max(0.0, fbm(q, 2.3, 3, key))
        hh = h * bulge * (.55 + .5 * rope + .7 * knob) * min(1, .2 + (1 - v) * 6)
        if ground:
            q = V((q.x, ground(q.x, q.z), q.z))
        return q + n * (hh - .05 * (1 - bulge))

    p.shell(nu, max(3, int(L[-1] / per)), F, 0, mat, smooth=True, uvm=(sum(widths) / len(widths) * 2, L[-1]))
    return F


def slump_petal(p, o, ax, out, w, L, curl, mat, inner, th=.03, key=0):
    """Torn strip of plate curling away: from edge o (width along ax), starts along +up then bends toward out."""
    o, ax, out = V(o), unit(V(ax)), unit(V(out))
    up = unit(out.cross(ax))
    if up.y < 0:
        up = -up
    sg = 1 if ax.cross(up).dot(out) > 0 else -1

    def P(u, v):
        a = curl * v
        r = L / max(abs(curl), .05)
        q = o + up * r * math.sin(a) + out * r * (1 - math.cos(a)) * (1 if curl >= 0 else 1)
        wid = w * (1 - .6 * v * v) * (1 + .3 * nz((u * 2, v * 2, key), 1.4))
        x = (u - .5) * sg
        return q + ax * x * wid + out * .06 * fbm((u * 2, v * 3, key), 1.5, 2) * v

    p.shell(max(3, int(w / .18)), max(3, int(L / .18)), P, th, mat, back=inner, edge='Steel', uvm=(w, L))


def carcass(p, C, ctx, x, z, yaw, mat, key=0, big=False):
    """Slumped burnt droid: plated torso, limbs, head. Returns the shoulder point."""
    s = 1.25 if big else 1.0
    A = frame(yaw)
    g = ctx.g(x, z)
    o = V((x, g, z))
    L = lambda a, b, c: o + (A[0] * a + UP * b + A[2] * c) * s
    T = frame(yaw, 22, 8)
    c = L(0, .36, 0)
    p.lump(V((x, min(g, ctx.g(x, z)) - .03, z)), (.46 * s, .2 * s, .4 * s), 'Char', amp=.5, rings=4, segs=10, key=3, flat=0.0)
    p.box(c, (.62 * s, .5 * s, .42 * s), mat, ax=T, cham=.06 * s)
    p.box(c + T[1] * .28 * s + T[2] * .03, (.5 * s, .16 * s, .34 * s), 'Steel', ax=T, cham=.04)
    p.box(c + T[2] * .22 * s, (.34 * s, .24 * s, .05 * s), 'SteelRust', ax=T, cham=.015)
    if p.d0:
        for i in range(4):
            p.box(c + T[2] * .25 * s + T[1] * (i - 1.5) * .05 * s, (.26 * s, .018, .03), 'Char', ax=T)
    p.tube([c + T[1] * .3 * s, c + T[1] * .42 * s + T[2] * .12 * s], .06 * s, 'Steel')
    h = c + T[1] * .46 * s + T[2] * .2 * s
    p.box(h, (.26 * s, .2 * s, .3 * s), mat, ax=frame(yaw + 25, -30, 15), cham=.05)
    p.tube([h + T[2] * .13 * s, h + T[2] * .19 * s], .045 * s, 'BloomGlass', sides=8)
    for side in (-1, 1):
        sh = c + T[0] * side * .38 * s + T[1] * .14 * s
        p.tube([sh - T[0] * .07, sh + T[0] * .07], .1 * s, 'SteelRust', sides=10)
        e = L(side * .62, .2, .05 if side > 0 else -.25)
        w = L(side * .55, .05, .5 if side > 0 else .1)
        if side > 0:
            p.tube([sh, e], .055 * s, mat)
            p.tube([e, w], .04 * s, 'Steel')
            p.tube([sh + T[2] * .08, e + T[2] * .07], .018, 'SteelHeat', sides=4)
            for i in range(3):
                p.beam([w, w + A[2] * .14 * s + A[0] * (i - 1) * .06], .025, .03, 'Steel', 'r')
        hip = L(side * .2, .18, .1)
        kn = L(side * .3, .28 if side < 0 else .12, .55)
        ft = L(side * .28, .06, .9 if side < 0 else .98)
        kn.y += ctx.g(kn.x, kn.z) - g
        ft.y = ctx.g(ft.x, ft.z) + .02
        p.tube([hip, kn], .07 * s, mat)
        p.tube([kn, ft], .05 * s, 'Steel')
        p.tube([kn - A[0] * .07, kn + A[0] * .07], .07 * s, 'SteelRust', sides=8)
        p.box(ft, (.15 * s, .08, .26 * s), 'Steel', ax=frame(yaw + side * 20), cham=.02)
    ash_patch(p, c + T[1] * .34 * s - T[2] * .05, .2 * s, .14 * s, .04, key)
    cbox(C, c, (.7 * s, .6 * s, .5 * s), ax=A)
    return c + T[0] * -.4 * s + T[1] * .14 * s, T


def in_box(x, z, size, m=0.0):
    return abs(x) <= size[0] / 2 + m and abs(z) <= size[1] / 2 + m
