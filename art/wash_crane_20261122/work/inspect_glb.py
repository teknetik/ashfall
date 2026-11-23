"""Read-only: connected parts and three orthographic views of a GLB's LOD0 (no Blender: the build holds its slot)."""
import sys, json, struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
DT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def read(path):
    b = Path(path).read_bytes(); n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20 + n]), b[28 + n:]
def acc(g, bin_, i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; dt = np.dtype(DT[a['componentType']]); k = N[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); stride = v.get('byteStride', dt.itemsize * k)
    raw = np.ndarray((a['count'], k), dt, bin_, off, (stride, dt.itemsize)).astype(np.float64)
    if a.get('normalized'): raw /= np.iinfo(dt).max
    return raw
def matrix(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    m = np.eye(4); x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    m[:3, :3] = R * np.array(n.get('scale', [1, 1, 1])); m[:3, 3] = n.get('translation', [0, 0, 0]); return m
src, out = sys.argv[1], sys.argv[2]
g, bin_ = read(src); V, F, M = [], [], []; base = 0
def walk(i, parent):
    global base
    n = g['nodes'][i]; m = parent @ matrix(n)
    if 'mesh' in n and not any(t in n.get('name', '') for t in ('LOD1', 'LOD2', 'COL')):
        for p in g['meshes'][n['mesh']]['primitives']:
            v = acc(g, bin_, p['attributes']['POSITION'])[:, :3]
            f = acc(g, bin_, p['indices']).astype(int).reshape(-1, 3) if 'indices' in p else np.arange(len(v)).reshape(-1, 3)
            V.append(v @ m[:3, :3].T + m[:3, 3]); F.append(f + base); base += len(v)
    for c in n.get('children', []): walk(c, m)
for r in g['scenes'][g.get('scene', 0)]['nodes']: walk(r, np.eye(4))
V = np.vstack(V); F = np.vstack(F)
_, w = np.unique(np.round(V / .002).astype(np.int64), axis=0, return_inverse=True); w = w.ravel()
p = np.arange(w.max() + 1)
def find(a):
    while p[a] != a: p[a] = p[p[a]]; a = p[a]
    return a
for a, b, c in w[F]:
    r = find(a); p[find(b)] = r; p[find(c)] = r
lab = np.array([find(a) for a in w[F[:, 0]]]); ids, cnt = np.unique(lab, return_counts=True)
print(src, 'triangles', len(F), 'parts', len(ids), 'min', V.min(0).round(2), 'max', V.max(0).round(2))
print('materials', [m.get('name') for m in g.get('materials', [])], 'nodes', [n.get('name') for n in g['nodes']])
order = np.argsort(-cnt); col = {}
pal = [(220,70,60),(70,150,230),(80,200,110),(230,200,60),(200,90,220),(90,220,220),(240,140,40),(160,120,80),(250,150,180),(120,120,250)]
for k, o in enumerate(order):
    v = V[F[lab == ids[o]]].reshape(-1, 3); col[ids[o]] = pal[k % 10]
    if k < 40: print(f'{k:3d} tris {cnt[o]:6d}  min {v.min(0).round(2)}  max {v.max(0).round(2)}')
im = Image.new('RGB', (1500, 1500), (28, 28, 30)); d = ImageDraw.Draw(im)
for row, (a, b) in enumerate(((0, 1), (2, 1), (0, 2))):
    s = min(1440 / max(np.ptp(V[:, a]), .1), 460 / max(np.ptp(V[:, b]), .1)); q = np.stack(((V[:, a] - V[:, a].min()) * s + 30, 490 + 500 * row - (V[:, b] - V[:, b].min()) * s), 1)
    for f, l in zip(F, lab): d.polygon([tuple(x) for x in q[f]], outline=col[l])
    d.text((8, 500 * row + 6), 'XY side / ZY end / XZ plan'.split(' / ')[row], fill=(255, 255, 255))
im.save(out)
