"""Burn zones mesh kit core (Blender 5.2, headless).

Everything is authored in Unity axes (X east, Y up, Z north) in metres, relative to the piece's origin. `Part.to_object`
converts a point (x, y, z) to Blender (-x, -z, y) and reverses the winding (the map mirrors); glTFast maps it back.

A Part is built once per LOD by the same authoring function: primitives thin themselves by `self.lod`, and authoring
code guards small items with `p.d0` (LOD0 only) / `p.d1` (LOD0 and 1). Randomness comes from position noise or from
`rng(key)`, so all LODs share one layout.
"""
import math, random, zlib
from functools import lru_cache

import bpy
import bmesh
from mathutils import Vector as V
from mathutils.noise import noise as _noise

TAU = math.tau
UP = V((0, 1, 0))
X = V((1, 0, 0))
Z = V((0, 0, 1))
ZERO = V((0, 0, 0))

# metres per texture tile
TILE = dict(Steel=2, SteelRust=2, SteelPaint=2, SteelHeat=2, Sheet=2, HotMetal=1.2, Concrete=4, Masonry=4, Rubble=1.1,
            Char=1.4, Ember=1.1, Slag=1.4, Ash=1.4, Sand=2, Drift=2, BloomCrust=1.3, BloomGlass=1.2, Crystal=.7, Copper=.35,
            Cloth=.9, Decals=1)
# which family may stand in when a mesh has too many slots, nearest look first
STAND_IN = dict(SteelRust=('Steel', 'Slag', 'SteelPaint'), SteelPaint=('SteelRust', 'Steel', 'Sheet'), SteelHeat=('Steel', 'Slag', 'SteelRust'),
                Steel=('Slag', 'SteelRust', 'SteelHeat', 'Char'), Sheet=('SteelRust', 'Steel', 'SteelPaint'),
                Slag=('Steel', 'Char', 'SteelHeat', 'SteelRust', 'BloomCrust'), Char=('Slag', 'Steel', 'Ember', 'BloomGlass'),
                Concrete=('Masonry', 'Rubble', 'Ash'), Masonry=('Concrete', 'Rubble'), Rubble=('Concrete', 'Ash', 'Masonry', 'Slag'),
                Ash=('Rubble', 'Concrete', 'Slag'), Sand=('Ash', 'Rubble'), Copper=('SteelRust', 'Slag', 'Steel', 'Char'),
                Cloth=('Char', 'SteelRust', 'Slag'), Ember=('HotMetal', 'Char'), HotMetal=('Ember', 'SteelHeat', 'Steel'),
                BloomCrust=('BloomGlass', 'Slag'), BloomGlass=('BloomCrust', 'Crystal', 'Char'), Crystal=('BloomGlass', 'BloomCrust'))
LEVELLED = ('Masonry', 'Concrete')  # keep their courses on world height


def rng(*key):
    return random.Random(zlib.crc32(repr(key).encode()))


def num(key):
    """Any key as a noise seed."""
    return float(key) if isinstance(key, (int, float)) else (zlib.crc32(repr(key).encode()) % 997) / 13.0


def nz(p, f=1.0, s=0.0):
    """Perlin in about -1..1."""
    return _noise(V((p[0] * f + s + .137, p[1] * f - s * .41 + .291, p[2] * f + s * .73 + .619)))


def fbm(p, f=1.0, octaves=3, s=0.0):
    t, a = 0.0, 1.0
    for i in range(octaves):
        t += a * nz(p, f, s + i * 7.1)
        f *= 2.07
        a *= .5
    return t / 1.6


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ss(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def v3(*p):
    return V(p[0] if len(p) == 1 else p)


def unit(v, fallback=UP):
    L = v.length
    return v / L if L > 1e-9 else fallback.copy()


def hdir(yaw):
    """Unity yaw in degrees: 0 = +Z, 90 = +X."""
    a = math.radians(yaw)
    return V((math.sin(a), 0, math.cos(a)))


def frame(yaw=0.0, pitch=0.0, roll=0.0):
    """Box axes: local x right, y up, z forward (yaw, then nose-up pitch, then roll about forward)."""
    f = hdir(yaw)
    r = UP.cross(f)
    p = math.radians(pitch)
    f2 = f * math.cos(p) + UP * math.sin(p)
    u = f2.cross(r)
    a = math.radians(roll)
    r2 = r * math.cos(a) + u * math.sin(a)
    return r2, f2.cross(r2), f2


def along(a, b, roll=0.0, hint=UP):
    """Box axes with local z from a to b."""
    f = unit(V(b) - V(a))
    h = X if abs(f.dot(hint)) > .995 else hint
    r = unit(h.cross(f))
    u = f.cross(r)
    t = math.radians(roll)
    r2 = r * math.cos(t) + u * math.sin(t)
    return r2, f.cross(r2), f


def newell(pts):
    n = V((0, 0, 0))
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return unit(n)


def catmull(pts, n):
    """Smooth polyline through pts, n spans per segment."""
    P = [V(p) for p in pts]
    if len(P) < 2 or n <= 1:
        return P
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    return out


def sag(a, b, drop, n):
    a, b = V(a), V(b)
    return [a.lerp(b, i / n) - UP * (drop * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]


@lru_cache(maxsize=None)
def circle(sides, rx=1.0, ry=None, phase=0.0):
    ry = rx if ry is None else ry
    return tuple((math.cos(phase + i * TAU / sides) * rx, math.sin(phase + i * TAU / sides) * ry) for i in range(sides))


def sec_rect(w, h):
    w, h = w / 2, h / 2
    return ((-w, -h), (w, -h), (w, h), (-w, h))


def sec_i(w, h, t=None):
    t = t or min(w, h) * .13
    t = max(t, .012)
    a, b, c = w / 2, h / 2, t / 2
    return ((-a, -b), (a, -b), (a, -b + t), (c, -b + t), (c, b - t), (a, b - t),
            (a, b), (-a, b), (-a, b - t), (-c, b - t), (-c, -b + t), (-a, -b + t))


def sec_c(w, h, t=None):
    t = t or max(.012, min(w, h) * .16)
    a, b = w / 2, h / 2
    return ((-a, -b), (a, -b), (a, -b + t), (-a + t, -b + t), (-a + t, b - t), (a, b - t), (a, b), (-a, b))


def sec_l(w, h, t=None):
    t = t or max(.01, min(w, h) * .16)
    a, b = w / 2, h / 2
    return ((-a, -b), (a, -b), (a, -b + t), (-a + t, -b + t), (-a + t, b), (-a, b))


class Part:
    def __init__(self, name='LOD0', lod=0, seed='bz', exposure=None, col=False):
        self.name, self.lod, self.seed, self.x, self.col = name, lod, seed, exposure, col
        self.v, self.f, self.fm, self.fs, self.fuv = [], [], [], [], []
        self.off = (0.0, 0.0)
        self.r = rng(seed)

    @property
    def d0(self):
        return self.lod == 0

    @property
    def d1(self):
        return self.lod <= 1

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def el(self, *key):
        """Start an element: its own random stream and texture offset."""
        self.r = rng(self.seed, *key)
        self.off = (self.r.random() * 3, self.r.random() * 3)
        return self.r

    def vert(self, p):
        self.v.append(V(p))
        return len(self.v) - 1

    def mat_of(self, mat, c, n):
        if self.col:
            return None
        while callable(mat):
            mat = mat(c, n)
        return mat

    def box_uv(self, p, n, mat):
        if abs(n.y) > .75:
            u, v = p.x, p.z
        else:
            r = unit(UP.cross(-n), X)
            up = (-n).cross(r)
            u, v = p.dot(r), p.dot(up)
        t = TILE.get(mat, 2)
        return (u / t + self.off[0], v / t + (0 if mat in LEVELLED else self.off[1]))

    def face(self, ids, mat, uv=None, smooth=False, n=None):
        """uv: per-corner metres (scaled by the material tile), or ('raw', coords)."""
        pts = [self.v[i] for i in ids]
        if n is None:
            n = newell(pts)
        m = self.mat_of(mat, sum(pts, V((0, 0, 0))) / len(pts), n)
        if m is None:
            uvs = None
        elif uv is None:
            uvs = [self.box_uv(p, n, m) for p in pts]
        elif uv[0] == 'raw':
            uvs = uv[1]
        else:
            t = TILE.get(m, 2)
            ov = 0 if m in LEVELLED else self.off[1]
            uvs = [(a / t + self.off[0], b / t + ov) for a, b in uv]
        self.f.append(tuple(ids))
        self.fm.append(m)
        self.fs.append(smooth)
        self.fuv.append(uvs)

    def out_face(self, ids, centre, mat, smooth=False):
        pts = [self.v[i] for i in ids]
        n = newell(pts)
        if n.dot(sum(pts, V((0, 0, 0))) / len(pts) - centre) < 0:
            ids = list(reversed(ids))
            n = -n
        self.face(ids, mat, smooth=smooth, n=n)

    # ------------------------------------------------------------ solids
    def box(self, c, s, mat='Steel', ax=None, cham=0.0, skip_bottom=False):
        c = V(c)
        A = ax or (X, UP, Z)
        h = [x / 2 for x in s]
        signs = [(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
        ch = min(cham, min(h) * .6) if (self.d0 and not self.col) else 0
        if ch <= 0:
            ids = {q: self.vert(c + A[0] * q[0] * h[0] + A[1] * q[1] * h[1] + A[2] * q[2] * h[2]) for q in signs}
            for ax_i in range(3):
                for sg in (-1, 1):
                    if skip_bottom and ax_i == 1 and sg < 0:
                        continue
                    j, k = (ax_i + 1) % 3, (ax_i + 2) % 3
                    q = []
                    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        e = [0, 0, 0]
                        e[ax_i], e[j], e[k] = sg, a, b
                        q.append(ids[tuple(e)])
                    self.out_face(q, c, mat)
            return
        ids = {}
        for q in signs:
            for m in range(3):
                d = [h[i] - (0 if i == m else ch) for i in range(3)]
                ids[q, m] = self.vert(c + A[0] * q[0] * d[0] + A[1] * q[1] * d[1] + A[2] * q[2] * d[2])
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            for sg in (-1, 1):
                if skip_bottom and i == 1 and sg < 0:
                    continue
                q = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    e = [0, 0, 0]
                    e[i], e[j], e[k] = sg, a, b
                    q.append(ids[tuple(e), i])
                self.out_face(q, c, mat)
            for a in (-1, 1):       # bevel along axis i, between the faces of j and k
                for b in (-1, 1):
                    e0, e1 = [0, 0, 0], [0, 0, 0]
                    e0[i], e0[j], e0[k] = -1, a, b
                    e1[i], e1[j], e1[k] = 1, a, b
                    self.out_face([ids[tuple(e0), j], ids[tuple(e1), j], ids[tuple(e1), k], ids[tuple(e0), k]], c, mat)
        for q in signs:
            self.out_face([ids[q, 0], ids[q, 1], ids[q, 2]], c, mat)

    def chunk(self, c, radii, mat='Rubble', key=0, n=9):
        """Broken masonry lump: hull of a jittered, turned block with knocked-off corners, never a pyramid."""
        c = V(c)
        r = rng(self.seed, 'chunk', key, round(c.x, 2), round(c.z, 2))
        bm = bmesh.new()
        A = frame(r.uniform(0, 180), r.uniform(-14, 14), r.uniform(-14, 14))
        signs = [(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
        cut = r.sample(range(8), {0: 2, 1: 1, 2: 0}[self.lod] if max(radii) < .3 else {0: 3, 1: 1, 2: 0}[self.lod])
        jit = [(r.uniform(.5, .92), r.uniform(.5, .92), r.uniform(.5, .92)) for _ in signs]
        for k, (q, j) in enumerate(zip(signs, jit)):
            p = V((q[0] * j[0], q[1] * j[1], q[2] * j[2]))
            if k in cut:        # a broken corner is a face, not a point
                pts = [p + V([-q[i] * j[i] * .7 if i == m else 0 for i in range(3)]) for m in range(3)]
            else:
                pts = [p]
            for e in pts:
                e = A[0] * e.x + A[1] * e.y + A[2] * e.z
                bm.verts.new((e.x * radii[0] * 1.2, e.y * radii[1] * 1.25, e.z * radii[2] * 1.2))
        res = bmesh.ops.convex_hull(bm, input=list(bm.verts))
        ids = {}
        self.off = (r.random(), r.random())
        for fc in [e for e in res['geom'] if isinstance(e, bmesh.types.BMFace)]:
            for vt in fc.verts:
                if vt not in ids:
                    ids[vt] = self.vert(c + vt.co)
            self.out_face([ids[vt] for vt in fc.verts], c, mat)
        bm.free()

    def sweep(self, pts, sec, mat='Steel', up=UP, smooth=False, caps=True, scale=None, roll=None, cap_mat=None):
        P = [V(p) for p in pts]
        P = [p for i, p in enumerate(P) if i == 0 or (p - P[i - 1]).length > 1e-5]
        N, M = len(P), len(sec)
        if N < 2:
            return
        ts = [unit(unit(P[min(i + 1, N - 1)] - P[i], unit(P[i] - P[i - 1]) if i else UP)
                   + unit(P[i] - P[i - 1]) if i else unit(P[1] - P[0])) for i in range(N)]
        h = V(up)
        if abs(ts[0].dot(unit(h))) > .985:
            h = X if abs(ts[0].x) < .9 else Z
        rings, length = [], [0.0]
        for i, p in enumerate(P):
            t = ts[i]
            r = unit(t.cross(h), X)
            u = r.cross(t)
            h = u
            if roll:
                a = math.radians(roll[i] if isinstance(roll, (list, tuple)) else roll * i / (N - 1))
                r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
            s = scale[i] if scale else 1.0
            rings.append([self.vert(p + r * (a * s) + u * (b * s)) for a, b in sec])
            if i:
                length.append(length[-1] + (p - P[i - 1]).length)
        per = [0.0]
        for j in range(M):
            a, b = sec[j], sec[(j + 1) % M]
            per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        flat = abs(unit(P[-1] - P[0]).y) < .6
        for i in range(N - 1):
            L0, L1 = length[i], length[i + 1]
            for j in range(M):
                k = (j + 1) % M
                a, b = per[j], per[j + 1]
                uv = [(L0, -a), (L1, -a), (L1, -b), (L0, -b)] if flat else [(a, L0), (a, L1), (b, L1), (b, L0)]
                self.face([rings[i][j], rings[i + 1][j], rings[i + 1][k], rings[i][k]], mat, uv, smooth)
        if caps:
            cm = cap_mat or mat
            self.face([self.vert(self.v[i]) for i in rings[0]], cm)
            self.face([self.vert(self.v[i]) for i in reversed(rings[-1])], cm)

    def beam(self, pts, w, h, mat='Steel', kind='i', up=UP, roll=None, t=None):
        if self.col or self.lod == 2 or (self.lod == 1 and max(w, h) < .17):
            sec = sec_rect(w, h)
        else:
            sec = dict(i=sec_i, c=sec_c, l=sec_l, r=lambda a, b, t=None: sec_rect(a, b))[kind](w, h, t)
        if self.lod == 2 and len(pts) > 3:
            n_ = len(pts) - 1
            idx = sorted({0, n_ // 2, n_} if n_ < 8 else {0, n_ // 4, n_ // 2, n_ * 3 // 4, n_})
            pts = [pts[i] for i in idx]
        elif self.lod == 1 and len(pts) > 5:
            pts = pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else [])
        if roll is not None and isinstance(roll, (list, tuple)) and len(roll) != len(pts):
            roll = roll[-1]
        self.sweep(pts, sec, mat, up=up, roll=roll)

    def tube(self, pts, r, mat='Steel', sides=None, caps=True, scale=None, cap_mat=None):
        s = sides or (14 if r >= .2 else 10 if r >= .08 else 6 if r >= .03 else 4)
        if self.lod == 1:
            s = max(3 if r < .03 else 4, int(s * .6))
        elif self.lod == 2:
            s = max(3, min(6, int(s * .4)))
        if self.lod and len(pts) > 3:
            step = 2 if self.lod == 1 else max(2, len(pts) // 2)
            idx = list(range(0, len(pts), step))
            if idx[-1] != len(pts) - 1:
                idx.append(len(pts) - 1)
            scale = [scale[i] for i in idx] if scale else None
            pts = [pts[i] for i in idx]
        self.sweep(pts, circle(s, r), mat, smooth=s > 5, caps=caps, scale=scale, cap_mat=cap_mat)

    def shell(self, nu, nv, fn, th=0.0, mat='Steel', back=None, edge=None, keep=None, wrap=False, smooth=True,
              fit=True, uvm=None):
        """Grid surface P(u, v), front = dP/du x dP/dv. torn borders follow keep(u, v) = 0."""
        k = (1, .55, .3)[self.lod]
        nu = max(6 if wrap else 1, int(round(nu * k)))
        nv = max(1, int(round(nv * k)))
        cols = nu if wrap else nu + 1
        U = [i / nu for i in range(nu + 1)]
        W = [j / nv for j in range(nv + 1)]
        field = None
        if keep is not None:    # the tear follows keep = 0 across the cells
            field = [[keep(U[i], W[j]) for j in range(nv + 1)] for i in range(cols)]
        par, polys = {}, []
        for i in range(nu):
            for j in range(nv):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                ids = [(a_ % cols if wrap else a_, b_) for a_, b_ in q]
                if field is None:
                    g = [1.0] * 4
                else:
                    g = [field[a_][b_] for a_, b_ in ids]
                    if max(g) <= 0:
                        continue
                poly = []
                for e in range(4):
                    f = (e + 1) % 4
                    A, B = q[e], q[f]
                    if g[e] > 0:
                        poly.append((ids[e], A))
                    if (g[e] > 0) != (g[f] > 0):
                        ra, rb, ga, gb = A, B, g[e], g[f]
                        ka, kb = ids[e], ids[f]
                        if kb < ka:         # the same point from either side
                            ra, rb, ga, gb, ka, kb = rb, ra, gb, ga, kb, ka
                        t = clamp(ga / (ga - gb), .04, .96)
                        poly.append(((ka, kb), (ra[0] + (rb[0] - ra[0]) * t, ra[1] + (rb[1] - ra[1]) * t)))
                if len(poly) >= 3:
                    for key, at in poly:
                        par.setdefault(key, at)
                    polys.append(poly)
        if not polys:
            return
        if keep is not None:    # no scraps hanging in the air where the tear cut them off
            up = {}

            def root(a_):
                while a_ in up:
                    a_ = up[a_]
                return a_

            for poly in polys:
                r0 = root(poly[0][0])
                for key, _ in poly[1:]:
                    r1 = root(key)
                    if r1 != r0:
                        up[r1] = r0
            size = {}
            for poly in polys:
                r0 = root(poly[0][0])
                size[r0] = size.get(r0, 0) + 1
            big = max(size.values())
            polys = [poly for poly in polys if size[root(poly[0][0])] >= max(2, big * .12)]
        if uvm is None:
            mid = [V(fn(u, W[nv // 2])) for u in U]
            su = [0.0]
            for i in range(nu):
                su.append(su[-1] + (mid[i + 1] - mid[i]).length)
            mid = [V(fn(U[cols // 2], w_)) for w_ in W]
            sv = [0.0]
            for j in range(nv):
                sv.append(sv[-1] + (mid[j + 1] - mid[j]).length)
        else:
            su = [u * uvm[0] for u in U]
            sv = [v * uvm[1] for v in W]

        def lin(S_, x):
            i = min(int(x), len(S_) - 2)
            return S_[i] + (S_[i + 1] - S_[i]) * (x - i)

        front, rear, pos = {}, {}, {}

        def vid(key, back_=False):
            d = rear if back_ else front
            if key not in d:
                u, v = par[key][0] / nu, par[key][1] / nv
                if key not in pos:
                    pos[key] = V(fn(u, v))
                p_ = pos[key]
                if back_:
                    e = 1e-3
                    v = clamp(v, e, 1 - e)
                    du = V(fn(u + e, v)) - V(fn(u - e, v))
                    dv = V(fn(u, v + e)) - V(fn(u, v - e))
                    p_ = p_ - unit(du.cross(dv)) * th
                d[key] = self.vert(p_)
            return d[key]

        bm, em = back or mat, edge or back or mat
        rim = set()
        for poly in polys:
            for e in range(len(poly)):
                rim.add((poly[e][0], poly[(e + 1) % len(poly)][0]))
        for poly in polys:
            keys = [key for key, _ in poly]
            uv = [(lin(su, a_), lin(sv, b_)) for _, (a_, b_) in poly]
            F_ = [vid(key) for key in keys]
            if (self.v[F_[0]] - self.v[F_[1]]).length + (self.v[F_[1]] - self.v[F_[2]]).length < 1e-7:
                continue
            self.face(F_, mat, uv, smooth)
            if not th:
                continue
            self.face([vid(key, True) for key in reversed(keys)], bm, uv[::-1], smooth)
            if self.lod == 2:
                continue
            for e in range(len(keys)):
                ka, kb = keys[e], keys[(e + 1) % len(keys)]
                if (kb, ka) in rim:
                    continue
                self.face([self.vert(self.v[x]) for x in (vid(kb), vid(ka), vid(ka, True), vid(kb, True))], em)

    def prism(self, outline, o, ax, ay, th, mat='Concrete', back=None, edge=None, rough=0.0):
        """Polygon (a, b) on (ax, ay), extruded th along ax x ay. rough frays the edge faces."""
        o, ax, ay = V(o), V(ax), V(ay)
        n = unit(ax.cross(ay))
        pts = list(outline)
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if area < 0:
            pts.reverse()
        M = len(pts)
        base = [o + ax * a + ay * b for a, b in pts]
        B = [self.vert(p) for p in base]
        T = [self.vert(p + n * th) for p in base]
        self.face(T, mat, n=n)
        self.face(B[::-1], back or mat, n=-n)
        em = edge or mat
        rings = [B, T]
        if rough and self.d0:
            mid = []
            for i in range(M):
                a, b = V(pts[i - 1]), V(pts[(i + 1) % M])
                t = unit(V((b[0] - a[0], b[1] - a[1], 0)), X)
                out = ax * t.y - ay * t.x
                p = base[i] + n * th * .5
                mid.append(self.vert(p + out * rough * nz(p, 4.3, 3.0)))
            rings = [B, mid, T]
        for R0, R1 in zip(rings[:-1], rings[1:]):
            for i in range(M):
                j = (i + 1) % M
                self.face([R0[i], R0[j], R1[j], R1[i]], em)

    # ------------------------------------------------------------ soft forms
    def lump(self, c, radii, mat='Slag', amp=.25, rings=7, segs=12, key=0.0, f=1.6, flat=-.15, smooth=True):
        key = num(key)
        c = V(c)
        k = (1, .6, .4)[self.lod]
        rings, segs = max(3, round(rings * k)), max(5, round(segs * k))
        ids = []
        for j in range(rings + 1):
            a = (j / rings) * math.pi
            ring = []
            for i in range(segs):
                b = -i / segs * TAU
                d = V((math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b)))
                s = 1 + amp * fbm(d * 1.0 + c * .37, f, 3, key)
                q = V((d.x * radii[0] * s, max(flat, d.y * s) * radii[1], d.z * radii[2] * s))
                ring.append(self.vert(c + q))
                if j in (0, rings):
                    ring = ring * segs
                    break
            ids.append(ring)
        for j in range(rings):
            for i in range(segs):
                k2 = (i + 1) % segs
                q = [ids[j][i], ids[j][k2], ids[j + 1][k2], ids[j + 1][i]]
                q = list(dict.fromkeys(q))
                if len(q) >= 3:
                    self.out_face(q, c - UP * .02, mat, smooth)

    def drift(self, c, rx, rz, h, mat='Ash', ground=None, yaw=0.0, crest=.25, key=0.0, plain=False):
        """A low bank, drawn out on the +x axis, with a long skirt tangent to the ground. Sand and ash banks take
        BZ_Drift, which runs out into the colour of the burnt yard at the rim (plain: a bank out on clean sand)."""
        key = num(key)
        c = V(c)
        g = ground or (lambda x, z: c.y)
        blend = mat in ('Sand', 'Ash') and not plain
        if mat in ('Sand', 'Ash'):
            h = min(h, .15, .2 * min(rx, rz))       # wind-laid: never a mound
            rx, rz = rx * 1.12, rz * 1.15
        nr, ns = ((6, 22), (3, 11), (2, 6))[self.lod]
        r, _, f = frame(yaw)

        def P(a, t):
            ca, sa = math.cos(a), math.sin(a)
            d = (ca * 1.6 + c.x, sa * 1.6 + c.z, key)
            wob = 1 + .32 * nz(d, 1.0) + .16 * nz(d, 2.3)
            tail = 1 + .3 * max(0.0, ca) ** 2          # the lee tail
            off = crest * rx * (1 - t)
            p = c + r * (ca * rx * t * wob * tail + off) + f * (sa * rz * t * wob)
            lump_ = 1 + .45 * nz(p, 1.3, key) + .12 * nz(p, 4.1, key)
            y = h * (1 - t * t) ** 2 * lump_ - .035 * t ** 6
            return V((p.x, g(p.x, p.z) + y, p.z))

        laps = max(1, round(math.pi * (rx + rz) / 2.0))
        row = (lambda t: .012 + .476 * t) if mat == 'Sand' else (lambda t: .512 + .476 * t)
        off = nz(c, 1.7) * 3
        top = self.vert(P(0, 0))
        last = None
        ts = [(j / nr) ** .85 for j in range(nr + 1)]
        for j in range(1, nr + 1):
            ring = [self.vert(P(-i / ns * TAU, ts[j])) for i in range(ns)]
            for i in range(ns):
                k = (i + 1) % ns
                u0, u1 = off + i / ns * laps, off + (i + 1) / ns * laps
                if last is None:
                    q = [top, ring[i], ring[k]]
                    uv = [((u0 + u1) / 2, row(0)), (u0, row(ts[j])), (u1, row(ts[j]))]
                else:
                    q = [last[i], ring[i], ring[k], last[k]]
                    uv = [(u0, row(ts[j - 1])), (u0, row(ts[j])), (u1, row(ts[j])), (u1, row(ts[j - 1]))]
                n = newell([self.v[e] for e in q])
                if n.y < 0:
                    q, uv, n = q[::-1], uv[::-1], -n
                if blend:
                    self.face(q, 'Drift', ('raw', uv), True, n)
                else:
                    self.face(q, mat, smooth=True, n=n)
            last = ring
        return top

    def crystal(self, base, d, L, r, mat='Crystal', tip=None, sides=6):
        base, d = V(base), unit(V(d))
        a, b, _ = along(base, base + d)
        s = sides if self.d0 else 4 if self.lod == 1 else 3
        B = [self.vert(base + (a * x + b * y) * r) for x, y in circle(s)]
        M = [self.vert(base + d * L * .72 + (a * x + b * y) * r * .85) for x, y in circle(s)]
        T = self.vert(base + d * L + a * r * .2)
        c = base + d * L * .4
        for i in range(s):
            j = (i + 1) % s
            self.out_face([B[i], B[j], M[j], M[i]], c, mat)
            self.out_face([M[i], M[j], T], c, tip or mat)

    def bolts(self, pts, n, r=.028, h=None, mat='Steel', sides=5, frustum=False):
        if not self.d0:
            return
        n = unit(V(n))
        a, b, _ = along(ZERO, n)
        h = h or r * .7
        for p in pts:
            p = V(p)
            B = [self.vert(p + (a * x + b * y) * r) for x, y in circle(sides)]
            if frustum:
                T = [self.vert(p + n * h + (a * x + b * y) * r * .8) for x, y in circle(sides)]
                self.out_face(T, p - n, mat)
                for i in range(sides):
                    j = (i + 1) % sides
                    self.out_face([B[i], B[j], T[j], T[i]], p, mat)
            else:
                T = self.vert(p + n * h)
                for i in range(sides):
                    self.out_face([B[i], B[(i + 1) % sides], T], p, mat, True)

    # ------------------------------------------------------------ alpha-clipped overlays
    def decal(self, cell, c, ax, ay, off=.006, flip=False, rect=None):
        """Quad centred at c; ax = half vector to the viewer's right, ay = up. Unity is left-handed: it faces ay x ax."""
        if self.lod > 1 or self.col:
            return
        c, ax, ay = V(c), V(ax), V(ay)
        n = unit(ay.cross(ax))
        c = c + n * (off * (2 if self.lod else 1))
        u0, v0, u1, v1 = rect or DECALS[cell]
        if flip:
            u0, u1 = u1, u0
        ids = [self.vert(p) for p in (c - ax - ay, c - ax + ay, c + ax + ay, c + ax - ay)]
        self.face(ids, 'Decals', ('raw', [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]), n=n)

    def decal_on(self, cell, fn, nu=4, nv=3, off=.008, rect=None):
        """Decal draped over a surface P(u, v), facing dP/du x dP/dv (u then runs to the viewer's left)."""
        if self.lod > 1 or self.col:
            return
        if self.lod:
            nu, nv = max(1, nu // 2), max(1, nv // 2)
        u0, v0, u1, v1 = rect or DECALS[cell]
        g = []
        for i in range(nu + 1):
            row = []
            for j in range(nv + 1):
                u, v = i / nu, j / nv
                e = 1e-3
                p = V(fn(u, v))
                n = unit((V(fn(u + e, v)) - V(fn(u - e, v))).cross(V(fn(u, v + e)) - V(fn(u, v - e))))
                row.append(self.vert(p + n * off * (2 if self.lod else 1)))
            g.append(row)
        for i in range(nu):
            for j in range(nv):
                uv = [(lerp(u1, u0, a / nu), lerp(v0, v1, b / nv)) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                self.face([g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]], 'Decals', ('raw', uv), True)

    # ------------------------------------------------------------ wear seams
    def seams(self, width=.09, key=0):
        """Where two faces of one surface take different steel states, lay a strip of flaked scale over the line so
        the change blends instead of cutting straight across a member."""
        if self.lod > 1 or self.col or 'seam' not in DECALS:
            return 0
        fam = {'Steel', 'SteelRust', 'SteelPaint', 'SteelHeat', 'Sheet'}
        edges = {}
        for fi, ids in enumerate(self.f):
            if self.fm[fi] not in fam:
                continue
            for k in range(len(ids)):
                a, b = ids[k], ids[(k + 1) % len(ids)]
                edges.setdefault((min(a, b), max(a, b)), []).append(fi)
        R = rng(self.seed, 'seams', key)
        u0, v0, u1, v1 = DECALS['seam']
        made = 0
        normals, centres = {}, {}
        for (a, b), fs in list(edges.items()):
            if len(fs) != 2 or self.fm[fs[0]] == self.fm[fs[1]]:
                continue
            for fi in fs:
                if fi not in normals:
                    pts = [self.v[i] for i in self.f[fi]]
                    normals[fi], centres[fi] = newell(pts), sum(pts, V((0, 0, 0))) / len(pts)
            if normals[fs[0]].dot(normals[fs[1]]) < .8:
                continue        # a real arris: the change of state is natural there
            A, B = self.v[a], self.v[b]
            L = (B - A).length
            if L < .02:
                continue
            e = (B - A) / L
            row = R.randrange(4)
            vm = v1 + (v0 - v1) * (row + .5) / 4         # the middle of the strip lies on the line
            half = (v0 - v1) / 8
            span = min(L, .9)
            us = u0 + (u1 - u0) * R.uniform(0, 1 - span / 1.2)
            ue = us + (u1 - u0) * span / 1.2 * (L / span)
            ue = min(ue, u1)
            for side, fi in ((-1, fs[0]), (1, fs[1])):
                n = normals[fi]
                d = centres[fi] - (A + B) / 2
                d = unit(d - e * d.dot(e) - n * d.dot(n), n.cross(e))
                lift = n * (.005 if self.d0 else .01)
                w = width * R.uniform(.8, 1.3)
                q = [A + lift, B + lift, B + d * w + lift, A + d * w + lift]
                uv = [(us, vm), (ue, vm), (ue, vm + side * half), (us, vm + side * half)]
                ids = [self.vert(p) for p in q]
                if newell(q).dot(n) < 0:
                    ids, uv = ids[::-1], uv[::-1]
                self.face(ids, 'Decals', ('raw', uv), n=n)
                made += 1
        return made

    # ------------------------------------------------------------ output
    def consolidate(self, limit, keep=()):
        """Fold the smallest-area materials into their stand-ins until at most `limit` slots are left."""
        if self.col or not limit:
            return
        area = {}
        for ids, m in zip(self.f, self.fm):
            a = self.v[ids[0]]
            t = sum((self.v[ids[i]] - a).cross(self.v[ids[i + 1]] - a).length for i in range(1, len(ids) - 1))
            area[m] = area.get(m, 0.0) + t
        while len(area) > limit:
            for m in sorted(area, key=area.get):
                if m in keep or m in ('Decals', 'Drift'):
                    continue
                to = next((q for q in STAND_IN.get(m, ()) if q in area and q != m), None)
                if to:
                    break
            else:
                return
            k = TILE[m] / TILE[to]
            for i, fm in enumerate(self.fm):
                if fm == m:
                    self.fm[i] = to
                    self.fuv[i] = [(u * k, v * k) for u, v in self.fuv[i]]
            area[to] += area.pop(m)

    def to_object(self, name=None, origin=ZERO):
        name = name or self.name
        me = bpy.data.meshes.new(name)
        used = sorted({i for f in self.f for i in f})
        at = {i: k for k, i in enumerate(used)}
        o = V(origin)
        me.from_pydata([(-(self.v[i].x - o.x), -(self.v[i].z - o.z), self.v[i].y - o.y) for i in used], [],
                       [[at[i] for i in reversed(f)] for f in self.f])
        if self.col:    # the installer hides collider renderers, but every primitive still needs a listed material
            me.materials.append(bpy.data.materials.get('BZ_Char') or bpy.data.materials.new('BZ_Char'))
        else:
            names = sorted({m for m in self.fm})
            idx = {m: i for i, m in enumerate(names)}
            for m in names:
                me.materials.append(bpy.data.materials.get('BZ_' + m) or bpy.data.materials.new('BZ_' + m))
            me.polygons.foreach_set('material_index', [idx[m] for m in self.fm])
            me.polygons.foreach_set('use_smooth', self.fs)
            uv = me.uv_layers.new(name='UVMap')
            flat = [c for uvs in self.fuv for q in reversed(uvs) for c in q]
            uv.data.foreach_set('uv', flat)
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.location = (-o.x, -o.z, o.y)
        bpy.context.collection.objects.link(ob)
        return ob


DECALS = {}
