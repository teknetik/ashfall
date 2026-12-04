"""Validate port/export/characters/*.glb against the Unity sources. Writes validation.json.
python3 port/tools/characters/validate.py"""
import json, sys, os
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glblib as G, inspect_glb, unity_anim as U
from build_characters import COLONIST, MIRA, OUT, ROOT

def tracks(j, b, anim):
    a = next(x for x in j['animations'] if x['name'] == anim) if isinstance(anim, str) else anim
    r = {}
    for ch in a['channels']:
        s = a['samplers'][ch['sampler']]
        r[(ch['target']['node'], ch['target']['path'])] = (G.accessor(j, b, s['input'])[:, 0], G.accessor(j, b, s['output']).astype(float))
    return r

def pose_world(j, tr, t):
    ov = {}
    for (n, p), (tt, vv) in tr.items():
        cur = ov.get(n, [None, None, None]); v = G.sample(tt, vv, t, rot=(p == 'rotation'))
        cur[{'translation': 0, 'rotation': 1, 'scale': 2}[p]] = v; ov[n] = cur
    return G.world(j, ov)

def skinned(j, b, W, mesh_node):
    n = j['nodes'][mesh_node]; sk = j['skins'][n['skin']]; p = j['meshes'][n['mesh']]['primitives'][0]
    pos = G.accessor(j, b, p['attributes']['POSITION']).astype(float); jn = G.accessor(j, b, p['attributes']['JOINTS_0']).astype(int)
    wt = G.accessor(j, b, p['attributes']['WEIGHTS_0']).astype(float)
    ibm = G.accessor(j, b, sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    M = np.stack([W[x] @ ibm[k] for k, x in enumerate(sk['joints'])])
    ph = np.c_[pos, np.ones(len(pos))]; out = np.zeros((len(pos), 3))
    for k in range(4):
        out += wt[:, k:k + 1] * np.einsum('nij,nj->ni', M[jn[:, k]], ph)[:, :3]
    return out

def byname(j): return {n.get('name'): i for i, n in enumerate(j['nodes'])}

def compare_world(j1, W1, j2, W2, names):
    n1, n2 = byname(j1), byname(j2)
    return {nm: float(np.linalg.norm(W1[n1[nm]][:3, 3] - W2[n2[nm]][:3, 3])) for nm in names}

def ground_speed(j, b, tr, mesh_node, scale):
    """Average backward speed of the lowest foot (planted foot) across the cycle, game metres/second."""
    nb = byname(j); feet = [nb[x] for x in ('LeftToeBase', 'RightToeBase')]; tt = max((v[0] for v in tr.values()), key=len)
    T = tt[-1]; ts = np.linspace(0, T, 121); P = []
    for t in ts:
        W = pose_world(j, tr, t); P.append([W[f][:3, 3] for f in feet])
    P = np.array(P) * scale   # (n, 2, 3)
    low = np.argmin(P[:, :, 1], axis=1); dt = ts[1] - ts[0]; v = []
    for k in range(len(ts) - 1):
        f = low[k]
        if low[k + 1] != f: continue
        v.append(-(P[k + 1, f, 2] - P[k, f, 2]) / dt)   # glTF +Z is the character's forward (faces +Z)
    return float(np.median(v)) if v else None

def main():
    res = {}
    # Mira and every other person are validated by validate_people.py (their GLBs now carry the resident walk clips too).
    for key, spec, height in (('colonist', COLONIST, 1.80),):
        out = OUT / f'{key}.glb'; j, b = G.read(out); sj, sb = G.read(str(spec['base']))
        rep = inspect_glb.report(out); sk = rep['skins'][0]
        r = {'file': str(out.relative_to(ROOT)), 'bytes': out.stat().st_size, 'skins': len(rep['skins']), 'meshes': [m['name'] for m in rep['meshes']],
             'jointCount': sk['jointCount'], 'rootJoint': sk['rootJoints'], 'restPoseVsInverseBindMaxError': sk['restPoseVsInverseBindMaxError'],
             'images': rep['images'], 'materials': rep['materials'], 'animations': []}
        # 1) geometry/skin byte identity with the Unity source GLB
        nb, snb = byname(j), byname(sj)
        mi = j['nodes'][nb['char1']]['mesh']; smi = sj['nodes'][snb['char1']]['mesh']
        same = {}
        for attr in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'):
            a1 = G.accessor(j, b, j['meshes'][mi]['primitives'][0]['attributes'][attr]); a2 = G.accessor(sj, sb, sj['meshes'][smi]['primitives'][0]['attributes'][attr])
            same[attr] = bool(np.array_equal(a1, a2))
        same['indices'] = bool(np.array_equal(G.accessor(j, b, j['meshes'][mi]['primitives'][0]['indices']), G.accessor(sj, sb, sj['meshes'][smi]['primitives'][0]['indices'])))
        same['inverseBindMatrices'] = bool(np.array_equal(G.accessor(j, b, j['skins'][0]['inverseBindMatrices']), G.accessor(sj, sb, sj['skins'][0]['inverseBindMatrices'])))
        same['jointNamesInOrder'] = [j['nodes'][x]['name'] for x in j['skins'][0]['joints']] == [sj['nodes'][x]['name'] for x in sj['skins'][0]['joints']]
        same['restLocalTRS'] = all(j['nodes'][nb[n]].get(k) == sj['nodes'][snb[n]].get(k) for n in nb for k in ('translation', 'rotation', 'scale'))
        r['identicalToUnitySource'] = same
        # 2) each clip
        Wrest = G.world(j)
        for a, c in zip(rep['animations'], spec['clips']):
            tr = tracks(j, b, a['name'])
            W0 = pose_world(j, tr, 0.0); pts = skinned(j, b, W0, nb['char1'])
            standing = float(pts[:, 1].max() - pts[:, 1].min()); sole = float(pts[:, 1].min())
            info = {'name': a['name'], 'duration': a['duration'], 'channels': a['channels'], 'paths': a['paths'],
                    'allTargetsAreSkinJoints': not a['targetsNotInSkin'], 'loopSeamMax': a['loopSeamMax'], 'hips': a['hipsTranslation'],
                    't0': {'meshHeight': round(standing, 4), 'soleY': round(sole, 4), 'topY': round(float(pts[:, 1].max()), 4)}}
            # reference pose at t=0 from the original source
            if 'from_base' in c:
                ref_tr = tracks(sj, sb, c['from_base']); Wr = pose_world(sj, ref_tr, 0.0); refj = sj; refdesc = 'source GLB clip ' + c['from_base']
            elif 'from_glb' in c:
                cj, cb = G.read(str(c['from_glb'])); ctr = tracks(cj, cb, cj['animations'][0]); Wr = pose_world(cj, ctr, 0.0); refj = cj; refdesc = 'animation-only GLB ' + os.path.basename(str(c['from_glb']))
            else:
                # Mira: the rig clip GLB Unity derived the .anim from (rotations identical; hips lifted by the installer)
                src = Path(str(c['from_anim'])); cand = src.parent.parent / 'Source' / (src.stem.split('_', 1)[1] + '.glb')
                if cand.exists():
                    cj, cb = G.read(str(cand)); ctr = tracks(cj, cb, cj['animations'][0]); Wr = pose_world(cj, ctr, 0.0); refj = cj; refdesc = 'Meshy clip GLB ' + str(cand.relative_to(ROOT))
                else:
                    ref_tr = tracks(sj, sb, 'idle'); Wr = pose_world(sj, ref_tr, 0.0); refj = sj; refdesc = 'source GLB clip idle (same Meshy library clip 252)'
            probe = ['Hips', 'Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftForeArm', 'neck']
            d = compare_world(j, W0, refj, Wr, probe)
            hipsd = np.array(W0[nb['Hips']][:3, 3]) - np.array(Wr[byname(refj)['Hips']][:3, 3])
            # relative to hips (removes the installer's uniform lift)
            rel = {nm: float(np.linalg.norm((W0[nb[nm]][:3, 3] - W0[nb['Hips']][:3, 3]) - (Wr[byname(refj)[nm]][:3, 3] - Wr[byname(refj)['Hips']][:3, 3]))) for nm in probe}
            info['t0VsReference'] = {'reference': refdesc, 'worldDistanceMetres': {k: round(v, 5) for k, v in d.items()},
                                     'hipsDelta': hipsd.round(5).tolist(), 'hipsRelativeDistanceMaxMetres': round(max(rel.values()), 5)}
            info['t0JointWorld'] = {nm: W0[nb[nm]][:3, 3].round(4).tolist() for nm in probe}
            if a['name'] in ('walk', 'run'):
                info['plantedFootSpeedFileUnits'] = round(ground_speed(j, b, tr, nb['char1'], 1.0), 3)
            r['animations'].append(info)
        idle0 = r['animations'][0]['t0']['meshHeight']
        r['heightInGame'] = height; r['fileHeightIdleT0'] = idle0; r['gameScale'] = round(height / idle0, 5)
        for x in r['animations']:
            if 'plantedFootSpeedFileUnits' in x: x['plantedFootSpeedGameMetresPerSecond'] = round(x['plantedFootSpeedFileUnits'] * r['gameScale'], 3)
        res[key] = r
    json.dump(res, open(OUT / 'validation.json', 'w'), indent=1)
    print(json.dumps(res, indent=1)[:12000])

if __name__ == '__main__': main()
