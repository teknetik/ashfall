"""Which bones own the upper-arm skin of a rig? blender.sh weights_probe.py -- rigged.glb"""
import bpy, sys, collections
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--') + 1], merge_vertices=True, bone_heuristic='BLENDER')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
H = lambda n: np.array(arm.matrix_world @ arm.data.bones[n].head_local)
for b in arm.data.bones:
    if 'Bone' in b.name or 'Shoulder' in b.name or b.name.endswith('Arm'):
        print('BONE', b.name, '<', b.parent.name if b.parent else None, np.round(H(b.name), 3), [c.name for c in b.children])
co = np.array([tuple(me.matrix_world @ v.co) for v in me.data.vertices]); names = [g.name for g in me.vertex_groups]
for side in ('Left', 'Right'):
    a, b = H(side + 'Arm'), H(side + 'ForeArm'); d = b - a; L = np.linalg.norm(d); d /= L
    t = (co - a) @ d; r = np.linalg.norm(co - a - t[:, None] * d, axis=1)
    for lo, hi in ((0, .3), (.3, .6), (.6, .9)):
        ids = np.nonzero((t >= lo * L) & (t < hi * L) & (r < .13))[0]; c = collections.Counter()
        for i in ids:
            for g in me.data.vertices[i].groups: c[names[g.group]] += g.weight
        s = sum(c.values()) or 1
        print('WEIGHTS', side, lo, hi, len(ids), [(k, round(v / s, 2)) for k, v in c.most_common(6)])
