"""Skin a fitted (and decimated) pack or belt on the hero armature, add the socket attach empties, carry it back to the
rest pose and export. Run after fit_pack.py and the pymeshlab decimation (build.sh does both).

Weights (all from the fit pose, hlib 'neutral'):
  * pack body (everything behind the back panel): ONE constant blend, Spine 0.8 / Spine01 0.2 (the two upper spine
    joints of this rig: Hips > Spine02 > Spine01 > Spine), so the bag moves as a rigid body with the rib cage;
  * straps and hip-belt wings (in front of the panel, 3 cm fade): the arm-less torso's weights at that point (torso
    bones only, the neck dropped), smoothed over space (sigma 2.5 cm) so both faces of a strap follow the same bones:
    collarbones over the shoulders and down the chest, Spine/Spine01 at the flanks, Hips/Spine02 on the hip belt;
  * belt: Hips 0.9 / Spine02 0.1 everywhere (rigid).
Sockets: empties named after the CharacterCatalog socket ids, parented to the bone the surface under them follows
(Spine for packs, Hips for the belt), placed on the outside of the fitted piece; local -Y (Blender) = out of the surface,
local +Z = up, which the glTF exporter writes as +Z out, +Y up. A module GLB (BLM_*) dropped at an empty with an
identity local transform sits with its back face on the surface.
Usage: blender.sh skin_pack.py -- <item> obj=<work obj name> out=<file name> [lod=0]"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
import blib as B
import strapfit as SF
import bpy, bmesh, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
H = B.H
A = sys.argv[sys.argv.index('--') + 1:]; ITEM = A[0]; OPT = dict(a.split('=', 1) for a in A[1:] if '=' in a)
OBJ = OPT.get('obj', f'{ITEM}_fit'); OUTF = OPT.get('out', f'BL_{ITEM}.glb'); WSIGMA = float(OPT.get('wsigma', 0.025))
PACK_BLEND = {'Spine': 0.8, 'Spine01': 0.2}
BELT_BLEND = {'Hips': 0.9, 'Spine02': 0.1}
# socket id: (face, u, v). face outer = the pack's outer (+Y) face, left = hero's left (+X), right = -X; u across the
# face (-1..1 of the half width / half depth), v up the pack body (0 bottom .. 1 top)
SOCKETS = {
    'field_backpack': [('pouch', 'right', 0.0, 0.42)],
    'frame_pack': [('pouch', 'outer', 0.0, 0.80), ('frame', 'outer', 0.0, 0.14), ('molle_1', 'left', 0.0, 0.50), ('molle_2', 'right', 0.0, 0.50)],
    'warden_patrol_pack': [('pouch', 'outer', 0.0, 0.88), ('frame', 'outer', 0.0, 0.10), ('molle_1', 'outer', -0.42, 0.50),
                           ('molle_2', 'outer', 0.42, 0.50), ('molle_3', 'left', 0.0, 0.48), ('molle_4', 'right', 0.0, 0.48)],
    # rows about 21 cm apart, so 20 cm pouches do not overlap: outer face two columns at 0.66 / 0.36, the frame pouch
    # under them, a lid pouch on top (pouch_2); right side pouch / molle_5 / molle_6; scabbard down the left side
    # lid pouch lies on the lid's top face; the scabbard's collar (module top, 0.37 of 0.81 m above its pivot) at about
    # shoulder-blade height z 1.40, tip near the back of the knee, leaning back 10 degrees
    'warden_assault_ruck': [('pouch', 'right', 0.0, 0.80), ('pouch_2', 'top', 0.0, 0.5), ('frame', 'outer', 0.0, 0.06),
                            ('molle_1', 'outer', -0.42, 0.66), ('molle_2', 'outer', 0.42, 0.66), ('molle_3', 'outer', -0.42, 0.36),
                            ('molle_4', 'outer', 0.42, 0.36), ('molle_5', 'right', 0.0, 0.50), ('molle_6', 'right', 0.0, 0.20),
                            ('scabbard', 'left', 0.0, None, dict(z=1.40 - 0.37 * 0.8145 * math.cos(math.radians(10)), tilt=10))],
}
# belt: socket id -> angle in degrees round the hip axis (0 = hero's left +X, -90 = front -Y, 180 = right -X); the
# angles are replaced by the belt's own loops when they are found (loop_angles)
BELT_SOCKETS = [('holster', -168.0), ('pouch', 0.0), ('pouch_2', -40.0)]
SNAP = {'pouch_2'}        # the holster goes on the right hip, not on the belt's front-right loop (-141 deg)


def rodin_material(item):
    objs = H.import_glb(B.RODIN / item / 'model.glb'); mat = next(o for o in objs if o.type == 'MESH').data.materials[0]
    mat.use_fake_user = True
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    return mat


def blend_weights(c, region_w, consts, transfer):
    """Per vertex: (1 - region) x constant blend + region x transferred weights (dict bone -> w per vertex)."""
    n = len(c.data.vertices)
    for g in list(c.vertex_groups): c.vertex_groups.remove(g)
    bones = sorted(set(consts) | set(k for t in transfer for k in t))
    G = {b: c.vertex_groups.new(name=b) for b in bones}
    for i in range(n):
        f = float(region_w[i]); acc = {k: (1 - f) * w for k, w in consts.items()}
        for k, w in transfer[i].items(): acc[k] = acc.get(k, 0.0) + f * w
        tot = sum(acc.values())
        for k, w in acc.items():
            if w / tot > 1e-4: G[k].add([i], w / tot, 'REPLACE')
    H.normalise(c)


def transferred(c, tp):
    """Torso weights at each vertex (no neck), smoothed over space."""
    H.clear_groups(c); H.skin_transfer(c, tp, bones=[b for b in H.TORSO if b != 'neck']); H.ensure_weighted(c, 'Spine01')
    names = [g.name for g in c.vertex_groups]; n = len(c.data.vertices)
    col = np.zeros((n, len(names)), np.float32)
    for v in c.data.vertices:
        for g in v.groups: col[v.index, g.group] = g.weight
    P = np.array([tuple(v) for v in H.world_verts(c)], np.float32); new = np.empty_like(col)
    for sl, g in SF.gauss_rows(P, P, WSIGMA, chunk=400): new[sl] = (g @ col) / g.sum(1)[:, None]
    out = []
    for i in range(n):
        row = {names[k]: float(new[i, k]) for k in np.nonzero(new[i] > 1e-3)[0]}
        top = dict(sorted(row.items(), key=lambda kv: -kv[1])[:4]); t = sum(top.values()); out.append({k: w / t for k, w in top.items()})
    return out


def empty_at(name, p, out, arm, bone, up=(0, 0, 1)):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.05
    y = -Vector(out).normalized(); z = Vector(up); z = (z - y * z.dot(y)).normalized(); x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = p
    e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone
    bpy.context.view_layer.update(); e.matrix_world = M; bpy.context.view_layer.update()
    return e


def pack_sockets(c, body_idx, arm):
    """Ray from outside on to the named face. Optional 5th entry: dict(z=<absolute z of the hit>, tilt=<degrees the
    module's up axis leans back, towards +Y>). Face 'top': ray straight down, u across x, v along y (0 = body side);
    the module lies on the lid with its up axis towards the back."""
    bm = bmesh.new(); bm.from_mesh(c.data); bm.transform(c.matrix_world); bvh = BVHTree.FromBMesh(bm); bm.free()
    ws = np.array([tuple(v) for v in H.world_verts(c)]); W = ws[body_idx]
    lo = W.min(0); hi = W.max(0); cx = (lo[0] + hi[0]) / 2; cyp = (lo[1] + hi[1]) / 2; hw = (hi[0] - lo[0]) / 2; hd = (hi[1] - lo[1]) / 2
    out = []
    for spec in SOCKETS[ITEM]:
        sid, face, u, v = spec[:4]; ex = spec[4] if len(spec) > 4 else {}
        z = ex.get('z', lo[2] + v * (hi[2] - lo[2]) if v is not None else 0)
        up = (0, 0, 1)
        if face == 'outer': o, d, n = Vector((cx + u * hw, hi[1] + 0.3, z)), Vector((0, -1, 0)), (0, 1, 0)
        elif face == 'left': o, d, n = Vector((hi[0] + 0.3, cyp + u * hd, z)), Vector((-1, 0, 0)), (1, 0, 0)
        elif face == 'top': o, d, n, up = Vector((cx + u * hw, lo[1] + v * (hi[1] - lo[1]), hi[2] + 0.3)), Vector((0, 0, -1)), (0, 0, 1), (0, 1, 0)
        else: o, d, n = Vector((lo[0] - 0.3, cyp + u * hd, z)), Vector((1, 0, 0)), (-1, 0, 0)
        if 'tilt' in ex:
            t = math.radians(ex['tilt']); up = (0, math.sin(t), math.cos(t))
        hit = bvh.ray_cast(o, d, 1.0)
        if hit[0] is None: B.log('SOCKET MISS', sid); continue
        out.append((sid, hit[0], n, 'Spine', None, up))
    return out


def belt_sockets(c):
    ws = np.array([tuple(v) for v in H.world_verts(c)]); rel = ws[:, :2] - np.array([0, SF.CY])
    th = np.degrees(np.arctan2(rel[:, 1], rel[:, 0])); zt = ws[:, 2].max()
    # the loops stand above the webbing: vertices in the top 1.2 cm, clustered by angle
    top = th[ws[:, 2] > zt - 0.012]; hist, edges = np.histogram(top, bins=72, range=(-180, 180))
    thr = max(3, hist.max() * 0.15); runs = []; k = 0
    while k < 72:
        if hist[k] >= thr:
            j = k
            while j + 1 < 72 and hist[j + 1] >= thr: j += 1
            sel = (top >= edges[k]) & (top < edges[j + 1]); runs.append(float(np.median(top[sel]))); k = j + 1
        else: k += 1
    B.log('BELT LOOPS at deg', [round(r, 1) for r in runs])
    bm = bmesh.new(); bm.from_mesh(c.data); bm.transform(c.matrix_world); bvh = BVHTree.FromBMesh(bm); bm.free()
    zc = (ws[:, 2].min() + zt) / 2; out = []; used = set()
    for sid, ang in BELT_SOCKETS:
        cand = [(abs((r - ang + 180) % 360 - 180), r) for r in runs if r not in used]
        cand = [cr for cr in cand if cr[0] < 40 and sid in SNAP]
        a = ang
        if cand: a = min(cand)[1]; used.add(a)
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        hit = bvh.ray_cast(Vector((0, SF.CY, zc)) + d * 0.5, -d, 0.6)
        if hit[0] is None: B.log('SOCKET MISS', sid); continue
        out.append((sid, hit[0], tuple(d), 'Hips', round(a, 1)))
    return out, runs


E = B.setup('neutral')
arm = E['arm']; FIT = OPT.get('fit', 'fit'); rec = json.loads((B.WORK / f'{ITEM}_{FIT}.json').read_text())
c = H.import_obj(B.WORK / f'{OBJ}.obj', 'BL_' + ITEM); H.merge_splits(c)
zc = rec.get('zc', 1.335); info = dict(item=ITEM, obj=OBJ, file=OUTF, fit=FIT, hull=rec.get('hull', 'armour'))
if ITEM != B.BELT:
    m = SF.strap_mask(c, rec['panel_y'])
    bvh = B.hull_bvh([E['nh']] if rec.get('hull') == 'bare' else [E['nh'], E['carrier'], E['vest']])
    info['clear_before_touchup'] = SF.clearance(c, bvh, np.nonzero(m > 0.02)[0], zc)
    SF.warp(c, bvh, m, zc, rec['gap'] * 0.8, rounds=4, tag='touchup')
    info['clear_after_touchup'] = SF.clearance(c, bvh, np.nonzero(m > 0.02)[0], zc)
H.smooth_shade(c, 60)
c.data.materials.clear(); c.data.materials.append(rodin_material(ITEM))
if ITEM == B.BELT:
    blend_weights(c, np.zeros(len(c.data.vertices)), BELT_BLEND, [{} for _ in c.data.vertices])
    socks, runs = belt_sockets(c); info['belt_loops_deg'] = [round(r, 1) for r in runs]
else:
    m = SF.strap_mask(c, rec['panel_y'])
    tr = transferred(c, E['tp'])
    blend_weights(c, m, PACK_BLEND, tr)
    socks = pack_sockets(c, np.nonzero(m < 0.5)[0], arm)
info['pen_neutral_body'] = H.penetration(c, E['posed'])
info['unpose_max_mm'] = round(H.unpose(c, E['mats']) * 1000, 1)
for o in ('posed', 'tp', 'nh', 'carrier', 'vest'): bpy.data.objects.remove(E[o], do_unlink=True)
H.rest(arm); H.bind(c, arm)
empties = []
for s in socks:
    e = empty_at(s[0], s[1], s[2], arm, s[3], s[5] if len(s) > 5 else (0, 0, 1)); empties.append(e)
    info.setdefault('sockets', {})[s[0]] = dict(bone=s[3], rest_world=[round(x, 4) for x in s[1]], out=[round(x, 3) for x in s[2]],
                                                 **({'angle_deg': s[4]} if len(s) > 4 and s[4] is not None else {}), **({'up': [round(x, 3) for x in s[5]]} if len(s) > 5 else {}))
H.normalise(c)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); c.select_set(True)
for e in empties: e.select_set(True)
bpy.context.view_layer.objects.active = arm
path = B.WORK / 'stage' / OUTF; path.parent.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_format='GLB', export_skins=True, export_animations=False,
                          export_morph=False, export_apply=False, export_image_format='AUTO', export_yup=True)
info['tris'] = H.tris(c); info['verts'] = len(c.data.vertices)
used = {x.group for v in c.data.vertices for x in v.groups if x.weight > 1e-4}; info['weighted_bones'] = sorted(c.vertex_groups[k].name for k in used)
B.log('SKIN', json.dumps(info))
(B.WORK / 'stage' / (OUTF.replace('.glb', '.json'))).write_text(json.dumps(info, indent=1))
