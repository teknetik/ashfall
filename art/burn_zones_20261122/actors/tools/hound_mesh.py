"""Cinder hound runtime mesh and maps: the Hyper3D quadruped rig plus two ear bones, raised hackle tufts, graded atlas.
Run after bake.py -- hound. Writes build/out/Actors/{Models,Textures} and build/hound/rig.npz (for the clips)."""
import sys, json
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / 'tools'))
from anim import Rig, norm, top4
import weights
import actor, texlib as T

D = H / 'build/hound'
OUT = H / 'build/out'
RIG = H / 'rig/hound/v2/rigged_character_glb_rigged_character.glb'
EARS = dict(LeftEar=((.074, .838, .433), (.118, .822, .385)), RightEar=((-.074, .838, .433), (-.118, .822, .385)))


def make_rig():
    r = Rig.load(RIG)
    for n, (base, _) in EARS.items():
        r.add(n, 'Head', base)
    return r


def full(part, names, r):
    W = np.zeros((len(part['P']), r.N), np.float32)
    ix = np.array([r.ix[n] for n in names])
    for c in range(4):
        np.add.at(W, (np.arange(len(W)), ix[part['J'][:, c]]), part['W'][:, c])
    return W


def ears(P, W, r):
    for n, (base, tip) in EARS.items():
        s = 1 if base[0] > 0 else -1
        zone = (P[:, 0] * s > .066) & (P[:, 1] > .798) & (P[:, 2] > .355) & (P[:, 2] < .465)
        a, b = np.array(base), np.array(tip)
        d = b - a
        along = ((P - a) @ d) / (d @ d)
        w = np.clip((P[:, 0] * s - .066) / .022, 0, 1) * np.clip(.55 + along, 0, 1) * zone
        W *= (1 - w[:, None])
        W[:, r.ix[n]] += w.astype(np.float32)
    return W


def jaw(P, W, r):
    """The auto-rig feathers the jaw into the upper lip: everything above the mouth line goes back to the skull."""
    j, h = r.ix['Jaw'], r.ix['Head']
    line = .701 - np.clip(P[:, 2] - .555, 0, 1) * .19
    up = np.clip((P[:, 1] - line + .004) / .01, 0, 1) * (P[:, 2] > .555)
    moved = W[:, j] * up
    W[:, j] -= moved
    W[:, h] += moved
    return W


def tufts(part, W, rng, n, size):
    """A raised ruff along the spine: curved two-segment tufts laid back at 20-40 degrees, wide at the root, shaded
    mostly with the coat's own normal and coloured by the coat texel under them, so they read as coarse hair standing
    up rather than spikes. Returns the part with the tufts appended and the weights for every vertex."""
    P = part['P'].astype(float)
    made = dict(P=[], N=[], T=[], UV=[], W=[])
    k = np.abs(P[:, 0]) < .075
    for c in range(n):
        u = c / max(n - 1, 1)
        z = .405 - .58 * u + rng.normal() * .01
        x = rng.normal() * .016
        band = k & (np.abs(P[:, 2] - z) < .03) & (np.abs(P[:, 0] - x) < .025)
        if not band.any():
            continue
        idx = np.where(band)[0]
        v = idx[np.argmax(P[idx, 1] - 1.5 * np.abs(P[idx, 0] - x))]
        mane = np.exp(-((u - .3) / .32) ** 2)
        L = size * (.45 + .75 * mane) * rng.uniform(.7, 1.15)
        sn = part['N'][v].astype(float)
        at = np.array([x, P[v, 1] - .008, z])
        lift = np.radians(rng.uniform(16, 30) * (.6 + .5 * mane))
        back = np.array([rng.normal() * .15 + x * 6, 0., -1.])
        back = norm(back - sn * (back @ sn))
        d = norm(back * np.cos(lift) + sn * np.sin(lift))
        side = norm(np.cross(d, sn) + [1e-4, 0, 0])
        up = norm(np.cross(side, d))
        wide = L * rng.uniform(.3, .42)
        base = [at + side * wide * .5, at - side * wide * .5, at - up * wide * .25 + d * .002]
        mid_at = at + d * L * .55 + up * L * .06
        mid = [mid_at + side * wide * .28, mid_at - side * wide * .28, mid_at - up * wide * .12]
        tip = at + d * L + up * L * .02 - sn * L * .1
        centre = lambda ring: sum(ring) / 3

        def tri(p, out_dir):
            nf = norm(np.cross(p[1] - p[0], p[2] - p[0]))
            if nf @ out_dir < 0:
                p = [p[1], p[0], p[2]]
                nf = -nf
            nm = norm(nf * .32 + sn * .68)
            t = norm(d - nm * (d @ nm))
            for q in p:
                made['P'].append(q); made['N'].append(nm); made['T'].append(np.r_[t, 1.]); made['UV'].append(part['UV'][v]); made['W'].append(W[v])
        for a_ in range(3):
            b_ = (a_ + 1) % 3
            o1 = (base[a_] + base[b_]) / 2 - centre(base)
            tri([base[a_], base[b_], mid[b_]], o1)
            tri([base[a_], mid[b_], mid[a_]], o1)
            tri([mid[a_], mid[b_], tip], (mid[a_] + mid[b_]) / 2 - centre(mid))
    base_n = len(P)
    out = {k_: np.concatenate([part[k_], np.array(made[k_], np.float32)]) for k_ in ('P', 'N', 'T', 'UV')}
    out['I'] = np.concatenate([part['I'], (base_n + np.arange(len(made['P'])).reshape(-1, 3)).astype(np.uint32)])
    return out, np.concatenate([W, np.array(made['W'], np.float32)])


def maps():
    base, nrm, rough, metal, P = T.load(D)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    lum = base.mean(-1)
    mouth = (z > .545) & (y < .712) & (y > .655) & (np.abs(x) < .05)
    # old healed skin: the pink goes to dull grey-brown, never raw
    redness = base[..., 0] - base[..., 1]
    heal = T.step(redness, .025, .075) * np.where(mouth, .25, 1.)
    dull = lum[..., None] * np.array([1.05, .98, .92], np.float32) * .92
    base = base + (dull - base) * (heal * .85)[..., None]
    # cold coat: char on the spine and lower legs, ash dust on shoulders and hip tops, broken by noise
    grey = base.mean(-1, keepdims=True)
    base = base + (grey * np.array([1.0, .985, .965], np.float32) - base) * .35
    n1, n2 = T.fbm(P, 11, 3, 1), T.fbm(P, 46, 3, 5)
    base = base * (1.36 + .3 * (n1 - .5))[..., None]
    top = T.step(y, .6, .76) * (np.exp(-((z - .17) / .13) ** 2) + np.exp(-((z + .33) / .12) ** 2))
    flank = np.exp(-((z + .05) / .25) ** 2) * T.step(y, .42, .55) * (1 - T.step(y, .64, .72))
    dust = np.clip(top * T.step(n1 * .6 + n2 * .4, .38, .6) * .68 + flank * T.step(n2, .48, .68) * .34, 0, .72)
    base = T.mix(base, T.rgb('8C8A86'), dust)
    soot = np.clip((1 - T.step(y, .08, .24)) * .55 + T.step(z, .5, .6) * T.step(y, .7, .74) * .25 + np.exp(-(x / .035) ** 2) * T.step(y, .66, .72) * (z < .4) * .4, 0, .8)
    base = T.mix(base, T.rgb('1E1C1B'), soot * (.6 + .4 * n2))
    rough = np.clip(rough * .5 + .48 - .1 * heal, .5, .96)
    # pale eyeshine in the soot mask
    emis = np.zeros(base.shape, np.float32)
    for s in (1, -1):
        d = P - np.array([.046 * s, .787, .562], np.float32)
        r2 = np.sqrt((d[..., 0] / .0165) ** 2 + (d[..., 1] / .014) ** 2 + (d[..., 2] / .022) ** 2)
        bright = T.step(lum, .24, .42)
        e = (1 - T.step(r2, .82, 1.15)) * bright
        front = np.sqrt((d[..., 0] / .0052) ** 2 + (d[..., 1] / .0062) ** 2)
        pupil = (1 - T.step(front, .75, 1.1)) * e
        base = T.mix(base, T.rgb('E4DDAA'), e * .95)
        base = T.mix(base, T.rgb('2A261C'), pupil)
        rough = rough + (.12 - rough) * e
        emis += (e * (1 - pupil * .85))[..., None] * T.rgb('F0E6A8')
    tooth = mouth & (lum > .45)
    base = T.mix(base, T.rgb('D9C89C'), tooth * .7)
    rough = np.where(mouth, np.minimum(rough, .38), rough)
    T.save(OUT / 'Actors/Textures', 'CinderHound', base, nrm, rough, np.zeros_like(metal), emis)


def main():
    z = np.load(D / 'mesh.npz')
    names = [str(n) for n in z['joints']]
    r = make_rig()
    rng = np.random.default_rng(22)
    lods, keep = [], {}
    for tag, n, size in (('l0', 320, .04), ('l1', 60, .05)):
        part = {k: z[f'{tag}_{k}'] for k in ('P', 'N', 'T', 'UV', 'J', 'W', 'I')}
        W = full(part, names, r)
        W = jaw(part['P'], ears(part['P'], W, r), r)
        # groin and sternum: left and right legs, or a foreleg and the spine, own neighbouring skin
        W, seam = weights.relax_seams(part['P'], part['I'], W, r.names, lambda x, y: weights.side_pair(x, y)
                                      or (('Arm' in x or 'Shoulder' in x) and y.startswith('Spine')) or (('Arm' in y or 'Shoulder' in y) and x.startswith('Spine')))
        out, W = tufts(part, W, rng, n, size)
        J, W4 = top4(np.tile(np.arange(r.N), (len(W), 1)), W)
        out['J'], out['W'] = J, W4
        lods.append(out)
        for k in ('P', 'I', 'J', 'W'):
            keep[f'{tag}_{k}'] = out[k]
    actor.write(OUT / 'Actors/Models/CinderHound.glb', r, 'CinderHound', lods, 'CinderHound')
    np.savez(D / 'rig.npz', names=r.names, parent=r.parent, t0=r.t0, q0=r.q0, **keep)
    maps()
    print('HOUND MESH', json.dumps(dict(bones=r.N, tris=[len(l['I']) for l in lods], verts=[len(l['P']) for l in lods],
                                        lo=lods[0]['P'].min(0).round(3).tolist(), hi=lods[0]['P'].max(0).round(3).tolist())))


if __name__ == '__main__':
    main()
