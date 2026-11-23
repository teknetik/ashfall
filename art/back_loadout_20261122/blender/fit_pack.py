"""Fit a Rodin pack (or the webbing belt) to the hero in the NEUTRAL pose (hlib 'neutral': the idle clip's collarbones and
arms on an upright spine; see art/hero_base_20261120/armour/README.md for why), over the bulkiest torso armour.

Packs (stage fit):
  1. uniform scale to the real height (file units = game x 1.88/1.80), body side towards -Y (prep.py turned them);
  2. the back panel is found by rays from the front through the middle of the pack; the pack is centred in x, hung at
     its height (hip belt centre or top) and pushed back until its body (everything behind the panel) clears the hull
     (arm-less body without head, Warden plate carrier and Field Vest as worn in the neutral pose) by GAP;
  3. the shoulder straps and hip-belt wings (everything in front of the panel, with a 3 cm fade) are stretched forward so
     their arcs reach past the chest, then warped out of the hull along rays from the torso axis (a vertical line that
     ends in a point at chest height, so the shoulders are covered; refit.py's warp, but against the OUTERMOST crossing
     of the hull so straps cannot stay between body and carrier), settled down on to it, and warped again. Layers on one
     ray move together and cannot cross. The pack body does not move in this step.
Belt (stage fit, item webbing_belt): uniform scale from the belt height, then a radial fit round the hips: every vertex
  moves along its horizontal direction from the hip axis by one smooth function of the angle, so the innermost layer at
  each angle sits GAP outside the hull (body + carrier hem). Layers keep their order.
Writes work/<item>_fit.obj (neutral-pose space) + work/<item>_fit.json.
Usage: blender.sh fit_pack.py -- <item> [gap=0.008] [stand=0.006] [front=-0.20] [sigma=0.03]"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import strapfit as SF
import bpy, bmesh, json, math
import numpy as np
from mathutils import Vector, Matrix
H = B.H
ARGS = sys.argv[sys.argv.index('--') + 1:]; ITEM = ARGS[0]; OPT = dict(a.split('=', 1) for a in ARGS[1:] if '=' in a)
FILE = 1.88 / 1.80                      # the hero is 1.88 m in the file and 1.80 m in the game
GAP = float(OPT.get('gap', 0.008)); STAND = float(OPT.get('stand', 0.006)); SIGMA = float(OPT.get('sigma', 0.03))
# height in the game (m); hip: target z of the hip belt's centre (file units) or top: target z of the pack's top;
# front: how far forward (y) the strap arcs are stretched before the warp; xs: lateral scale of the straps about x=0
SPEC = {
    'field_backpack':      dict(h=0.45, top=1.585, front=-0.19, proc=1, sw=0.05, st=0.010),
    'frame_pack':          dict(h=0.70, hip=1.10, front=-0.20, proc=1, sw=0.06, st=0.014, symax=1.0, zcut=0.04, trim=0.045),
    'warden_patrol_pack':  dict(h=0.55, hip=1.10, front=-0.20, proc=1, sw=0.065, st=0.016, symax=1.0),
    'warden_assault_ruck': dict(h=0.70, hip=1.10, front=-0.20, proc=1, sw=0.065, st=0.016, uvsrc='body', uvz=0.93, zcut=0.04),
    'webbing_belt':        dict(h=0.072, z=1.015),
}
S = dict(SPEC[ITEM]); S.update({k: float(v) for k, v in OPT.items() if k in ('h', 'hip', 'top', 'front', 'symax', 'z', 'xs', 'fragmax', 'zcut', 'uvz', 'trim')})
HULL = OPT.get('hull', 'armour'); TAG = OPT.get('tag', 'fit'); SRC = OPT.get('src', f'{ITEM}_fitden')
CY = 0.01                                # torso axis y (between back and front at chest and hips, probe_body.json)


def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def gauss_rows(P, Q, sigma, chunk=800):
    for i in range(0, len(P), chunk):
        d2 = ((P[i:i + chunk, None, :] - Q[None, :, :]) ** 2).sum(-1)
        yield slice(i, i + chunk), np.exp(-d2 / (2 * sigma * sigma)).astype(np.float32)


def panel_y(c):
    """The back panel: rays from the front over the middle 60 % of the width and height; the frontmost 1 cm depth bin
    that takes at least 25 % of the hits (middle 30 % of the width) (straps take less; a recessed air channel between pads is behind it)."""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(c.data); bm.transform(c.matrix_world); bvh = BVHTree.FromBMesh(bm); bm.free()
    lo, hi = H.bounds(c); ys = []
    for a in np.linspace(-0.15, 0.15, 25):
        for k in range(31):
            z = lo.z + (0.2 + 0.6 * k / 30) * (hi.z - lo.z)
            hit = bvh.ray_cast(Vector((a * (hi.x - lo.x), lo.y - 0.5, z)), Vector((0, 1, 0)), 3)
            if hit[0] is not None: ys.append(hit[0].y)
    ys = np.array(ys); b0 = ys.min(); bins = np.floor((ys - b0) / 0.01).astype(int); cnt = np.bincount(bins)
    for k, n in enumerate(cnt):
        if n >= 0.25 * len(ys): return float(np.median(ys[bins == k]))
    return float(np.median(ys))


def axis_dirs(P, zc):
    A = np.zeros_like(P); A[:, 1] = CY; A[:, 2] = np.minimum(P[:, 2], zc)
    D = P - A; r = np.linalg.norm(D, axis=1); D = D / np.maximum(r, 1e-9)[:, None]
    return A, D, r


def needs(bvh, P, idx, zc, gap, reach=0.35):
    """For the vertices idx: how far each must move out along its axis ray to sit `gap` outside the outermost hull
    crossing on that ray."""
    A, D, r = axis_dirs(P, zc); need = np.zeros(len(P))
    for i in idx:
        R = B.outer_r(bvh, Vector(A[i]), Vector(D[i]), r[i] + reach)
        if R is not None: need[i] = max(0.0, R + gap - r[i])
    return need, A, D


def warp(c, bvh, mask, zc, rounds=6, tag='warp'):
    P = np.array([tuple(v) for v in H.world_verts(c)]); idx = np.nonzero(mask > 0.02)[0]; stats = []
    start = P.copy()
    for it in range(rounds):
        need, A, D = needs(bvh, P, idx, zc, GAP)
        short = idx[need[idx] > 0.0005]; stats.append((len(short), round(float(need.max()) * 1000, 1)))
        if len(short) < 3: break
        key = A + D * 0.18; s = SIGMA * (1.0 if it < 2 else 0.6)
        K = key[idx]; env = np.zeros(len(idx)); mv = np.zeros(len(idx))
        for sl, g in gauss_rows(K, key[short], s): env[sl] = (g * need[short][None, :]).max(1)
        for sl, g in gauss_rows(K, K, s * 0.4): mv[sl] = (g @ env) / g.sum(1)
        P[idx] = P[idx] + D[idx] * (mv * mask[idx])[:, None]
    inv = c.matrix_world.inverted()
    for i in idx: c.data.vertices[i].co = inv @ Vector(P[i])
    c.data.update(); B.log(tag.upper(), 'short/worst mm per round', stats, 'max move mm', round(float(np.linalg.norm(P - start, axis=1).max()) * 1000, 1))
    return stats


def settle(c, bvh, mask, zc, rounds=4, k=0.85):
    """Straps down on to the hull: where even the innermost strap layer round a ray stands off more than STAND, all
    layers on it come in by the same smooth amount."""
    P = np.array([tuple(v) for v in H.world_verts(c)]); idx = np.nonzero(mask > 0.02)[0]; stats = []
    for it in range(rounds):
        A, D, r = axis_dirs(P, zc); key = A + D * 0.18
        stand = np.full(len(P), np.nan)
        for i in idx:
            if mask[i] < 0.5: continue
            hit = bvh.ray_cast(Vector(P[i]), -Vector(D[i]), 0.30)
            if hit[0] is not None: stand[i] = (Vector(P[i]) - hit[0]).length
        has = idx[~np.isnan(stand[idx])]
        if not len(has): break
        K = key[has]; Sv = stand[has]; inner = np.empty(len(has)); pull = np.zeros(len(idx))
        for sl, g in gauss_rows(K, K, 0.015): inner[sl] = np.where(g > 0.3, Sv[None, :], 1e9).min(1)
        excess = np.maximum(0.0, inner - STAND)
        for sl, g in gauss_rows(key[idx], K, 0.028): pull[sl] = (g @ excess) / (g.sum(1) + 0.3)
        pull *= k * mask[idx]; stats.append(round(float(pull.max()) * 1000, 1))
        P[idx] = P[idx] - D[idx] * pull[:, None]
    inv = c.matrix_world.inverted()
    for i in idx: c.data.vertices[i].co = inv @ Vector(P[i])
    c.data.update(); B.log('SETTLE max pull mm per round', stats)


def clearance(c, bvh, idx, zc):
    P = np.array([tuple(v) for v in H.world_verts(c)]); need, _, _ = needs(bvh, P, idx, zc, 0.0)
    n = int((need[idx] > 0.0005).sum()); return n, round(float(need[idx].max()) * 1000, 1) if len(idx) else 0.0


def cut_straps(c, m, ws, zcut):
    """Remove the Rodin shoulder straps (strap set above zcut; the hip belt stays) and return a UV triangle from the
    middle of one of them for the procedural straps."""
    bm = bmesh.new(); bm.from_mesh(c.data); bm.verts.ensure_lookup_table(); uvl = bm.loops.layers.uv.active
    st = [v.index for v in bm.verts if m[v.index] > 0.5 and ws[v.index, 2] > zcut]
    if not st: bm.free(); return c, ((0.5, 0.5), (0.51, 0.5), (0.5, 0.51)), 0
    P = ws[st]; tgt = np.array([np.median(np.abs(P[:, 0])), np.median(P[:, 1]), np.percentile(P[:, 2], 70)])
    pick = lambda f: all(m[v.index] > 0.5 for v in f.verts)
    if S.get('uvsrc') == 'body':          # a patch of the bag's own outer fabric (the ruck: darker grey-olive)
        lo_, hi_ = ws.min(0), ws.max(0); tgt = np.array([0.0, hi_[1], lo_[2] + S.get('uvz', 0.55) * (hi_[2] - lo_[2])])
        pick = lambda f: all(m[v.index] < 0.05 for v in f.verts)
    best = None
    for f in bm.faces:
        if pick(f):
            cc = np.mean([ws[v.index] for v in f.verts], 0); d = np.linalg.norm((np.array([abs(cc[0]), cc[1], cc[2]]) if S.get('uvsrc') != 'body' else cc) - tgt)
            if best is None or d < best[0]: best = (d, f)
    uvtri = tuple(tuple(lp[uvl].uv) for lp in best[1].loops)[:3]
    kill = [f for f in bm.faces if any(m[v.index] > 0.5 and ws[v.index, 2] > zcut for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    # small loose fragments the cut left in front of the panel (strap ends, buckle tails): gone
    bm.verts.ensure_lookup_table(); seen = set(); frag = []
    for v in bm.verts:
        if v.index in seen: continue
        isl = [v]; seen.add(v.index); k = 0
        while k < len(isl):
            for e in isl[k].link_edges:
                o = e.other_vert(isl[k])
                if o.index not in seen: seen.add(o.index); isl.append(o)
            k += 1
        if len(isl) < S.get('fragmax', 400) and np.mean([m[x.index] for x in isl]) > 0.5: frag += isl
    if frag: bmesh.ops.delete(bm, geom=frag, context='VERTS')
    B.log('CUT loose fragments removed: vertices', len(frag))
    bm.to_mesh(c.data); bm.free(); c.data.update(); return c, uvtri, len(kill)


def trim_tails(c, bvh, ybp, zc, trim, zcut, nproc):
    """Hip-belt strap tails that stick out sideways: faces of the Rodin hip belt (in front of the panel, below the strap
    cut) with a vertex more than `trim` outside the hull on its axis ray are removed (frame pack: the stub at the hips)."""
    P = np.array([tuple(v) for v in H.world_verts(c)]); m = smooth01((ybp - P[:, 1]) / 0.03)
    n = len(P) if nproc is None else nproc
    idx = np.nonzero((m[:n] > 0.5) & (P[:n, 2] < zcut))[0]
    A, D, r = SF.axis_dirs(P, zc); far = set()
    for i in idx:
        R = B.outer_r(bvh, Vector(A[i]), Vector(D[i]), r[i] + 0.02)
        if R is not None and r[i] - R > trim: far.add(int(i))
    bm = bmesh.new(); bm.from_mesh(c.data); bm.verts.ensure_lookup_table()
    kill = [f for f in bm.faces if any(v.index in far for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(c.data); bm.free(); c.data.update(); B.log('TRIM tails: vertices further out than', trim, len(far), 'faces', len(kill))


def proc_straps(c, bvh, ybp, zc, uvtri):
    lo, hi = H.bounds(c)
    zt = min(S['top'] if 'top' in S else hi.z, 1.61) - 0.06; zt = min(zt, 1.55)
    zb = (S['hip'] + 0.05) if 'hip' in S else lo.z + 0.05
    W, T = S.get('sw', 0.055), S.get('st', 0.012)
    bm = bmesh.new(); bm.from_mesh(c.data); uvl = bm.loops.layers.uv.active; tot = []
    for sx in (1, -1):
        g = [(0.075, ybp + 0.03, zt + 0.01), (0.085, ybp - 0.01, zt), (0.11, 0.12, 1.585), (0.12, 0.02, 1.625), (0.13, -0.10, 1.56),
             (0.14, -0.17, 1.42), (0.16, -0.16, 1.30), (0.20, -0.08, 1.22), (0.21, 0.06, zb + 0.03), (0.17, ybp - 0.01, zb),
             (0.16, ybp + 0.03, zb)]
        g = [(sx * x, y, z) for x, y, z in g]
        P, L = SF.strap_path(bvh, g, zc, GAP, T); SF.add_strap(bm, uvl, P, zc, W, T, uvtri); tot.append(len(P))
        B.log('PROC strap side', sx, 'length m', round(L, 3), 'samples', len(P))
    bm.to_mesh(c.data); bm.free(); c.data.update(); return tot


def fit_pack(E):
    c = H.import_obj(B.WORK / 'src' / f'{SRC}.obj', ITEM); H.merge_splits(c)
    lo, hi = H.bounds(c); s = S['h'] * FILE / (hi.z - lo.z)
    c.data.transform(Matrix.Scale(s, 4)); lo, hi = H.bounds(c)
    c.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, 0, 0)))
    ybp = panel_y(c)
    ws = np.array([tuple(v) for v in H.world_verts(c)])
    front = ws[:, 1] < ybp - 0.03
    if 'hip' in S:                       # hip belt: the forward parts in the lowest 35 %
        lo, hi = H.bounds(c); low = front & (ws[:, 2] < lo.z + 0.35 * (hi.z - lo.z))
        zb = float(np.median(ws[low, 2])) if low.sum() > 50 else lo.z + 0.1 * (hi.z - lo.z)
        dz = S['hip'] - zb
    else:
        dz = S['top'] - H.bounds(c)[1].z
    c.data.transform(Matrix.Translation((0, 0, dz)))
    lo, hi = H.bounds(c)
    bvh = B.hull_bvh(([E['nh']] if HULL == 'bare' else [E['nh'], E['carrier'], E['vest']]) + E['extra'])
    zc = min(H.pose_head(E['arm'], 'LeftArm').z, H.pose_head(E['arm'], 'RightArm').z) - 0.12
    # hang: panel GAP behind the hull's back over the pack's height, then push back until the body set clears
    ws = np.array([tuple(v) for v in H.world_verts(c)])
    hb = []
    for z in np.linspace(lo.z, min(hi.z, 1.62), 40):
        for x in np.linspace(-0.12, 0.12, 9):
            R = B.outer_r(bvh, Vector((x, -0.6, z)), Vector((0, 1, 0)), 1.2)
            if R is not None: hb.append(-0.6 + R)
    yb = max(hb) if hb else 0.2
    c.data.transform(Matrix.Translation((0, yb + GAP - ybp, 0))); ybp = yb + GAP
    ws = np.array([tuple(v) for v in H.world_verts(c)])
    m = smooth01((ybp - ws[:, 1]) / 0.03)                       # 1 = strap/hip belt, 0 = pack body
    body_idx = np.nonzero(m < 0.5)[0]
    for k in range(4):
        n, worst = clearance(c, bvh, body_idx, zc)
        B.log('BODY CLEAR round', k, 'inside', n, 'worst mm', worst)
        if n == 0: break
        c.data.transform(Matrix.Translation((0, worst / 1000 + GAP, 0))); ybp += worst / 1000 + GAP
    ws = np.array([tuple(v) for v in H.world_verts(c)]); m = smooth01((ybp - ws[:, 1]) / 0.03)
    isproc = np.zeros(len(c.data.vertices), bool)
    if S.get('proc'):
        c, uvtri, ndel = cut_straps(c, m, ws, S.get('hip', -1) + S.get('zcut', 0.07) if 'hip' in S else -1.0)
        ws = np.array([tuple(v) for v in H.world_verts(c)]); m = smooth01((ybp - ws[:, 1]) / 0.03)
        B.log('PROC straps: removed faces', ndel, 'uv patch', [tuple(round(x, 4) for x in t) for t in uvtri])
    # straps forward: the strap set is scaled in y about the panel so its arcs reach FRONT (capped at SYMAX); the
    # thickness this adds is taken out again after the warp (compress)
    sy = (ybp - S['front']) / max(1e-3, ybp - ws[m > 0.5, 1].min()) if (m > 0.5).any() else 1.0
    sy = min(max(1.0, sy), S.get('symax', 3.0))
    inv = c.matrix_world.inverted()
    for v, w, mm in zip(c.data.vertices, ws, m):
        if mm <= 0: continue
        v.co = inv @ Vector((w[0] * (1 + (S.get('xs', 1.0) - 1) * mm), ybp - (ybp - w[1]) * (1 + (sy - 1) * mm), w[2]))
    c.data.update()
    m = np.array(m)
    if S.get('proc'):
        nv0 = len(c.data.vertices); rings = proc_straps(c, bvh, ybp, zc, uvtri)
        ws = np.array([tuple(v) for v in H.world_verts(c)]); m = smooth01((ybp - ws[:, 1]) / 0.03)
        isproc = np.zeros(len(ws), bool); isproc[nv0:] = True
    mw = m * (~isproc)          # the procedural straps are already on the hull: the field warps would twist them
    warp(c, bvh, mw, zc, tag='warp1'); settle(c, bvh, mw, zc); warp(c, bvh, mw, zc, tag='warp2')
    SF.compress(c, bvh, m * (~isproc), zc, 1.0 / sy, GAP, tmax=lambda z: np.where(z < S.get('hip', 0) + 0.08, 0.035, 0.018))
    warp(c, bvh, mw, zc, tag='warp3')
    if S.get('trim'): trim_tails(c, bvh, ybp, zc, S['trim'], S.get('hip', 0) + S.get('zcut', 0.07), nv0 if S.get('proc') else None)
    if S.get('proc'):
        nv0 = len(c.data.vertices) - 8 * sum(rings)               # the trim deleted vertices before the straps
        SF.ring_clear(c, bvh, nv0, rings, zc, GAP)
    rec = dict(item=ITEM, hull=HULL, src=SRC, scale=round(s, 5), panel_y=round(ybp, 4), strap_sy=round(sy, 3), zc=round(zc, 4), gap=GAP,
               stand=STAND, spec=S, lo=[round(x, 4) for x in H.bounds(c)[0]], hi=[round(x, 4) for x in H.bounds(c)[1]],
               tris=H.tris(c), clear_all=clearance(c, bvh, list(range(len(c.data.vertices))), zc),
               pen_body_full=H.penetration(c, E['posed']), pen_proxy=H.penetration(c, E['tp']))
    return c, rec


def fit_belt(E):
    c = H.import_obj(B.WORK / 'src' / f'{ITEM}_fitden.obj', ITEM); H.merge_splits(c)
    lo, hi = H.bounds(c); s = S['h'] * FILE / (hi.z - lo.z)
    c.data.transform(Matrix.Scale(s, 4)); lo, hi = H.bounds(c)
    c.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2 + CY, S['z'] - (lo.z + hi.z) / 2)))
    lo, hi = H.bounds(c)
    bvh = B.hull_bvh([E['nh'], E['carrier']])
    # hull radius per angle: outermost crossing over the belt's height, rays from the hip axis
    nb = 180; R = np.zeros(nb)
    for k in range(nb):
        t = 2 * math.pi * k / nb; d = Vector((math.cos(t), math.sin(t), 0)); best = 0.0
        for z in np.linspace(lo.z - 0.005, hi.z + 0.005, 9):
            r = B.outer_r(bvh, Vector((0, CY, z)), d, 0.5)
            if r is not None: best = max(best, r)
        R[k] = best
    ws = np.array([tuple(v) for v in H.world_verts(c)]); rel = ws[:, :2] - np.array([0, CY])
    th = np.arctan2(rel[:, 1], rel[:, 0]); rr = np.linalg.norm(rel, axis=1)
    bins = ((th % (2 * math.pi)) / (2 * math.pi) * nb).astype(int) % nb
    inner = np.array([rr[bins == k].min() if (bins == k).any() else np.nan for k in range(nb)])
    inner = np.where(np.isnan(inner), np.nanmedian(inner), inner)
    shift = R + GAP - inner
    # smooth over the angle (circular), then make sure no bin is short
    ker = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2); ker /= ker.sum()
    sm = np.convolve(np.concatenate([shift[-12:], shift, shift[:12]]), ker, 'valid')
    sm = np.maximum(sm, shift - 0.0)                       # never short anywhere
    sm = np.convolve(np.concatenate([sm[-12:], sm, sm[:12]]), ker, 'valid')
    sm = np.maximum(sm, shift)
    tt = (th % (2 * math.pi)) / (2 * math.pi) * nb; i0 = np.floor(tt).astype(int) % nb; f = tt - np.floor(tt)
    mv = sm[i0] * (1 - f) + sm[(i0 + 1) % nb] * f
    inv = c.matrix_world.inverted()
    for v, w, t, d in zip(c.data.vertices, ws, th, mv):
        v.co = inv @ Vector((w[0] + math.cos(t) * d, w[1] + math.sin(t) * d, w[2]))
    c.data.update()
    rec = dict(item=ITEM, scale=round(s, 5), z=S['z'], gap=GAP, hull_r_min=round(float(R.min()), 4), hull_r_max=round(float(R.max()), 4),
               shift_min=round(float(sm.min()), 4), shift_max=round(float(sm.max()), 4),
               lo=[round(x, 4) for x in H.bounds(c)[0]], hi=[round(x, 4) for x in H.bounds(c)[1]], tris=H.tris(c),
               pen_body_full=H.penetration(c, E['posed']), pen_proxy=H.penetration(c, E['tp']))
    return c, rec


E = B.setup('neutral', with_belt=(ITEM != B.BELT))
c, rec = (fit_belt if ITEM == B.BELT else fit_pack)(E)
B.log('FIT', json.dumps(rec))
(B.WORK / f'{ITEM}_{TAG}.json').write_text(json.dumps(rec, indent=1))
H.export_obj(c, B.WORK / f'{ITEM}_{TAG}.obj')
