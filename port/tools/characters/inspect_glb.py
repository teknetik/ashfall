"""Report a character GLB: skins, joints, animations (channel targets, durations, loop seam, root motion), images.
python3 inspect_glb.py file.glb [--json out.json]"""
import sys, json, struct
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__file__))
import glblib as G

def img_size(data):
    if data[:8] == b'\x89PNG\r\n\x1a\n': return 'png', struct.unpack('>II', data[16:24])
    if data[:2] == b'\xff\xd8':
        i = 2
        while i < len(data):
            if data[i] != 0xFF: i += 1; continue
            m = data[i + 1]
            if m in (0xC0, 0xC1, 0xC2): h, w = struct.unpack('>HH', data[i + 5:i + 9]); return 'jpg', (w, h)
            i += 2 + struct.unpack('>H', data[i + 2:i + 4])[0]
    return 'other', (0, 0)

def report(path):
    j, b = G.read(path); P = G.parents(j); N = j['nodes']
    r = {'file': str(path), 'nodes': len(N), 'meshes': [], 'skins': [], 'animations': [], 'images': [], 'materials': [m.get('name') for m in j.get('materials', [])]}
    for mi, m in enumerate(j.get('meshes', [])):
        tris = 0
        for p in m['primitives']:
            tris += (j['accessors'][p['indices']]['count'] // 3) if 'indices' in p else j['accessors'][p['attributes']['POSITION']]['count'] // 3
        users = [N[i].get('name') for i, n in enumerate(N) if n.get('mesh') == mi]
        r['meshes'].append({'name': m.get('name'), 'nodes': users, 'triangles': tris, 'primitives': len(m['primitives']),
                            'attributes': sorted(m['primitives'][0]['attributes'])})
    W = G.world(j)
    for s in j.get('skins', []):
        joints = s['joints']; names = [N[i].get('name') for i in joints]
        jset = set(joints); roots = [i for i in joints if P.get(i) not in jset]
        ibm = G.accessor(j, b, s['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1) if 'inverseBindMatrices' in s else None
        bindErr = None
        if ibm is not None:
            bindErr = float(max(np.abs(W[jn] @ ibm[k] - np.eye(4)).max() for k, jn in enumerate(joints)))
        ys = [W[i][1, 3] for i in joints]
        r['skins'].append({'name': s.get('name'), 'jointCount': len(joints), 'rootJoints': [N[i].get('name') for i in roots],
                           'rootParents': [N[P[i]].get('name') if i in P else None for i in roots],
                           'skeleton': N[s['skeleton']].get('name') if 'skeleton' in s else None,
                           'joints': names, 'restPoseVsInverseBindMaxError': bindErr,
                           'jointYRange': [float(min(ys)), float(max(ys))]})
    skinjoints = set(i for s in j.get('skins', []) for i in s['joints'])
    for a in j.get('animations', []):
        tgt = {}; dur = 0; seam = {'rotation': 0.0, 'translation': 0.0}; hips = None
        for c in a['channels']:
            smp = a['samplers'][c['sampler']]; t = G.accessor(j, b, smp['input'])[:, 0]; v = G.accessor(j, b, smp['output']).astype(float)
            if smp.get('interpolation') == 'CUBICSPLINE': v = v[1::3]
            dur = max(dur, float(t[-1])); node = c['target'].get('node'); path_ = c['target']['path']
            tgt.setdefault(path_, set()).add(node)
            if path_ == 'rotation':
                d = min(np.abs(v[0] - v[-1]).max(), np.abs(v[0] + v[-1]).max()); seam['rotation'] = max(seam['rotation'], float(d))
            elif path_ == 'translation':
                seam['translation'] = max(seam['translation'], float(np.abs(v[0] - v[-1]).max()))
                nm = N[node].get('name')
                if nm in ('Hips', 'hips', 'mixamorig:Hips', 'Root', 'root'):
                    hips = {'node': nm, 'first': v[0].round(4).tolist(), 'last': v[-1].round(4).tolist(), 'min': v.min(0).round(4).tolist(), 'max': v.max(0).round(4).tolist(),
                            'netDisplacement': (v[-1] - v[0]).round(4).tolist(), 'keys': len(t), 'interp': smp.get('interpolation', 'LINEAR')}
        allnodes = set().union(*tgt.values()) if tgt else set()
        r['animations'].append({'name': a.get('name'), 'duration': round(dur, 4), 'channels': len(a['channels']),
                                'paths': {k: len(v) for k, v in tgt.items()},
                                'targetsNotInSkin': sorted(N[i].get('name') for i in allnodes - skinjoints),
                                'targetsInSkin': len(allnodes & skinjoints), 'loopSeamMax': seam, 'hipsTranslation': hips})
    for i, im in enumerate(j.get('images', [])):
        if 'bufferView' in im:
            bv = j['bufferViews'][im['bufferView']]; data = b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
            kind, wh = img_size(data)
            r['images'].append({'name': im.get('name'), 'mime': im.get('mimeType'), 'bytes': bv['byteLength'], 'size': list(wh)})
        else: r['images'].append({'name': im.get('name'), 'uri': im.get('uri')})
    # mesh vertical extent (bind pose, POSITION of skinned meshes transformed by their node? skinned meshes ignore node transform)
    ys = []
    for m in j.get('meshes', []):
        for p in m['primitives']:
            a_ = j['accessors'][p['attributes']['POSITION']]; ys += [a_['min'][1], a_['max'][1]]
    r['meshYRangeRaw'] = [min(ys), max(ys)] if ys else None
    return r

if __name__ == '__main__':
    rep = report(sys.argv[1])
    if '--json' in sys.argv: json.dump(rep, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
    s = json.loads(json.dumps(rep))
    for sk in s['skins']: sk['joints'] = ' '.join(sk['joints'])
    print(json.dumps(s, indent=1))
