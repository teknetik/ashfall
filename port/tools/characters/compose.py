"""Compose a port character GLB at the glTF level (no Blender round trip, so mesh, skin, inverse bind matrices,
materials and embedded images stay byte-identical to the Unity source GLB).

compose(base_glb, out_glb, drop_nodes=[...], clips=[...]) where each clip is one of
  {'name': 'walk', 'from_base': 'walk'}                          keep a clip already in the base file
  {'name': 'run',  'from_glb': path, 'clip': 'run'}              copy an animation-only GLB's clip, matched by node name
  {'name': 'idle', 'from_anim': path}                            convert a Unity legacy .anim (rotation/position/scale
                                                                 curves, matched by the last path segment)
Every channel in the output targets a joint of the output skin (checked)."""
import json, struct
import numpy as np
import glblib as G
import unity_anim as U

class Builder:
    def __init__(self): self.bin = bytearray(); self.views = []; self.accessors = []
    def _align(self):
        while len(self.bin) % 4: self.bin.append(0)
    def copy_view(self, view, src_bin):
        self._align(); off = view.get('byteOffset', 0)
        nv = {k: v for k, v in view.items() if k not in ('byteOffset', 'buffer')}
        nv['buffer'] = 0; nv['byteOffset'] = len(self.bin)
        self.bin += src_bin[off:off + view['byteLength']]; self.views.append(nv); return len(self.views) - 1
    def add_array(self, arr, typ, minmax=False):
        arr = np.ascontiguousarray(arr, dtype=np.float32); self._align()
        self.views.append({'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': arr.nbytes}); self.bin += arr.tobytes()
        acc = {'bufferView': len(self.views) - 1, 'componentType': 5126, 'count': int(arr.shape[0]), 'type': typ}
        if minmax:
            a2 = arr.reshape(arr.shape[0], -1); acc['min'] = a2.min(0).tolist(); acc['max'] = a2.max(0).tolist()
        self.accessors.append(acc); return len(self.accessors) - 1

def _continuous(q):
    q = np.array(q, float)
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0: q[i] = -q[i]
    return q / np.linalg.norm(q, axis=1, keepdims=True)

def compose(base_glb, out_glb, clips, drop_nodes=(), meta_extras=None, strict=True, dropped=None):
    dropped = [] if dropped is None else dropped
    j, b = G.read(base_glb); N = j['nodes']
    drop = {i for i, n in enumerate(N) if n.get('name') in drop_nodes}
    keep = [i for i in range(len(N)) if i not in drop]; nmap = {o: k for k, o in enumerate(keep)}
    out = {'asset': dict(j['asset']), 'scene': j.get('scene', 0)}
    out['asset']['generator'] = 'ashfall-port compose.py (from ' + j['asset'].get('generator', '?') + ')'
    nodes = []
    for o in keep:
        n = dict(N[o])
        if 'children' in n:
            ch = [nmap[c] for c in n['children'] if c in nmap]
            if ch: n['children'] = ch
            else: n.pop('children')
        nodes.append(n)
    out['nodes'] = nodes
    out['scenes'] = [{**s, 'nodes': [nmap[x] for x in s['nodes'] if x in nmap]} for s in j['scenes']]
    used_meshes = sorted({N[o]['mesh'] for o in keep if 'mesh' in N[o]}); mmap = {o: k for k, o in enumerate(used_meshes)}
    used_skins = sorted({N[o]['skin'] for o in keep if 'skin' in N[o]}); smap = {o: k for k, o in enumerate(used_skins)}
    for n in nodes:
        if 'mesh' in n: n['mesh'] = mmap[n['mesh']]
        if 'skin' in n: n['skin'] = smap[n['skin']]
    B = Builder(); vmap = {}; amap = {}
    def view(i):
        if i not in vmap: vmap[i] = B.copy_view(j['bufferViews'][i], b)
        return vmap[i]
    def acc(i):
        if i not in amap:
            a = dict(j['accessors'][i]); a['bufferView'] = view(a['bufferView']); B.accessors.append(a); amap[i] = len(B.accessors) - 1
        return amap[i]
    meshes = []
    for o in used_meshes:
        m = json.loads(json.dumps(j['meshes'][o]))
        for p in m['primitives']:
            p['attributes'] = {k: acc(v) for k, v in p['attributes'].items()}
            if 'indices' in p: p['indices'] = acc(p['indices'])
            if 'targets' in p: p['targets'] = [{k: acc(v) for k, v in t.items()} for t in p['targets']]
        meshes.append(m)
    out['meshes'] = meshes
    skins = []
    for o in used_skins:
        s = dict(j['skins'][o]); s['joints'] = [nmap[x] for x in s['joints']]
        if 'skeleton' in s: s['skeleton'] = nmap[s['skeleton']]
        if 'inverseBindMatrices' in s: s['inverseBindMatrices'] = acc(s['inverseBindMatrices'])
        skins.append(s)
    out['skins'] = skins
    for k in ('materials', 'textures', 'samplers'):
        if k in j: out[k] = j[k]
    if 'images' in j:
        out['images'] = []
        for im in j['images']:
            im = dict(im)
            if 'bufferView' in im: im['bufferView'] = view(im['bufferView'])
            out['images'].append(im)
    joint_set = {x for s in skins for x in s['joints']}
    by_name = {n['name']: k for k, n in enumerate(nodes) if 'name' in n}
    report = []
    anims = []
    for c in clips:
        tracks = []   # (node_index, path, times, values)
        if 'from_base' in c:
            a = next(x for x in j['animations'] if x['name'] == c['from_base'])
            for ch in a['channels']:
                s = a['samplers'][ch['sampler']]
                if ch['target']['node'] in drop: continue
                tracks.append((nmap[ch['target']['node']], ch['target']['path'], G.accessor(j, b, s['input'])[:, 0], G.accessor(j, b, s['output']).astype(float), s.get('interpolation', 'LINEAR')))
            src = base_glb + '#' + c['from_base']
        elif 'from_glb' in c:
            cj, cb = G.read(c['from_glb'])
            a = next(x for x in cj['animations'] if x['name'] == c['clip']) if c.get('clip') else cj['animations'][0]
            for ch in a['channels']:
                s = a['samplers'][ch['sampler']]; nm = cj['nodes'][ch['target']['node']].get('name')
                if nm not in by_name: raise SystemExit('clip node %s not in base' % nm)
                tracks.append((by_name[nm], ch['target']['path'], G.accessor(cj, cb, s['input'])[:, 0], G.accessor(cj, cb, s['output']).astype(float), s.get('interpolation', 'LINEAR')))
            src = c['from_glb'] + '#' + a.get('name', '')
        else:
            curves, meta = U.parse(c['from_anim'])
            for kind, d in curves.items():
                for p, (t, v) in d.items():
                    nm = p.split('/')[-1]
                    if nm not in by_name:
                        if strict: raise SystemExit('anim path %s not in base' % p)
                        dropped.append({'clip': c['name'], 'path': p, 'kind': kind, 'reason': 'no node of that name'}); continue
                    if len(t) == 0: continue
                    tracks.append((by_name[nm], kind, t, U.to_gltf(kind, v), 'LINEAR'))
            src = c['from_anim']
        bad = sorted({nodes[t[0]].get('name') for t in tracks if t[0] not in joint_set})
        if bad and strict: raise SystemExit('%s: channels target non-joints %s' % (c['name'], bad))
        if bad:
            dropped.extend({'clip': c['name'], 'path': n, 'reason': 'not a skin joint'} for n in bad)
            tracks = [t for t in tracks if t[0] in joint_set]
        samplers, channels = [], []
        for node, path, t, v, interp in tracks:
            if interp == 'CUBICSPLINE': raise SystemExit('cubic spline not handled')
            if path == 'rotation': v = _continuous(v)
            ti = B.add_array(t.reshape(-1, 1), 'SCALAR', minmax=True)
            vo = B.add_array(v, {'rotation': 'VEC4', 'translation': 'VEC3', 'scale': 'VEC3'}[path])
            samplers.append({'input': ti, 'output': vo, 'interpolation': 'LINEAR'})
            channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})
        anims.append({'name': c['name'], 'samplers': samplers, 'channels': channels})
        report.append({'name': c['name'], 'source': src, 'channels': len(channels), 'duration': float(max(t[2][-1] for t in tracks))})
    out['animations'] = anims
    out['accessors'] = B.accessors; out['bufferViews'] = B.views; out['buffers'] = [{'byteLength': len(B.bin)}]
    for k in ('extensionsUsed', 'extensionsRequired'):
        if k in j: out[k] = j[k]
    if meta_extras: out['asset']['extras'] = meta_extras
    G.write(out_glb, out, bytes(B.bin))
    return report
