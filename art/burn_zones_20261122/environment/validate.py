"""Asserts the Environment contract of ../AGENT-RULES.md on the exported files (never on the authoring code).

  ~/.local/state/ward-programme/heavy.sh uv run --offline --with numpy --with pillow python validate.py

Checks files and node names, materials (none default, all in materials.json), textures, bounds against the layout
footprints, triangle and collider budgets, route capsules against every collider mesh, a walk over the real ground
and the colliders to every stand, masks and their orientation, and the ground shader. Writes validate.json; exit 1
on any problem.
"""
import json, math, struct, subprocess, sys
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
BURN = HERE.parent
ROOT = HERE.parents[2]
ART = ROOT / 'unity/AthenHill/Assets/AthenHill/Art/BurnZones'
sys.path.insert(0, str(ROOT / 'art/berms_variety_20261120'))
import bv_common as bv
sys.path.insert(0, str(HERE))
import connect

L = json.loads((BURN / 'layout.json').read_text())
SURVEY = json.loads((BURN / 'survey.json').read_text())['solids']
F = bv.Field()
R_CAP, H_CAP = .35, 1.8
STEP = .35
BAD, NOTE, INFO = [], [], {}


def fail(msg):
    if msg not in BAD:
        BAD.append(msg)


def need(ok, msg):
    if not ok:
        fail(msg)
    return ok


def bearing(z, models):
    """Every component chains to the ground (connect.py). Static set first; then each state of what hangs from it."""
    zid = z['id']
    cx, cz = z['centre']
    gf = lambda x, q: np.asarray(F.ground(cx + x, cz + q))
    used = []

    def judge(world, first, label, decals=True, ends=True):
        for kind, found in (('float', [(c, c.c) for c in world.floating(first)]),
                            ('one end', world.one_ended(first) if ends else []),
                            ('decal', [(c, c.c) for c in world.loose_decals()] if decals else [])):
            for c, at in found:
                why = connect.allowed(kind, c, at)
                if why:
                    used.append(f'{zid}: {kind}: {c.label()}: {why}')
                else:
                    extra = f' near ({at[0]:.2f}, {at[1]:.2f}, {at[2]:.2f})' if kind == 'one end' else ''
                    fail(f"{zid}: {dict(float='floats', decal='decal off its surface')[kind] if kind != 'one end' else 'bears on one end'}"
                         f"{label}: {c.label()}{extra}")

    static = [m for m in models if m[0] == 'static']
    W = connect.World(gf)
    for _, g, name, at, y in static:
        W.add(g.comps('LOD0', name, at, y))
    judge(W, 0, '')
    n = len(W.C)
    W.decals = []
    rest = [m for m in models if m[0] != 'static']
    for kind, g, name, at, y in rest:
        sets = [('Sound',), ('Weak',), ('Failing',), ('Fallen',)] if kind == 'moving' else [('Body', 'Work'), ('Body', 'Spent')]
        for states in sets:
            # only what is near can carry it
            lo = np.array([at[0] - 5, -1e9, at[1] - 5])
            hi = np.array([at[0] + 5, 1e9, at[1] + 5])
            S = connect.World(gf)
            keep = [i for i, c in enumerate(W.C) if (c.lo <= hi).all() and (c.hi >= lo).all()]
            stood = W.standing()
            S.C = [W.C[i] for i in keep]
            at_ = {i: k for k, i in enumerate(keep)}
            S.adj = [[at_[j] for j in W.adj[i] if j in at_] for i in keep]
            foots = [c.foot for c in S.C]
            for k, i in enumerate(keep):
                S.C[k].foot = bool(stood[i])            # already shown to stand without this piece
            first = len(S.C)
            for node in states:
                S.add(g.comps(node, f'{name}/{node}', at, y))
            judge(S, first, '', ends=False)
            for c, f_ in zip(S.C, foots):
                c.foot = f_
    # the coarser levels may lose fittings, never whole supports
    for lod, tol, least in ((1, .12, 1.0), (2, .40, 2.0)):
        C = connect.World(gf, tol)
        for _, g, name, at, y in static:
            C.add(g.comps(f'LOD{lod}', f'{name}/LOD{lod}', at, y))
        for c in C.floating():
            if (c.hi - c.lo).max() >= least and not connect.allowed('float', c):
                fail(f'{zid}: floats: {c.label()}')
    return used


# ---------------------------------------------------------------- glTF
CT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)


def qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class Glb:
    """Top nodes with Unity-space triangles (glTFast: x negated, winding reversed)."""

    def __init__(self, path):
        b = path.read_bytes()
        n = struct.unpack('<I', b[12:16])[0]
        self.j = json.loads(b[20:20 + n])
        self.bin = b[20 + n + 8:]
        self.path = path
        self.name = f'{path.parent.name}/{path.name}'
        self.nodes = {}
        sc = self.j['scenes'][self.j.get('scene', 0)]
        for i in sc['nodes']:
            self.nodes[self.j['nodes'][i].get('name', f'#{i}')] = self.j['nodes'][i]

    def acc(self, i):
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        dt = np.dtype(CT[a['componentType']])
        c = NC[a['type']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        st = v.get('byteStride')
        if st and st != dt.itemsize * c:
            return np.ndarray((a['count'], c), dt, self.bin, o, (st, dt.itemsize)).copy()
        return np.frombuffer(self.bin, dt, a['count'] * c, o).reshape(a['count'], c)

    def prims(self, node):
        n = self.nodes[node]
        return self.j['meshes'][n['mesh']]['primitives'] if 'mesh' in n else []

    def origin(self, node):
        t = np.array(self.nodes[node].get('translation', (0, 0, 0)), float)
        return np.array([-t[0], t[1], t[2]])

    def tris(self, node):
        out = [np.zeros((0, 3, 3))]
        n = self.nodes[node]
        for p in self.prims(node):
            v = self.acc(p['attributes']['POSITION']).astype(float)
            v = v * np.array(n.get('scale', (1, 1, 1)))
            if 'rotation' in n:
                v = v @ qmat(n['rotation']).T
            v = v + np.array(n.get('translation', (0, 0, 0)))
            v[:, 0] *= -1
            i = self.acc(p['indices']).astype(np.int64).reshape(-1, 3)
            out.append(v[i[:, [0, 2, 1]]])
        return np.concatenate(out)

    def comps(self, node, owner, at, y):
        """Connected components of a node, placed in the zone."""
        n = self.nodes[node]
        T, M = [np.zeros((0, 3, 3))], []
        for p in self.prims(node):
            v = self.acc(p['attributes']['POSITION']).astype(float) + np.array(n.get('translation', (0, 0, 0)))
            v[:, 0] *= -1
            i = self.acc(p['indices']).astype(np.int64).reshape(-1, 3)
            T.append(v[i[:, [0, 2, 1]]] + np.array([at[0], y, at[1]]))
            M += [self.j['materials'][p['material']]['name'] if 'material' in p else ''] * len(i)
        return connect.split(owner, np.concatenate(T), M)

    def count(self, node):
        return sum(self.j['accessors'][p['indices']]['count'] // 3 for p in self.prims(node))


# ---------------------------------------------------------------- geometry
def closest_sq(P, T):
    """Squared distance, points P (n, 3) to triangles T (m, 3, 3): (n, m)."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    ab, ac, bc = b - a, c - a, c - b
    n = np.cross(ab, ac)
    nn = (n * n).sum(1)
    nn = np.where(nn < 1e-14, 1e-14, nn)
    out = None
    best = []
    for o, e in ((a, ab), (b, bc), (a, ac)):
        d = P[:, None] - o
        t = np.clip((d * e).sum(2) / np.maximum((e * e).sum(1), 1e-14), 0, 1)
        q = d - e * t[..., None]
        best.append((q * q).sum(2))
    out = np.minimum(np.minimum(best[0], best[1]), best[2])
    d = P[:, None] - a
    s1 = (np.cross(ab, d) * n).sum(2)
    s2 = (np.cross(d, ac) * n).sum(2)
    inside = (s1 >= 0) & (s2 >= 0) & (s1 + s2 <= nn)
    h = (d * n).sum(2)
    return np.where(inside, h * h / nn, out)


class Soup:
    """Collider triangles in zone coordinates (world y), bucketed by the metre."""

    def __init__(self, groups):
        T = [np.zeros((0, 3, 3))]
        tag = []
        for name, t in groups:
            T.append(t)
            tag += [name] * len(t)
        self.T = np.concatenate(T)
        self.tag = tag
        n = np.cross(self.T[:, 1] - self.T[:, 0], self.T[:, 2] - self.T[:, 0])
        L_ = np.linalg.norm(n, axis=1)
        self.ny = n[:, 1] / np.maximum(L_, 1e-12)
        self.lo, self.hi = self.T.min(1), self.T.max(1)
        self.cell = {}
        pad = .52
        for k, (a, b) in enumerate(zip(self.lo, self.hi)):
            for i in range(math.floor(a[0] - pad), math.floor(b[0] + pad) + 1):
                for j in range(math.floor(a[2] - pad), math.floor(b[2] + pad) + 1):
                    self.cell.setdefault((i, j), []).append(k)
        self.cell = {k: np.array(v) for k, v in self.cell.items()}

    def blocked(self, x, z, y, r=R_CAP, low=None):
        """A 1.8 m capsule standing on y: the name of what it hits. The lowest STEP is step-up."""
        ks = self.cell.get((math.floor(x), math.floor(z)))
        if ks is None:
            return None
        y0 = y + (low if low is not None else STEP + r * .45)
        y1 = y + H_CAP - r
        lo, hi = self.lo[ks], self.hi[ks]
        m = ((lo[:, 0] < x + r) & (hi[:, 0] > x - r) & (lo[:, 2] < z + r) & (hi[:, 2] > z - r)
             & (lo[:, 1] < y1 + r) & (hi[:, 1] > max(y + STEP * .8, y0 - r)))
        ks = ks[m]
        if not len(ks):
            return None
        P = np.stack([np.full(7, x), np.linspace(y0, y1, 7), np.full(7, z)], 1)
        d = closest_sq(P, self.T[ks]).min(0)
        # walkable faces under the feet are floor, not walls
        floor = (np.abs(self.ny[ks]) > .88) & (hi[m][:, 1] < y + STEP + .25)
        d = np.where(floor, 1e9, d)
        k = int(d.argmin())
        return self.tag[int(ks[k])] if d[k] < r * r else None

    def tops(self, x, z):
        ks = self.cell.get((math.floor(x), math.floor(z)))
        if ks is None:
            return []
        ks = ks[(np.abs(self.ny[ks]) > math.cos(math.radians(45))) & (self.lo[ks, 0] <= x) & (self.hi[ks, 0] >= x)
                & (self.lo[ks, 2] <= z) & (self.hi[ks, 2] >= z)]
        out = []
        for k in ks:
            a, b, c = self.T[k]
            d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-12:
                continue
            u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
            v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                out.append(u * a[1] + v * b[1] + (1 - u - v) * c[1])
        return out


# ---------------------------------------------------------------- materials and textures
MJ = ART / 'materials.json'
MATS = json.loads(MJ.read_text()) if need(MJ.exists(), 'materials.json missing') else {}
for name, m in MATS.items():
    need(name.startswith('BZ_'), f'material {name} is not BZ_')
    for k in ('base', 'normal', 'mask'):
        need(k in m, f'material {name} has no {k}')
    for k in ('base', 'normal', 'mask', 'emission'):
        if k not in m:
            continue
        p = ART / m[k]
        if not need(p.exists(), f'{name}: {m[k]} missing'):
            continue
        im = Image.open(p)
        if k in ('base', 'normal'):
            need(im.size == (2048, 2048), f'{m[k]} is {im.size}, not 2k')
        if k == 'mask':
            need(im.mode == 'RGBA', f'{m[k]} has no smoothness in alpha')
        if k == 'base' and m.get('clip'):
            need(im.mode == 'RGBA', f'{name} clips but {m[k]} has no alpha')
    need(('emission' in m) == ('emissionColor' in m), f'{name}: emission needs both the map and the colour')

used = set()


def open_glb(folder, stem, want, optional=()):
    path = ART / folder / f'{stem}.glb'
    if not need(path.exists(), f'{folder}/{stem}.glb missing'):
        return None
    g = Glb(path)
    for n in want:
        need(n in g.nodes, f'{g.name}: no top node {n}')
    for n, node in g.nodes.items():
        need(n in want or n in optional or n.startswith('COL_'), f'{g.name}: unexpected top node {n}')
        if n != 'Work' and 'mesh' in node:
            need(not any(node.get('translation', (0, 0, 0))), f'{g.name}: {n} has an offset')
        need('children' not in node, f'{g.name}: {n} has children')
        for p in g.prims(n):
            mi = p.get('material')
            if not need(mi is not None, f'{g.name}: {n} has a primitive with the default material'):
                continue
            mn = g.j['materials'][mi].get('name', '')
            need(mn in MATS, f'{g.name}: {n} uses "{mn}", not in materials.json')
            used.add(mn)
            if not n.startswith('COL_'):
                need('NORMAL' in p['attributes'] and 'TEXCOORD_0' in p['attributes'], f'{g.name}: {n} lacks normals or UVs')
            v = g.acc(p['attributes']['POSITION'])
            need(np.isfinite(v).all(), f'{g.name}: {n} has a non-finite position')
    need(not g.j.get('images'), f'{g.name}: textures inside the GLB')
    return g


rings = json.loads((HERE / 'ground.json').read_text()) if (HERE / 'ground.json').exists() else {}
pieces = {s['piece'] for z in L['zones'] for s in z['salvage'] if not s['piece'].startswith('loot_')}
for item in sorted(pieces):
    g = open_glb('Pieces', item, ['Piece'])
    if g:
        t = g.tris('Piece')
        mid = (t.min((0, 1)) + t.max((0, 1))) / 2
        need(np.abs(mid).max() < .01, f'{g.name}: origin is not at the centre')
        size = np.ptp(t.reshape(-1, 3), 0).max()
        need(.1 < size < .8, f'{g.name}: {size:.2f} m across')

for z in L['zones']:
    zid = z['id']
    cx, cz = z['centre']
    wid = lambda p: f'local ({p[0]:.1f}, {p[1]:.1f}), world ({cx + p[0]:.1f}, {cz + p[1]:.1f})'
    ground = lambda x, zz: float(F.ground(cx + x, cz + zz))
    need(abs(ground(0, 0) - z['ground']) < .01, f'{zid}: layout ground is stale')
    info = INFO[zid] = dict(files={}, lod=[0, 0, 0], collider_tris=0)
    place = lambda t, at, y: t + np.array([at[0], y, at[1]])
    standing, spans, fallen, visual = [], [], [], []
    models = []

    stems = [(k, f'{zid}_{k}', b) for k, b in z['structures'].items()] + [('scatter', f'{zid}_scatter', None)]
    for key, stem, box in stems:
        opt = ('FlareTip',) if key == 'flare_stack' else ()
        g = open_glb('Structures', stem, ['LOD0', 'LOD1', 'LOD2'], opt)
        if not g:
            continue
        models.append(('static', g, key, (box['at'] if box else [0, 0]), (box['ground'] if box else z['ground'])))
        if key == 'flare_stack':
            need('FlareTip' in g.nodes, f'{g.name}: no FlareTip node for the flame')
        at, base = (box['at'], box['ground']) if box else ([0, 0], z['ground'])
        counts = [g.count(f'LOD{i}') for i in range(3)]
        info['files'][stem] = counts
        for i in range(3):
            info['lod'][i] += counts[i]
        need(counts[1] <= max(400, counts[0] * .34), f'{g.name}: LOD1 {counts[1]} is over 30 % of {counts[0]}')
        need(counts[2] <= max(120, counts[0] * .075), f'{g.name}: LOD2 {counts[2]} is over 6 % of {counts[0]}')
        for i, most in enumerate((11, 7, 5)):
            got = len(g.prims(f'LOD{i}'))
            need(got <= most, f'{g.name}: LOD{i} has {got} material slots (max {most})')
        cols = [n for n in g.nodes if n.startswith('COL_')]
        need(cols, f'{g.name}: no COL_ node')
        for n in cols:
            t = g.tris(n)
            info['collider_tris'] += len(t)
            standing.append((f'{key}/{n}', place(t, at, base)))
        t = place(g.tris('LOD0'), at, base)
        visual.append((key, t))
        v = t.reshape(-1, 3)
        gv = np.asarray(F.ground(cx + v[:, 0], cz + v[:, 2]))
        rel = v[:, 1] - gv
        need(rel.min() > -1.5, f'{g.name}: {rel.min():.2f} m below the ground')
        if box:
            hx, hz = box['size'][0] / 2, box['size'][1] / 2
            over = np.maximum(np.abs(v[:, 0] - at[0]) - hx, np.abs(v[:, 2] - at[1]) - hz)
            low = rel < 2.2
            lm = dict(fuel_line=1.7, vat=2.3, tank_row=2.0, warning_post=.8).get(key, 1.4)   # drifts, spills, jet risers
            hm = dict(flare_stack=2.8, cooling_tower=4.5).get(key, 1.4)                      # lean and the hanging ledge
            if low.any():
                need(over[low].max() <= lm, f'{g.name}: {over[low].max():.2f} m outside its footprint near the ground')
            if (~low).any():
                need(over[~low].max() <= hm, f'{g.name}: {over[~low].max():.2f} m outside its footprint up high')
            top = rel.max()
            need(top <= box['height'] + 2.0, f'{g.name}: {top:.1f} m tall, layout {box["height"]}')
            need(top >= box['height'] * .72, f'{g.name}: only {top:.1f} m tall, layout {box["height"]}')
            need(rel.min() < -.15, f'{g.name}: nothing goes below the ground')
        else:
            need(np.hypot(v[:, 0], v[:, 2]).max() < z['radius'] + 10, f'{g.name}: scatter leaves the pocket')

    extra = 0
    for h in z['hazards']:
        if h['kind'] not in ('span', 'overhead'):
            continue
        span = h['kind'] == 'span'
        stand = 'COL_Span' if span else 'COL_Slab'
        g = open_glb('Moving', h['id'], ['Sound', 'Weak', 'Failing', 'Fallen', stand, 'COL_Fallen'])
        if not g or any(n not in g.nodes for n in ('Sound', 'Weak', 'Failing', 'Fallen', stand, 'COL_Fallen')):
            continue
        base = h['ground'] + h['y']
        models.append(('moving', g, h['id'], h['at'], base))
        if not span:    # all three states plainly cover the hazard box
            for s in ('Sound', 'Weak', 'Failing'):
                t = place(g.tris(s), h['at'], base).reshape(-1, 3)
                for k, i in ((0, 0), (1, 2)):
                    cover = min(h['at'][k] - t[:, i].min(), t[:, i].max() - h['at'][k])
                    least = h['size'][k] / 2 - (.45 if s == 'Failing' else .2)
                    need(cover >= least, f'{g.name}: {s} covers only {cover:.2f} of {h["size"][k] / 2} m on {"xz"[k]}')
        extra += max(g.count(n) for n in ('Sound', 'Weak', 'Failing', 'Fallen'))
        info['collider_tris'] += g.count(stand) + g.count('COL_Fallen')
        ext = {}
        for s in ('Sound', 'Weak', 'Failing'):
            t = place(g.tris(s), h['at'], base).reshape(-1, 3)
            ext[s] = t.min(0), t.max(0)
            for k, i in ((0, 0), (1, 2)):
                mx = max(abs(ext[s][0][i] - h['at'][k]), abs(ext[s][1][i] - h['at'][k]))
                need(mx <= h['size'][k] / 2 + 1.0, f'{g.name}: {s} leaves the footprint by {mx - h["size"][k] / 2:.2f} m')
            if not span:
                need(ext[s][0][1] - h['ground'] >= 1.9, f'{g.name}: {s} hangs to {ext[s][0][1] - h["ground"]:.2f} m, under head height')
        need(ext['Sound'][0][1] > ext['Weak'][0][1] + .1 and ext['Weak'][0][1] > ext['Failing'][0][1] + .1,
             f'{g.name}: the three states do not sag in steps')
        t = place(g.tris('Fallen'), h['at'], base).reshape(-1, 3)
        rel = t[:, 1] - np.asarray(F.ground(cx + t[:, 0], cz + t[:, 2]))
        need(-.8 < rel.min() and rel.max() < .9, f'{g.name}: Fallen does not lie on the ground ({rel.min():.2f}..{rel.max():.2f})')
        c = place(g.tris('COL_Fallen'), h['at'], base)
        v = c.reshape(-1, 3)
        rel = v[:, 1] - np.asarray(F.ground(cx + v[:, 0], cz + v[:, 2]))
        need(rel.max() <= .40, f'{g.name}: COL_Fallen stands {rel.max():.2f} m, over a step')
        fallen.append((f"{h['id']}/COL_Fallen", c))
        c = place(g.tris(stand), h['at'], base)
        if span:
            need(abs(g.tris(stand)[..., 1].max()) < .005, f'{g.name}: COL_Span top is not the walk surface (0)')
            need(np.ptp(c[..., 0]) >= h['size'][0] - .02 and np.ptp(c[..., 2]) >= h['size'][1] - .02, f'{g.name}: COL_Span short')
            spans.append((f"{h['id']}/{stand}", c))
        else:
            standing.append((f"{h['id']}/{stand}", c))

    for s in z['salvage']:
        g = open_glb('Salvage', s['id'], ['Body', 'Work', 'Spent'])
        if not g or any(n not in g.nodes for n in ('Body', 'Work', 'Spent')):
            continue
        base = s['ground'] + s['y']
        models.append(('salvage', g, s['id'], s['at'], base))
        extra += g.count('Body') + g.count('Work')
        for n in ('Body', 'Work', 'Spent'):
            t = g.tris(n).reshape(-1, 3)
            need(len(t) > 30, f'{g.name}: {n} is empty')
            need(np.hypot(t[:, 0], t[:, 2]).max() < 1.65, f'{g.name}: {n} strays from its node')
        w = g.tris('Work').reshape(-1, 3)
        p = g.origin('Work')
        need(((p > w.min(0) - .45) & (p < w.max(0) + .45)).all(), f'{g.name}: Work pivot is away from the part')
        for n in g.nodes:
            if n.startswith('COL_'):
                t = g.tris(n)
                info['collider_tris'] += len(t)
                standing.append((f"{s['id']}/{n}", place(t, s['at'], base)))

    if '--no-bearing' not in sys.argv:
        info['bearing_exceptions'] = bearing(z, models)
    vat_t = next((t for k, t in visual if k == 'vat'), None)
    for kind, g, name, at, y in models:
        if kind == 'moving' and name == 'b_rib' and vat_t is not None:
            for s in ('Sound', 'Weak', 'Failing'):
                m = connect.Comp(name, '', place(g.tris(s), at, y))
                v_ = connect.Comp('vat', '', vat_t)
                need(not connect.touch(m, v_, .04), f'{g.name}: {s} runs into the vat')
    info['pocket_lod0'] = info['lod'][0] + extra
    need(info['pocket_lod0'] <= 262000, f"{zid}: {info['pocket_lod0']} LOD0 triangles (budget about 250k)")
    need(info['collider_tris'] < 4000, f"{zid}: {info['collider_tris']} collider triangles (budget 4k)")

    # ---------------------------------------------------- routes, spawns, stands
    S0 = Soup(standing)
    S1 = Soup(standing + spans)
    S2 = Soup(standing + fallen)
    for label, soup in (('standing', S1), ('fallen', S2)):
        for rn, r in z['routes'].items():
            for a, b in zip(r['points'][:-1], r['points'][1:]):
                for t in np.linspace(0, 1, max(2, int(math.dist(a, b) / .1))):
                    x, q = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    hit = soup.blocked(x, q, ground(x, q), low=None if label == 'fallen' else .37)
                    if hit:
                        fail(f'{zid}: route {rn} ({label}) is blocked by {hit} at {wid((x, q))}')
                        break
        for t in z['threats']:
            for kind, p, _ in t['spawns']:
                hit = soup.blocked(p[0], p[1], ground(*p), r=.42)
                need(not hit, f"{zid}: spawn {t['id']} {kind} is blocked by {hit} at {wid(p)}")
        for e, p in z['entries'].items():
            need(not soup.blocked(p[0], p[1], ground(*p)), f'{zid}: entry {e} is blocked')
    # nothing seen hangs into a walker's chest and head on a route (low dressing is stepped through)
    seen = Soup(visual)
    for rn, r in z['routes'].items():
        worst = None
        for a, b in zip(r['points'][:-1], r['points'][1:]):
            for t in np.linspace(0, 1, max(2, int(math.dist(a, b) / .2))):
                x, q = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                hit = seen.blocked(x, q, ground(x, q), r=.3, low=.8)
                if hit:
                    worst = f'{zid}: route {rn} walks through the mesh of {hit} at {wid((x, q))}'
                    break
        if worst:
            fail(worst)

    CELL = .2
    half = z['radius'] + 4
    N = int(2 * half / CELL) + 1
    gr = np.asarray(F.ground(*np.meshgrid(cx - half + np.arange(N) * CELL, cz - half + np.arange(N) * CELL)))

    def walk(soup):
        start = next(iter(z['entries'].values()))
        i, j = round((start[0] + half) / CELL), round((start[1] + half) / CELL)
        seen_ = {(i, j, round(gr[j, i] / .25)): gr[j, i]}
        todo = deque([(i, j, gr[j, i])])
        cache = {}
        while todo:
            i, j, y = todo.popleft()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = i + di, j + dj
                if not (0 <= a < N and 0 <= b < N):
                    continue
                x, q = -half + a * CELL, -half + b * CELL
                if (a, b) not in cache:
                    cache[a, b] = [float(gr[b, a])] + soup.tops(x, q)
                ok = [h for h in cache[a, b] if abs(h - y) <= STEP * .75 and h >= gr[b, a] - .05]
                if not ok:
                    # stepping or dropping off an edge
                    ok = [h for h in cache[a, b] if y - 4 < h < y - STEP * .75 and h >= gr[b, a] - .05]
                if not ok:
                    continue
                h = max(ok)
                k = (a, b, round(h / .25))
                if k in seen_ or soup.blocked(x, q, h):
                    continue
                seen_[k] = h
                todo.append((a, b, h))
        return np.array([(-half + a * CELL, -half + b * CELL, h) for (a, b, _), h in seen_.items()])

    info['reach'] = {}
    for label, soup, spanless in (('intact', S1, False), ('spans down', S2, True)):
        P = walk(soup)
        for s in z['salvage']:
            y = s['ground'] + s['y']
            d = np.hypot(P[:, 0] - s['at'][0], P[:, 1] - s['at'][1])
            m = np.abs(P[:, 2] - y) < .7
            near = float(d[m].min()) if m.any() else 99
            if s['y'] and spanless:
                need(near > 3.0, f"{zid}: {s['id']}: the island can be reached without the span")
                continue
            need(near <= 2.0, f"{zid}: {s['id']} is not reachable to 2 m ({label}): nearest {near:.2f} m")
            if label == 'intact':
                info['reach'][s['id']] = round(near, 2)
        for e, p in z['entries'].items():
            need(np.hypot(P[:, 0] - p[0], P[:, 1] - p[1]).min() < .4, f'{zid}: entry {e} cannot be walked to ({label})')
    # the walkway itself: continuous, at most 25 degrees
    G = z['gantry']
    last = None
    steepest = 0.0
    for x in np.arange(G['ramp'][0] + .1, G['island'][1] - .4, .1):     # a rail closes the far end
        tops = S1.tops(float(x), G['z'])
        gy = ground(float(x), G['z'])
        tops = [t for t in tops if last is None and t < gy + .5 or last is not None and abs(t - last) < .9]
        if x > G['ramp'][0] + .3 and not need(tops, f'{zid}: walkway has no surface at x {x:.1f}'):
            break
        if not tops:
            continue
        y = max(tops)
        if last is not None:
            rise = abs(y - last)
            need(rise < .12, f'{zid}: walkway steps {rise:.2f} m at x {x:.1f}')
        hit = S1.blocked(float(x), G['z'], y, low=.5)
        if hit and all(math.dist((x, G['z']), s['at']) > .9 for s in z['salvage']):
            fail(f'{zid}: walkway is blocked by {hit} at x {x:.1f}')
        last = y
    a, b = G['ramp']
    for x in np.arange(a + .4, b - .4, .5):
        u, v = S1.tops(float(x), G['z']), S1.tops(float(x) + .3, G['z'])
        if u and v:
            steepest = max(steepest, math.degrees(math.atan2(abs(max(v) - max(u)), .3)))
    info['ramp_degrees'] = round(steepest, 1)
    need(steepest <= 25.05, f'{zid}: ramp is {steepest:.1f} degrees')

    # ---------------------------------------------------- what already stands there
    clash = set()
    for key, box in z['structures'].items():
        for o in SURVEY:
            if o['kind'] != 'collider':
                continue
            a, b = o['min'], o['max']
            if a[0] < cx + box['at'][0] + box['size'][0] / 2 and b[0] > cx + box['at'][0] - box['size'][0] / 2 \
                    and a[2] < cz + box['at'][1] + box['size'][1] / 2 and b[2] > cz + box['at'][1] - box['size'][1] / 2:
                fail(f"{zid}: {key} stands on {o['path']}")
        for o in SURVEY:
            if o['kind'] != 'renderer' or 'LOD0' not in o['path']:
                continue
            a, b = o['min'], o['max']
            if b[1] - a[1] > .5 and a[0] < cx + box['at'][0] + box['size'][0] / 2 and b[0] > cx + box['at'][0] - box['size'][0] / 2 \
                    and a[2] < cz + box['at'][1] + box['size'][1] / 2 and b[2] > cz + box['at'][1] - box['size'][1] / 2:
                clash.add(f"{zid}: {o['path'].split('/')[-1]} (existing scrub, no collider) inside the {key} footprint")
    NOTE.extend(sorted(clash))

    # ---------------------------------------------------- mask, orientation
    p = ART / f'Ground/BurnMask_{zid}.png'
    if need(p.exists(), f'{p.name} missing'):
        im = Image.open(p)
        if need(im.size == (1024, 1024) and im.mode == 'RGBA', f'{p.name}: not 1024 RGBA'):
            M = np.asarray(im).astype(float) / 255
            H = z['radius'] + 9
            def px(x, q):
                col = min(1023, max(0, int((x + H) / (2 * H) * 1024)))
                row = min(1023, max(0, int((H - q) / (2 * H) * 1024)))      # row 0 = max Z
                return M[row, col]
            edge = np.concatenate([M[0], M[-1], M[:, 0], M[:, -1]])
            need(edge.max() < .02, f'{p.name}: not empty at the border (clamp would smear it)')
            need(px(0, 0)[0] > .6, f'{p.name}: no ash in the middle')
            for h in z['hazards']:
                x, q = h['at']
                if h['kind'] == 'fire':
                    need(px(x, q)[2] > .6, f"{p.name}: no embers at {h['id']} (orientation?)")
                if h['kind'] == 'heat':
                    need(px(x, q)[1] > .5, f"{p.name}: no char at {h['id']} (orientation?)")
                if h['kind'] != 'nanite':
                    continue
                rs = sorted((r for r, _ in h['rings']), reverse=True)
                val = [.33, .66, 1.0] if len(rs) == 3 else [.33, 1.0]
                need(px(x, q)[3] > .95, f"{p.name}: no glass at the middle of {h['id']} (orientation?)")
                for k, r in enumerate(rs):
                    inner = rs[k + 1] if k + 1 < len(rs) else 0
                    m = np.median([px(x + math.cos(a) * (r + inner) / 2, q + math.sin(a) * (r + inner) / 2)[3]
                                   for a in np.linspace(0, math.tau, 32, endpoint=False)])
                    need(abs(m - val[k]) < .09, f"{p.name}: {h['id']} band {k + 1} reads {m:.2f}, wants {val[k]}")
    want = [cx - z['radius'] - 9, cz - z['radius'] - 9]
    need(zid in rings and np.allclose(rings[zid]['rect'][:2], want), f'{zid}: ground.json is from another centre')

built = HERE / 'built.json'
if need(built.exists(), 'built.json missing'):
    B = json.loads(built.read_text())
    for z in L['zones']:
        for k, b in z['structures'].items():
            e = B.get(f"Structures/{z['id']}_{k}")
            need(e and abs(e['ground'] - b['ground']) < 1e-6, f"{z['id']}_{k}: built on a stale ground")
        for s in z['salvage']:
            e = B.get(f"Salvage/{s['id']}")
            need(e and abs(e['ground'] - s['ground']) < 1e-6, f"{s['id']}: built on a stale ground")

src = (ROOT / 'unity/AthenHill/Assets/AthenHill/Shaders/BermsGroundV3.shader').read_text()
for p, d in (('_BurnMaskA', '"black"'), ('_BurnMaskB', '"black"'), ('_BurnRectA', 'Vector'), ('_BurnRectB', 'Vector'), ('_BurnStrength', ') = 0')):
    line = next((l for l in src.split('\n') if p + '("' in l), '')
    need(d in line, f'shader: property {p} missing or wrong default')
need('SAMPLER(sampler_BurnMask' not in src, 'shader: the burn masks must reuse a sampler state')
r = subprocess.run([sys.executable, str(HERE / 'check_shader.py')], capture_output=True, text=True)
need(r.returncode == 0, 'shader: check_shader.py fails\n' + r.stdout[-1200:])

INFO['materials'] = dict(defined=len(MATS), used=sorted(used))
out = dict(ok=not BAD, problems=BAD, notes=NOTE, counts=INFO)
(HERE / 'validate.json').write_text(json.dumps(out, indent=1))
for z in L['zones']:
    i = INFO[z['id']]
    print(f"{z['id']}: LOD0 {i['pocket_lod0']} (structures+scatter {i['lod']}), colliders {i['collider_tris']}, ramp {i['ramp_degrees']} deg")
for z in L['zones']:
    for e in INFO[z['id']].get('bearing_exceptions', []):
        print('allowed', e)
for b in BAD:
    print('FAIL', b)
for n in NOTE:
    print('note', n)
print(f'validate: {len(BAD)} problems')
sys.exit(1 if BAD else 0)
