"""Warden plate carrier re-fit (22 Nov 2026; Carl: "Yes, re-fit straps"). Writes only under carrier/work.

What tore it (diag/stages_*.jpg, diag/steps_*.jpg): the source is whole. In fit_torso.py, `conform` and `push_out_smooth`
both end in per-vertex moves (hard clearance), which pull the liner through the straps and crumple the armholes; then the
63 % decimation collapses the straps, tape, buckle and belt edges.

Here placement, scale, hem cut and flank snugging are fit_torso.py's own. The two tearing steps are replaced by one warp:
points move only along rays from the torso's axis (a vertical line that ends in a point at chest height, so the shoulders
are covered too), by a distance that is smooth over the directions. Layers on one ray move together and cannot cross.
Weights come from the arm-less torso as before, then are smoothed over SPACE, not over the mesh, so the two walls of the
shell and the straps lying on it follow the same bones. Unpose, export and graft as shipped; normals by fix_normals.py.

Usage: blender.sh refit.py -- fit  [sigma=0.030] [gap=0.007] [hemgap=0.014] [stand=0.012]
       blender.sh refit.py -- skin [obj=refit_fit] [wsigma=0.025]     -> work/stage.glb"""
import sys, pathlib, math, json
HERE = pathlib.Path(__file__).resolve().parent; W = HERE / 'work'
A = HERE.parents[1] / 'hero_base_20261120/armour/blender'
sys.dont_write_bytecode = True; sys.path.insert(0, str(A))
ARGS = sys.argv[sys.argv.index('--') + 1:]; STAGE = ARGS[0]; OPT = dict(a.split('=', 1) for a in ARGS[1:])
sys.argv = [sys.argv[0], '--', 'carrier', 'library']          # fit_torso.py: definitions only, no stage runs
import bpy, bmesh
import numpy as np
from mathutils import Vector
import fit_torso as T
H = T.H
SIGMA = float(OPT.get('sigma', 0.030)); GAP = float(OPT.get('gap', 0.007)); WSIGMA = float(OPT.get('wsigma', 0.025))
HEMGAP = float(OPT.get('hemgap', 0.014)); STAND = float(OPT.get('stand', 0.012))


def gauss(P, Q, sigma):
    """Yields (slice, weights of Q for P[slice]) in chunks."""
    for i in range(0, len(P), 1500):
        d2 = ((P[i:i + 1500, None, :] - Q[None, :, :]) ** 2).sum(-1)
        yield slice(i, i + 1500), np.exp(-d2 / (2 * sigma * sigma))


def warp(c, tp, centre, hem_z, rounds=6):
    bvh, bm = H.body_bvh(tp); P = np.array([tuple(v) for v in H.world_verts(c)]); start = P.copy(); stats = []
    for it in range(rounds):
        axis = np.repeat(centre[None, :], len(P), 0); axis[:, 2] = np.minimum(P[:, 2], centre[2])
        r = np.linalg.norm(P - axis, axis=1); d = (P - axis) / r[:, None]
        key = axis + d * 0.18                                    # the direction, as a point on a capsule round the axis
        need = np.zeros(len(P))
        for i in range(len(P)):
            p = Vector(P[i]); dd = Vector(d[i]); GAP = gap_at(P[i, 2], hem_z)
            out = bvh.ray_cast(p, dd, 0.08)
            if out[0] is not None and out[1].dot(dd) > 0.05:                    # inside: the body's exit is further out
                need[i] = (out[0] - p).length + GAP; continue
            back = bvh.ray_cast(p, -dd, GAP)
            if back[0] is not None and back[1].dot(dd) > 0.05:                  # outside, but closer than the gap
                need[i] = GAP - (p - back[0]).length
        short = need > 0.0005; stats.append((int(short.sum()), round(float(need.max()) * 1000, 1)))
        if short.sum() < 5: break
        s = SIGMA * (1.0 if it < 2 else 0.6); env = np.empty(len(P)); move = np.empty(len(P))
        for sl, g in gauss(key, key[short], s): env[sl] = (g * need[short]).max(1)        # upper envelope of the need
        for sl, g in gauss(key, key, s * 0.4): move[sl] = (g @ env) / g.sum(1)            # without its ridges
        P = P + d * move[:, None]
    bm.free()
    inv = c.matrix_world.inverted()
    for v, p in zip(c.data.vertices, P): v.co = inv @ Vector(p)
    c.data.update(); H.log('WARP short/worst mm per round', stats, 'max move mm', round(float(np.linalg.norm(P - start, axis=1).max()) * 1000, 1))


def gap_at(z, hem_z):
    """More air at the hem, where the spine bends the belly into the cloth in idle and walk."""
    return GAP + (HEMGAP - GAP) * max(0.0, min(1.0, 1.0 - (z - hem_z) / 0.14))


def settle(c, tp, centre, z0, k=0.85, rounds=3):
    """The straps and yoke down on to the shoulders: where even the innermost layer on a ray stands off more than STAND,
    everything on that ray comes in by the same smooth amount (above z0, with a 10 cm fade)."""
    bvh, bm = H.body_bvh(tp); P = np.array([tuple(v) for v in H.world_verts(c)]); stats = []
    for it in range(rounds):
        axis = np.repeat(centre[None, :], len(P), 0); axis[:, 2] = np.minimum(P[:, 2], centre[2])
        d = P - axis; d /= np.linalg.norm(d, axis=1)[:, None]; key = axis + d * 0.18
        stand = np.full(len(P), np.nan)
        for i in range(len(P)):
            hit = bvh.ray_cast(Vector(P[i]), -Vector(d[i]), 0.12)
            if hit[0] is not None and hit[1].dot(Vector(d[i])) > 0.05: stand[i] = (Vector(P[i]) - hit[0]).length
        has = ~np.isnan(stand); inner = np.empty(has.sum()); pull = np.empty(len(P))
        K = key[has]; S = stand[has]
        for sl, g in gauss(K, K, 0.015): inner[sl] = np.where(g > 0.3, S, 1e9).min(1)      # innermost layer round here
        excess = np.maximum(0.0, inner - STAND)
        for sl, g in gauss(key, K, 0.028): pull[sl] = (g @ excess) / (g.sum(1) + 0.3)
        f = np.clip((P[:, 2] - z0) / 0.10, 0, 1); pull *= f * f * (3 - 2 * f) * k
        stats.append(round(float(pull.max()) * 1000, 1)); P = P - d * pull[:, None]
    bm.free()
    inv = c.matrix_world.inverted()
    for v, p in zip(c.data.vertices, P): v.co = inv @ Vector(p)
    c.data.update(); H.log('SETTLE max pull mm per round', stats)


def no_head(tp):
    """The torso proxy without neck and head: rays through the neck opening lifted the collar off the shoulders."""
    q = tp.copy(); q.data = tp.data.copy(); q.name = 'warp_target'; bpy.context.collection.objects.link(q)
    ids = {g.index for g in q.vertex_groups if g.name in ('neck', 'Head')}
    high = [sum(g.weight for g in v.groups if g.group in ids) > 0.4 for v in q.data.vertices]
    bm = bmesh.new(); bm.from_mesh(q.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(high[v.index] for v in f.verts)], context='FACES')
    bm.to_mesh(q.data); bm.free(); return q


def fit():
    arm, body, posed, tp, mats = T.setup()
    c = H.import_piece(T.SPEC['src'], T.SPEC['name']); H.merge_splits(c); rec, cy = T.place(c, posed, arm, tp)
    bm = bmesh.new(); bm.from_mesh(c.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, H.pose_head(arm, 'Hips').z + T.CUT),
                           plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(c.data); bm.free(); c.data.update()
    armz = min(H.pose_head(arm, 'LeftArm').z, H.pose_head(arm, 'RightArm').z)
    T.snug_flanks(c, tp, armz - 0.07, T.SNUG, x_min=0.15)
    target = no_head(tp); centre = np.array([0.0, cy, armz - 0.12]); hem = H.bounds(c)[0].z
    warp(c, target, centre, hem)
    settle(c, target, centre, armz - 0.22)
    warp(c, target, centre, hem)                                  # whatever the settling brought too close
    H.log('REFIT', 'tris', H.tris(c), 'pen torso', H.penetration(c, tp), 'pen body', H.penetration(c, posed), json.dumps(H.gap_stats(c, tp)))
    H.export_obj(c, W / 'refit_fit.obj')


def skin():
    arm, body, posed, tp, mats = T.setup()
    c = H.import_obj(W / (OPT.get('obj', 'refit_fit') + '.obj'), T.SPEC['name']); H.merge_splits(c)
    H.smooth_shade(c, 50); H.clear_groups(c)
    H.skin_transfer(c, tp, bones=H.TORSO); H.log('UNWEIGHTED', H.ensure_weighted(c, 'Spine01'))
    n = len(c.data.vertices); col = np.zeros((n, len(c.vertex_groups)))
    for v in c.data.vertices:
        for g in v.groups: col[v.index, g.group] = g.weight
    P = np.array([tuple(v) for v in H.world_verts(c)]); new = np.empty_like(col)
    for sl, g in gauss(P, P, WSIGMA): new[sl] = (g @ col) / g.sum(1)[:, None]
    for k, g in enumerate(c.vertex_groups):
        g.remove(list(range(n)))
        for i in np.nonzero(new[:, k] > 1e-4)[0]: g.add([int(i)], float(new[i, k]), 'REPLACE')
    H.normalise(c)
    H.log('UNPOSE max move mm', round(H.unpose(c, mats) * 1000, 1))
    for o in (posed, tp): bpy.data.objects.remove(o, do_unlink=True)
    H.rest(arm); H.bind(c, arm); H.export_skinned(c, arm, W / 'stage.glb')


{'fit': fit, 'skin': skin}[STAGE]()
