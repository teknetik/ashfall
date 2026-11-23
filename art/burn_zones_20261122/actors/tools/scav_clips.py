"""Scavenger clips. Meshy library motion supplies legs, bodies and falls; the hands are solved onto the weapon in every
frame, so the gun and the bar stay in both hands. Clips bought on the first (rejected) bodies are carried over by
rest-relative world rotations: same rig generator, same A-pose.

  gun    idle (low ready), aim, attack (one shot, 0.28 s), walk, run (port), strafe_left, strafe_right, hit, death
  blade  idle, walk, run (head-down charge), attack (overhead chop landing at 0.65 s), hit, death"""
import sys, json
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / 'tools'))
from anim import Rig, qmul, qinv, qrot, qmat, matq, axis, slerp, smooth, norm, between, loop, resample
import scav_mesh, strip, weapons

FPS = 30
M = H.parents[2] / 'meshy/burn-zones-actors-20261122'
X, Y, Z = np.eye(3)
SPINE = ('Spine02', 'Spine01', 'Spine')      # Meshy counts down: Spine02 sits on the hips
LEGS = {s: (s + 'UpLeg', s + 'Leg', s + 'Foot') for s in ('Left', 'Right')}


def key(time, pairs):
    if time <= pairs[0][0]:
        return np.asarray(pairs[0][1], float)
    for (a, va), (b, vb) in zip(pairs, pairs[1:]):
        if time <= b:
            u = smooth((time - a) / max(b - a, 1e-6))
            return np.asarray(va, float) + (np.asarray(vb, float) - np.asarray(va, float)) * u
    return np.asarray(pairs[-1][1], float)


def aimed(d, up=Y, roll=0.):
    z = norm(np.asarray(d, float))
    x = norm(np.cross(up, z))
    q = matq(np.stack([x, np.cross(z, x), z], 1))
    return qmul(q, axis(Z, roll)) if roll else q


class Body:
    def __init__(self, name):
        self.name = name
        self.R, self.G = scav_mesh.make_rig(name)
        z = np.load(H / f'build/{name}/rig.npz')
        self.P, self.I, self.J, self.W = z['l1_P'].astype(float), z['l1_I'].astype(int), z['l1_J'].astype(int), z['l1_W'].astype(float)
        self.wpn = z['weapon_P'].astype(float), z['weapon_I'].astype(int)
        K = self.R.ix
        self.sole = {}
        for s in LEGS:
            m = np.isin(self.J[:, 0], [K[s + 'Foot'], K[s + 'ToeBase']])
            self.sole[s] = self.P[m], self.J[m], self.W[m]
        self.fingers = self.curl()
        self.miss = {}

    def src(self, attempt, clip):
        path = M / f'{self.name}/{attempt}/{clip}.glb'
        R = self.R
        if attempt == 'a2':
            _, q, t = R.sample(path, FPS)
            return q, t
        s = Rig.load(M / f'{self.name}/{attempt}/rigged.glb')
        _, sq, st = s.sample(path, FPS)
        swq, swp = s.fk(sq, st)
        q = np.repeat(R.q0[None], len(sq), 0); t = np.repeat(R.t0[None], len(sq), 0)
        k = R.wp0[R.ix['Hips'], 1] / s.wp0[s.ix['Hips'], 1]
        t[:, 0] = R.wp0[0] + (swp[:, s.ix['Hips']] - s.wp0[s.ix['Hips']]) * k
        wq = np.empty(q.shape)
        for i, n in enumerate(R.names):
            p = R.parent[i]
            if n in s.ix:
                j = s.ix[n]
                wq[:, i] = qmul(qmul(swq[:, j], qinv(np.repeat(s.wq0[j][None], len(sq), 0))), R.wq0[i])
                q[:, i] = wq[:, i] if p < 0 else qmul(qinv(wq[:, p]), wq[:, i])
            else:
                wq[:, i] = qmul(wq[:, p], q[:, i])
        return norm(q), t

    def curl(self):
        R = self.R
        q, t = R.q0.copy(), R.t0.copy()
        out = {}
        for side, S in (('R', 'Right'), ('L', 'Left')):
            f0, k, n = self.G.rest[side]
            for fin in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
                for seg, deg in zip((1, 2, 3), (38, 70, 55)):
                    b = f'{S}Hand{fin}{seg}'
                    if b not in R.ix:
                        continue
                    i = R.ix[b]
                    _, wp = R.fk(q, t)
                    kids = R.kids[i]
                    d = norm(wp[kids[0]] - wp[i]) if kids else f0
                    deg = deg * dict(Index=.92, Middle=1., Ring=1.06, Pinky=1.12, Thumb=1.)[fin]
                    if fin == 'Thumb':
                        deg = (18, 30, 28)[seg - 1]
                        ax = norm(np.cross(d, norm(n - k * .35)))
                    else:
                        if self.name == 'gun' and side == 'R' and fin == 'Index':
                            deg = (16, 40, 30)[seg - 1]      # along the guard
                        ax = norm(np.cross(f0, n))
                    R.turn(q, t, b, axis(ax, deg))
                    out[i] = None
        return {i: q[i].copy() for i in out}

    # ------------------------------------------------------------------ posing one frame
    def bend(self, q, t, name, pitch=0., yaw=0., roll=0.):
        self.R.turn(q, t, name, qmul(axis(Y, yaw), qmul(axis(X, pitch), axis(Z, roll))))

    def torso(self, q, t, pitch=0., yaw=0., head=1.):
        for n in SPINE:
            self.bend(q, t, n, pitch / 3, yaw / 3)
        self.bend(q, t, 'neck', -pitch * .4 * head, -yaw * .4 * head)
        self.bend(q, t, 'Head', -pitch * .45 * head, -yaw * .5 * head)

    def feet(self, q, t):
        wq, wp = self.R.fk(q, t)
        return {s: (wp[self.R.ix[c[2]]].copy(), wq[self.R.ix[c[2]]].copy()) for s, c in LEGS.items()}

    def plant(self, q, t, goals):
        for s, (p, fq) in goals.items():
            a, b, c = LEGS[s]
            self.R.ik(q, t, a, b, c, p)
            self.R.set_world(q, t, c, fq)

    def sole_low(self, q, t, s):
        P, J, W = self.sole[s]
        return float(self.R.skin(q, t, P, J, W)[:, 1].min())

    def chest(self, q, t):
        """Shoulder midpoint and the yaw of the shoulders."""
        wp = self.R.fk(q, t)[1]
        a, b = wp[self.R.ix['LeftArm']], wp[self.R.ix['RightArm']]
        d = a - b
        return (a + b) / 2, axis(Y, np.degrees(np.arctan2(-d[2], d[0])))

    def arm(self, q, t, side, wrist, hq, pole):
        R, K = self.R, self.R.ix
        S = 'Right' if side == 'R' else 'Left'
        a, b, c = S + 'Arm', S + 'ForeArm', S + 'Hand'
        wq, wp = R.fk(q, t)
        L = np.linalg.norm(wp[K[b]] - wp[K[a]]) + np.linalg.norm(wp[K[c]] - wp[K[b]])
        d = wrist - wp[K[a]]
        over = np.linalg.norm(d) - .965 * L
        if over > 0:
            sh = wp[K[S + 'Shoulder']]
            to = wp[K[a]] + norm(d) * min(over, .09)
            R.turn(q, t, S + 'Shoulder', between(wp[K[a]] - sh, to - sh))
        R.ik(q, t, a, b, c, wrist, pole)
        wq, wp = R.fk(q, t)
        u = norm(wp[K[c]] - wp[K[b]])
        dq = qmul(hq, qinv(wq[K[c]]))
        tw = 2 * np.arctan2(dq[:3] @ u, dq[3])
        tw = (tw + np.pi) % (2 * np.pi) - np.pi
        R.turn(q, t, b, axis(u, float(np.degrees(tw) * .55)))
        R.set_world(q, t, c, hq)
        return float(np.linalg.norm(R.fk(q, t)[1][K[c]] - wrist))

    def hold(self, q, t, gp, gq, slide=None, left=True, label=''):
        G, R = self.G, self.R
        for i, v in self.fingers.items():
            q[i] = v
        q[R.ix['Weapon']] = R.q0[R.ix['Weapon']]
        _, cq = self.chest(q, t)
        wr, hq = G.hand(R, 'R', gp, gq)
        self.arm(q, t, 'R', wr, hq, qrot(cq, np.array([-1., -.85, -.45])))
        wq, wp = R.fk(q, t)
        gp, gq = wp[R.ix['Weapon']], wq[R.ix['Weapon']]
        if not left:
            return
        if self.name == 'gun':
            p = gp + qrot(gq, np.array([.002, .028, weapons.GUN['fore'] if slide is None else slide]))
            pole = np.array([.8, -1., .05])
        else:
            p = gp + qrot(gq, np.array([0, 0, weapons.BAR['second'] if slide is None else slide]))
            pole = np.array([1., -.6, -.3])
        wr, hq = G.hand(R, 'L', p, gq)
        e = self.arm(q, t, 'L', wr, hq, qrot(cq, pole))
        self.miss[label] = max(self.miss.get(label, 0), e)

    def carried(self, q, t, pose, label, left=True):
        """A carry given about the shoulders: (grip offset, barrel direction, roll)."""
        c, cq = self.chest(q, t)
        off, d, roll = pose
        self.hold(q, t, c + qrot(cq, np.asarray(off, float)), qmul(cq, aimed(d, roll=roll)), left=left, label=label)

    # ------------------------------------------------------------------ whole clips
    def grounded(self, q, t, whole=False):
        """Vertical shift so the soles meet the ground in stance."""
        low = np.array([[self.sole_low(q[f], t[f], s) for s in LEGS] for f in range(len(q))])
        v = low.min(1)
        t[:, 0, 1] -= v if whole else np.percentile(v, 35)

    def cycle(self, q, t, flat_dir, stride=1.):
        """In place, closed, and with every stance foot moving back at exactly one speed."""
        R, K = self.R, self.R.ix
        n = len(q)
        drift = (t[-1, 0] - t[0, 0]) * np.array([1, 0, 1])
        t[:, 0] -= drift * np.linspace(0, 1, n)[:, None]
        t[:, 0] -= np.r_[t[:, 0, 0].mean(), 0, t[:, 0, 2].mean()]
        q, t = loop(q, t, 4)
        if stride != 1:     # the library runs are sprints: a shorter stride at the same cadence
            wq, wp = R.fk(q, t)
            for f in range(n):
                g = {}
                for s, c in LEGS.items():
                    p = wp[f, K[c[2]]].copy()
                    mid = wp[:, K[c[2]], 2].mean()
                    p[2] = mid + (p[2] - mid) * stride
                    g[s] = p, wq[f, K[c[2]]]
                self.plant(q[f], t[f], g)
            drift = drift * stride
        self.grounded(q, t)
        d = norm(np.asarray(flat_dir, float))
        cyc = n - 1
        wq, wp = R.fk(q[:cyc], t[:cyc])
        low = {s: np.array([self.sole_low(q[f], t[f], s) for f in range(cyc)]) for s in LEGS}
        stance, rates = {}, []
        for s, c in LEGS.items():
            p = wp[:, K[c[2]]]
            along = p @ d
            back = -(np.roll(along, -1) - np.roll(along, 1)) * FPS / 2
            near = low[s] < low[s].min() + .052
            rates += list(back[near & (back > 0)])
            stance[s] = near, back
        # the ankle's plateau through stance (or the clip's own root motion where it has any)
        v = float(np.linalg.norm(drift) / (cyc / FPS))
        if v < .3:
            v = float(np.percentile(rates, 80))
        for s, (near, back) in list(stance.items()):
            on = near & (back > .55 * v)
            if on.sum() < 3:        # a charge at 30 fps: the three frames nearest the ground
                f = int(np.argmin(np.where(back > 0, low[s], 9.)))
                on = np.zeros(cyc, bool)
                on[[(f - 1) % cyc, f, (f + 1) % cyc]] = True
            stance[s] = on
        goals = {}
        for s, c in LEGS.items():
            p = wp[:, K[c[2]]].copy()
            on = stance[s]
            target, weight = p.copy(), np.zeros(cyc)
            if on.any() and not on.all():
                first = next(f for f in range(cyc) if on[f] and not on[f - 1])
                runs, cur = [], []
                for o in range(cyc):
                    f = (first + o) % cyc
                    if on[f]:
                        cur.append((o, f))
                    elif cur:
                        runs.append(cur); cur = []
                if cur:
                    runs.append(cur)
                for run in runs:
                    if len(run) < 3:
                        continue
                    os_ = np.array([o for o, _ in run], float); fs = np.array([f for _, f in run])
                    mo, mp = os_.mean(), p[fs].mean(0)
                    ground = np.median(p[fs, 1] - low[s][fs])
                    for o in range(int(os_[0]) - 2, int(os_[-1]) + 3):
                        f = (first + o) % cyc
                        out = max(os_[0] - o, o - os_[-1], 0)
                        w = float(1 - smooth(out / 3.))
                        if w < weight[f]:
                            continue
                        g = mp - d * v * (o - mo) / FPS
                        g[1] = ground if out == 0 else max(p[f, 1], ground)
                        if out == 0:
                            g[1] = p[f, 1] - low[s][f]
                        target[f], weight[f] = g, w
            goals[s] = p + (target - p) * weight[:, None], wq[:, K[c[2]]]
        for f in range(cyc):
            self.plant(q[f], t[f], {s: (g[f], o[f]) for s, (g, o) in goals.items()})
        q[-1], t[-1] = q[0], t[0]
        return q, t, v

    def retime(self, q, t, secs):
        return resample(q, t, int(round(secs * FPS)) + 1)

    def recoil_from(self, base, src, peak_frames, secs, weight, carry, flinch=0.):
        """A hit: the clip's torso and head as a delta on the stand, feet planted, weapon following the chest."""
        R, K = self.R, self.R.ix
        Q0, T0 = base
        sq, st = src
        home = self.feet(Q0, T0)
        wq0, wp0 = R.fk(Q0, T0)
        c0, cq0 = self.chest(Q0, T0)
        gp0 = c0 + qrot(cq0, np.asarray(carry[0], float)); gq0 = qmul(cq0, aimed(carry[1], roll=carry[2]))
        out = []
        n = int(round(secs * FPS))
        for f in range(n + 1):
            s = f / FPS
            sf = float(key(s, [(0, 0), (.13, peak_frames[0]), (.3, peak_frames[1]), (secs, peak_frames[2])]))
            w = float(key(s, [(0, 0), (.07, 1), (.3, .85), (secs, 0)])) * weight
            i = int(sf); u = sf - i; j = min(i + 1, len(sq) - 1)
            now = slerp(sq[i], sq[j], u)
            q, t = Q0.copy(), T0.copy()
            for b in ('Hips', *SPINE, 'neck', 'Head'):
                k = K[b]
                q[k] = slerp(Q0[k], norm(qmul(Q0[k], qmul(qinv(sq[0, k]), now[k]))), w)
            t[0] += (0, -.05 * w, -.06 * w)
            if flinch:          # thrown back off the shot shoulder, then doubling over it
                a = float(key(s, [(0, 0), (.08, 1), (.2, .55), (.34, 0), (secs, 0)])) * flinch
                b = float(key(s, [(0, 0), (.14, 0), (.3, 1), (secs, 0)])) * flinch
                t[0] += (.03 * a, -.06 * a - .05 * b, -.11 * a)
                self.torso(q, t, -26 * a + 17 * b, 22 * a, .1)
                self.bend(q, t, 'Head', -16 * a + 8 * b, 12 * a, 10 * a)
            self.plant(q, t, home)
            wq, wp = R.fk(q, t)
            D = qmul(wq[K['Spine']], qinv(wq0[K['Spine']]))
            self.hold(q, t, wp[K['Spine']] + qrot(D, gp0 - wp0[K['Spine']]), qmul(D, gq0), label='hit')
            out.append((q, t))
        return out

    def fall(self, base, q, t, secs, release, shrink):
        """A death: out of the stand, the weapon let go to lie beside the body."""
        R, K = self.R, self.R.ix
        W = K['Weapon']
        Q0, T0 = base
        q, t = self.retime(q, t, secs)
        rel = (t[:, 0] - t[0, 0]) * np.array([shrink, 1, shrink])
        t[:, 0] = np.r_[0, t[0, 0, 1], 0] + rel
        out, held = [], None
        for f in range(len(q)):
            s = f / FPS
            w = smooth(s / .22)
            qq = slerp(Q0, q[f], np.full(R.N, w))
            tt = T0 + (t[f] - T0) * w
            for i, v in self.fingers.items():
                qq[i] = slerp(v, R.q0[i], np.clip((s - release) / .25, 0, .75))
            qq[W] = R.q0[W]; tt[W] = R.t0[W]
            V = R.skin(qq, tt, self.P, self.J, self.W)
            tt[0, 1] -= np.percentile(V[:, 1], .12) + .004
            wq, wp = R.fk(qq, tt)
            h = R.parent[W]
            if s >= release:
                if held is None:
                    fw = qrot(wq[W], Z) * np.array([1, 0, 1])
                    fw = norm(fw) if np.linalg.norm(fw) > .2 else np.array([.6, 0, .8])
                    side = norm(wp[W] * np.array([1, 0, 1]) - wp[0] * np.array([1, 0, 1]) + [1e-3, 0, 0])
                    lie = qmul(aimed(fw), axis(Z, 88))
                    low = qrot(lie, self.wpn[0])[:, 1].min()
                    end = np.r_[wp[W][0] + side[0] * .22, -low + .004, wp[W][2] + side[2] * .22]
                    held = s, wp[W].copy(), wq[W].copy(), lie, end
                s0, p0, q0, lie, end = held
                u = min((s - s0) / .46, 1.)
                p = p0 + (end - p0) * np.array([u, u * u, u])
                g = slerp(q0, lie, smooth(u / .9))
                low = (p + qrot(g, self.wpn[0]))[:, 1].min()
                p[1] += max(0, .004 - low)
                qq[W] = qmul(qinv(wq[h]), g)
                tt[W] = qrot(qinv(wq[h]), p - wp[h])
            out.append((qq, tt))
        return out


def stack(fr):
    return np.stack([a for a, _ in fr]), np.stack([b for _, b in fr])


def gun():
    B = Body('gun')
    R, K = B.R, B.R.ix
    LOW = ((-.085, -.30, .15), (.34, -.42, .84), 4.)
    PORT = ((-.10, -.34, .17), (.62, .30, .72), 0.)
    AIM = ((-.095, -.075, .235), (0, 0, 1.), 0.)
    clips, speed = {}, {}

    q, t = B.src('a1', 'idle_2')
    q, t = loop(q, t, 8)
    t[:, 0, [0, 2]] -= t[0, 0, [0, 2]]
    B.grounded(q, t)
    home = B.feet(q[0], t[0])
    for s in home:
        p, fq = home[s]
        home[s] = p - [0, B.sole_low(q[0], t[0], s), 0], fq
    stand_q, stand_t = q[0].copy(), t[0].copy()
    for f in range(len(q)):
        p = f / (len(q) - 1)
        B.torso(q[f], t[f], 5 + 1.2 * np.sin(p * 6 * np.pi), -8)
        B.bend(q[f], t[f], 'Head', 0, 10 * np.sin(p * 2 * np.pi))
        B.plant(q[f], t[f], home)
        B.carried(q[f], t[f], LOW, 'idle')
    clips['idle'] = q, t
    ready = q[0].copy(), t[0].copy()

    def aim_frame(kick=0., breath=0.):
        q, t = stand_q.copy(), stand_t.copy()
        t[0] += (0, -.035, -.02 * kick)
        B.torso(q, t, 12 - 6 * kick + breath, -21, .95)
        B.bend(q, t, 'Head', 5, -2, 7)     # cheek to the stock
        B.plant(q, t, home)
        c, _ = B.chest(q, t)
        sh = R.fk(q, t)[1][K['RightArm']]
        gp = np.array([sh[0] + .075, sh[1] - .035 + .003 * breath, sh[2] + .215]) + np.array([0, .012, -.06]) * kick
        B.hold(q, t, gp, qmul(axis(X, -7.5 * kick), aimed((0, 0, 1.))), label='aim')
        return q, t
    n = int(2.4 * FPS)
    fr = [aim_frame(0, np.sin(f / n * 2 * np.pi)) for f in range(n + 1)]
    clips['aim'] = stack(fr)
    fr = [aim_frame(float(key(f / 60, [(0, 0), (.045, 1), (.12, .45), (.27, 0)]))) for f in range(18)]
    clips['attack'] = stack(fr)

    q, t = B.src('a2', 'basic_walking')
    for f in range(len(q)):
        B.torso(q[f], t[f], 6, -5)
    q, t, v = B.cycle(q, t, Z)
    for f in range(len(q)):
        B.carried(q[f], t[f], LOW, 'walk')
    clips['walk'] = q, t
    speed['walk'] = v

    q, t = B.src('a2', 'basic_running')
    for f in range(len(q)):
        B.torso(q[f], t[f], 9, 0)
    q, t, v = B.cycle(q, t, Z, .76)
    for f in range(len(q)):
        B.carried(q[f], t[f], PORT, 'run')
    clips['run'] = q, t
    speed['run'] = v

    aq, at_ = clips['aim'][0][0], clips['aim'][1][0]
    awq, _ = R.fk(aq, at_)
    for label, clip, d in (('strafe_left', 'strafe_left_525', X), ('strafe_right', 'strafe_right_526', -X)):
        q, t = B.src('a1', clip)
        for f in range(len(q)):
            g = B.feet(q[f], t[f])
            t[f, 0, 1] += .085
            wq, _ = R.fk(q[f], t[f])
            for b in (*SPINE, 'neck', 'Head'):     # upright out of the crouch, looking down the barrel
                R.set_world(q[f], t[f], b, slerp(wq[K[b]], awq[K[b]], .92))
            B.plant(q[f], t[f], g)
        q, t, v = B.cycle(q, t, d)
        # FeralDroid plays strafes against the walk's stride speed
        secs = (len(q) - 1) / FPS * v / speed['walk']
        q, t = B.retime(q, t, secs)
        q[-1], t[-1] = q[0], t[0]
        speed[label] = speed['walk'] * secs / ((len(q) - 1) / FPS)
        for f in range(len(q)):
            c, _ = B.chest(q[f], t[f])
            sh = R.fk(q[f], t[f])[1][K['RightArm']]
            B.hold(q[f], t[f], np.array([sh[0] + .075, sh[1] - .04, sh[2] + .215]), aimed((0, 0, 1.)), label=label)
        clips[label] = q, t

    hq = B.src('a2', 'hit_178')
    clips['hit'] = stack(B.recoil_from(ready, hq, (9, 14, 30), .62, .85, LOW, 1.))
    q, t = B.src('a2', 'death_183')
    clips['death'] = stack(B.fall(ready, q[14:88], t[14:88], 1.75, .30, .65))
    return B, clips, speed, dict(impact=.15)


def blade():
    B = Body('blade')
    R, K = B.R, B.R.ix
    GUARD = ((-.13, -.46, .30), (.40, .52, .75), 0.)
    CHARGE = ((-.15, -.40, .30), (.52, .62, .58), 8.)
    clips, speed = {}, {}

    q, t = B.src('a1', 'idle_335')
    span = int(4.4 * FPS)
    q, t = q[:span + 1].copy(), t[:span + 1].copy()
    t[:, 0, [0, 2]] -= t[0, 0, [0, 2]]
    q, t = loop(q, t, 20)
    B.grounded(q, t)
    home = B.feet(q[0], t[0])
    for s in home:
        p, fq = home[s]
        home[s] = p - [0, B.sole_low(q[0], t[0], s), 0], fq
    stand = q[0].copy(), t[0].copy()
    for f in range(len(q)):
        p = f / (len(q) - 1)
        B.torso(q[f], t[f], 1.5 * np.sin(p * 6 * np.pi), 0)
        B.bend(q[f], t[f], 'Head', -17, 4 * np.sin(p * 2 * np.pi))     # the slit looks at you
        B.plant(q[f], t[f], home)
        B.carried(q[f], t[f], GUARD, 'idle')
    clips['idle'] = q, t
    ready = q[0].copy(), t[0].copy()

    for label, attempt, clip, pitch, pose in (('walk', 'a2', 'basic_walking', 11, GUARD), ('run', 'a2', 'run_512', -4, CHARGE)):
        q, t = B.src(attempt, clip)
        for f in range(len(q)):
            B.torso(q[f], t[f], pitch, 0)
            B.bend(q[f], t[f], 'Head', -22 if label == 'run' else 0)
        q, t, v = B.cycle(q, t, Z, .88 if label == 'run' else 1.)
        for f in range(len(q)):
            B.carried(q[f], t[f], pose, label)
        clips[label] = q, t
        speed[label] = v

    # overhead chop: the raised bar is the tell, the edge lands at 0.65 s
    secs, impact = 1.4, .65
    c0, cq0 = B.chest(*ready)
    g = np.asarray(GUARD[1], float)
    hipy = ready[1][0, 1]
    fr = []
    for f in range(int(secs * FPS) + 1):
        s = f / FPS
        q, t = stand[0].copy(), stand[1].copy()
        t[0] += key(s, [(0, (0, 0, 0)), (.3, (0, .035, -.07)), (.52, (0, .03, -.06)), (.65, (0, -.12, .26)), (.8, (0, -.16, .28)), (1.12, (0, -.03, .04)), (secs, (0, 0, 0))])
        pitch = float(key(s, [(0, 0), (.3, -30), (.52, -34), (.65, 16), (.8, 28), (1.1, 6), (secs, 0)]))
        yaw = float(key(s, [(0, 0), (.3, -24), (.52, -26), (.65, 10), (.8, 17), (secs, 0)]))
        B.torso(q, t, pitch, yaw, .85)
        B.bend(q, t, 'Head', -17)
        goals = {}
        for side, (p, fq) in home.items():
            p = p.copy()
            lead = side == 'Left'
            if lead:
                if s < .64:
                    u = smooth((s - .46) / .18); z, y = .30 * u, .12 * np.sin(np.pi * u)
                elif s < .98:
                    z, y = .30, 0
                else:
                    u = smooth((s - .98) / .3); z, y = .30 * (1 - u), .07 * np.sin(np.pi * u)
                p += (0, y, z)
            goals[side] = p, fq
        B.plant(q, t, goals)
        c, cq = B.chest(q, t)
        off = key(s, [(0, GUARD[0]), (.16, (-.17, -.10, .30)), (.32, (-.12, .33, .06)), (.52, (-.11, .36, .02)), (.59, (-.07, .27, .30)), (.65, (-.02, -.17, .44)),
                      (.78, (.03, -.42, .34)), (.92, (.02, -.43, .34)), (1.2, GUARD[0]), (secs, GUARD[0])])
        d = key(s, [(0, g), (.16, (.1, .9, .4)), (.32, (-.12, .85, -.5)), (.52, (-.12, .65, -.75)), (.59, (0, .95, .4)), (.65, (.05, -.05, 1)),
                    (.78, (.1, -.62, .78)), (.92, (.12, -.58, .8)), (1.2, g), (secs, g)])
        d = norm(d)
        # the edge (-Y of the bar) leads the swing
        side_ = norm(np.array([1., 0, 0]) - d * d[0])
        gq = qmul(cq, matq(np.stack([side_, np.cross(d, side_), d], 1)))
        blendq = min(smooth(s / .18), 1 - smooth((s - .98) / .28))
        gq = slerp(qmul(cq, aimed(GUARD[1], roll=GUARD[2])), gq, blendq)
        slide = float(key(s, [(0, .185), (.3, .13), (.8, .13), (1.2, .185)]))
        # overhead the second hand cannot always reach the bar where the clip puts it: bring the bar in toward the
        # shoulders until both hands hold it (the frame with the smallest slip wins)
        best = None
        shoulder = R.fk(q, t)[1][K['LeftArm']]
        for pull in (0, .03, .06, .09, .12, .15):
            gp = c + qrot(cq, off) + qrot(cq, np.array([0, -.6, -.35]) * pull * (1 if off[1] > .1 else 0)) - qrot(cq, np.asarray(off) * pull * .7)
            along = float(np.clip((shoulder - gp) @ qrot(gq, np.array([0, 0, 1.])), .09, .30))
            for sl in dict.fromkeys((slide, along, (slide + along) / 2)):
                qq, tt = q.copy(), t.copy()
                B.miss['attack_try'] = 0
                B.hold(qq, tt, gp, gq, slide=sl, label='attack_try')
                e = B.miss['attack_try'] + pull * .05
                if best is None or e < best[0] - .002:
                    best = (e, qq, tt)
            if best[0] < .015:
                break
        B.miss['attack'] = max(B.miss.get('attack', 0), best[0])
        fr.append((best[1], best[2]))
    clips['attack'] = stack(fr)

    hq = B.src('a2', 'hit_171')
    clips['hit'] = stack(B.recoil_from(ready, hq, (12, 20, 46), .66, .75, GUARD))
    q, t = B.src('a2', 'death_184')
    clips['death'] = stack(B.fall(ready, q, t, 1.75, .36, .85))
    return B, clips, speed, dict(impact=impact / secs)


def main(name):
    B, clips, speed, extra = dict(gun=gun, blade=blade)[name]()
    title = scav_mesh.TITLE[name]
    R, W = B.R, B.R.ix['Weapon']
    rep = dict(speed=speed, **extra, clips={})
    rows, store = [], {}
    wp, wi = B.wpn
    for n, (q, t) in clips.items():
        fps = 60 if (name == 'gun' and n == 'attack') else FPS
        if n != 'death':
            t = t.copy(); t[:, W] = R.t0[W]
        R.write_clip(H / f'build/out/Actors/Source/{title}_{n}.glb', n, q, t, fps, moving=('Weapon',))
        store[n + '_q'], store[n + '_t'] = q, t
        wq, wpos = R.fk(q, t)
        lows = [R.skin(q[f], t[f], B.P, B.J, B.W)[:, 1].min() for f in range(0, len(q), max(1, len(q) // 24))]
        rep['clips'][n] = dict(seconds=round((len(q) - 1) / fps, 4), fps=fps, lowest=round(float(min(lows)), 4), highest_low=round(float(max(lows)), 4),
                               left_hand_miss=round(B.miss.get(n, 0.), 4),
                               weapon_low=round(float(min((wpos[f, W] + qrot(wq[f, W], wp))[:, 1].min() for f in range(0, len(q), 2))), 4))
        ks = np.linspace(0, len(q) - 1, 9).astype(int)
        for view in ('right', 'q') if n not in ('death',) else ('right', 'front'):
            ims = []
            for k in ks:
                V = R.skin(q[k], t[k], B.P, B.J, B.W)
                ims.append(strip.frame(V, B.I, view, (-.95, .95, -.05, 2.15), 118, extra=[(wpos[k, W] + qrot(wq[k, W], wp), wi, (190, 100, 50))]))
            rows.append((f'{n} {view}  {(len(q) - 1) / fps:.2f} s', ims))
    np.savez(H / f'build/{name}/clips.npz', **store)
    strip.strip(rows, H / f'build/{name}/strip.png')
    (H / f'build/{name}/clips.json').write_text(json.dumps(rep, indent=1) + '\n')
    print('SCAV CLIPS', name, json.dumps(rep))


if __name__ == '__main__':
    for n in sys.argv[1:] or ('gun', 'blade'):
        main(n)
