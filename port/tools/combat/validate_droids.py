"""Independent checks of the droid GLBs (reads only the written files and the Unity sources).
python3 port/tools/combat/validate_droids.py  -> port/export/combat/droids-check.json, exit 1 on a failure

Per droid: one skin, joint count, world rest * inverse bind == identity for every joint, every animation channel
targets a skin joint, clip length equals the Unity source (.anim m_StopTime or the source GLB clip), the rest pose of
every source node equals the Unity model (source GLB node world transforms, compared by name), every source clip's
first-frame joint positions equal an evaluation of the source curves, and the mesh is non-empty.
"""
import json, sys
import numpy as np
import ulib
from ulib import G
import unity_anim as U
import build_droids as BD

def evaluate(j, b, anim_name, t):
    a = next(x for x in j['animations'] if x['name'] == anim_name); over = {}
    for ch in a['channels']:
        s = a['samplers'][ch['sampler']]; n = ch['target']['node']
        T = G.accessor(j, b, s['input'])[:, 0]; V = G.accessor(j, b, s['output']).astype(float)
        cur = list(over.get(n, (None, None, None))); k = {'translation': 0, 'rotation': 1, 'scale': 2}[ch['target']['path']]
        cur[k] = G.sample(T, V, t, rot=(k == 1)); over[n] = tuple(cur)
    return G.world(j, over)


def main():
    fails = []; out = {}
    man = json.loads((ulib.OUT / 'droid-visuals.json').read_text())['droids']
    for did, sp in BD.SPECS.items():
        f = ulib.ROOT / man[did]['glb']; j, b = G.read(f); r = {}
        sk = j['skins']; r['skins'] = len(sk)
        if len(sk) != 1: fails.append('%s: %d skins' % (did, len(sk)))
        joints = sk[0]['joints']; r['bones'] = len(joints)
        W = G.world(j)
        ibm = G.accessor(j, b, sk[0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        r['restVsInverseBind'] = float(max(np.abs(W[n] @ ibm[k] - np.eye(4)).max() for k, n in enumerate(joints)))
        if r['restVsInverseBind'] > 1e-4: fails.append('%s: rest/inverse-bind mismatch %g' % (did, r['restVsInverseBind']))
        js = set(joints)
        off = [a['name'] for a in j.get('animations', []) for c in a['channels'] if c['target']['node'] not in js]
        if off: fails.append('%s: channels off the skeleton %s' % (did, sorted(set(off))))
        tris = sum(j['accessors'][p['indices']]['count'] // 3 for p in j['meshes'][0]['primitives']); r['triangles'] = tris
        if not tris: fails.append(did + ': empty mesh')
        # rest pose against the Unity model (source GLB = what glTFast gives Unity, X negated)
        if sp['model']:
            sj, sb = G.read(ulib.apath(sp['model'])); SW = G.world(sj)
            src = {n.get('name'): i for i, n in enumerate(sj['nodes'])}
            names = {n['name']: i for i, n in enumerate(j['nodes'])}
            dmax = 0.0; compared = 0
            for nm, i in src.items():
                k = names.get(BD.D.sanitize(nm))
                if k is None or nm in sp['drop']: continue
                dmax = max(dmax, float(np.abs(SW[i] - W[k]).max())); compared += 1
            r['restVsSourceModel'] = {'nodes': compared, 'maxAbs': dmax}
            if dmax > 1e-5: fails.append('%s: rest pose differs from the source model by %g' % (did, dmax))
        # clips: length and first frame
        clips = {}
        for role, c in sp['clips'].items():
            a = next((x for x in j.get('animations', []) if x['name'] == role), None)
            if a is None: fails.append('%s: clip %s missing' % (did, role)); continue
            dur = max(float(j['accessors'][s['input']]['max'][0]) for s in a['samplers'])
            if 'from_anim' in c:
                curves, meta = U.parse(ulib.apath(c['from_anim'])); want = meta['stopTime']
                # first frame: every source curve's key 0 equals the output node's sampled value at t=0
                Wt = evaluate(j, b, role, 0.0); dev = 0.0
                names = {n['name']: i for i, n in enumerate(j['nodes'])}
                for kind, d in curves.items():
                    for p, (t, v) in d.items():
                        k = names[BD.D.sanitize(p.split('/')[-1])]; n = j['nodes'][k]
                        node = Wt  # world matrices; compare local value by recomputing from parent
                        par = G.parents(j).get(k); L = (np.linalg.inv(Wt[par]) @ Wt[k]) if par is not None else Wt[k]
                        g = U.to_gltf(kind, v[:1])[0]
                        if kind == 'translation': dev = max(dev, float(np.abs(L[:3, 3] - g).max()))
                        elif kind == 'rotation':
                            R = L[:3, :3] / np.linalg.norm(L[:3, :3], axis=0); Rg = G.quat_to_mat(g / np.linalg.norm(g))
                            dev = max(dev, float(np.abs(R - Rg).max()))
                clips[role] = {'seconds': round(dur, 5), 'unityStopTime': want, 'firstFrameMaxDev': dev}
                if abs(dur - want) > 1e-3: fails.append('%s/%s: %g s vs Unity %g s' % (did, role, dur, want))
                if dev > 1e-4: fails.append('%s/%s: first frame differs by %g' % (did, role, dev))
            else:
                sj, sb = G.read(ulib.apath(sp['model']))
                sa = next(x for x in sj['animations'] if x['name'] == c['from_base'])
                want = max(float(sj['accessors'][s['input']]['max'][0]) for s in sa['samplers'])
                SWt = evaluate(sj, sb, c['from_base'], 0.0); Wt = evaluate(j, b, role, 0.0)
                src = {n.get('name'): i for i, n in enumerate(sj['nodes'])}; names = {n['name']: i for i, n in enumerate(j['nodes'])}
                dev = max(float(np.abs(SWt[i][:3, 3] - Wt[names[BD.D.sanitize(nm)]][:3, 3]).max()) for nm, i in src.items() if BD.D.sanitize(nm) in names)
                clips[role] = {'seconds': round(dur, 5), 'sourceSeconds': want, 'firstFrameJointPosMaxDev': dev}
                if abs(dur - want) > 1e-3 or dev > 1e-5: fails.append('%s/%s: length %g vs %g, first frame dev %g' % (did, role, dur, want, dev))
        r['clips'] = clips
        out[did] = r
        print('%-18s bones %3d tris %6d rest/ibm %.1e %s clips %s' % (did, r['bones'], tris, r['restVsInverseBind'],
              ('src %.1e' % r['restVsSourceModel']['maxAbs']) if 'restVsSourceModel' in r else 'src n/a  ', {k: v['seconds'] for k, v in clips.items()}))
    (ulib.OUT / 'droids-check.json').write_text(json.dumps({'droids': out, 'failures': fails}, indent=1))
    print('FAILURES:' if fails else 'all checks pass', *fails, sep='\n  ')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
