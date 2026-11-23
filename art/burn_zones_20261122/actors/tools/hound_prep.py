"""Rodin hound -> the untextured mesh that goes to the auto-rig (the maps come back in from build/src).
Welded by position, 60k triangles, UVs kept, +Y up / +Z forward in glTF, feet on the ground, 0.80 m at the withers.
blender.sh hound_prep.py -- rodin.glb out.glb"""
import bpy, sys, bmesh, json
import numpy as np
from mathutils import Matrix
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src, merge_vertices=True)
o = max((x for x in bpy.data.objects if x.type == 'MESH'), key=lambda x: len(x.data.vertices))
o.data.transform(o.matrix_world)
o.parent = None
o.matrix_world = Matrix.Identity(4)
for x in list(bpy.data.objects):
    if x != o:
        bpy.data.objects.remove(x)
try:
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception as e:
    print('normals', e)
bm = bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.to_mesh(o.data)
print('WELD open edges', sum(e.is_boundary for e in bm.edges), 'non-manifold', sum(not e.is_manifold for e in bm.edges), 'of', len(bm.edges))
bm.free()
co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
lo, hi = co.min(0), co.max(0)
L = hi[1] - lo[1]
band = np.abs(co[:, 1] - (lo[1] + .36 * L)) < .02 * L
withers = co[band, 2].max() - lo[2]
k = .80 / withers
o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 60000 / sum(len(p.vertices) - 2 for p in o.data.polygons); d.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='d')
for p in o.data.polygons:
    p.use_smooth = True
o.data.materials.clear()
o.name = o.data.name = 'hound'
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_materials='NONE')
print('PREP', json.dumps(dict(scale=float(k), length=float(L * k), height=float((hi[2] - lo[2]) * k), width=float((hi[0] - lo[0]) * k),
                              tris=sum(len(p.vertices) - 2 for p in o.data.polygons))))
