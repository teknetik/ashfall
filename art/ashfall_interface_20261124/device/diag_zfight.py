"""QA helper: list where loose parts of the exported LOD0 have coplanar overlapping faces facing the same way
(z-fighting), in device millimetres (Blender frame: X ulnar, Y toward the elbow, Z dorsal).

Run: blender.sh /abs/path/diag_zfight.py [-- file.glb]
"""
import os
import sys
from collections import Counter

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bl_common as C  # noqa: E402

args = C.script_args()
path = args[0] if args else os.path.join(HERE, "AnchorDevice_LOD0.glb")
C.reset_scene()
new = C.import_glb(path)
ob = next(o for o in new if o.type == "MESH" and o.name.startswith("AnchorDeviceBody"))
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.transform(ob.matrix_world)
bm.faces.ensure_lookup_table()
# islands
part = {}
pid = 0
for f in bm.faces:
    if f in part:
        continue
    stack = [f]
    part[f] = pid
    while stack:
        g = stack.pop()
        for e in g.edges:
            for h in e.link_faces:
                if h not in part:
                    part[h] = pid
                    stack.append(h)
    pid += 1
tree = BVHTree.FromBMesh(bm)
eps = 2e-5
hits = Counter()
for f in bm.faces:
    c = f.calc_center_median()
    for loc, hn, idx, _ in tree.find_nearest_range(c, eps):
        g = bm.faces[idx]
        if part[g] == part[f] or f.normal.dot(hn) < 0.999:
            continue
        off = c - loc
        if (off - off.dot(hn) * hn).length < eps * 0.01:
            key = tuple(round(v * 1000, 0) for v in c)
            hits[(key, tuple(round(v, 2) for v in f.normal))] += 1
print("parts", pid, "z-fight faces", sum(hits.values()))
for (c, n), k in sorted(hits.items()):
    print("at mm", c, "normal", n, "x", k)
print("RESULT ok")
