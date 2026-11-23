#!/usr/bin/env python3
"""Wash scrapyard crane, collapsed (22 Nov 2026, Carl's choice 1).

The bridge crane was placed with no hall, rails or columns, so its hook block carried 5 m of steel, and DP_Cables hung
from a hall that is not there. This takes the same meshes and UVs apart into rigid groups and settles each one on the
real ground or the scrap heap: girder across the heap, hoist in the sand, cables on the ground.

  heavy.sh uv run --offline --with numpy --with pillow python collapse.py
      -> Assets/AthenHill/Art/OuterBermsDepot/Props/PHD_CraneCollapsed.glb, collapse.json (contacts, colliders), work/preview.png

Everything is computed in Unity world axes round the old crane's pivot. The installer places it there, rotation zero.
"""
import sys, json, math, struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent; R = H.parents[1]
sys.path.insert(0, str(R / 'art/berms_variety_20261120'))
import bv_common as bv
F = bv.Field()
DEPOT = R / 'unity/AthenHill/Assets/AthenHill/Art/OuterBermsDepot'
OUT = Path(__import__('os').environ.get('CRANE_OUT', DEPOT / 'Props/PHD_CraneCollapsed.glb'))
PIVOT = np.array([-292.0, 1.7322723, -106.0]); CRANE_YAW = 15.0
HEAPS = [('Meshy/MX_ScrapHeapA.glb', [-286.79, 1.4564928, -98.39], 355.0)]
FLIP = np.array([-1.0, 1, 1])          # glTFast: glTF (x,y,z) is Unity (-x,y,z)
DT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

# ------------------------------------------------------------------ glTF
def load(path):
    b = path.read_bytes(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); data = b[28 + n:]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; dt = np.dtype(DT[a['componentType']]); k = WIDTH[a['type']]
        x = np.ndarray((a['count'], k), dt, data, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', dt.itemsize * k), dt.itemsize)).astype(np.float64)
        if a.get('normalized'): x = x / np.iinfo(dt).max
        return x
    levels = {}
    for node in g['nodes']:
        if 'mesh' not in node or 'COL' in node.get('name', ''): continue
        assert not any(k in node for k in ('matrix', 'rotation', 'scale')), node['name'] + ' has a transform'
        prims = []
        for p in g['meshes'][node['mesh']]['primitives']:
            a = {k: acc(v) for k, v in p['attributes'].items() if k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'TANGENT')}
            a['POSITION'] = (a['POSITION'] + np.array(node.get('translation', [0, 0, 0]))) * FLIP
            if 'NORMAL' in a: a['NORMAL'] = a['NORMAL'] * FLIP
            if 'TANGENT' in a: a['TANGENT'] = a['TANGENT'] * np.array([-1.0, 1, 1, 1])
            f = acc(p['indices']).astype(int).reshape(-1, 3)[:, ::-1]
            prims.append(dict(a=a, f=f, mat=g['materials'][p['material']]['name']))
        key = node['name'].rsplit('_', 1)[-1]
        levels[key if key.startswith('LOD') else 'LOD0'] = prims
    return levels

def save(path, levels):
    g = dict(asset=dict(version='2.0', generator='art/wash_crane_20261122/collapse.py'), scene=0, scenes=[dict(nodes=[])],
             nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[]); blob = bytearray(); mats = {}
    def put(x, kind, ct, target):
        raw = x.astype(DT[ct]).tobytes()
        g['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(raw), target=target)); blob.extend(raw)
        while len(blob) % 4: blob.append(0)
        a = dict(bufferView=len(g['bufferViews']) - 1, componentType=ct, count=len(x), type=kind)
        if kind == 'VEC3': a.update(min=x.astype('f4').min(0).tolist(), max=x.astype('f4').max(0).tolist())
        g['accessors'].append(a); return len(g['accessors']) - 1
    for name, prims in levels.items():
        out = []
        for p in prims:
            a = p['a']
            if p['mat'] not in mats:
                mats[p['mat']] = len(g['materials']); g['materials'].append(dict(name=p['mat'], pbrMetallicRoughness=dict(baseColorFactor=[.3, .28, .25, 1])))
            at = dict(POSITION=put(a['POSITION'] * FLIP, 'VEC3', 5126, 34962))
            if 'NORMAL' in a: at['NORMAL'] = put(a['NORMAL'] * FLIP, 'VEC3', 5126, 34962)
            if 'TEXCOORD_0' in a: at['TEXCOORD_0'] = put(a['TEXCOORD_0'], 'VEC2', 5126, 34962)
            if 'TANGENT' in a: at['TANGENT'] = put(a['TANGENT'] * np.array([-1.0, 1, 1, 1]), 'VEC4', 5126, 34962)
            out.append(dict(attributes=at, material=mats[p['mat']], indices=put(p['f'][:, ::-1].reshape(-1, 1), 'SCALAR', 5125, 34963)))
        g['meshes'].append(dict(name=name, primitives=out)); g['nodes'].append(dict(name=name, mesh=len(g['meshes']) - 1))
        g['scenes'][0]['nodes'].append(len(g['nodes']) - 1)
    g['buffers'] = [dict(byteLength=len(blob))]
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    path.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob))

# ------------------------------------------------------------------ parts and rotations
def yaw(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rx(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def parts(prim):
    v = prim['a']['POSITION']; f = prim['f']
    _, w = np.unique(np.round(v / .002).astype(np.int64), axis=0, return_inverse=True); w = w.ravel(); p = list(range(w.max() + 1))
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for a, b, c in w[f]:
        r = find(a); p[find(b)] = r; p[find(c)] = r
    lab = np.array([find(a) for a in w[f[:, 0]]])
    for l in np.unique(lab):
        tri = f[lab == l]; idx = np.unique(tri)
        remap = np.zeros(len(v), int); remap[idx] = np.arange(len(idx))
        yield dict(a={k: x[idx] for k, x in prim['a'].items()}, f=remap[tri], mat=prim['mat'])

def classify(part):
    v = part['a']['POSITION']; lo, hi = v.min(0), v.max(0); c = (lo + hi) / 2; e = hi - lo
    if e[2] > 3.5: return ('rail_a' if c[0] < 0 else 'rail_b') + ('_top' if c[1] > 3.35 else '_low')
    if e[0] > 8: return 'beam'
    if abs(c[0]) > 4.6: return 'beam' if c[1] >= 3.66 else ('carriage_a' if c[0] < 0 else 'carriage_b')
    if abs(c[0]) < 1.2 and hi[1] < 3.6 and e[1] > .45 and e[0] < .2 and lo[1] < 2.6: return 'rope'  # the hanging falls are replaced by slack ones
    if c[1] < 1.9: return 'hook'
    return 'hoist'

# ------------------------------------------------------------------ surfaces
def ground(x, z): return np.asarray(F.ground(x, z), float)

class Top:
    """Highest point of the heap in 6 cm cells, from dense samples of its triangles."""
    CELL = .06
    def __init__(self):
        pts = []
        for rel, at, y in HEAPS:
            for p in load(DEPOT / rel)['LOD0']:
                t = (p['a']['POSITION'] @ yaw(y).T + np.array(at))[p['f']]
                rnd = np.random.default_rng(7).random((len(t), 14, 2)); flip = rnd.sum(2) > 1; rnd[flip] = 1 - rnd[flip]
                pts.append((t[:, None, 0] + rnd[..., :1] * (t[:, None, 1] - t[:, None, 0]) + rnd[..., 1:] * (t[:, None, 2] - t[:, None, 0])).reshape(-1, 3))
        p = np.vstack(pts); self.lo = p[:, [0, 2]].min(0) - .2; self.n = ((p[:, [0, 2]].max(0) + .2 - self.lo) / self.CELL).astype(int) + 1
        self.h = np.full(self.n, -1e9); ij = ((p[:, [0, 2]] - self.lo) / self.CELL).astype(int)
        np.maximum.at(self.h, (ij[:, 0], ij[:, 1]), p[:, 1])
    def __call__(self, v):
        ij = ((v[:, [0, 2]] - self.lo) / self.CELL).astype(int); ok = (ij >= 0).all(1) & (ij < self.n).all(1)
        out = np.full(len(v), -1e9); out[ok] = self.h[ij[ok, 0], ij[ok, 1]]; return out

TOP = Top()
def support(v): return np.maximum(ground(v[:, 0], v[:, 2]), TOP(v))

# ------------------------------------------------------------------ poses
HEAP = np.array([-287.12, -97.95]); LOW = np.array([-296.60, -105.80])
DIR = (HEAP - LOW) / np.linalg.norm(HEAP - LOW); SIDE = np.array([DIR[1], -DIR[0]]); MID = HEAP - DIR * 5.3
THETA = math.degrees(math.atan2(-DIR[1], DIR[0]))
def xz(along, side): return MID + DIR * along + SIDE * side

def pose_beam(v):
    """Pitch until the low end is bedded in the sand and the high end bears on the heap."""
    c = (v.min(0) + v.max(0)) / 2; best = None
    for pitch in np.arange(0, 22, .2):
        M = yaw(THETA) @ rz(pitch) @ rx(13); q = (v - c) @ M.T; q[:, 0] += MID[0]; q[:, 2] += MID[1]
        t = (q[:, [0, 2]] - MID) @ DIR; low = t < -3.5; high = t > 2.5
        g = ground(q[:, 0], q[:, 2]); y = float((g[low] - q[low, 1]).max()) - .22
        gap = float((q[high, 1] + y - support(q[high])).min())
        if best is None or abs(gap + .24) < abs(best[0] + .24): best = (gap, pitch, M, np.array([MID[0], y, MID[1]]) - M @ c)
    return best

def pose_flat(v, M, at, sink):
    c = (v.min(0) + v.max(0)) / 2; q = (v - c) @ M.T; q[:, 0] += at[0]; q[:, 2] += at[1]
    return M, np.array([at[0], float((support(q) - q[:, 1]).max()) - sink, at[1]]) - M @ c

FLAT = dict(
    hoist=(yaw(THETA + 9) @ rx(76), xz(-.6, 1.75), .30),
    hook=(yaw(THETA + 64) @ rz(86), xz(.3, 3.7), .07),
    carriage_a=(yaw(THETA + 28) @ rx(84), xz(-4.7, 1.9), .20),
    carriage_b=(yaw(THETA - 39) @ rx(-80), xz(1.6, -2.0), .16),
    rail_a_top=(yaw(THETA + 71) @ rz(4), xz(-6.9, .2), .03),
    rail_a_low=(yaw(THETA + 80) @ rz(-6), xz(-7.5, .5), .05),
    rail_b_top=(yaw(THETA + 96) @ rz(8), xz(.2, -3.0), .03),
    rail_b_low=(yaw(THETA + 104) @ rz(-3), xz(-.9, -2.9), .05))

# ------------------------------------------------------------------ cables
def lay(way, radius, sides):
    """A slack cable draped on whatever is under it."""
    way = [np.asarray(p, float) for p in way]; pts = []
    for i in range(len(way) - 1):
        p0, p1, p2, p3 = way[max(i - 1, 0)], way[i], way[i + 1], way[min(i + 2, len(way) - 1)]
        n = max(3, int(np.linalg.norm(p2 - p1) / .16))
        for t in np.linspace(0, 1, n, endpoint=i == len(way) - 2):
            pts.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    p = np.array(pts); y = ground(p[:, 0], p[:, 1]) + radius * .55
    P = np.stack((p[:, 0], y, p[:, 1]), 1); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    a = np.cross([0, 1, 0], d); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(d, a)
    ang = np.linspace(0, 2 * math.pi, sides + 1); N = np.cos(ang)[None, :, None] * a[:, None] + np.sin(ang)[None, :, None] * b[:, None]
    V = (P[:, None] + N * radius).reshape(-1, 3); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    uv = np.stack(np.broadcast_arrays(run[:, None], ang[None] / (2 * math.pi)), -1).reshape(-1, 2)
    w = sides + 1; f = []
    for i in range(len(P) - 1):
        for j in range(sides):
            k = i * w + j; f += [(k, k + w, k + 1), (k + 1, k + w, k + w + 1)]
    f = np.array(f); t = V[f[0]]; face = np.cross(t[1] - t[0], t[2] - t[0])
    if np.dot(face, N.reshape(-1, 3)[f[0]].sum(0)) < 0: f = f[:, ::-1]   # Unity's front is clockwise = cross product outward
    return dict(a=dict(POSITION=V, NORMAL=N.reshape(-1, 3), TEXCOORD_0=uv), f=f, mat='WG_Rubber' if radius > .025 else 'PH_overhead_crane')

CABLES = [
    ([xz(-.9, 2.2), xz(-.2, 2.6), xz(-.6, 3.2), xz(.1, 3.7)], .018),
    ([xz(-.3, 2.1), xz(.6, 2.5), xz(.2, 3.1), xz(.4, 3.6)], .018),
    ([xz(-5.4, .5), xz(-5.9, 2.2), xz(-4.0, 3.4), xz(-2.6, 2.5), xz(-1.6, 2.2)], .05),
    ([xz(-6.2, -.4), xz(-5.0, -1.6), xz(-2.8, -1.1), xz(-.8, -1.9), xz(1.0, -1.2), xz(2.4, -1.5)], .05),
    ([xz(-1.4, 2.4), xz(-2.2, 4.4), xz(-.6, 5.8), xz(1.8, 5.1), xz(2.7, 5.9)], .05),
    ([xz(1.2, 1.6), xz(2.6, 1.2), xz(3.3, 2.5), xz(4.4, 2.2)], .045)]

# ------------------------------------------------------------------ build
def merge(items):
    out = []
    for mat in dict.fromkeys(p['mat'] for p in items):
        ps = [p for p in items if p['mat'] == mat]; keys = set.intersection(*[set(p['a']) for p in ps]); base = 0; fs = []
        for p in ps: fs.append(p['f'] + base); base += len(p['a']['POSITION'])
        out.append(dict(mat=mat, f=np.vstack(fs), a={k: np.vstack([p['a'][k] for p in ps]) for k in keys}))
    return out

def main():
    src = load(DEPOT / 'Props/PHD_Crane.glb'); grouped = {}
    for lod, prims in src.items():
        g = grouped[lod] = {}
        for prim in prims:
            for part in parts(prim): g.setdefault(classify(part), []).append(part)
    pts = {k: np.vstack([p['a']['POSITION'] for p in ps]) for k, ps in grouped['LOD0'].items()}
    for p in grouped['LOD0'].get('rope', []): print('rope', p['a']['POSITION'].min(0).round(2), p['a']['POSITION'].max(0).round(2), len(p['f']))
    gap, pitch, M, T = pose_beam(pts['beam']); pose = dict(beam=(M, T))
    for k, (M, at, sink) in FLAT.items():
        if k in pts: pose[k] = pose_flat(pts[k], M, at, sink)
    moved = {}
    for lod, g in grouped.items():
        items = []
        for k, ps in g.items():
            if k == 'rope': continue
            M, T = pose[k]
            for p in ps:
                a = dict(p['a']); a['POSITION'] = a['POSITION'] @ M.T + T
                if 'NORMAL' in a: a['NORMAL'] = a['NORMAL'] @ M.T
                if 'TANGENT' in a: a['TANGENT'] = np.hstack((a['TANGENT'][:, :3] @ M.T, a['TANGENT'][:, 3:]))
                items.append(dict(a=a, f=p['f'], mat=p['mat'], group=k))
        if lod != 'LOD2':
            for way, r in CABLES: items.append(dict(lay(way, r, 8 if lod == 'LOD0' else 4), group='cable'))
        moved[lod] = items

    # support: parts touching within 5 cm form an island, and every island must bear on ground, heap or a supported island
    items = moved['LOD0']; n = len(items); lo = np.array([p['a']['POSITION'].min(0) for p in items]); hi = np.array([p['a']['POSITION'].max(0) for p in items])
    held = np.array([(p['a']['POSITION'][:, 1] - support(p['a']['POSITION'])).min() <= .02 for p in items])
    touch = ((lo[:, None] - .05 <= hi[None]) & (hi[:, None] + .05 >= lo[None])).all(2)
    while True:
        more = held | touch[held].any(0)
        if (more == held).all(): break
        held = more
    loose = [dict(group=items[i]['group'], bottom=round(float((items[i]['a']['POSITION'][:, 1] - support(items[i]['a']['POSITION'])).min()), 3)) for i in range(n) if not held[i]]

    contacts = {}; cols = []
    for k in pose:
        q = pts[k] @ pose[k][0].T + pose[k][1]; g = q[:, 1] - ground(q[:, 0], q[:, 2]); s = q[:, 1] - support(q)
        contacts[k] = dict(nearestSupport=round(float(s.min()), 3), highestAboveGround=round(float(g.max()), 2))
    beam = max((p for p in grouped['LOD0']['beam']), key=lambda p: np.ptp(p['a']['POSITION'][:, 0]))
    for k, v in [('beam', beam['a']['POSITION'])] + [(k, pts[k]) for k in ('hoist', 'carriage_a', 'carriage_b') if k in pts]:
        M, T = pose[k]; l, u = v.min(0), v.max(0); c = M @ ((l + u) / 2) + T
        cols.append(dict(name=k, centre=(c - PIVOT).round(4).tolist(), size=(u - l).round(4).tolist(), right=M[:, 0].tolist(), up=M[:, 1].tolist(), forward=M[:, 2].tolist()))

    survey = json.loads((R / 'art/burn_zones_20261122/survey.json').read_text()); near = []
    solid = np.vstack([p['a']['POSITION'] for p in items if p['group'] != 'cable']); solid = solid[solid[:, 1] - ground(solid[:, 0], solid[:, 2]) < 1.9]
    for m in survey['markers']:
        at = np.array(m['at'])
        if m['kind'] in ('Spawn', 'WorldInteractable') and np.hypot(*(at - PIVOT)[[0, 2]]) < 18:
            near.append(dict(what=m['path'].split('/')[-1], clear=round(float(np.hypot(solid[:, 0] - at[0], solid[:, 2] - at[2]).min()), 2)))

    for items_ in moved.values():
        for p in items_:
            p['a'] = dict(p['a']); p['a']['POSITION'] = p['a']['POSITION'] - PIVOT
    save(OUT, {lod: merge([dict(a=p['a'], f=p['f'], mat=p['mat']) for p in moved[lod]]) for lod in sorted(moved)})
    doc = dict(model='Assets/AthenHill/Art/OuterBermsDepot/Props/PHD_CraneCollapsed.glb', pivot=PIVOT.tolist(), beamPitch=float(pitch), beamHeapGap=round(gap, 3),
               unsupported=loose, contacts=contacts, colliders=cols, clearance=near,
               triangles={lod: int(sum(len(p['f']) for p in moved[lod])) for lod in moved})
    (H / 'collapse.json').write_text(json.dumps(doc, indent=1))
    preview(moved['LOD0'])
    print(json.dumps({k: doc[k] for k in ('beamPitch', 'beamHeapGap', 'triangles', 'contacts', 'clearance')}, indent=0))
    print('unsupported parts:', len(loose), loose[:12])

def preview(items):
    tri = []; col = []
    pal = dict(beam=(176, 160, 138), hoist=(120, 128, 136), hook=(200, 150, 60), carriage_a=(150, 110, 90), carriage_b=(150, 110, 90), cable=(30, 30, 30))
    for p in items:
        t = (p['a']['POSITION'] + PIVOT)[p['f']]; tri.append(t); col += [pal.get(p['group'], (135, 95, 70))] * len(t)
    for rel, at, y in HEAPS:
        for p in load(DEPOT / rel).get('LOD2', load(DEPOT / rel)['LOD0']):
            t = (p['a']['POSITION'] @ yaw(y).T + np.array(at))[p['f']]; tri.append(t); col += [(190, 92, 42)] * len(t)
    g = np.arange(-9, 9, .6); X, Z = np.meshgrid(MID[0] + g, MID[1] + g); G = np.stack((X, ground(X, Z) - .03, Z), -1)
    a, b, c, d = G[:-1, :-1], G[:-1, 1:], G[1:, :-1], G[1:, 1:]
    t = np.concatenate((np.stack((a, c, b), 2).reshape(-1, 3, 3), np.stack((b, c, d), 2).reshape(-1, 3, 3))); tri.append(t); col += [(205, 164, 112)] * len(t)
    T3 = np.vstack(tri); C = np.array(col, float)
    n = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    C = C * (.45 + .55 * abs(n @ (np.array([.4, .8, -.45]) / 1.003)))[:, None]
    y0 = float(ground(*MID)); target = np.array([MID[0], y0 + .9, MID[1]]); out = Image.new('RGB', (1600, 900))
    for i, (off, up) in enumerate(((SIDE * 15.5, 1.65), (-SIDE * 15.5, 1.65), (-DIR * 13 + SIDE * 7, 1.65), (SIDE * 3 - DIR * 2, 17))):
        eye = np.array([MID[0] + off[0], y0 + up, MID[1] + off[1]]); f = target - eye; f /= np.linalg.norm(f)
        r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r); q = (T3 - eye) @ np.stack((r, u, f), 1)
        im = Image.new('RGB', (800, 450), (120, 145, 180)); d = ImageDraw.Draw(im); keep = np.flatnonzero((q[:, :, 2] > .5).all(1)); z = q[:, :, 2].mean(1)
        for k in keep[np.argsort(-z[keep])]:
            s = q[k]; d.polygon([tuple(x) for x in np.stack((400 + 620 * s[:, 0] / s[:, 2], 225 - 620 * s[:, 1] / s[:, 2]), 1)], fill=tuple(int(x) for x in C[k]))
        out.paste(im, (i % 2 * 800, i // 2 * 450))
    (H / 'work').mkdir(exist_ok=True); out.save(H / 'work/preview.png')

if __name__ == '__main__': main()
