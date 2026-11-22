"""out/ against rollback/ (the shipped files) and the body: joints, bind poses, names, material, texture bytes, weights.
Usage: python3 -I check_identity.py      -> identity.json, exit 1 on any failure"""
import json, struct, hashlib, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
BODY = HERE.parents[1] / 'unity/AthenHill/Assets/AthenHill/Art/Imported/Meshy/colonist.glb'
F = {5121: ('B', 255.0), 5123: ('H', 65535.0), 5125: ('I', 1), 5126: ('f', 1)}; N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read(p):
    b = p.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); d = b[28 + n:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; f, div = F[a['componentType']]; k = N[a['type']]
        s = struct.Struct('<%d%s' % (k, f)); st = v.get('byteStride', s.size); o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        div = div if a.get('normalized') else 1
        return [tuple(x / div for x in s.unpack_from(d, o + r * st)) for r in range(a['count'])]
    def view(i):
        v = j['bufferViews'][i]; o = v.get('byteOffset', 0); return d[o:o + v['byteLength']]
    s = j['skins'][0]
    r = dict(sha=hashlib.sha256(b).hexdigest(), joints=[j['nodes'][i]['name'] for i in s['joints']], ibm=acc(s['inverseBindMatrices']),
             mesh=j['meshes'][0].get('name'), node=next(x.get('name') for x in j['nodes'] if 'mesh' in x), anim=len(j.get('animations', [])),
             materials=j['materials'], images=[hashlib.sha256(view(i['bufferView'])).hexdigest() for i in j.get('images', [])],
             roots=[j['nodes'][i].get('name') for i in j['scenes'][0]['nodes']])
    p = j['meshes'][0]['primitives'][0]; r['tris'] = j['accessors'][p['indices']]['count'] // 3
    w = acc(p['attributes']['WEIGHTS_0']); r['weight_err'] = max(abs(sum(x) - 1) for x in w); r['influences'] = len(w[0])
    return r


body = read(BODY); out = {}
for f in ('TS_FieldVest.glb', 'TS_WardenCarrier.glb'):
    a, b = read(HERE / 'rollback' / f), read(HERE / 'out' / f)
    checks = {k + '_same': a[k] == b[k] for k in ('mesh', 'node', 'materials', 'images', 'roots', 'anim')}
    checks['joints_are_the_bodys'] = b['joints'] == body['joints'] and len(b['joints']) == 54
    diff = max(abs(x - y) for m, n in zip(b['ibm'], body['ibm']) for x, y in zip(m, n)); checks['bind_poses_are_the_bodys'] = diff < 1e-6
    checks['weights_normalised'] = b['weight_err'] < 1e-3 and b['influences'] <= 4
    out[f] = dict(shipped_sha=a['sha'], sha=b['sha'], triangles=[a['tris'], b['tris']], bind_diff=diff, checks=checks, passed=all(checks.values()))
    print('PASS' if out[f]['passed'] else 'FAIL', f, json.dumps(out[f]))
(HERE / 'identity.json').write_text(json.dumps(out, indent=1))
sys.exit(0 if all(v['passed'] for v in out.values()) else 1)
