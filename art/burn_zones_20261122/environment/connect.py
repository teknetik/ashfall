"""Nothing may float: the bearing test behind validate.py.

Every mesh is cut into connected components (welded by position). Two components touch when their surfaces come
within TOL. A component stands when it reaches the ground itself or chains through touching components to one that
does. Moving pieces and salvage may hang from the static set, the static set may never hang from them, because
they fall or are taken away. Long members off the ground are also asked to bear at both ends: each outer third must
touch something that still stands with the member taken out. Painted overlays (BZ_Decals) bear nothing and must lie
on a surface.

Deliberate exceptions are listed in ALLOW with the reason, and validate.py prints every one that was used.
"""
from collections import defaultdict
import numpy as np

TOL = .05
GROUND_TOL = .05
LONG = 2.4          # members longer than this are checked at both ends
DECAL_OFF = .13

# (owner prefix, test, centre in zone x, y, z (or None for any), radius, reason)
ALLOW = []


class Comp:
    __slots__ = ('owner', 'mat', 'T', 'V', 'lo', 'hi', 'foot', 'c', 'i')

    def __init__(self, owner, mat, T):
        self.owner, self.mat, self.T = owner, mat, T
        self.V = np.unique(T.reshape(-1, 3), axis=0)
        self.lo, self.hi = T.min((0, 1)), T.max((0, 1))
        self.c = (self.lo + self.hi) / 2
        self.foot = False

    def label(self):
        d = self.hi - self.lo
        return (f'{self.owner} [{self.mat}] at ({self.c[0]:.2f}, {self.c[1]:.2f}, {self.c[2]:.2f}) '
                f'size {d[0]:.2f}x{d[1]:.2f}x{d[2]:.2f}')


def split(owner, tris, mats):
    """Components of a triangle soup, welded by position."""
    if not len(tris):
        return []
    key = np.round(tris.reshape(-1, 3) * 10000).astype(np.int64)
    _, ids = np.unique(key, axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3).tolist()
    up = {}

    def root(a):
        r = a
        while up.get(r, r) != r:
            r = up[r]
        while up.get(a, a) != a:
            up[a], a = r, up[a]
        return r

    for a, b, c in ids:
        ra = root(a)
        for q in (b, c):
            rq = root(q)
            if rq != ra:
                up[rq] = ra
    group = defaultdict(list)
    for k, (a, _, _) in enumerate(ids):
        group[root(a), mats[k] == 'BZ_Decals'].append(k)
    return [Comp(owner, mats[ks[0]], tris[ks]) for ks in group.values()]


def to_tris(P, T, limit):
    """Whether any point comes within limit of any triangle; the distances are left early on a hit."""
    for k in range(0, len(P), 128):
        p = P[k:k + 128]
        lo, hi = p.min(0) - limit, p.max(0) + limit
        near = (T.max(1) >= lo).all(1) & (T.min(1) <= hi).all(1)
        if near.any() and (dist_sq(p, T[near]).min() <= limit * limit):
            return True
    return False


def dist_sq(P, T):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    ab, ac = b - a, c - a
    n = np.cross(ab, ac)
    nn = np.maximum((n * n).sum(1), 1e-14)
    best = None
    for o, e in ((a, ab), (b, c - b), (a, ac)):
        d = P[:, None] - o
        t = np.clip((d * e).sum(2) / np.maximum((e * e).sum(1), 1e-14), 0, 1)
        q = d - e * t[..., None]
        s = (q * q).sum(2)
        best = s if best is None else np.minimum(best, s)
    d = P[:, None] - a
    s1 = (np.cross(ab, d) * n).sum(2)
    s2 = (np.cross(d, ac) * n).sum(2)
    inside = (s1 >= 0) & (s2 >= 0) & (s1 + s2 <= nn)
    h = (d * n).sum(2)
    return np.where(inside, h * h / nn, best)


def edge_points(T, lo, hi, step):
    out = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = T[:, i], T[:, j]
        L = np.linalg.norm(b - a, axis=1)
        m = ((np.maximum(a, b) >= lo) & (np.minimum(a, b) <= hi)).all(1) & (L > step)
        if not m.any():
            continue
        a, b, L = a[m], b[m], L[m]
        for n in np.unique(np.minimum(np.ceil(L / step), 160).astype(int)):
            s = np.minimum(np.ceil(L / step), 160).astype(int) == n
            t = (np.arange(1, n) / n)[None, :, None]
            q = (a[s][:, None] + (b[s] - a[s])[:, None] * t).reshape(-1, 3)
            out.append(q[((q >= lo) & (q <= hi)).all(1)])
    return np.concatenate(out) if out else np.zeros((0, 3))


def touch(A, B, tol, lo=None, hi=None):
    l, h = np.maximum(A.lo, B.lo) - tol, np.minimum(A.hi, B.hi) + tol
    if lo is not None:
        l, h = np.maximum(l, lo), np.minimum(h, hi)
    if (l > h).any():
        return False
    TA = A.T[((A.T.max(1) >= l) & (A.T.min(1) <= h)).all(1)]
    TB = B.T[((B.T.max(1) >= l) & (B.T.min(1) <= h)).all(1)]
    if not len(TA) or not len(TB):
        return False
    PA = A.V[((A.V >= l) & (A.V <= h)).all(1)]
    PB = B.V[((B.V >= l) & (B.V <= h)).all(1)]
    if len(PA) and to_tris(PA, TB, tol):
        return True
    if len(PB) and to_tris(PB, TA, tol):
        return True
    step = max(tol * 1.2, .05)
    for X, Y in ((TA, TB), (TB, TA)):        # crossings with no vertex near
        q = edge_points(X, l, h, step)
        if len(q) and to_tris(q, Y, tol):
            return True
    return False


class World:
    def __init__(self, ground, tol=TOL):
        self.ground, self.tol = ground, tol
        self.C = []
        self.decals = []
        self.adj = []

    def copy(self):
        w = World(self.ground, self.tol)
        w.C, w.decals, w.adj = list(self.C), list(self.decals), [list(a) for a in self.adj]
        return w

    def add(self, comps):
        new = []
        for c in comps:
            if c.mat == 'BZ_Decals':
                self.decals.append(c)
                continue
            rel = c.V[:, 1] - self.ground(c.V[:, 0], c.V[:, 2])
            c.foot = bool(rel.min() <= GROUND_TOL)
            new.append(c)
        start = len(self.C)
        self.C += new
        self.adj += [[] for _ in new]
        if not self.C:
            return new
        lo = np.array([c.lo for c in self.C])
        hi = np.array([c.hi for c in self.C])
        for i in range(start, len(self.C)):
            a = self.C[i]
            m = ((lo[:i] <= a.hi + self.tol) & (hi[:i] >= a.lo - self.tol)).all(1)
            for j in np.nonzero(m)[0]:
                if touch(a, self.C[j], self.tol):
                    self.adj[i].append(int(j))
                    self.adj[j].append(i)
        return new

    def standing(self, without=None, base=None):
        """Indices that chain to the ground. base limits what may act as a footing or a link."""
        ok = np.zeros(len(self.C), bool)
        todo = [i for i, c in enumerate(self.C) if c.foot and i != without]
        ok[todo] = True
        while todo:
            i = todo.pop()
            for j in self.adj[i]:
                if j != without and not ok[j]:
                    ok[j] = True
                    todo.append(j)
        return ok

    def floating(self, first=0):
        ok = self.standing()
        return [c for i, c in enumerate(self.C) if i >= first and not ok[i]]

    def one_ended(self, first=0):
        """Long members in the air that bear on one end only."""
        ok = self.standing()
        bad = []
        for i, a in enumerate(self.C):
            if i < first or not ok[i] or a.foot or (a.hi - a.lo).max() < LONG:
                continue
            p = a.V - a.V.mean(0)
            w, ev = np.linalg.eigh(p.T @ p)
            d = ev[:, -1]
            if abs(d[1]) > .75 or w[-1] < 6 * max(w[-2], 1e-9):
                continue            # upright, or a slab or shell and not a member
            t = a.V @ d
            t0, t1 = t.min(), t.max()
            if t1 - t0 < LONG:
                continue
            rest = self.standing(without=i)
            all_ = np.concatenate([a.V, edge_points(a.T, a.lo, a.hi, .1)])
            t = all_ @ d
            for end in (t < t0 + (t1 - t0) / 3, t > t1 - (t1 - t0) / 3):
                pts = all_[end]
                lo, hi = pts.min(0) - self.tol, pts.max(0) + self.tol
                if not any(rest[j] and touch(a, self.C[j], self.tol, lo, hi) for j in self.adj[i]):
                    bad.append((a, pts.mean(0)))
                    break
        return bad

    def loose_decals(self):
        bad = []
        for d in self.decals:
            rel = d.V[:, 1] - self.ground(d.V[:, 0], d.V[:, 2])
            near = np.abs(rel) <= DECAL_OFF
            rest = d.V[~near]
            hits = int(near.sum())
            if len(rest):
                l, h = d.lo - DECAL_OFF, d.hi + DECAL_OFF
                T = [c.T[((c.T.max(1) >= l) & (c.T.min(1) <= h)).all(1)] for c in self.C
                     if (c.lo <= h).all() and (c.hi >= l).all()]
                if T:
                    hits += int((dist_sq(rest, np.concatenate(T)).min(1) <= DECAL_OFF ** 2).sum())
            if hits < .75 * len(d.V):
                bad.append(d)
        return bad


def allowed(kind, comp, at=None):
    p = comp.c if at is None else at
    for owner, test, centre, radius, reason in ALLOW:
        if test == kind and comp.owner.startswith(owner) and (centre is None or np.linalg.norm(p - np.array(centre)) <= radius):
            return reason
    return None
