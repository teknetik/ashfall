# phase3/art/common.py: what the vest and armourfix families share (armour crafting phase 3, 23 Nov 2026).
#
# These two families replace greybox stand-ins that the bench job was already played and tested on (192/192 and 60/60
# natively on batch-sh-armour24). So the art is a DROP-IN: every node, its pose in the family, every helper empty
# (__clear, __grab, __mark_*, __path_*_NN, __zone_*) and every param are taken from the greybox parts.json
# (phase3/data/<family>.parts.json, the "grey" blocks) and only the mesh is new. Geometry is authored in each part's own
# frame in UNITY terms (x right, y up, z forward) through ub(), which turns a Unity point into Blender's:
#
#   glTF export (export_yup) then glTFast give  Unity (x, y, z) = (-X, Z, -Y)   (fixtures/src/probe_bench.py)
#   so                                          Blender (X, Y, Z) = (-x, -z, y)
#
# Helper empties are given their Unity pose exactly (rotation and scale too, by the change of basis C^-1 M_u C), so a
# mark faces where the greybox mark faced and has the same pick size.
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
KIT = os.path.join(REPO, 'art', 'steady_hands_bench_20261120', 'kit')
if KIT not in sys.path:
    sys.path.insert(0, KIT)
from family import Family, G, MT, CT, RG, BK     # noqa: E402
import bpy                                       # noqa: E402
from mathutils import Vector, Matrix, Quaternion  # noqa: E402

MM = 0.001
DATA = os.path.join(HERE, '..', 'data')
C = Matrix(((-1, 0, 0), (0, 0, 1), (0, -1, 0)))       # Blender -> Unity
CI = C.transposed()                                    # Unity -> Blender


def ub(x, y=None, z=None):
    """A Unity-frame point or direction as a Blender vector."""
    if y is None:
        x, y, z = x
    return Vector((-x, -z, y))


UX, UY, UZ = ub(1, 0, 0), ub(0, 1, 0), ub(0, 0, 1)    # UX x UZ = UY: a right-handed frame for prisms (outline in x,z; depth y)


def flat(name, outline_xz, y0, y1, mat, cx=0.0, cz=0.0):
    """A flat Unity-frame prism: outline [(x, z)] about (cx, cz), from height y0 to y1."""
    return G.prism(name, outline_xz, y1 - y0, ub(cx, 0, cz), UX, UZ, UY, mat, w0=y0)


def ucyl(name, p0, p1, r, segs=16, mat=None, r1=None, chamfer=0.0):
    return G.cyl(name, ub(*p0), ub(*p1), r, segs, mat, r1=r1, chamfer=chamfer)


def ubox(name, centre, size, mat=None, bevel=0.0):
    o = G.box(name, ub(*centre), (size[0], size[2], size[1]), None, mat)
    if bevel:
        G.bevel(o, bevel, 1, 30, clamp=False)
    return o


def ulathe(name, prof, segs, origin, axis, mat=None, ref=None):
    """Revolve [(s, r)] about a Unity axis from a Unity origin."""
    a = ub(*axis)
    rf = ub(*ref) if ref is not None else (UX if abs(a.dot(UX)) < 0.9 else UZ)
    return G.lathe(name, [(prof, False)], segs, ub(*origin), a, rf, mat)


# ---------------------------------------------------------------------- the greybox record
def grey_file(family):
    return json.load(open(os.path.join(DATA, family + '.parts.json')))


def grey_entries():
    out = {}
    for fam in ('vest', 'armourfix'):
        for e in grey_file(fam)['parts']:
            out[e['id']] = e
    return out


def _euler_unity(e):
    """Quaternion.Euler(x, y, z) in Unity: z, then x, then y (about fixed axes), as a 3x3 in Unity space."""
    x, y, z = (math.radians(v) for v in e)
    # Unity's quaternion and matrix arithmetic is numerically the textbook one (Euler(0,90,0) * forward = right,
    # Euler(90,0,0) * forward = down), so the same matrices serve; only the meaning of the axes differs.
    Rx = Matrix.Rotation(x, 3, 'X'); Ry = Matrix.Rotation(y, 3, 'Y'); Rz = Matrix.Rotation(z, 3, 'Z')
    return Ry @ Rx @ Rz


def _look_unity(d):
    """Quaternion.LookRotation(d, up) as GreyboxSource uses it: up is +z when d is nearly vertical."""
    f = Vector(d).normalized()
    up = Vector((0, 0, 1)) if abs(f.y) > .9 else Vector((0, 1, 0))
    # Unity: x = normalize(cross(up, f)) with Unity's (left-handed) cross, which is the same formula on components
    x = Vector((up.y * f.z - up.z * f.y, up.z * f.x - up.x * f.z, up.x * f.y - up.y * f.x)).normalized()
    y = Vector((f.y * x.z - f.z * x.y, f.z * x.x - f.x * x.z, f.x * x.y - f.y * x.x))
    return Matrix((x, y, f)).transposed()


def pose_u(e, E):
    """The part's pose in the family (Unity): 4x4, the greybox PoseOf."""
    g = e['grey']
    L = Matrix.Translation(Vector(g['pos'])) @ _euler_unity(g['rot']).to_4x4()
    p = e.get('parent')
    return pose_u(E[p], E) @ L if p and p in E else L


def to_b(Mu):
    """A Unity-space 4x4 (rotation, scale, translation) as a Blender-space 4x4."""
    C4 = C.to_4x4(); CI4 = CI.to_4x4()
    return CI4 @ Mu @ C4


def trs_u(pos, R3=None, scale=None):
    M = Matrix.Translation(Vector(pos)) @ (R3 or Matrix.Identity(3)).to_4x4()
    if scale is not None:
        s = scale if hasattr(scale, '__len__') else (scale, scale, scale)
        M = M @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    return M


# ---------------------------------------------------------------------- registering a part
KIT_KIND = {'part': 'part', 'fastener': 'fastener', 'fixture': 'fixture', 'tool': 'tool', 'consumable': 'consumable'}


def place(o, family, e, E):
    """Give a mesh built in its own (Unity-frame-authored) space its greybox node pose, register it with the kit and
    make every helper the greybox had, at the greybox's exact Unity pose."""
    g = e['grey']
    Pu = pose_u(e, E)
    o.matrix_world = to_b(Pu)
    bpy.context.view_layer.update()
    pid = e['id'].split('.', 1)[1]
    parent = e.get('parent')
    has_clear = 'clear' in g
    kw = dict(kind=KIT_KIND[e['kind']], parent=parent.split('.', 1)[1] if parent else None, material=e['material'],
              mass=e['mass'], item=e.get('item'), symmetry=e['seat'].get('symmetry', 1), tol_mm=e['seat'].get('tol_mm', 5),
              tol_deg=e['seat'].get('tol_deg', 20), loose=not parent, fixed=bool(parent) and not has_clear)
    if e['kind'] == 'fastener':
        # the kit wants a fastener block; the greybox has none (so the bench's bit is ""), and the final parts.json is
        # written from the greybox entry, so this block is only for the kit's own validation
        CT.fastener(o, family, pid, e['label'], bit='pin', turns=1, holds=[], **kw)
    else:
        CT.part(o, family, pid, e['label'], **kw)
    node = o.name
    assert node == e['node'], (node, e['node'])
    Mb = o.matrix_world.copy()

    def child(name, Lu, kind='PLAIN_AXES', size=0.004):
        return CT._empty(name, Mb @ to_b(Lu), kind, size)
    if has_clear:
        par = pose_u(E[parent], E) if parent and parent in E else Matrix.Identity(4)
        Mc = Matrix.Translation(Pu.to_translation() + par.to_3x3() @ Vector(g['clear'])) @ Pu.to_3x3().to_4x4()
        CT._empty(node + '__clear', to_b(Mc), 'ARROWS', 0.012)
    if 'grab' in g:
        child(node + '__grab', trs_u(g['grab']), 'SPHERE', 0.003)
    if 'tip' in g:
        t = g['tip']
        child(node + '__tip', trs_u(t[:3], _look_unity(t[3:6])), 'SINGLE_ARROW', 0.01)
    for mid, m in g.get('marks', {}).items():
        child('%s__mark_%s' % (node, mid), trs_u(m[:3], _look_unity(m[3:6]), m[6]), 'SPHERE', 1.0)
    for pid_, pts in g.get('paths', {}).items():
        for i, p in enumerate(pts):
            child('%s__path_%s_%02d' % (node, pid_, i), trs_u(p), 'PLAIN_AXES', 0.002)
    for zid, z in g.get('zones', {}).items():
        zr = g.get('zone_rot', {}).get(zid)
        R = _euler_unity(zr) if zr else Matrix.Identity(3)
        child('%s__zone_%s' % (node, zid), trs_u(z[:3], R, [abs(v) * .5 for v in z[3:6]]), 'CUBE', 1.0)
    return o


def finish_part(o, bevel=None, angle=40):
    if bevel:
        G.bevel(o, bevel, 1, 30, clamp=False)
    G.shade(o, angle, weighted=True)
    return o


# ---------------------------------------------------------------------- the final parts.json
def write_parts(F, family):
    """Replace the kit's parts.json by the greybox entries (same semantics the bench was tested on) with the art's
    numbers added: tris, size_mm, the helper empties by node, seat.clear by name. The kit's own file is kept as
    parts.kit.json. Params are the greybox's verbatim (with their grey motion: the art has no rig)."""
    out = F.out
    kit = json.load(open(os.path.join(out, 'parts.json')))
    json.dump(kit, open(os.path.join(out, 'parts.kit.json'), 'w'), indent=1)
    kp = {p['id']: p for p in kit['parts']}
    gf = grey_file(family)
    parts = []
    for e in gf['parts']:
        n = {k: v for k, v in e.items() if k != 'grey'}
        k = kp[e['id']]
        n['tris'] = k['tris']; n['size_mm'] = k['size_mm']
        seat = dict(e.get('seat', {}))
        if 'clear' in e['grey']:
            seat = {'clear': e['node'] + '__clear', **seat}
        n['seat'] = seat
        for f in ('grab', 'paths', 'marks', 'zones'):
            if f in k:
                n[f] = k[f]
        parts.append(n)
    pj = {'family': family, 'glb': family + '.glb', 'greybox': False, 'blender': kit['blender'], 'generated': kit['generated'],
          'unit_scale_m': 1.0, 'source': 'art/armour_crafting_20261122/phase3/art/%s/build.py' % family,
          'from_greybox': 'art/armour_crafting_20261122/phase3/data/%s.parts.json' % family,
          'parts': parts, 'params': gf.get('params', [])}
    for k_ in ('absent_at_start',):
        if gf.get(k_):
            pj[k_] = gf[k_]
    json.dump(pj, open(os.path.join(out, 'parts.json'), 'w'), indent=1)
    F.log('parts.json rewritten from the greybox record: %d parts, %d params' % (len(parts), len(pj['params'])))
    return pj
