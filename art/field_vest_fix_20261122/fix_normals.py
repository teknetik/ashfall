"""Rebuild the vertex normals of a skinned armour GLB and nothing else (CPU, numpy).

Cause (fold_probe.py): fit_torso.py fits and weights the piece in the neutral pose, then H.unpose moves every vertex to
the rest pose by the inverse of its OWN blended bone matrix. Across a weight gradient that folds triangles over in the
rest pose (Field Vest 512, carrier 25). They unfold when skinned, so the worn shape is right, but Blender computed the
exported vertex normals on the folded rest mesh. Skinned, those normals point sideways or inwards: dark torn dents.

Here the normals are computed in the pose the piece was fitted in (hlib 'neutral': rest pose plus the idle clip's
collarbone, upper arm and forearm rotations) and carried back by the inverse of each vertex's blended matrix, so that
skinning returns exactly those normals. Each corner averages the faces round its position within `crease` of its own
face, weighted by area x corner angle so slivers cannot steer it (a face wound the other way counts with its normal
turned over, as the double-sided material shades it). A split vertex whose corners disagree is duplicated with
identical position, UV, joints and weights.

Triangles, positions, UVs, weights, joints, bind matrices, material and image bytes are unchanged; asserted below.
Usage: uv run --offline --with numpy --with pillow python -B fix_normals.py IN.glb OUT.glb [crease_deg]
"""
import json, struct, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
from diagnose import Glb, CT, NC, BODY

NEUTRAL = {s + b for s in ('Left', 'Right') for b in ('Shoulder', 'Arm', 'ForeArm')}      # hlib.set_pose 'neutral'


def skin_matrices(g, at):
    body = Glb(BODY); bw = body.world('idle', NEUTRAL); byname = {n.get('name'): bw[i] for i, n in enumerate(body.j['nodes'])}
    s = g.j['skins'][0]; ib = g.acc(s['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    js = np.array([byname[g.j['nodes'][j]['name']] for j in s['joints']]) @ ib
    return (js[g.acc(at['JOINTS_0']).astype(int)] * g.acc(at['WEIGHTS_0'])[:, :, None, None]).sum(1)


def normals(v, f, crease, rest):
    _, wi = np.unique(np.round(rest, 6), axis=0, return_inverse=True); wf = wi.ravel()[f]
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); area = np.linalg.norm(fn, axis=1) / 2
    fn = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-15)
    ang = np.zeros(f.shape)
    for k in range(3):
        a, b = v[f[:, (k + 1) % 3]] - v[f[:, k]], v[f[:, (k + 2) % 3]] - v[f[:, k]]
        ang[:, k] = np.arccos(np.clip((a * b).sum(1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) + 1e-15), -1, 1))
    weight = area[:, None] * ang; fans = {}
    for i, k in np.ndindex(f.shape): fans.setdefault(wf[i, k], []).append((i, k))
    cosc = np.cos(np.radians(crease)); out = np.empty(f.shape + (3,))
    for fan in fans.values():
        fi, ki = np.array(fan).T; N = fn[fi]; W = weight[fi, ki]
        d = N @ N.T; M = (np.abs(d) >= cosc) * np.sign(d) * W; m = M @ N
        l = np.linalg.norm(m, axis=1); good = l > 1e-14
        r = N.copy(); r[good] = m[good] / l[good, None]
        d = r @ N.T; M = (np.abs(d) >= cosc) * np.sign(d) * W; m = M @ N
        l = np.linalg.norm(m, axis=1); good = (l > 1e-14) & ((m * N).sum(1) > 0)
        r = N.copy(); r[good] = m[good] / l[good, None]
        out[fi, ki] = r
    return out


def rebuild(src, dst, crease):
    g = Glb(src); j = json.loads(json.dumps(g.j)); p = j['meshes'][0]['primitives'][0]; at = p['attributes']
    assert len(j['meshes']) == 1 and len(j['meshes'][0]['primitives']) == 1 and 'TANGENT' not in at
    f = g.acc(p['indices']).astype(int).reshape(-1, 3); v = g.acc(at['POSITION']); M = skin_matrices(g, at)
    worn = np.einsum('nij,nj->ni', M[:, :3, :3], v) + M[:, :3, 3]
    cn = normals(worn, f, crease, v)
    cn = np.einsum('fkij,fkj->fki', np.linalg.inv(M[:, :3, :3])[f], cn)
    cn /= np.linalg.norm(cn, axis=2, keepdims=True)
    keys = {}; orig = []; nn = []; idx = []
    for i, k in np.ndindex(f.shape):
        key = (f[i, k],) + tuple(np.round(cn[i, k] * 64).astype(int))
        if key not in keys: keys[key] = len(orig); orig.append(f[i, k]); nn.append(cn[i, k])
        idx.append(keys[key])
    orig = np.array(orig); data = {}
    def put(ai, arr, count):
        a = j['accessors'][ai]; data[a['bufferView']] = arr.tobytes()
        j['bufferViews'][a['bufferView']].pop('byteStride', None); a['byteOffset'] = 0; a['count'] = count
    views = [j['accessors'][i]['bufferView'] for i in list(at.values()) + [p['indices']]]
    assert len(set(views)) == len(views), 'attributes share a view'
    for name, ai in at.items():
        a = g.j['accessors'][ai]; d = np.dtype(CT[a['componentType']]); k = NC[a['type']]
        bv = g.j['bufferViews'][a['bufferView']]; st = bv.get('byteStride', d.itemsize * k)
        raw = np.ndarray((a['count'], k), d, g.b, bv.get('byteOffset', 0) + a.get('byteOffset', 0), (st, d.itemsize))
        put(ai, np.array(nn, dtype='<f4') if name == 'NORMAL' else np.array(raw[orig]), len(orig))
    it = '<u2' if len(orig) < 65535 else '<u4'
    j['accessors'][p['indices']]['componentType'] = 5123 if it == '<u2' else 5125
    put(p['indices'], np.array(idx, dtype=it)[:, None], len(idx))
    out = bytearray()
    for i, bv in enumerate(j['bufferViews']):
        o = g.j['bufferViews'][i].get('byteOffset', 0)
        d = data.get(i, g.b[o:o + g.j['bufferViews'][i]['byteLength']])
        out += b'\0' * (-len(out) % 4); bv['byteOffset'] = len(out); bv['byteLength'] = len(d); out += d
    out += b'\0' * (-len(out) % 4); j['buffers'] = [{'byteLength': len(out)}]
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as fh:
        fh.write(b'glTF' + struct.pack('<II', 2, 28 + len(s) + len(out)) + struct.pack('<I', len(s)) + b'JSON' + s)
        fh.write(struct.pack('<I', len(out)) + b'BIN\0' + out)

    h = Glb(dst); q = h.j['meshes'][0]['primitives'][0]; fi = f.ravel(); fo = h.acc(q['indices']).astype(int).ravel()
    for name in at:
        if name != 'NORMAL':
            assert np.array_equal(g.acc(at[name])[fi], h.acc(q['attributes'][name])[fo]), name + ' changed'
    for key in ('nodes', 'materials', 'textures', 'images', 'skins', 'samplers', 'scenes'):
        assert g.j.get(key) == h.j.get(key), key + ' changed'
    for s_ in g.j['skins']:
        assert np.array_equal(g.acc(s_['inverseBindMatrices']), h.acc(s_['inverseBindMatrices'])), 'bind poses changed'
    def img(x, im):
        b = x.j['bufferViews'][im['bufferView']]; o = b.get('byteOffset', 0); return x.b[o:o + b['byteLength']]
    assert all(img(g, a) == img(h, b) for a, b in zip(g.j['images'], h.j['images'])), 'images changed'
    print(f'{pathlib.Path(dst).name}: {len(f)} triangles, {len(v)} -> {len(orig)} split vertices; all but NORMAL identical per corner')


if __name__ == '__main__':
    rebuild(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 62.0)
