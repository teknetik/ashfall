"""Strap warp helpers shared by fit_pack.py and skin_pack.py (numpy + BVH; Blender space, Z up, hero faces -Y).
The torso axis is a vertical line at (0, CY) that ends in a point at chest height zc: points above zc are moved along
rays from that point (over the shoulders), points below along horizontal rays."""
import math
import numpy as np
from mathutils import Vector
import blib as B
H = B.H
CY = 0.01


def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def gauss_rows(P, Q, sigma, chunk=800):
    for i in range(0, len(P), chunk):
        d2 = ((P[i:i + chunk, None, :] - Q[None, :, :]) ** 2).sum(-1)
        yield slice(i, i + chunk), np.exp(-d2 / (2 * sigma * sigma)).astype(np.float32)


def axis_dirs(P, zc):
    A = np.zeros_like(P); A[:, 1] = CY; A[:, 2] = np.minimum(P[:, 2], zc)
    D = P - A; r = np.linalg.norm(D, axis=1); D = D / np.maximum(r, 1e-9)[:, None]
    return A, D, r


def needs(bvh, P, idx, zc, gap, reach=0.35):
    """How far each vertex in idx must move out along its axis ray to sit `gap` outside the OUTERMOST hull crossing."""
    A, D, r = axis_dirs(P, zc); need = np.zeros(len(P))
    for i in idx:
        R = B.outer_r(bvh, Vector(A[i]), Vector(D[i]), r[i] + reach)
        if R is not None: need[i] = max(0.0, R + gap - r[i])
    return need, A, D


def warp(c, bvh, mask, zc, gap, sigma=0.03, rounds=6, tag='warp'):
    """refit.py's warp: the need is spread over directions (upper envelope, then smoothed), so all layers on one ray
    move together; each vertex moves by mask x field."""
    P = np.array([tuple(v) for v in H.world_verts(c)]); idx = np.nonzero(mask > 0.02)[0]; stats = []
    start = P.copy()
    for it in range(rounds):
        need, A, D = needs(bvh, P, idx, zc, gap)
        short = idx[need[idx] > 0.0005]; stats.append((len(short), round(float(need.max()) * 1000, 1)))
        if len(short) < 3: break
        key = A + D * 0.18; s = sigma * (1.0 if it < 2 else 0.6)
        K = key[idx]; env = np.zeros(len(idx)); mv = np.zeros(len(idx))
        for sl, g in gauss_rows(K, key[short], s): env[sl] = (g * need[short][None, :]).max(1)
        for sl, g in gauss_rows(K, K, s * 0.4): mv[sl] = (g @ env) / g.sum(1)
        P[idx] = P[idx] + D[idx] * (mv * mask[idx])[:, None]
    inv = c.matrix_world.inverted()
    for i in idx: c.data.vertices[i].co = inv @ Vector(P[i])
    c.data.update()
    B.log(tag.upper(), 'short/worst mm per round', stats, 'max move mm', round(float(np.linalg.norm(P - start, axis=1).max()) * 1000, 1))
    return stats


def settle(c, bvh, mask, zc, stand, rounds=3, k=0.85):
    """Straps down on to the hull: where even the innermost strap layer round a ray stands off more than `stand`, all
    layers on it come in by the same smooth amount."""
    P = np.array([tuple(v) for v in H.world_verts(c)]); idx = np.nonzero(mask > 0.02)[0]; stats = []
    for it in range(rounds):
        A, D, r = axis_dirs(P, zc); key = A + D * 0.18
        stand_v = np.full(len(P), np.nan)
        for i in idx:
            if mask[i] < 0.5: continue
            hit = bvh.ray_cast(Vector(P[i]), -Vector(D[i]), 0.15)
            if hit[0] is not None: stand_v[i] = (Vector(P[i]) - hit[0]).length
        has = idx[~np.isnan(stand_v[idx])]
        if not len(has): break
        K = key[has]; Sv = stand_v[has]; inner = np.empty(len(has)); pull = np.zeros(len(idx))
        for sl, g in gauss_rows(K, K, 0.015): inner[sl] = np.where(g > 0.3, Sv[None, :], 1e9).min(1)
        excess = np.maximum(0.0, inner - stand)
        for sl, g in gauss_rows(key[idx], K, 0.028): pull[sl] = (g @ excess) / (g.sum(1) + 0.3)
        pull *= k * mask[idx]; stats.append(round(float(pull.max()) * 1000, 1))
        P[idx] = P[idx] - D[idx] * pull[:, None]
    inv = c.matrix_world.inverted()
    for i in idx: c.data.vertices[i].co = inv @ Vector(P[i])
    c.data.update(); B.log('SETTLE max pull mm per round', stats)


def clearance(c, bvh, idx, zc):
    P = np.array([tuple(v) for v in H.world_verts(c)]); need, _, _ = needs(bvh, P, idx, zc, 0.0)
    if not len(idx): return 0, 0.0
    return int((need[idx] > 0.0005).sum()), round(float(need[idx].max()) * 1000, 1)


def strap_mask(c, panel_y, fade=0.03):
    ws = np.array([tuple(v) for v in H.world_verts(c)]); return smooth01((panel_y - ws[:, 1]) / fade)


def compress(c, bvh, mask, zc, t, gap, tmax=None):
    """Undo the thickness the forward stretch added: on each axis ray, every strap layer's standoff above the innermost
    strap layer round it is multiplied by t, and further where the strap stack round it is still thicker than tmax(z)
    (a strap wrapped edge-on round the flank stands out like a fin; this lays it flat). Layers keep their order; the
    innermost layer stays where it is."""
    P = np.array([tuple(v) for v in H.world_verts(c)]); idx = np.nonzero(mask > 0.02)[0]
    A, D, r = axis_dirs(P, zc); key = A + D * 0.18
    R = np.full(len(P), np.nan)
    for i in idx:
        x = B.outer_r(bvh, Vector(A[i]), Vector(D[i]), r[i] + 0.02)
        if x is not None: R[i] = x
    has = idx[~np.isnan(R[idx])]; s = r[has] - R[has]; inner = np.empty(len(has)); ext = np.empty(len(has))
    for sl, g in gauss_rows(key[has], key[has], 0.012): inner[sl] = np.where(g > 0.3, s[None, :], 1e9).min(1)
    f = np.full(len(has), t)
    if tmax is not None:
        th = (s - inner) * t
        for sl, g in gauss_rows(key[has], key[has], 0.02): ext[sl] = np.where(g > 0.2, th[None, :], 0).max(1)
        cap = tmax(P[has, 2]); f = f * np.minimum(1.0, cap / np.maximum(ext, 1e-6))
    target = inner + (s - inner) * f
    mv = (target - s) * mask[has]
    P[has] = P[has] + D[has] * mv[:, None]
    inv = c.matrix_world.inverted()
    for i in has: c.data.vertices[i].co = inv @ Vector(P[i])
    c.data.update(); B.log('COMPRESS t %.2f max in mm %.1f' % (t, -float(mv.min()) * 1000 if len(mv) else 0))


# ------------------------------------------------------------------------------------ procedural shoulder straps
def catmull(pts, n):
    P = np.array(pts, float); out = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1]); return np.array(out)


def strap_path(bvh, guide, zc, gap, thick, ends=2):
    """Guide points -> dense path whose middle lies on the hull: every sample but the `ends` at either end is put at the
    hull's outermost crossing on its axis ray + gap + half the thickness (whether it started inside or outside), then
    the path is smoothed (ends fixed) and re-projected."""
    P = catmull(guide, 8); n = len(P)
    w = np.ones(n); w[:ends * 8] = np.linspace(0, 1, ends * 8); w[-ends * 8:] = np.linspace(1, 0, ends * 8)
    for it in range(4):
        A, D, r = axis_dirs(P, zc); Q = P.copy()
        for i in range(n):
            R = B.outer_r(bvh, Vector(A[i]), Vector(D[i]), 0.6)
            if R is not None: Q[i] = A[i] + D[i] * (R + gap + thick / 2)
        P = P + (Q - P) * w[:, None]
        for _ in range(6):                                          # Laplacian smoothing, ends fixed
            S = P.copy(); S[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:]); P = P + (S - P) * w[:, None]
    # resample evenly by arc length
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); m = max(8, int(L[-1] / 0.012))
    s = np.linspace(0, L[-1], m); return np.stack([np.interp(s, L, P[:, k]) for k in range(3)], 1), L[-1]


def add_strap(bm, uvl, P, zc, width, thick, uvtri, rounds=0.35):
    """Sweep a rounded-rectangle section (8 corners) along P; N = outward (from the torso axis), across = T x N.
    UVs: every vertex is mapped into the triangle uvtri (u across, v along, ping-pong every 6 cm), so the band takes
    the colour, roughness and normal of a patch of the Rodin strap."""
    A, D, r = axis_dirs(P, zc); n = len(P)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    # reference "out" direction: the axis ray over the shoulders and chest; below the armpits, where the strap runs back
    # along the flank to the pack's corner, sideways (the axis ray there is nearly along the strap and twists it)
    side = np.zeros_like(D); side[:, 0] = np.sign(P[:, 0])
    f = np.clip((1.30 - P[:, 2]) / 0.08, 0, 1)[:, None]; D = D * (1 - f) + side * f
    D /= np.linalg.norm(D, axis=1)[:, None]
    N = D - T * (D * T).sum(1)[:, None]; nl = np.linalg.norm(N, axis=1)
    for i in range(n):                                   # where the path runs along the ray, keep the previous normal
        if nl[i] < 0.4 and i > 0: N[i] = N[i - 1] - T[i] * (N[i - 1] @ T[i])
    N /= np.linalg.norm(N, axis=1)[:, None]
    for _ in range(4):                                   # no sudden twists
        M = N.copy(); M[1:-1] = (N[:-2] + 2 * N[1:-1] + N[2:]) / 4; M -= T * (M * T).sum(1)[:, None]
        N = M / np.linalg.norm(M, axis=1)[:, None]
    X = np.cross(T, N)
    hw, ht = width / 2, thick / 2; c = rounds
    sec = [(-hw, -ht * (1 - c)), (-hw * (1 - c * 0.3), -ht), (hw * (1 - c * 0.3), -ht), (hw, -ht * (1 - c)),
           (hw, ht * (1 - c)), (hw * (1 - c * 0.3), ht), (-hw * (1 - c * 0.3), ht), (-hw, ht * (1 - c))]
    rings = []
    for i in range(n):
        rings.append([bm.verts.new(Vector(P[i] + X[i] * a + N[i] * b)) for a, b in sec])
    a0, b0, c0 = [Vector(x) for x in uvtri]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    def uv(k, i):
        u = (k % 8) / 8.0; v = (L[i] / 0.06) % 2.0; v = v if v <= 1 else 2 - v
        u = 0.1 + 0.8 * u; v = 0.1 + 0.8 * v
        return a0 + (b0 - a0) * u * (1 - v * 0.5) + (c0 - a0) * v * (1 - u * 0.5)
    faces = 0
    for i in range(n - 1):
        for k in range(8):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % 8], rings[i + 1][(k + 1) % 8], rings[i + 1][k])); faces += 1
            for lp, (kk, ii) in zip(f.loops, ((k, i), ((k + 1) % 8, i), ((k + 1) % 8, i + 1), (k, i + 1))):
                lp[uvl].uv = uv(kk, ii)
    for ring in (rings[0], rings[-1]):                                # caps (inside the pack)
        f = bm.faces.new(ring if ring is rings[-1] else list(reversed(ring)))
        for lp in f.loops: lp[uvl].uv = a0
    return faces


def ring_clear(c, bvh, start, counts, zc, gap):
    """Procedural straps: each 8-vertex ring moves as one piece, out along its centre's axis ray by the largest need of
    its vertices (smoothed along the strap), so the cross-section is kept."""
    P = np.array([tuple(v) for v in H.world_verts(c)]); inv = c.matrix_world.inverted(); k0 = start; worst = 0.0
    for n in counts:
        idx = np.arange(k0, k0 + 8 * n); need, A, D = needs(bvh, P, idx, zc, gap)
        R = need[idx].reshape(n, 8).max(1); cen = P[idx].reshape(n, 8, 3).mean(1)
        a, d, _ = axis_dirs(cen, zc)
        for _ in range(2): R = np.maximum(R, np.convolve(np.pad(R, 2, mode='edge'), np.ones(5) / 5, 'valid'))
        for r in range(n):
            for j in range(8): P[k0 + 8 * r + j] += d[r] * R[r]
        worst = max(worst, float(R.max())); k0 += 8 * n
    for i in range(start, k0): c.data.vertices[i].co = inv @ Vector(P[i])
    c.data.update(); B.log('RING CLEAR max move mm', round(worst * 1000, 1))
