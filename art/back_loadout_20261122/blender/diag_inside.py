"""Where are a piece's vertices inside the body? Per pose: inside vertices grouped by the body bone that owns the
nearest skin point (largest weight of the nearest body vertex) and by the piece's own dominant bone (pack body = Spine,
straps = collarbones/Spine01, hip belt = Hips/Spine02), with counts, deepest mm and the z range.
Usage: blender.sh diag_inside.py -- file1.glb,file2.glb poses=neutral,idle:0,clip:aim_95:50 -> work/diag_inside.json"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import gear as G
import bpy, bmesh, json
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
H = B.H
A = sys.argv[sys.argv.index('--') + 1:]; FILES = A[0].split(','); OPT = dict(a.split('=', 1) for a in A[1:] if '=' in a)
POSES = OPT.get('poses', 'neutral,idle:0,clip:aim_95:50,clip:rifle_573:50').split(',')
arm, body = H.load_hero()
pieces = {f: G.load_piece(arm, B.OUT / f)[0] for f in FILES}
bnames = {g.index: g.name for g in body.vertex_groups}
own = {}
for f, p in pieces.items():
    nm = {g.index: g.name for g in p.vertex_groups}
    own[f] = [max(v.groups, key=lambda g: g.weight) for v in p.data.vertices]
    own[f] = [nm[g.group] for g in own[f]]
out = {}
for pose in POSES:
    H.set_pose(arm, body, pose); dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new(); bm.from_object(body, dg); bm.transform(body.matrix_world); bm.normal_update(); bvh = BVHTree.FromBMesh(bm)
    bw = H.eval_world_verts(body); kd = KDTree(len(bw))
    for i, w in enumerate(bw): kd.insert(w, i)
    kd.balance()
    for f, p in pieces.items():
        rows = {}
        for i, w in enumerate(H.eval_world_verts(p)):
            hit = bvh.find_nearest(w, 0.1)
            if hit[0] is None: continue
            s = (w - hit[0]).dot(hit[1])
            if s >= 0: continue
            bi = kd.find(hit[0])[1]; v = body.data.vertices[bi]
            bb = bnames[max(v.groups, key=lambda g: g.weight).group] if v.groups else '?'
            k = f'{own[f][i]} -> {bb}'; r = rows.setdefault(k, [0, 0.0, 9, -9])
            r[0] += 1; r[1] = min(r[1], s); r[2] = min(r[2], w.z); r[3] = max(r[3], w.z)
        rows = {k: dict(n=v[0], worst_mm=round(v[1] * 1000, 1), z=[round(v[2], 2), round(v[3], 2)]) for k, v in sorted(rows.items(), key=lambda kv: -kv[1][0])}
        out.setdefault(f, {})[pose] = rows
        B.log('DIAG', f, pose, json.dumps(dict(list(rows.items())[:8])))
    bm.free()
(B.WORK / 'diag_inside.json').write_text(json.dumps(out, indent=1))
