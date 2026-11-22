"""Carrier in the poses of the armour README, shipped against re-fit.
  inside / deeper / worst  the README's measure (piece vertices inside the deformed body, arms included)
  pct                      inside as a share of the piece's vertices (the two meshes differ in density)
  through                  torso skin points poking out through the cloth: the cloth is up to 5 cm behind the point along
                           its normal and nothing is in front of it
Usage: blender.sh check_poses.py -- tag=path.glb [tag=path.glb ...] [render=1]   -> carrier/check_poses.json, diag/pose_*.jpg"""
import sys, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True; sys.path.insert(0, str(HERE.parents[1] / 'hero_base_20261120/armour/blender'))
import bpy, bmesh
from mathutils.bvhtree import BVHTree
import hlib as H
opt = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:]); render = opt.pop('render', '') == '1'
POSES = ['neutral', 'idle:0', 'idle:50', 'walk:25', 'walk:75', 'run:25', 'run:75', 'rifle', 'clip:rifle_573:50',
         'clip:aim_95:50', 'clip:carry_334:50', 'clip:draw_222:50']
SHOW = ['idle:0', 'walk:25', 'run:25', 'clip:rifle_573:50', 'clip:aim_95:50', 'clip:carry_334:50', 'clip:draw_222:50']
arm, body = H.load_hero()
pieces = {}
for tag, path in opt.items():
    pieces[tag] = H.load_pieces(arm, ['carrier'], files={'carrier': path})['carrier']
for o in pieces.values(): o.hide_render = True
TORSO = {g.index for g in body.vertex_groups if g.name in ('Hips', 'Spine', 'Spine01', 'Spine02')}
torso = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in TORSO) > 0.5]


def through(piece):
    dg = bpy.context.evaluated_depsgraph_get()
    b = bmesh.new(); b.from_object(body, dg); b.transform(body.matrix_world); b.normal_update(); b.verts.ensure_lookup_table()
    p = bmesh.new(); p.from_object(piece, dg); p.transform(piece.matrix_world); t = BVHTree.FromBMesh(p); n = 0
    for i in torso:
        v = b.verts[i]
        if t.ray_cast(v.co + v.normal * 1e-4, v.normal, 0.15)[0] is None and t.ray_cast(v.co, -v.normal, 0.05)[0] is not None: n += 1
    b.free(); p.free(); return n


cam = H.setup_render((430, 430), 12) if render else None
out = {}; shots = {t: [] for t in pieces}
for pose in POSES:
    H.set_pose(arm, body, pose); out[pose] = {}
    for tag, o in pieces.items():
        r = H.posed_penetration(o, body); r['pct'] = round(100 * r['inside'] / len(o.data.vertices), 1); r['through'] = through(o)
        out[pose][tag] = r; H.log('POSE', pose, tag, json.dumps(r))
        if render and pose in SHOW:
            o.hide_render = False; lo, hi = H.eval_bounds([o]); centre = (lo + hi) / 2
            for view in ('back', 'q_br', 'q_bl', 'front', 'left'):
                shots[tag].append(H.shot(cam, HERE / 'work' / f'pose_{tag}_{len(shots[tag])}.png', centre, 0.82, view))
            o.hide_render = True
if render:
    for tag, paths in shots.items(): H.sheet(paths, HERE / 'diag' / f'pose_{tag}.jpg', cols=5)
(HERE / 'check_poses.json').write_text(json.dumps(out, indent=1))
