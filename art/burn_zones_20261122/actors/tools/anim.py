"""Animation maths for the actor pipeline (numpy only): FK, sampling, two-bone IK, skinning and clip GLBs.

A `Rig` is a node hierarchy in glTF space (+Y up, +Z forward, +X the character's left). A pose is a pair
(q, t) of local rotations (N x 4, xyzw) and local translations (N x 3); scales stay at the rest values."""
import numpy as np
from glb import Glb, Writer

I4 = np.array([0., 0., 0., 1.])


def norm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0)
    bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def qinv(q):
    return np.asarray(q, float) * np.array([-1., -1., -1., 1.])


def qrot(q, v):
    q = np.asarray(q, float); v = np.asarray(v, float)
    u, w = q[..., :3], q[..., 3:4]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def axis(ax, deg):
    a = np.radians(deg) / 2
    ax = norm(np.asarray(ax, float))
    return np.concatenate([np.sin(a)[..., None] * ax, np.cos(a)[..., None]], -1) if np.ndim(deg) else np.r_[np.sin(a) * ax, np.cos(a)]


def between(a, b):
    """Shortest rotation taking direction a to direction b."""
    a, b = norm(np.asarray(a, float)), norm(np.asarray(b, float))
    d = float(a @ b)
    if d < -.99999:
        o = np.cross(a, [1, 0, 0])
        if np.linalg.norm(o) < 1e-3:
            o = np.cross(a, [0, 1, 0])
        return np.r_[norm(o), 0.]
    return norm(np.r_[np.cross(a, b), 1 + d])


def slerp(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.asarray(t, float)
    d = (a * b).sum(-1, keepdims=True)
    b = np.where(d < 0, -b, b); d = np.abs(d).clip(0, 1)
    if t.ndim == a.ndim - 1:
        t = t[..., None]
    th = np.arccos(d); s = np.sin(th)
    near = s < 1e-4
    wa = np.where(near, 1 - t, np.sin((1 - t) * th) / np.where(near, 1, s))
    wb = np.where(near, t, np.sin(t * th) / np.where(near, 1, s))
    return norm(wa * a + wb * b)


def qmat(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def matq(m):
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = np.sqrt(t + 1) * 2
        return norm(np.array([(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]))
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]])); j, k = (i + 1) % 3, (i + 2) % 3
    s = np.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12)) * 2
    q = np.zeros(4)
    q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s
    return norm(q)


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x * x * (3 - 2 * x)


class Rig:
    def __init__(self, names, parent, t, q, root='Armature'):
        """Nodes must be ordered parents first. `root` is the single top node (identity)."""
        self.names, self.parent = list(names), list(parent)
        self.t0, self.q0 = np.array(t, float), norm(np.array(q, float))
        self.N = len(self.names)
        self.ix = {n: i for i, n in enumerate(self.names)}
        self.root = root
        self.wq0, self.wp0 = self.fk(self.q0, self.t0)
        self.kids = [[c for c in range(self.N) if self.parent[c] == i] for i in range(self.N)]

    @classmethod
    def load(cls, glb, root='Armature'):
        """Joints of the first skin, baked to unit scale (the Meshy and Hyper3D rigs carry 1 +- 1e-6)."""
        g = glb if isinstance(glb, Glb) else Glb(glb)
        j = g.j
        par = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}
        joints = set(j['skins'][0]['joints'])
        order = []

        def visit(i):
            if i in joints:
                order.append(i)
            for c in j['nodes'][i].get('children', []):
                visit(c)
        for r in j['scenes'][j.get('scene', 0)]['nodes']:
            visit(r)
        W = {}

        def world(i):
            if i not in W:
                n = j['nodes'][i]
                m = np.eye(4)
                if 'matrix' in n:
                    m = np.array(n['matrix'], float).reshape(4, 4).T
                else:
                    m[:3, :3] = qmat(n.get('rotation', I4)) @ np.diag(n.get('scale', [1, 1, 1]))
                    m[:3, 3] = n.get('translation', [0, 0, 0])
                W[i] = world(par[i]) @ m if i in par else m
            return W[i]
        ws, qs, ps = [], [], []
        for i in order:
            m = world(i)
            u, _, vt = np.linalg.svd(m[:3, :3])
            qs.append(matq(u @ vt)); ps.append(m[:3, 3])
        parent = [order.index(par[i]) if par.get(i) in joints else -1 for i in order]
        t, q = [], []
        for k in range(len(order)):
            p = parent[k]
            q.append(qs[k] if p < 0 else qmul(qinv(qs[p]), qs[k]))
            t.append(ps[k] if p < 0 else qrot(qinv(qs[p]), ps[k] - ps[p]))
        r = cls([j['nodes'][i]['name'] for i in order], parent, t, q, root)
        r.src_order, r.src_parent_world = order, {}
        for k, i in enumerate(order):
            if parent[k] < 0 and i in par:
                r.src_parent_world[k] = world(par[i])
        r.skin_to_rig = [order.index(i) for i in j['skins'][0]['joints']]
        return r

    def add(self, name, parent, pos, q=I4):
        """New bone at a world position (appended, so parents stay first)."""
        p = self.ix[parent]
        self.names.append(name); self.parent.append(p)
        self.t0 = np.vstack([self.t0, qrot(qinv(self.wq0[p]), np.asarray(pos) - self.wp0[p])])
        self.q0 = np.vstack([self.q0, qmul(qinv(self.wq0[p]), q)])
        self.__init__(self.names, self.parent, self.t0, self.q0, self.root)
        return self.ix[name]

    def fk(self, q, t=None):
        t = self.t0 if t is None else t
        wq, wp = np.empty_like(q, dtype=float), np.empty_like(t, dtype=float)
        for i in range(self.N):
            p = self.parent[i]
            if p < 0:
                wq[..., i, :], wp[..., i, :] = q[..., i, :], t[..., i, :]
            else:
                wq[..., i, :] = qmul(wq[..., p, :], q[..., i, :])
                wp[..., i, :] = wp[..., p, :] + qrot(wq[..., p, :], t[..., i, :])
        return wq, wp

    def sample(self, path, fps=30):
        """A clip GLB as (times, q[F,N,4], t[F,N,3]) on this rig's bones, matched by name."""
        g = Glb(path)
        j = g.j
        a = j['animations'][0]
        end = max(float(g.acc(s['input']).max()) for s in a['samplers'])
        times = np.arange(int(round(end * fps)) + 1) / fps
        q = np.repeat(self.q0[None], len(times), 0); t = np.repeat(self.t0[None], len(times), 0)
        par = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}
        for c in a['channels']:
            node = c['target']['node']
            name = j['nodes'][node].get('name')
            if name not in self.ix:
                continue
            i = self.ix[name]
            s = a['samplers'][c['sampler']]
            ti, v = g.acc(s['input']).ravel().astype(float), g.acc(s['output']).astype(float)
            k = np.searchsorted(ti, times).clip(1, len(ti) - 1) if len(ti) > 1 else np.zeros(len(times), int)
            if len(ti) == 1:
                val = np.repeat(v, len(times), 0); f = None
            else:
                f = ((times - ti[k - 1]) / np.maximum(ti[k] - ti[k - 1], 1e-9)).clip(0, 1)
            path_ = c['target']['path']
            if path_ == 'rotation':
                q[:, i] = norm(val) if f is None else slerp(v[k - 1], v[k], f)
            elif path_ == 'translation' and name == 'Weapon':
                t[:, i] = val if f is None else v[k - 1] + (v[k] - v[k - 1]) * f[:, None]
            elif path_ == 'translation' and self.parent[i] < 0:
                val = val if f is None else v[k - 1] + (v[k] - v[k - 1]) * f[:, None]
                P = node
                m = np.eye(4)
                chain = []
                while P in par:
                    P = par[P]; chain.append(P)
                for P in reversed(chain):
                    n = j['nodes'][P]; mm = np.eye(4)
                    mm[:3, :3] = qmat(n.get('rotation', I4)) @ np.diag(n.get('scale', [1, 1, 1])); mm[:3, 3] = n.get('translation', [0, 0, 0])
                    m = m @ mm
                t[:, i] = val @ m[:3, :3].T + m[:3, 3]
                self._root_q = (i, matq(m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)))
        rq = getattr(self, '_root_q', None)
        if rq:
            q[:, rq[0]] = qmul(np.repeat(rq[1][None], len(times), 0), q[:, rq[0]])
        return times, q, t

    def turn(self, q, t, name, world_q):
        """Rotate one bone (and what hangs from it) by a world-space rotation about its joint. One frame, in place."""
        i = self.ix[name]
        wq, _ = self.fk(q, t)
        p = self.parent[i]
        new = qmul(world_q, wq[i])
        q[i] = norm(new if p < 0 else qmul(qinv(wq[p]), new))

    def set_world(self, q, t, name, world_q):
        i = self.ix[name]
        wq, _ = self.fk(q, t)
        p = self.parent[i]
        q[i] = norm(world_q if p < 0 else qmul(qinv(wq[p]), world_q))

    def ik(self, q, t, a, b, c, goal, pole=None, weight=1.):
        """Two bones a->b->c: puts c on goal, the elbow or knee toward `pole` (a world direction). One frame, in place."""
        A, B, C = self.ix[a], self.ix[b], self.ix[c]
        wq, wp = self.fk(q, t)
        pa, pb, pc = wp[A], wp[B], wp[C]
        l1, l2 = np.linalg.norm(pb - pa), np.linalg.norm(pc - pb)
        goal = pc + (np.asarray(goal) - pc) * weight
        d = goal - pa
        dist = np.clip(np.linalg.norm(d), abs(l1 - l2) + 1e-3, (l1 + l2) * .999)
        u = norm(d)
        pv = np.asarray(pole, float) if pole is not None else pb - (pa + pc) / 2
        pv = pv - u * (pv @ u)
        if np.linalg.norm(pv) < 1e-5:
            pv = pb - pa - u * ((pb - pa) @ u)
        pv = norm(pv)
        x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
        h = np.sqrt(max(l1 * l1 - x * x, 0))
        nb, nc = pa + u * x + pv * h, pa + u * dist
        self.turn(q, t, a, between(pb - pa, nb - pa))
        wq, wp = self.fk(q, t)
        self.turn(q, t, b, between(wp[C] - wp[B], nc - wp[B]))

    def skin(self, q, t, P, J, W, bind=None):
        wq, wp = self.fk(q, t)
        rq = qmul(wq, qinv(self.wq0))
        M = qmat(rq)
        o = wp - np.einsum('nij,nj->ni', M, self.wp0)
        out = np.zeros_like(P, float)
        for k in range(J.shape[1]):
            j = J[:, k]
            out += W[:, k:k + 1] * (np.einsum('nij,nj->ni', M[j], P) + o[j])
        return out

    # ------------------------------------------------------------------ writing
    def nodes(self, w, extra=()):
        """The hierarchy under one identity root. Returns (root node, node index per bone)."""
        root = w.node(self.root)
        ids = []
        for i, n in enumerate(self.names):
            p = self.parent[i]
            ids.append(w.node(n, root if p < 0 else ids[p], translation=self.t0[i], rotation=self.q0[i]))
        return root, ids

    def write_clip(self, path, name, q, t, fps=30, moving=()):
        """Rotations of every bone; translation of the top bones and of any bone named in `moving`."""
        w = Writer()
        _, ids = self.nodes(w)
        times = w.add(np.arange(len(q)) / fps, 'SCALAR', 5126, minmax=True)
        ch, sa = [], []
        q = q.copy()
        for f in range(1, len(q)):
            flip = (q[f] * q[f - 1]).sum(1) < 0
            q[f][flip] *= -1
        for i in range(self.N):
            sa.append(dict(input=times, output=w.add(q[:, i], 'VEC4', 5126), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sa) - 1, target=dict(node=ids[i], path='rotation')))
            if self.parent[i] < 0 or self.names[i] in moving:
                sa.append(dict(input=times, output=w.add(t[:, i], 'VEC3', 5126), interpolation='LINEAR'))
                ch.append(dict(sampler=len(sa) - 1, target=dict(node=ids[i], path='translation')))
        w.j['animations'] = [dict(name=name, channels=ch, samplers=sa)]
        w.save(path)


def top4(J, W):
    o = np.argsort(-W, 1)[:, :4]
    J4, W4 = np.take_along_axis(J, o, 1), np.take_along_axis(W, o, 1).astype(np.float64)
    W4 /= W4.sum(1, keepdims=True) + 1e-12
    J4 = np.where(W4 > 0, J4, 0)
    return J4.astype(np.int64), W4.astype(np.float32)


def loop(q, t, blend=5):
    """Closes a cycle: the last frame becomes the first, the seam error spread over the last `blend` frames."""
    q, t = q.copy(), t.copy()
    F = len(q)
    for k in range(blend + 1):
        f = F - 1 - blend + k
        a = smooth(k / blend)
        q[f] = slerp(q[f], q[0], a)
        t[f] = t[f] + (t[0] - t[f]) * a
    return q, t


def resample(q, t, n):
    x = np.linspace(0, len(q) - 1, n)
    i = np.floor(x).astype(int).clip(0, len(q) - 2)
    f = x - i
    qq = np.stack([slerp(q[a], q[a + 1], b) for a, b in zip(i, f)])
    return qq, t[i] + (t[i + 1] - t[i]) * f[:, None, None]
