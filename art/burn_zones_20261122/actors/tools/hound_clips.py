"""Cinder hound clips: Hyper3D canine presets (motion capture style) re-cut for the game, with planted paws.

  idle   standing preset: head carried below the withers, a sniff bout, a scan, breathing, ears and tail working
  walk   stalk: the walk preset lowered, paws on true lateral-sequence four-beat tracks (LH LF RH RF)
  run    gallop preset with the hind pair mirrored into a rotary gallop (RH LH LF RF), flights shortened, stances locked
  attack 1.2 s: snarl crouch to 0.40, lunge and bite landing at 0.50, head shake, hop back to the stand
  hit    chest-hit preset as a delta on the stand, with a yelp
  death  falls on its side, a last breath, settles on the ground
Stance paws move back at exactly the stride speed, so FeralDroid's playback rate never makes them skate."""
import sys, json
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / 'tools'))
from anim import Rig, qmul, qinv, qrot, axis, slerp, smooth, norm
import hound_mesh, strip

FPS = 60
D = H / 'build/hound'
R = hound_mesh.make_rig()
K = R.ix
CH = {'LH': ('LeftUpLeg', 'LeftLeg', 'LeftHindFoot', 'LeftHindToeBase'), 'LF': ('LeftArm', 'LeftForeArm', 'LeftFrontFoot', 'LeftFrontToeBase'),
      'RH': ('RightUpLeg', 'RightLeg', 'RightHindFoot', 'RightHindToeBase'), 'RF': ('RightArm', 'RightForeArm', 'RightFrontFoot', 'RightFrontToeBase')}
TAIL = [f'Tail{i}' for i in range(1, 7)]
X, Y, Z = np.eye(3)


def preset(n):
    i = [1, 2, 7, 13, 14, 15, 16, 18, 21, 33].index(n)
    return R.sample(H / f'rig/hound/v2/animations_{i}_animation_glb_animation_{i + 1}.glb', 30)


def at(qs, ts, f, wrap=False):
    n = len(qs) - (1 if wrap else 0)
    f = f % n if wrap else float(np.clip(f, 0, n - 1))
    a = int(f); b = min(a + 1, len(qs) - 1); u = f - a
    return slerp(qs[a], qs[b], u), ts[a] + (ts[b] - ts[a]) * u


def key(time, pairs, ease=True):
    ts = [p[0] for p in pairs]
    if time <= ts[0]:
        return np.asarray(pairs[0][1], float)
    for (a, va), (b, vb) in zip(pairs, pairs[1:]):
        if time <= b:
            u = (time - a) / max(b - a, 1e-6)
            u = smooth(u) if ease else u
            return np.asarray(va, float) + (np.asarray(vb, float) - np.asarray(va, float)) * u
    return np.asarray(pairs[-1][1], float)


def bend(q, t, name, pitch=0., yaw=0., roll=0.):
    """Model-space turn of one bone: +pitch noses down, +yaw to its left, +roll about the spine."""
    r = qmul(axis(Y, yaw), qmul(axis(X, pitch), axis(Z, roll)))
    R.turn(q, t, name, r)


def ears(q, t, back, flick=0.):
    for n, s in (('LeftEar', 1), ('RightEar', -1)):
        bend(q, t, n, -back * .25, s * back * .8 + (flick if s > 0 else 0), -s * back * .35)


def tail(q, t, droop, wave=0., phase=0.):
    for i, n in enumerate(TAIL):
        bend(q, t, n, droop * (1 if i < 2 else .25), wave * np.sin(phase - i * .8))


def legs(q, t):
    wq, wp = R.fk(q, t)
    return {k: (wp[K[c[3]]].copy(), wq[K[c[2]]].copy(), wq[K[c[3]]].copy()) for k, c in CH.items()}


def place(q, t, leg, toe, footq, toeq):
    a, b, c, d = CH[leg]
    R.ik(q, t, a, b, c, np.asarray(toe) - qrot(footq, R.t0[K[d]]))
    R.set_world(q, t, c, footq)
    R.set_world(q, t, d, toeq)
    return float(np.linalg.norm(R.fk(q, t)[1][K[d]] - toe))


def flat(leg):
    return R.wq0[K[CH[leg][3]]]


def ground(leg):
    return float(R.wp0[K[CH[leg][3]]][1])


miss = {}


def note(clip, e):
    miss[clip] = max(miss.get(clip, 0.), e)


# ------------------------------------------------------------------ idle
_, IQ, IT = preset(1)
hold = legs(IQ[0], IT[0])
HOME = {k: np.r_[hold[k][0][0], ground(k), hold[k][0][2]] for k in CH}
HOME_FQ = {k: hold[k][1] for k in CH}


def stand(time):
    P = (len(IQ) - 1) / 30
    p = (time / P) % 1
    q, t = at(IQ, IT, p * (len(IQ) - 1), True)
    q, t = q.copy(), t.copy()
    sniff = float(key(p, [(0, 0), (.18, 0), (.28, 1), (.52, 1), (.63, 0), (1, 0)]))
    scan = float(key(p, [(0, 0), (.62, 0), (.71, 1), (.8, .8), (.88, -.7), (.95, -.25), (1, 0)]))
    breath = np.sin(p * 2 * np.pi * 4)
    t[0] += (0, -.035 + .004 * breath, 0)
    bend(q, t, 'Spine2', 3 + .9 * breath)
    bend(q, t, 'Spine3', 2 - .6 * breath)
    bend(q, t, 'Neck', 20 + 14 * sniff, 7 * scan)
    bend(q, t, 'Neck1', 8 + 8 * sniff, 8 * scan)
    bend(q, t, 'Head', -33 + 14 * sniff + 2.2 * sniff * np.sin(p * 2 * np.pi * 16), 9 * scan, 4 * scan)
    bend(q, t, 'Jaw', 7 + 2.5 * breath * (1 - sniff) - 6 * sniff)
    ears(q, t, 16 + 12 * sniff, 14 * np.exp(-((p - .74) / .025) ** 2))
    tail(q, t, 7, 3, p * 4 * np.pi)
    for k in CH:
        note('idle', place(q, t, k, HOME[k], HOME_FQ[k], flat(k)))
    return q, t


Q0, T0 = stand(0)


def idle():
    n = int(round((len(IQ) - 1) / 30 * FPS))
    return [stand(f / FPS) for f in range(n + 1)]


# ------------------------------------------------------------------ stalk walk
def walk():
    _, q0, t0 = preset(7)
    q0, t0 = q0[:-1], t0[:-1]
    F = len(q0)
    wq, wp = R.fk(q0, t0)
    v, period, duty = .95, .933, .64
    reach = v * period * duty
    land = {k: int(np.argmax(wp[:, K[c[3]], 2])) for k, c in CH.items()}
    origin = land['LH']
    beat = dict(LH=0., LF=.25, RH=.5, RF=.75)
    mid = {k: np.r_[wp[:, K[c[3]], 0].mean() * .8, ground(k), (wp[:, K[c[3]], 2].max() + wp[:, K[c[3]], 2].min()) / 2] for k, c in CH.items()}
    cq = np.vstack([q0, q0[:1]]); ct = np.vstack([t0, t0[:1]])
    t_mean = t0[:, 0].mean(0)
    n = int(round(period * FPS))
    out = []
    for f in range(n + 1):
        p = f / n
        q, t = at(cq, ct, origin + p * F, True)
        q, t = q.copy(), t.copy()
        t[0] += (0, -.075, -.315 - t_mean[2])
        bend(q, t, 'Spine', -1.5); bend(q, t, 'Spine3', 4)
        bend(q, t, 'Neck', 27); bend(q, t, 'Neck1', 8); bend(q, t, 'Head', -38 + 1.5 * np.sin(p * 4 * np.pi))
        bend(q, t, 'Jaw', 8)
        ears(q, t, 30)
        tail(q, t, 9, 3, p * 2 * np.pi)
        for k, c in CH.items():
            ph = (p - beat[k]) % 1
            m = mid[k] + (0, 0, -.315 - t_mean[2])
            m[2] += .03 if k[1] == 'F' else -.02
            sq, _ = at(wq, wp, land[k] + ph * F) if land[k] + ph * F < F - 1 else at(np.vstack([wq, wq]), np.vstack([wp, wp]), land[k] + ph * F)
            fq, tq = sq[K[c[2]]], sq[K[c[3]]]
            if ph < duty:
                goal = m + (0, 0, reach * (.5 - ph / duty)); toe = flat(k)
            else:
                u = (ph - duty) / (1 - duty)
                lift = (.075 if k[1] == 'F' else .06) * np.sin(np.pi * u)
                # leaves and meets the ground at the stance speed (cubic Hermite)
                d = -v * period * (1 - duty)
                z = (2 * u**3 - 3 * u * u + 1) * (-reach / 2) + (u**3 - 2 * u * u + u) * d * .5 + (-2 * u**3 + 3 * u * u) * (reach / 2) + (u**3 - u * u) * d * .5
                goal = m + (0, lift, z); toe = slerp(flat(k), tq, np.sin(np.pi * u))
            note('walk', place(q, t, k, goal, fq, toe))
        out.append((q, t))
    out[-1] = out[0]
    return out, dict(speed=v, period=period, duty=duty, beats=beat)


# ------------------------------------------------------------------ rotary gallop
def mirror(q):
    return q * np.array([1., -1., -1., 1.])


def run():
    _, q0, t0 = preset(2)
    q0, t0 = q0[:-1], t0[:-1]
    F = len(q0)
    # swap the hind pair (mirrored in the hips' frame): transverse becomes rotary
    for f in range(F):
        q = q0[f].copy()
        wq, _ = R.fk(q, t0[f])
        hip = qmul(wq[0], qinv(R.wq0[0])) if R.names[0] == 'Hips' else qmul(wq[K['Hips']], qinv(R.wq0[K['Hips']]))
        want = {}
        for a, b in (('LH', 'RH'), ('RH', 'LH')):
            for na, nb in zip(CH[a], CH[b]):
                rel = qmul(qinv(hip), qmul(wq[K[nb]], qinv(R.wq0[K[nb]])))
                want[na] = qmul(hip, qmul(mirror(rel), R.wq0[K[na]]))
        for a in ('LH', 'RH'):
            for n in CH[a]:
                R.set_world(q, t0[f], n, want[n])
        q0[f] = q
    wq, wp = R.fk(q0, t0)
    spans = {}
    for k, c in CH.items():
        p = wp[:, K[c[3]]]
        low = int(np.argmin(p[:, 1]))
        spans[k] = [low - 1.3, low + 1.3]
    # stance frames play a little faster than the preset, the two flights much faster
    dens = np.ones(F * 20) * (1 / 2.05)
    for a, b in spans.values():
        for i in range(len(dens)):
            x = ((i + .5) / 20 - (a + b) / 2 + F / 2) % F - F / 2
            w = 1 - smooth((abs(x) - (b - a) / 2) / 1.4)
            dens[i] = max(dens[i], 1 / 2.05 + (1 / 1.2 - 1 / 2.05) * w)
    clock = np.r_[0, np.cumsum(dens)] / 20 / 30
    n = int(round(clock[-1] * FPS))
    secs = n / FPS
    clock *= secs / clock[-1]
    src = lambda s: float(np.interp(s, clock, np.arange(len(clock)) / 20))
    when = lambda f: float(np.interp(f % F, np.arange(len(clock)) / 20, clock))
    cq = np.vstack([q0, q0[:1]]); ct = np.vstack([t0, t0[:1]])
    wq, wp = R.fk(cq, ct)
    info = {}
    rates = []
    for k, (a, b) in spans.items():
        ta, tb = when(a), when(b)
        dur = (tb - ta) % secs
        za, zb = np.interp([a % F, b % F], range(F + 1), wp[:, K[CH[k][3]], 2])
        info[k] = (ta, dur, (za + zb) / 2)
        rates.append((za - zb) / dur)
    v = float(np.clip(np.median(rates), 5.0, 5.8))
    out = []
    for i in range(n + 1):
        s = (i / FPS) % secs if i < n else 0.
        f = src(s)
        q, t = at(cq, ct, f, True)
        q, t = q.copy(), t.copy()
        t[0] += (0, -.04, 0)
        flex = np.cos(2 * np.pi * f / F)
        bend(q, t, 'Spine1', 4 * flex)
        bend(q, t, 'Neck', 10 - 3 * flex); bend(q, t, 'Head', -16)
        bend(q, t, 'Jaw', 13 + 5 * np.sin(2 * np.pi * f / F))
        ears(q, t, 42 + 5 * flex)
        sq, sp = at(wq, wp, f, True)
        for k, c in CH.items():
            ta, dur, zm = info[k]
            since = (s - ta) % secs
            off = 0. if since <= dur else min(since - dur, secs - since)
            near = 1 - smooth(off / .065)
            rel = since if since <= dur + .07 else since - secs
            free = sp[K[c[3]]].copy()
            free[1] = max(free[1], ground(k) + .004)
            plant = np.r_[free[0], ground(k), zm - v * (rel - dur / 2)]
            goal = free + (plant - free) * near
            note('run', place(q, t, k, goal, sq[K[c[2]]], slerp(sq[K[c[3]]], flat(k), near)))
        out.append((q, t))
    out[-1] = out[0]
    td = {k: round(((i[0]) % secs) / secs, 3) for k, i in info.items()}
    return out, dict(speed=v, period=secs, touchdowns=td, order=sorted(td, key=lambda k: (td[k] - td['RH']) % 1),
                     stance={k: round(i[1], 3) for k, i in info.items()})


# ------------------------------------------------------------------ attack
ATTACK, IMPACT = 1.2, .5


def attack():
    _, rq, rt = preset(2)
    out = []
    body = [(0, (0, 0, 0)), (.16, (0, -.085, -.05)), (.38, (0, -.145, -.10)), (.46, (0, -.03, .28)), (.52, (0, -.07, .48)), (.70, (0, -.11, .46)),
            (.86, (0, .0, .24)), (1.02, (0, -.04, 0)), (ATTACK, (0, 0, 0))]
    tracks = {'LF': (.385, .505, .60, .77, .95), 'RF': (.40, .525, .58, .80, .98), 'LH': (.41, .535, .43, .74, .92), 'RH': (.42, .55, .42, .77, .955)}
    for f in range(int(ATTACK * FPS) + 1):
        s = f / FPS
        q, t = Q0.copy(), T0.copy()
        crouch = float(key(s, [(0, 0), (.16, .8), (.38, 1), (.48, 0), (.62, .35), (.8, .3), (1.05, 0)]))
        reach = float(key(s, [(0, 0), (.38, 0), (.46, 1), (.56, .55), (.75, .2), (.95, 0)]))
        for n, p in (('Hips', 5), ('Spine', -7), ('Spine1', 3), ('Spine2', 10), ('Spine3', 7)):
            q[K[n]] = slerp(q[K[n]], rq[0, K[n]], reach * .6)
            bend(q, t, n, p * crouch)
        for n in TAIL:
            q[K[n]] = slerp(q[K[n]], rq[0, K[n]], max(reach, crouch * .5) * .8)
        t[0] += key(s, body)
        snarl = float(key(s, [(0, 0), (.12, 1), (.38, 1), (.47, 0)]))
        shake = float(key(s, [(0, 0), (.53, 0), (.57, 1), (.72, .8), (.82, 0)]))
        wag = np.sin((s - .53) * 2 * np.pi * 6.5) * shake
        bend(q, t, 'Neck', float(key(s, [(0, 0), (.2, 4), (.38, 4), (.46, -12), (.52, -3), (.62, 12), (.9, 2), (ATTACK, 0)])), 8 * wag)
        bend(q, t, 'Neck1', float(key(s, [(0, 0), (.2, -8), (.38, -10), (.46, -8), (.54, 3), (.8, 0)])), 9 * wag)
        bend(q, t, 'Head', float(key(s, [(0, 0), (.2, -22), (.38, -25), (.45, -18), (.505, 14), (.62, 4), (.9, 0)])) + 1.2 * snarl * np.sin(s * 2 * np.pi * 14), 13 * wag, 10 * wag)
        bend(q, t, 'Jaw', float(key(s, [(0, 0), (.12, 15), (.36, 20), (.45, 38), (.485, 36), (.508, -17), (.74, -14), (.84, 8), (ATTACK, 0)])) + 2.5 * snarl * np.sin(s * 2 * np.pi * 17))
        ears(q, t, float(key(s, [(0, 0), (.12, 30), (.8, 32), (ATTACK, 0)])))
        for k, (a, b, far, c, d) in tracks.items():
            if s < b:
                u = smooth((s - a) / (b - a)); z = far * u; y = np.sin(np.pi * u) * (.14 if k[1] == 'F' else .08)
            elif s < c:
                z, y = far, 0
            else:
                u = smooth((s - c) / (d - c)); z = far * (1 - u); y = np.sin(np.pi * u) * .07
            moving = a < s < b or c < s < d
            toe = qmul(axis(X, 25 * np.sin(np.pi * u)), flat(k)) if moving else flat(k)
            note('attack', place(q, t, k, HOME[k] + (0, y, z), HOME_FQ[k], toe))
        out.append((q, t))
    return out


def hit():
    _, hq, ht = preset(13)
    secs = .75
    out = []
    for f in range(int(secs * FPS) + 1):
        s = f / FPS
        sf = float(key(s, [(0, 0), (.1, 9), (.22, 13), (.5, 25), (secs, 35)], False))
        dq, dt = at(hq, ht, sf)
        q = slerp(Q0, norm(qmul(Q0, qmul(qinv(hq[0]), dq))), np.full(R.N, .62))
        t = T0.copy()
        t[0] += (dt[0] - ht[0, 0]) * .62
        yelp = float(key(s, [(0, 0), (.07, 1), (.22, .6), (.45, 0)]))
        t[0] += (-.02 * yelp, 0, -.05 * yelp)
        bend(q, t, 'Neck', -6 * yelp, 9 * yelp)
        bend(q, t, 'Head', -9 * yelp, 16 * yelp, 9 * yelp)
        bend(q, t, 'Jaw', 24 * yelp)
        ears(q, t, 34 * yelp)
        w = 1 - smooth((s - (secs - .16)) / .16)
        q, t = slerp(Q0, q, w), T0 + (t - T0) * w
        for k in CH:
            note('hit', place(q, t, k, HOME[k], HOME_FQ[k], flat(k)))
        out.append((q, t))
    return out


def death(P, J, W):
    _, dq, dt = preset(18)
    secs = 1.6
    out = []
    last = len(dq) - 1
    for f in range(int(secs * FPS) + 1):
        s = f / FPS
        sf = float(key(s, [(0, 0), (.18, 3), (.36, 7), (.5, 11), (.62, 15), (.78, last)], False))
        q, t = at(dq, dt, sf)
        w = smooth(s / .24)
        q, t = slerp(Q0, q, w), T0 + (t - T0) * w
        breath = np.exp(-((s - 1.02) / .16) ** 2)
        bend(q, t, 'Spine2', 0, 4 * breath)
        bend(q, t, 'Jaw', float(key(s, [(0, 0), (.1, 26), (.4, 14), (1.0, 20), (secs, 10)])))
        ears(q, t, float(key(s, [(0, 0), (.1, 25), (.8, 6)])))
        jolt = np.exp(-((s - .66) / .05) ** 2)
        bend(q, t, 'Neck1', 5 * jolt, -6 * jolt)
        low = np.percentile(R.skin(q, t, P, J, W)[:, 1], .15)
        t[0, 1] -= low + .006
        out.append((q, t))
    return out


def main():
    z = np.load(D / 'rig.npz')
    P, I, J, W = z['l1_P'].astype(float), z['l1_I'].astype(int), z['l1_J'].astype(int), z['l1_W'].astype(float)
    wk, wi = walk()
    rn, ri = run()
    clips = dict(idle=idle(), walk=wk, run=rn, attack=attack(), hit=hit(), death=death(P, J, W))
    rep = dict(walk=wi, run=ri, attack=dict(impact=IMPACT / ATTACK), clips={})
    rows, store = [], {}
    for n, fr in clips.items():
        q = np.stack([a for a, _ in fr]); t = np.stack([b for _, b in fr])
        R.write_clip(H / f'build/out/Actors/Source/CinderHound_{n}.glb', n, q, t, FPS)
        store[n + '_q'], store[n + '_t'] = q, t
        lows, top = [], []
        for f in range(0, len(fr), 2):
            V = R.skin(q[f], t[f], P, J, W)
            lows.append(V[:, 1].min()); top.append(V[:, 1].max())
        rep['clips'][n] = dict(seconds=round((len(fr) - 1) / FPS, 4), lowest=round(float(min(lows)), 4),
                               highest_low=round(float(max(lows)), 4), top=round(float(max(top)), 3), paw_miss=round(miss.get(n, 0.), 4))
        ks = np.linspace(0, len(fr) - 1, 10).astype(int)
        rows.append((f'{n}  {(len(fr) - 1) / FPS:.2f} s', [strip.frame(R.skin(q[k], t[k], P, J, W), I, 'left', (-.95, 1.25, -.05, 1.05), 100) for k in ks]))
        if n in ('idle', 'attack', 'death', 'run'):
            rows.append((f'{n} front', [strip.frame(R.skin(q[k], t[k], P, J, W), I, 'front', (-.7, .7, -.05, 1.05), 157) for k in ks]))
    np.savez(D / 'clips.npz', fps=FPS, **store)
    strip.strip(rows, H / 'build/hound/strip.png')
    (D / 'clips.json').write_text(json.dumps(rep, indent=1) + '\n')
    print('HOUND CLIPS', json.dumps(rep))


if __name__ == '__main__':
    main()
