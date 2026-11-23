"""Looks at a Meshy result before anything is built on it.
blender.sh inspect_source.py -- MODEL.glb OUT_PREFIX [size_m] [axis: h|l]"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio

src, out, size, axis = (sys.argv[sys.argv.index('--') + 1:] + [None] * 4)[:4]
studio.reset()
bpy.ops.import_scene.gltf(filepath=src, merge_vertices=True)
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and len(o.data.vertices) > 100]
pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
d = hi - lo
k = float(size or 1.8) / (max(d.x, d.y) if axis == 'l' else d.z)
root = bpy.data.objects.new('root', None)
bpy.context.collection.objects.link(root)
for o in bpy.data.objects:
    if o != root and not o.parent:
        o.parent = root
root.scale = (k, k, k)
root.location = (-(lo.x + hi.x) / 2 * k, -(lo.y + hi.y) / 2 * k, -lo.z * k)
info = dict(lo=list(lo), hi=list(hi), scale=k, size=list(d * k), meshes=[])
for o in meshes:
    me = o.data
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    seen, parts = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        st, n = [v], 0
        seen.add(v.index)
        while st:
            x = st.pop(); n += 1
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index); st.append(y)
        parts.append(n)
    info['meshes'].append(dict(name=o.name, tris=sum(len(p.vertices) - 2 for p in me.polygons), verts=len(me.vertices),
                               open_edges=sum(e.is_boundary for e in bm.edges), parts=len(parts), largest=sorted(parts)[-4:]))
    bm.free()
info['images'] = [(i.name, tuple(i.size)) for i in bpy.data.images if i.size[0]]
Path(out + '.json').write_text(json.dumps(info, indent=1))
print('INFO', json.dumps(info))
long_ = axis == 'l'
studio.studio(marker=(-1.2, .5), cards=(1.0, .5) if not long_ else None)
mid = Vector((0, 0, d.z * k / 2))
dist = 2.6 if long_ else 3.9
for i, (n, v) in enumerate((('front', (0, -1, .12)), ('back', (0, 1, .12)), ('side', (1, 0, .12)), ('q', (.8, -1, .35)),
                             ('side2', (-1, 0, .12)), ('top', (.01, -.01, 1)), ('under', (.5, -.75, .03)))):
    if not long_ and n in ('top', 'under', 'side2'):
        continue
    studio.look(mid + Vector(v).normalized() * dist, mid, 55)
    studio.shot(f'{out}_{n}.png', 520, 520)
if not long_:
    t = Vector((0, 0, d.z * k * .9))
    studio.look(t + Vector((.35, -1, .05)).normalized() * 1.15, t, 70)
    studio.shot(f'{out}_face.png', 520, 520)
