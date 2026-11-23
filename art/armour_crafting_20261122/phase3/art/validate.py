#!/usr/bin/env python3
"""Check an art family against the greybox family it replaces (system Python, no Blender, no Unity).

  python3 art/armour_crafting_20261122/phase3/art/validate.py [vest armourfix] [--tol-mm 12]

Reads <family>/export/<family>.glb (its JSON chunk), <family>/export/parts.json and data/<family>.parts.json, and checks:
  1. parts.json: the same part ids, nodes, parents, kinds, materials, masses, items, held_by, seat numbers and params
     as the greybox record (the bench job was tested on those);
  2. the GLB has a node for every part and every helper empty the greybox made (__clear, __grab, __tip, __mark_*,
     __path_*_NN, __zone_*);
  3. node and helper poses, read in Unity's frame the way glTFast imports them (x mirrored), equal the greybox ones:
     position within 0.05 mm, rotation within 0.05 degrees, mark and zone scales within 1 %;
  4. each part's mesh bounds against the greybox box (the union of its shapes): the largest face offset in mm. Over
     --tol-mm is reported as a deviation (the art is not a box), not a failure.
Writes <family>/export/validate.json; exit 1 when 1-3 fail.
"""
import json, math, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qrot(q, v):
    x, y, z, w = q
    p = (v[0], v[1], v[2], 0.0)
    r = qmul(qmul(q, p), (-x, -y, -z, w))
    return r[:3]


def m3_of_q(q):
    return [qrot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]     # columns


def euler_unity(e):
    x, y, z = (math.radians(a) for a in e)
    qx = (math.sin(x / 2), 0, 0, math.cos(x / 2)); qy = (0, math.sin(y / 2), 0, math.cos(y / 2)); qz = (0, 0, math.sin(z / 2), math.cos(z / 2))
    return qmul(qmul(qy, qx), qz)


def look_unity(d):
    n = math.sqrt(sum(c * c for c in d)); f = [c / n for c in d]
    up = (0, 0, 1) if abs(f[1]) > .9 else (0, 1, 0)
    x = (up[1] * f[2] - up[2] * f[1], up[2] * f[0] - up[0] * f[2], up[0] * f[1] - up[1] * f[0])
    n = math.sqrt(sum(c * c for c in x)); x = [c / n for c in x]
    y = (f[1] * x[2] - f[2] * x[1], f[2] * x[0] - f[0] * x[2], f[0] * x[1] - f[1] * x[0])
    return [tuple(x), tuple(y), tuple(f)]


class Pose:
    def __init__(self, t=(0, 0, 0), q=(0, 0, 0, 1), s=(1, 1, 1)):
        self.t, self.q, self.s = tuple(t), tuple(q), tuple(s)

    def __matmul__(self, o):   # self then o in self's frame (no shear: parents here have unit scale)
        st = [o.t[i] * self.s[i] for i in range(3)]
        t = qrot(self.q, st)
        return Pose([self.t[i] + t[i] for i in range(3)], qmul(self.q, o.q), [self.s[i] * o.s[i] for i in range(3)])


def read_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20 + n])


def unity_local(node):
    """glTFast: position (-x, y, z), rotation (x, -y, -z, w), scale unchanged."""
    t = node.get('translation', [0, 0, 0]); r = node.get('rotation', [0, 0, 0, 1]); s = node.get('scale', [1, 1, 1])
    if 'matrix' in node:
        raise SystemExit('node %s uses a matrix: not handled' % node.get('name'))
    return Pose((-t[0], t[1], t[2]), (r[0], -r[1], -r[2], r[3]), s)


def qangle(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return math.degrees(2 * math.acos(min(1.0, d)))


def grey_pose(e, E):
    g = e['grey']
    L = Pose(g['pos'], euler_unity(g['rot']))
    p = e.get('parent')
    return grey_pose(E[p], E) @ L if p and p in E else L


def check(family, tol_mm):
    G = json.load(open(os.path.join(DATA, family + '.parts.json')))
    E = {}
    for f in ('vest', 'armourfix'):
        for e in json.load(open(os.path.join(DATA, f + '.parts.json')))['parts']:
            E[e['id']] = e
    A = json.load(open(os.path.join(HERE, family, 'export', 'parts.json')))
    js = read_glb(os.path.join(HERE, family, 'export', family + '.glb'))
    fail, notes, dev = [], [], {}
    # 1. records
    ap = {p['id']: p for p in A['parts']}
    if set(ap) != {e['id'] for e in G['parts']}:
        fail.append('part ids differ: missing %s, extra %s' % (sorted({e['id'] for e in G['parts']} - set(ap)), sorted(set(ap) - {e['id'] for e in G['parts']})))
    for e in G['parts']:
        a = ap.get(e['id'])
        if not a:
            continue
        for k in ('node', 'label', 'kind', 'parent', 'item', 'material', 'mass', 'held_by', 'fastener', 'tool'):
            if e.get(k) != a.get(k):
                fail.append('%s: %s %r != greybox %r' % (e['id'], k, a.get(k), e.get(k)))
        for k in ('symmetry', 'tol_mm', 'tol_deg'):
            if e['seat'].get(k) != a['seat'].get(k):
                fail.append('%s: seat.%s differs' % (e['id'], k))
        if ('clear' in e['grey']) != ('clear' in a['seat']):
            fail.append('%s: seat.clear presence differs' % e['id'])
    if json.dumps(G.get('params', []), sort_keys=True) != json.dumps(A.get('params', []), sort_keys=True):
        fail.append('params differ from the greybox')
    # 2-3. nodes and poses
    nodes = js['nodes']
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i
    world = {}

    def W(i):
        if i not in world:
            L = unity_local(nodes[i])
            world[i] = W(parent[i]) @ L if i in parent else L
        return world[i]
    byname = {n.get('name'): i for i, n in enumerate(nodes)}
    checked = 0

    def cmp(name, want, scale=None):
        nonlocal checked
        i = byname.get(name)
        if i is None:
            fail.append('GLB has no node %s' % name); return
        w = W(i)
        dp = math.sqrt(sum((w.t[k] - want.t[k]) ** 2 for k in range(3))) * 1000
        da = qangle(w.q, want.q)
        checked += 1
        if dp > 0.05:
            fail.append('%s: position off by %.3f mm' % (name, dp))
        if da > 0.05:
            fail.append('%s: rotation off by %.3f deg' % (name, da))
        if scale is not None:
            for k in range(3):
                if abs(abs(w.s[k]) - scale[k]) > 0.01 * max(scale[k], 1e-6):
                    fail.append('%s: scale %s != %s' % (name, [round(x, 5) for x in w.s], scale)); break
    for e in G['parts']:
        g = e['grey']; node = e['node']; P = grey_pose(e, E)
        cmp(node, P)
        if 'clear' in g:
            par = grey_pose(E[e['parent']], E) if e.get('parent') in E else Pose()
            off = qrot(par.q, g['clear'])
            cmp(node + '__clear', Pose([P.t[k] + off[k] for k in range(3)], P.q))
        if 'grab' in g:
            cmp(node + '__grab', P @ Pose(g['grab']))
        if 'tip' in g:
            fail.append('%s: has a tip; this check does not compare tips yet' % node)   # neither family has one
        for mid, m in g.get('marks', {}).items():
            # LookRotation as a quaternion: from its columns
            c = look_unity(m[3:6])
            m00, m10, m20 = c[0]; m01, m11, m21 = c[1]; m02, m12, m22 = c[2]
            tr = m00 + m11 + m22
            if tr > 0:
                s = math.sqrt(tr + 1) * 2; q = ((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s)
            elif m00 > m11 and m00 > m22:
                s = math.sqrt(1 + m00 - m11 - m22) * 2; q = (0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
            elif m11 > m22:
                s = math.sqrt(1 + m11 - m00 - m22) * 2; q = ((m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s)
            else:
                s = math.sqrt(1 + m22 - m00 - m11) * 2; q = ((m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s)
            cmp('%s__mark_%s' % (node, mid), P @ Pose(m[:3], q), [m[6]] * 3)
        for pid, pts in g.get('paths', {}).items():
            for k, p in enumerate(pts):
                cmp('%s__path_%s_%02d' % (node, pid, k), P @ Pose(p))
        for zid, z in g.get('zones', {}).items():
            zr = g.get('zone_rot', {}).get(zid)
            cmp('%s__zone_%s' % (node, zid), P @ Pose(z[:3], euler_unity(zr) if zr else (0, 0, 0, 1)), [abs(v) * .5 for v in z[3:6]])
        # 4. bounds against the greybox box, in the node's own frame (glTF local -> Unity local: x mirrored)
        i = byname.get(node)
        if i is None or 'mesh' not in nodes[i]:
            fail.append('%s: no mesh on the node' % node); continue
        lo, hi = [1e9] * 3, [-1e9] * 3
        for prim in js['meshes'][nodes[i]['mesh']]['primitives']:
            acc = js['accessors'][prim['attributes']['POSITION']]
            mn, mx = acc['min'], acc['max']
            mn, mx = (-mx[0], mn[1], mn[2]), (-mn[0], mx[1], mx[2])
            lo = [min(lo[k], mn[k]) for k in range(3)]; hi = [max(hi[k], mx[k]) for k in range(3)]
        glo, ghi = [1e9] * 3, [-1e9] * 3
        for s in g['shapes']:
            if 'box' in s:
                c, h = s['box'][:3], [v / 2 for v in s['box'][3:6]]
            else:
                cx, cy, cz, r, ln, ax = s['cyl']
                c = (cx, cy, cz); h = {'x': (ln / 2, r, r), 'y': (r, ln / 2, r), 'z': (r, r, ln / 2)}[ax]
            glo = [min(glo[k], c[k] - h[k]) for k in range(3)]; ghi = [max(ghi[k], c[k] + h[k]) for k in range(3)]
        faces = [lo[k] - glo[k] for k in range(3)] + [hi[k] - ghi[k] for k in range(3)]
        worst = max(abs(f) for f in faces) * 1000
        dev[e['id']] = {'art_mm': [[round(v * 1000, 1) for v in lo], [round(v * 1000, 1) for v in hi]],
                        'grey_mm': [[round(v * 1000, 1) for v in glo], [round(v * 1000, 1) for v in ghi]], 'worst_face_mm': round(worst, 1)}
    over = {k: v['worst_face_mm'] for k, v in dev.items() if v['worst_face_mm'] > tol_mm}
    rep = {'family': family, 'ok': not fail, 'failures': fail, 'poses_checked': checked, 'bounds_tol_mm': tol_mm,
           'bounds_over_tol': over, 'bounds': dev}
    json.dump(rep, open(os.path.join(HERE, family, 'export', 'validate.json'), 'w'), indent=1)
    print('%s: %s, %d node and helper poses checked, %d failures, %d parts whose bounds differ from the greybox box by more than %g mm%s'
          % (family, 'PASS' if not fail else 'FAIL', checked, len(fail), len(over), tol_mm, (': ' + ', '.join('%s %.0f' % kv for kv in sorted(over.items()))) if over else ''))
    for f in fail[:30]:
        print('  ', f)
    return not fail


if __name__ == '__main__':
    args = sys.argv[1:]
    tol = 12.0
    if '--tol-mm' in args:
        tol = float(args[args.index('--tol-mm') + 1]); i = args.index('--tol-mm'); args = args[:i] + args[i + 2:]
    fams = args or ['vest', 'armourfix']
    ok = all([check(f, tol) for f in fams])
    sys.exit(0 if ok else 1)
