#!/usr/bin/env python3
"""World-space rest-delta retarget of a Meshy clip between two Meshy rigs with the same bone names (23 Nov 2026).

Unity's legacy clips set each bone's local rotation outright, so a clip fetched on another Meshy rig (Pell's Walking 2,
Nadje's Inspect) puts that rig's local rotations on Oren's bones; Meshy SmartRig rests differ by up to 75 degrees per
spine/neck bone between characters, which bent Oren's body. This writes the clip as each bone's change from its own rest,
measured in world space on the source rig and applied to the target rig's rest:
    W_t(b, t) = W_s(b, t) * inv(W_s_rest(b)) * W_t_rest(b);  local = inv(W_t(parent, t)) * W_t(b, t)
Hips translation: the source's change from rest, in world space, scaled by the hips-height ratio.

    python3 retarget.py source_clip.glb target_template.glb out.glb [--absolute]
target_template: an animation-only GLB on the target rig (its nodes give the target rest; its own animation is dropped).
--absolute writes what Unity did before (source local rotations copied as they are), for side-by-side renders only."""
import json, struct, sys
import numpy as np


def read(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    o = 20 + n; bl = struct.unpack('<I', b[o:o + 4])[0]; return j, b[o + 8:o + 8 + bl]


def acc(j, binary, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]; assert a['componentType'] == 5126
    start = v.get('byteOffset', 0) + a.get('byteOffset', 0); stride = v.get('byteStride', 4 * k)
    raw = np.frombuffer(binary, np.uint8, count=stride * (a['count'] - 1) + 4 * k, offset=start)
    return np.stack([np.frombuffer(raw[r * stride:r * stride + 4 * k].tobytes(), np.float32) for r in range(a['count'])])


def qmul(a, b):   # [x,y,z,w]
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def qinv(q): return q * np.array([-1, -1, -1, 1.0])


def qrot(q, v):
    p = np.concatenate([v, np.zeros(v.shape[:-1] + (1,))], -1); return qmul(qmul(q, p), qinv(q))[..., :3]


def rig(j):
    nodes = j['nodes']; parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    names = {n.get('name'): i for i, n in enumerate(nodes)}
    rest_r = {i: np.array(n.get('rotation', [0, 0, 0, 1.0])) for i, n in enumerate(nodes)}
    rest_t = {i: np.array(n.get('translation', [0, 0, 0.0])) for i, n in enumerate(nodes)}
    rest_s = {i: np.array(n.get('scale', [1, 1, 1.0])) for i, n in enumerate(nodes)}
    order = []; seen = set()
    def visit(i):
        if i in seen: return
        if i in parent: visit(parent[i])
        seen.add(i); order.append(i)
    for i in range(len(nodes)): visit(i)
    return nodes, parent, names, rest_r, rest_t, rest_s, order


def world_rot(order, parent, local):   # local: {i: (T,4)} -> {i: (T,4)}
    w = {}
    for i in order: w[i] = qmul(w[parent[i]], local[i]) if i in parent else local[i]
    return w


def world_point(i, parent, rest_r, rest_t, rest_s):   # rest world transform as (rot, scale-applied fn)
    chain = []; k = i
    while k is not None: chain.append(k); k = parent.get(k)
    R = np.array([0, 0, 0, 1.0]); S = np.ones(3); T = np.zeros(3)
    for k in reversed(chain):
        T = T + qrot(R, S * rest_t[k]); R = qmul(R, rest_r[k]); S = S * rest_s[k]
    return R, S, T


def main():
    src, tmpl, out = sys.argv[1:4]; absolute = '--absolute' in sys.argv
    sj, sb = read(src); tj, tb = read(tmpl)
    sn, sp, snames, sr, st, ss, sorder = rig(sj)
    tn, tp, tnames, tr, tt, ts, torder = rig(tj)
    an = sj['animations'][0]; srot = {}; spos = {}; raw = []
    for c in an['channels']:
        smp = an['samplers'][c['sampler']]; raw.append((c, acc(sj, sb, smp['input'])[:, 0].astype(np.float64), acc(sj, sb, smp['output']).astype(np.float64)))
    times = max((r[1] for r in raw), key=len)   # the densest key track; shorter tracks (constant bones) are resampled
    def resample(tin, val, rot):
        if len(tin) == len(times) and np.allclose(tin, times): return val
        if len(tin) == 1: return np.tile(val[0], (len(times), 1))
        if rot:
            for k in range(1, len(val)):
                if np.dot(val[k], val[k - 1]) < 0: val[k] = -val[k]
        out = np.stack([np.interp(times, tin, val[:, d]) for d in range(val.shape[1])], 1)
        return out / np.linalg.norm(out, axis=1, keepdims=True) if rot else out
    for c, tin, val in raw:
        node = c['target']['node']
        if c['target']['path'] == 'rotation': srot[node] = resample(tin, val, True)
        elif c['target']['path'] == 'translation': spos[node] = resample(tin, val, False)
    T = len(times)
    sl = {i: srot.get(i, np.tile(sr[i], (T, 1))) for i in range(len(sn))}
    ws = world_rot(sorder, sp, sl); wsr = world_rot(sorder, sp, {i: sr[i][None] for i in range(len(sn))})
    twr = world_rot(torder, tp, {i: tr[i][None] for i in range(len(tn))})
    # target world rotation per frame: source delta from rest (world) on the target rest; unmatched bones stay at rest
    tw = {}; tl = {}
    for i in torder:
        nm = tn[i].get('name'); si = snames.get(nm)
        if si is not None and si in srot and not absolute:
            tw[i] = qmul(qmul(ws[si], qinv(wsr[si])), twr[i])
        elif si is not None and si in srot and absolute:
            tl[i] = sl[si]; tw[i] = qmul(tw[tp[i]], tl[i]) if i in tp else tl[i]; continue
        else:
            tw[i] = qmul(tw[tp[i]], np.tile(tr[i], (T, 1))) if i in tp else np.tile(tr[i], (T, 1))
        tl[i] = qmul(qinv(tw[tp[i]]), tw[i]) if i in tp else tw[i]
        if si is None or si not in srot: tl.pop(i)
    # quaternion continuity
    for i, q in tl.items():
        q = q / np.linalg.norm(q, axis=1, keepdims=True)
        for k in range(1, T):
            if np.dot(q[k], q[k - 1]) < 0: q[k] = -q[k]
        tl[i] = q
    hs, ht = snames['Hips'], tnames['Hips']
    hips = None
    if hs in spos:
        if absolute: hips = spos[hs]
        else:
            sR, sS, sT = world_point(sp[hs], sp, sr, st, ss); tR, tS, tT = world_point(tp[ht], tp, tr, tt, ts)
            s_rest_w = sT + qrot(sR, sS * st[hs]); t_rest_w = tT + qrot(tR, tS * tt[ht])
            ratio = (t_rest_w[1]) / (s_rest_w[1])
            d_world = qrot(np.tile(sR, (T, 1)), sS * (spos[hs] - st[hs])) * ratio
            hips = tt[ht] + qrot(np.tile(qinv(tR), (T, 1)), d_world) / tS
            print('hips height source %.3f target %.3f ratio %.3f' % (s_rest_w[1], t_rest_w[1], ratio))
    # write: target template json, one new animation (--body FILE: onto that skinned file's nodes, for Blender review renders)
    body = sys.argv[sys.argv.index('--body') + 1] if '--body' in sys.argv else None
    if body:
        bj, bb = read(body); bnames = {n.get('name'): k for k, n in enumerate(bj['nodes'])}
        remap = {i: bnames[tn[i]['name']] for i in range(len(tn)) if tn[i].get('name') in bnames}
        tl = {remap[i]: q for i, q in tl.items()}; ht_out = remap[ht]
        j = json.loads(json.dumps(bj)); blob = bytearray(bb); views = j['bufferViews']; accs = j['accessors']
        while len(blob) % 4: blob.append(0)
    else:
        j = json.loads(json.dumps(tj)); blob = bytearray(); views = []; accs = []; ht_out = ht
    def add(arr, typ):
        arr = np.ascontiguousarray(arr, np.float32); off = len(blob); blob.extend(arr.tobytes())
        while len(blob) % 4: blob.append(0)
        views.append({'buffer': 0, 'byteOffset': off, 'byteLength': arr.nbytes})
        a = {'bufferView': len(views) - 1, 'componentType': 5126, 'count': int(arr.shape[0]), 'type': typ}
        if typ == 'SCALAR': a['min'] = [float(arr.min())]; a['max'] = [float(arr.max())]
        accs.append(a); return len(accs) - 1
    ti = add(times.reshape(-1, 1), 'SCALAR'); samplers = []; channels = []
    for i, q in sorted(tl.items()):
        samplers.append({'input': ti, 'output': add(q, 'VEC4'), 'interpolation': 'LINEAR'}); channels.append({'sampler': len(samplers) - 1, 'target': {'node': i, 'path': 'rotation'}})
    if hips is not None:
        samplers.append({'input': ti, 'output': add(hips, 'VEC3'), 'interpolation': 'LINEAR'}); channels.append({'sampler': len(samplers) - 1, 'target': {'node': ht_out, 'path': 'translation'}})
    j['animations'] = [{'name': an.get('name', 'clip') + ('|absolute' if absolute else '|retarget'), 'samplers': samplers, 'channels': channels}]
    j['accessors'] = accs; j['bufferViews'] = views; j['buffers'] = [{'byteLength': len(blob)}]
    if not body:
        for k in ('meshes', 'skins', 'materials', 'textures', 'images', 'samplers'): j.pop(k, None)
        for n in j['nodes']: n.pop('mesh', None); n.pop('skin', None)
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js
                          + struct.pack('<I4s', len(blob), b'BIN\x00') + bytes(blob))
    print('wrote', out, 'frames', T, 'rotation channels', len(tl), 'hips', hips is not None)


if __name__ == '__main__':
    main()
