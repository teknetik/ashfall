"""Runtime geometry and maps for one actor from its high mesh (headless Blender, Cycles CPU).

Welded decimation to LOD0 (head and hands protected), a fresh UV layout (the generators ship thousands of islands,
which smear when decimated), selected-to-active bakes of colour, normal, metallic/roughness and position, LOD1 from
LOD0 on the same UVs, and the skin carried over from the rigged mesh by closest surface point.

blender.sh bake.py -- NAME          (hound, gun, blade; inputs and targets in CONFIG below)
Writes build/NAME/{mesh.npz, base.png, normal.png, mr.png, position.npy, bake.json}.
Positions, normals and tangents are glTF (+Y up, +Z forward); tangent w follows Blender's own exporter (+bitangent sign)."""
import bpy, sys, json, bmesh
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parents[1]
M = H.parents[2] / 'meshy/burn-zones-actors-20261122'
sys.path.insert(0, str(H / 'tools'))
from glb import Glb

CONFIG = dict(
    hound=dict(high=H / 'rodin/hound/v2/model.glb', rigged=H / 'rig/hound/v2/rigged_character_glb_rigged_character.glb',
               fit=True, lod=(17600, 5200), head=('Head', 'Jaw'), hand=('Toe',), detail=6600),
    gun=dict(high=M / 'gun/a2/rigged.glb', rigged=M / 'gun/a2/rigged.glb',
             lod=(23000, 7200), head=('Head', 'head'), hand=('Hand', 'mixamorig'), detail=7400),
    blade=dict(high=M / 'blade/a2/rigged.glb', rigged=M / 'blade/a2/rigged.glb',
               lod=(22500, 7200), head=('Head', 'head'), hand=('Hand', 'mixamorig'), detail=6800),
)
args = sys.argv[sys.argv.index('--') + 1:]
if ',' in args[0]:          # several actors in one slot
    import runpy
    for one in args[0].split(','):
        sys.argv = sys.argv[:sys.argv.index('--') + 1] + [one] + args[1:]
        runpy.run_path(str(Path(__file__).resolve()), run_name=one)
    sys.exit(0)
name = args[0]
C = dict(CONFIG[name])
SIZE = 2048
out = H / 'build' / name
out.mkdir(parents=True, exist_ok=True)
for a in args[1:]:
    k, v = a.split('=', 1)
    C[k] = v

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 4
sc.render.threads_mode = 'FIXED'
sc.render.threads = 10


def imported(path, merge):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=merge)
    new = [o for o in bpy.data.objects if o not in before]
    o = max((x for x in new if x.type == 'MESH' and x.data.materials), key=lambda x: len(x.data.vertices))
    o.modifiers.clear()
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
    o.data.transform(mw)
    for x in new:
        if x != o:
            bpy.data.objects.remove(x)
    return o


def coords(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


def active(o, also=None):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    if also:
        also.select_set(True)
    bpy.context.view_layer.objects.active = o


high = imported(C['high'], False)
low = imported(C['high'], True)
rec = dict(name=name, high=str(C['high']), high_tris=sum(len(p.vertices) - 2 for p in high.data.polygons))
if C.get('fit'):
    # the same fit hound_prep.py gave the mesh that was sent to the rig
    co = coords(high.data)
    lo, hi = co.min(0), co.max(0)
    L = hi[1] - lo[1]
    band = np.abs(co[:, 1] - (lo[1] + .36 * L)) < .02 * L
    k = .80 / (co[band, 2].max() - lo[2])
    fit = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    high.data.transform(fit)
    low.data.transform(fit)
    rec['fit_scale'] = float(k)

# the rig's skin, as arrays in Blender axes
g = Glb(C['rigged'])
j = g.j
node = next(n for n in j['nodes'] if 'mesh' in n and 'skin' in n)
pr = j['meshes'][node['mesh']]['primitives'][0]['attributes']
sP = g.acc(pr['POSITION']).astype(float)[:, [0, 2, 1]] * [1, -1, 1]
sI = g.acc(j['meshes'][node['mesh']]['primitives'][0]['indices']).reshape(-1, 3).astype(int)
sJ = np.hstack([g.acc(pr[a]) for a in ('JOINTS_0', 'JOINTS_1') if a in pr]).astype(int)
sW = np.hstack([g.acc(pr[a]) for a in ('WEIGHTS_0', 'WEIGHTS_1') if a in pr]).astype(float)
joints = [j['nodes'][i]['name'] for i in j['skins'][node['skin']]['joints']]
tree = BVHTree.FromPolygons([tuple(p) for p in sP], [tuple(t) for t in sI])
dense = np.zeros((len(sP), len(joints)), np.float32)
for c in range(sJ.shape[1]):
    np.add.at(dense, (np.arange(len(sP)), sJ[:, c]), sW[:, c])


def skin_of(points):
    W = np.zeros((len(points), len(joints)), np.float32)
    worst = 0
    for i, p in enumerate(points):
        loc, _, f, d = tree.find_nearest(Vector(p))
        a, b, c = (sP[k] for k in sI[f])
        v0, v1, v2 = b - a, c - a, np.array(loc) - a
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01
        if den < 1e-18:
            w = np.full(3, 1 / 3)
        else:
            v = (d11 * d20 - d01 * d21) / den
            u = (d00 * d21 - d01 * d20) / den
            w = np.clip([1 - v - u, v, u], 0, 1)
            w /= w.sum()
        W[i] = w @ dense[sI[f]]
        worst = max(worst, d)
    return W, worst


me = low.data
active(low)
try:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception:
    pass
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
bm.to_mesh(me); bm.free()
W, worst = skin_of(coords(me))
rec['skin_transfer_worst_m'] = worst
# Blender's weighted collapse empties the unprotected region before it touches the protected one (88 % of the
# triangles ended on heads and hands), so each region is taken down to its own budget in turn.
mask = np.zeros(len(W))
for i, n in enumerate(joints):
    if any(h in n for h in (*C['head'], *C['hand'])):
        mask += W[:, i]
mask = mask > .5
kept, other = low.vertex_groups.new(name='detail'), low.vertex_groups.new(name='rest')
kept.add(np.where(mask)[0].tolist(), 1., 'REPLACE')
other.add(np.where(~mask)[0].tolist(), 1., 'REPLACE')


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimate(o, target, keep=None):
    active(o)
    m = o.modifiers.new('d', 'DECIMATE')
    m.ratio = target / tris(o)
    m.use_collapse_triangulate = True
    if keep:                 # collapse only outside this vertex group
        m.vertex_group = keep
        m.vertex_group_factor = 1000
        m.invert_vertex_group = True
    bpy.ops.object.modifier_apply(modifier='d')
    for p in o.data.polygons:
        p.use_smooth = True


fine = np.array([mask[list(p.vertices)].all() for p in me.polygons]).sum()
decimate(low, int(fine) + C['lod'][0] - C['detail'], 'detail')
decimate(low, C['lod'][0], 'rest')
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me); bm.free()
while me.uv_layers:
    me.uv_layers.remove(me.uv_layers[0])
me.uv_layers.new(name='UVMap')
active(low)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=np.radians(72), island_margin=.0015, area_weight=.2, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
# the head carries what is looked at: a little over twice the texel density of the body
bpy.ops.object.mode_set(mode='OBJECT')
uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', vi)
co = coords(me)
W, _ = skin_of(co)
hw = np.zeros(len(co))
for i, n in enumerate(joints):
    if any(h in n for h in C['head']):
        hw += W[:, i]
I = vi.reshape(-1, 3)
L = uv.reshape(-1, 3, 2)
key = {}
par = list(range(len(I)))


def find(a):
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a


for f in range(len(I)):
    for c in range(3):
        k = (I[f, c], round(L[f, c, 0], 6), round(L[f, c, 1], 6))
        if k in key:
            par[find(f)] = find(key[k])
        else:
            key[k] = f
isl = np.array([find(f) for f in range(len(I))])
for r in np.unique(isl):
    fs = isl == r
    if hw[I[fs]].mean() > .5:
        mid = L[fs].reshape(-1, 2).mean(0)
        L[fs] = mid + (L[fs] - mid) * 1.7
rec['uv_islands'] = int(len(np.unique(isl)))
me.uv_layers[0].data.foreach_set('uv', L.ravel())
active(low)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, margin=.002, scale=True)
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------------ bakes
mat = high.data.materials[0]
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
if C.get('maps'):
    mm = Glb(C['maps']).maps()
    tmp = {}
    for k, b in mm.items():
        p = out / f'src_{k}.{"png" if b[:4] == bytes([137, 80, 78, 71]) else "jpg"}'
        p.write_bytes(b)
        tmp[k] = bpy.data.images.load(str(p))
    role = {}
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE':
            for l in n.outputs[0].links:
                t = l.to_node.type
                role[n] = 'normal' if t == 'NORMAL_MAP' else 'mr' if t in ('SEPARATE_COLOR', 'SEPRGB') else 'base'
    for n, r in role.items():
        n.image = tmp[r]
        n.image.colorspace_settings.name = 'sRGB' if r == 'base' else 'Non-Color'
src_of = {}
for s in ('Base Color', 'Roughness', 'Metallic'):
    ls = bsdf.inputs[s].links
    src_of[s] = ls[0].from_socket if ls else None
output = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
em = nt.nodes.new('ShaderNodeEmission')

tm = bpy.data.materials.new('target')
tm.use_nodes = True
tn = tm.node_tree.nodes.new('ShaderNodeTexImage')
tm.node_tree.nodes.active = tn
me.materials.clear()
me.materials.append(tm)
bk = sc.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = .006
bk.max_ray_distance = .02
bk.margin = 10
bk.margin_type = 'EXTEND'
bk.normal_space = 'TANGENT'


def bake(label, kind, link=None, srgb=False, flt=False, path=None):
    im = bpy.data.images.new(label, SIZE, SIZE, alpha=False, float_buffer=flt)
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    tn.image = im
    if link is not None:
        nt.links.new(link, em.inputs[0])
        nt.links.new(em.outputs[0], output.inputs['Surface'])
    else:
        nt.links.new(bsdf.outputs[0], output.inputs['Surface'])
    active(low, high)
    bpy.ops.object.bake(type=kind)
    if path and str(path).endswith('.png'):
        im.filepath_raw = str(path)
        im.file_format = 'PNG'
        im.save()
    elif path:
        a = np.empty(SIZE * SIZE * 4, np.float32)
        im.pixels.foreach_get(a)
        np.save(path, a.reshape(SIZE, SIZE, 4)[::-1, :, :3])


bake('base', 'EMIT', src_of['Base Color'], srgb=True, path=out / 'base.png')
bake('normal', 'NORMAL', path=out / 'normal.png')
comb = nt.nodes.new('ShaderNodeCombineColor')
for s, i in (('Roughness', 1), ('Metallic', 2)):
    if src_of[s]:
        nt.links.new(src_of[s], comb.inputs[i])
    else:
        comb.inputs[i].default_value = bsdf.inputs[s].default_value
bake('mr', 'EMIT', comb.outputs[0], path=out / 'mr.png')
geo = nt.nodes.new('ShaderNodeNewGeometry')
bake('position', 'EMIT', geo.outputs['Position'], flt=True, path=out / 'position.npy')

# ------------------------------------------------------------------ arrays
lod1 = low.copy()
lod1.data = low.data.copy()
bpy.context.collection.objects.link(lod1)
decimate(lod1, C['lod'][1])


def arrays(o):
    m = o.data
    m.calc_tangents(uvmap=m.uv_layers[0].name)
    n = len(m.loops)
    v = np.empty(n, np.int64); m.loops.foreach_get('vertex_index', v)
    N = np.array([c.vector for c in m.corner_normals])
    T = np.empty(n * 3); m.loops.foreach_get('tangent', T); T = T.reshape(-1, 3)
    S = np.empty(n); m.loops.foreach_get('bitangent_sign', S)
    U = np.empty(n * 2); m.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 2)
    P = coords(m)
    key = np.hstack([v[:, None].astype(float), np.round(U, 6), np.round(N, 3), S[:, None]])
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    swap = lambda a: a[:, [0, 2, 1]] * [1, 1, -1]
    W, d = skin_of(P)
    J = np.argsort(-W, 1)[:, :4]
    W4 = np.take_along_axis(W, J, 1)
    W4 /= W4.sum(1, keepdims=True) + 1e-12
    uvs = U[first].copy(); uvs[:, 1] = 1 - uvs[:, 1]
    r = dict(P=swap(P[v[first]]).astype(np.float32), N=swap(N[first]).astype(np.float32),
             T=np.hstack([swap(T[first]), np.where(S[first] >= 0, 1., -1.)[:, None]]).astype(np.float32),
             UV=uvs.astype(np.float32), J=J[v[first]].astype(np.int64), W=W4[v[first]].astype(np.float32),
             I=inv.ravel().reshape(-1, 3).astype(np.uint32))
    return r


d = {}
for tag, o in (('l0', low), ('l1', lod1)):
    a = arrays(o)
    for k, v in a.items():
        d[f'{tag}_{k}'] = v
    rec[f'{tag}_tris'] = len(a['I']); rec[f'{tag}_verts'] = len(a['P'])
d['joints'] = np.array(joints)
np.savez(out / 'mesh.npz', **d)
(out / 'bake.json').write_text(json.dumps(rec, indent=1) + '\n')
print('BAKE OK', json.dumps(rec))
