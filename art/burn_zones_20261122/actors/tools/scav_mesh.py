"""Scavenger runtime meshes: baked Rodin body, skin repairs, a `Weapon` bone in the right hand, the modelled weapon.
Run after bake.py. Writes build/out/Actors/{Models,Textures} and build/NAME/rig.npz (for the clips)."""
import sys, json
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / 'tools'))
from anim import Rig, norm, top4, matq, qmat, qinv, qmul, qrot
import actor, weapons, weights, texlib as T

M = H.parents[2] / 'meshy/burn-zones-actors-20261122'
OUT = H / 'build/out'
TITLE = dict(gun='ScavengerGun', blade='ScavengerBlade')


def o(a, b):
    return norm(a - b * (a @ b))


class Grip:
    """How each hand takes hold: (fingers, thumb side, palm normal) in weapon space, matched to the rest hand."""

    def __init__(self, name, r):
        w = dict(gun=dict(R=(np.array([0, -.34, .94]), np.array([0, .94, .34]), np.array([1., 0, 0])), kind='gun'),
                 blade=dict(R=(np.array([0, -1., 0]), np.array([0, 0, 1.]), np.array([1., 0, 0])), kind='bar'))[name]
        n = norm(np.array([-.35, .94, 0]))
        k = np.array([0, 0, 1.])
        w['L'] = (np.cross(k, n), k, n) if name == 'gun' else (np.array([0, -1., 0]), k, np.array([-1., 0, 0]))
        self.M, self.off, self.rest = {}, {}, {}
        for side, S, sx in (('R', 'Right', -1), ('L', 'Left', 1)):
            h = r.wp0[r.ix[S + 'Hand']]
            f = norm(r.wp0[r.ix[S + 'HandMiddle1']] - h)
            f = norm(f + np.array([0, -.25, 0]))
            k_ = o(np.array([0, 0, 1.]), f)
            n_ = norm(np.cross(f, k_))
            if n_[0] * sx > 0:
                n_ = -n_
            self.rest[side] = (f, k_, n_)
            A = np.stack([f, k_, n_], 1)
            wf, wk, wn = w[side]
            B = np.stack([wf, wk, wn], 1)
            u, _, vt = np.linalg.svd(B @ A.T)
            self.M[side] = matq(u @ np.diag([1, 1, np.linalg.det(u @ vt)]) @ vt)
            fat = (.076, .034) if name == 'gun' else (.082, .040)
            pad = .012 if (side == 'L' and name == 'gun') else 0
            self.off[side] = f * fat[0] + n_ * (fat[1] + pad)      # wrist -> the middle of what is held, at rest

    def hand(self, r, side, point, gq):
        """World position and rotation of the wrist that holds `point` with the weapon turned gq."""
        S = 'Right' if side == 'R' else 'Left'
        d = qmul(gq, self.M[side])
        return point - qrot(d, self.off[side]), qmul(d, r.wq0[r.ix[S + 'Hand']])


FINGERS = ('Index', 'Ring', 'Pinky')      # the blade's auto-rig made one finger chain (Middle) per glove


def finger_bands(r, g, side):
    """Across-the-hand (thumb-side) offsets of the four glove fingers, measured on the baked mesh beyond the knuckles."""
    z = np.load(H / 'build/blade/mesh.npz')
    names = [str(n) for n in z['joints']]
    S = 'Left' if side == 'L' else 'Right'
    chain = [names.index(f'{S}HandMiddle{i}') for i in (1, 2, 3)]
    P, J, W = z['l0_P'], z['l0_J'], z['l0_W']
    w = sum(np.where(J[:, c][:, None] == chain, W[:, c][:, None], 0).sum(1) for c in range(4))
    f, k, _ = g.rest[side]
    h = r.wp0[r.ix[S + 'Hand']]
    q = P - h
    sel = (w > .5) & (q @ f > .15)
    kk = np.sort(q[sel] @ k)
    centres = [float(np.percentile(kk, p)) for p in (12.5, 37.5, 62.5, 87.5)]       # pinky ... index
    mid = float((r.wp0[r.ix[f'{S}HandMiddle1']] - h) @ k)
    return dict(Pinky=centres[0] - mid, Ring=centres[1] - mid, Middle=0., Index=centres[3] - mid), centres


def make_rig(name):
    r = Rig.load(M / f'{name}/a2/rigged.glb')
    g = Grip(name, r)
    if name == 'blade':
        r.bands = {}
        for side, S in (('L', 'Left'), ('R', 'Right')):
            off, centres = finger_bands(r, g, side)
            r.bands[side] = centres
            k = g.rest[side][1]
            for fin in FINGERS:
                parent = S + 'Hand'
                for i in (1, 2, 3):
                    m = r.ix[f'{S}HandMiddle{i}']
                    # a little shorter toward the pinky, as hands are
                    along = (r.wp0[m] - r.wp0[r.ix[S + 'Hand']]) * dict(Index=.97, Ring=.97, Pinky=.9)[fin]
                    r.add(f'{S}Hand{fin}{i}', parent, r.wp0[r.ix[S + 'Hand']] + along + k * off[fin], r.wq0[m])
                    parent = f'{S}Hand{fin}{i}'
    r.add('Weapon', 'RightHand', r.wp0[r.ix['RightHand']] + g.off['R'], qinv(g.M['R']))
    return r, g


def split_fingers(P, W, r):
    """Hands the glove's finger skin from the one Middle chain to four chains, by across-the-hand band."""
    for side, S in (('L', 'Left'), ('R', 'Right')):
        c = r.bands[side]
        edges = [(c[0] + c[1]) / 2, (c[1] + c[2]) / 2, (c[2] + c[3]) / 2]
        h = r.wp0[r.ix[S + 'Hand']]
        k = Grip('blade', r).rest[side][1]
        kk = (P - h) @ k
        soft = .004
        share = {}
        lo = -np.inf
        for fin, hi in zip(('Pinky', 'Ring', 'Middle', 'Index'), edges + [np.inf]):
            a = np.clip((kk - lo) / soft + .5, 0, 1) if np.isfinite(lo) else np.ones_like(kk)
            b = np.clip((hi - kk) / soft + .5, 0, 1) if np.isfinite(hi) else np.ones_like(kk)
            share[fin] = a * b
            lo = hi
        tot = sum(share.values()) + 1e-9
        for i in (1, 2, 3):
            m = r.ix[f'{S}HandMiddle{i}']
            w = W[:, m].copy()
            W[:, m] = w * share['Middle'] / tot
            for fin in FINGERS:
                W[:, r.ix[f'{S}Hand{fin}{i}']] += w * share[fin] / tot
    return W


def repair(name, P, W, r, I):
    ix = r.ix
    if name != 'gun':
        W = split_fingers(P, W, r)
        # the auto-skin steps from upper arm to waist inside a few centimetres: spread it
        _, g = np.unique(P.round(5), axis=0, return_inverse=True)
        g = g.ravel(); n = g.max() + 1
        e = g[I.reshape(-1, 3)]
        a, b = np.concatenate([e[:, 0], e[:, 1], e[:, 2]]), np.concatenate([e[:, 1], e[:, 2], e[:, 0]])
        a, b = np.concatenate([a, b]), np.concatenate([b, a])
        w = np.zeros((n, W.shape[1]), np.float32); w[g] = W
        at = np.zeros((n, 3), np.float32); at[g] = P
        x, y = np.abs(at[:, 0]), at[:, 1]
        k = np.clip((.34 - x) / .05, 0, 1) * np.clip((1.30 - y) / .08, 0, 1) * np.clip((y - .88) / .08, 0, 1)
        count = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
        for _ in range(9):
            s_ = np.zeros_like(w)
            np.add.at(s_, a, w[b])
            w += (s_ / count - w) * (k * .7)[:, None]
        W = w[g]
        W, _ = weights.relax_seams(P, I, W, r.names, weights.side_pair)
        return W
    for S, s in (('Left', 1), ('Right', -1)):
        # bags and jacket hem at the hip must never follow the arm
        e, h = r.wp0[ix[S + 'ForeArm']], r.wp0[ix[S + 'Hand']]
        slope = (abs(h[0]) - abs(e[0])) / (e[1] - h[1])
        line = np.minimum(abs(e[0]) + (e[1] - P[:, 1]) * slope - (.062 if name == 'gun' else .085),
                          abs(h[0]) - (.062 if name == 'gun' else .11))     # short of the thumb
        arm = [i for i, n in enumerate(r.names) if n.startswith(S) and any(k in n for k in ('Arm', 'Hand')) or ('mixamorig:' + S) in n]
        z = (P[:, 0] * s > 0) & (P[:, 1] > .76) & (P[:, 1] < e[1] - .04) & (np.abs(P[:, 0]) < line)
        if name == 'gun':      # only the bag on the left hip and the hem; the right sleeve starts higher
            z &= P[:, 1] < (1.10 if s > 0 else 1.05)
        a = W[z][:, arm].sum(1)
        W[np.ix_(np.where(z)[0], arm)] = 0
        W[z, ix['Hips']] += a
        # and a sleeve or glove never hangs half on the hip
        o_ = (P[:, 0] * s > 0) & (P[:, 1] > .70) & (P[:, 1] < e[1] - .04) & ~z
        o_ &= W[:, arm].sum(1) > .55
        body = [i for i in range(r.N) if i not in arm]
        W[np.ix_(np.where(o_)[0], body)] = 0
        W[o_] /= W[o_].sum(1, keepdims=True)
    back = np.clip((-P[:, 2] - .062) / .03, 0, 1) * (P[:, 1] > 1.17) * (P[:, 1] < 1.60) * (np.abs(P[:, 0]) < .30)
    W *= 1 - back[:, None]
    W[:, ix['Spine']] += back.astype(np.float32)
    W, _ = weights.relax_seams(P, I, W, r.names, weights.side_pair)
    # the satchel and jacket hem on the left hip hang between hips, thigh and spine: no hard steps between them
    x, y = np.abs(P[:, 0]), P[:, 1]
    hem = np.clip((x - .12) / .03, 0, 1) * np.clip((.30 - x) / .03, 0, 1) * np.clip((y - .92) / .04, 0, 1) * np.clip((1.18 - y) / .04, 0, 1)
    arm = np.array(['Arm' in n or 'Hand' in n for n in r.names])
    hem *= W[:, arm].sum(1) < .2
    W = weights.relax_zone(P, I, W, hem)
    return W


def maps(name):
    d = H / f'build/{name}'
    base, nrm, rough, metal, P = T.load(d)
    y = P[..., 1]
    n1, n2 = T.fbm(P, 9, 3, 3), T.fbm(P, 40, 3, 9)
    if name == 'gun':
        base = base * np.array([.94, .965, .90], np.float32)     # the sheet's violet cast out, a soot-dulled oatmeal
        base = T.mix(base, T.rgb('2B2826'), T.step(n1 * .6 + n2 * .4, .55, .78) * .38)
        metal, rough = metal * .75, np.maximum(rough, np.where(metal > .4, .42, .62))      # foil dull, never a mirror
        # the respirator and the brow: matte sooted leather, not a wet dark shell; the goggle lenses stay glass
        x, z = P[..., 0], P[..., 2]
        face = T.step(y, 1.545, 1.57) * (1 - T.step(y, 1.725, 1.75)) * T.step(z, .035, .07) * (np.abs(x) < .1)
        lens = np.zeros_like(y)
        for s_ in (1, -1):
            dd = np.sqrt(((x - .046 * s_) / .024) ** 2 + ((y - 1.689) / .02) ** 2)
            lens = np.maximum(lens, (1 - T.step(dd, .8, 1.05)) * T.step(z, .08, .1))
        leather = face * (1 - lens)
        base = base + (base * np.array([1.32, 1.24, 1.12], np.float32) + .02 - base) * leather[..., None]
        base = T.mix(base, T.rgb('6E6A64'), leather * T.step(n2, .48, .72) * .35)
        rough = rough + (np.maximum(rough, .82) - rough) * leather
        rough = rough + (.22 - rough) * lens
        metal = metal * (1 - leather)
    else:
        base = base * np.array([1.12, 1.11, 1.08], np.float32)
        rough = np.maximum(rough, .4)
        base = T.mix(base, T.rgb('2B2826'), T.step(n1 * .5 + n2 * .5, .6, .8) * .25)
    top = np.maximum(T.step(y, 1.38, 1.5) * .9, (1 - T.step(y, .1, .42)) * .85)
    dust = top * T.step(n2, .45, .68) * .33
    base = T.mix(base, T.rgb('8C8A86'), dust)
    rough = rough + (.92 - rough) * dust
    metal = metal * (1 - dust)
    T.save(OUT / 'Actors/Textures', TITLE[name], base, nrm, rough, metal)


def main(name):
    d = H / f'build/{name}'
    z = np.load(d / 'mesh.npz')
    names = [str(n) for n in z['joints']]
    r, g = make_rig(name)
    to = np.array([r.ix[n] for n in names])
    lods, keep = [], {}
    for tag in ('l0', 'l1'):
        part = {k: z[f'{tag}_{k}'] for k in ('P', 'N', 'T', 'UV', 'J', 'W', 'I')}
        W = np.zeros((len(part['P']), r.N), np.float32)
        for c in range(4):
            np.add.at(W, (np.arange(len(W)), to[part['J'][:, c]]), part['W'][:, c])
        W = repair(name, part['P'], W, r, part['I'].astype(np.int64))
        part['J'], part['W'] = top4(np.tile(np.arange(r.N), (len(W), 1)), W)
        lods.append(part)
        for k in ('P', 'I', 'J', 'W'):
            keep[f'{tag}_{k}'] = part[k]
    wp = weapons.gun() if name == 'gun' else weapons.bar()
    node = 'ScrapLongGun' if name == 'gun' else 'PryBarBlade'
    empties = [('Muzzle', node, np.array(weapons.GUN['muzzle']), np.array([0, 0, 0, 1.]))] if name == 'gun' else []
    actor.write(OUT / f'Actors/Models/{TITLE[name]}.glb', r, TITLE[name], lods, TITLE[name],
                props=[(node, 'Weapon', np.zeros(3), np.array([0, 0, 0, 1.]), wp, 'ScavengerWeapons')], empties=empties)
    np.savez(d / 'rig.npz', weapon_P=wp['P'], weapon_I=wp['I'], **keep)
    maps(name)
    print('SCAV MESH', json.dumps(dict(name=name, bones=r.N, tris=[len(l['I']) for l in lods], weapon=len(wp['I']))))


if __name__ == '__main__':
    weapons.maps(OUT / 'Actors/Textures')
    for n in sys.argv[1:] or ('gun', 'blade'):
        main(n)
