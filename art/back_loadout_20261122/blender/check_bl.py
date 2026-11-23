"""Check the BL_*.glb files: file facts against colonist.glb (joints, names, inverse bind matrices, influences, weights,
sockets) and, per pose, penetration of each piece into the deformed body, into the Warden plate carrier and the Field
Vest as worn, plus how far each socket empty drifts off the skinned surface.
Penetration measures (hlib.posed_penetration, nearest-surface sign): vertices inside / deeper than 3 mm / deepest mm.
'under' = piece vertices within 6 cm of the body that have carrier (or vest) cloth further out along the line from the
body to them, i.e. strap or pack trapped between body and armour.
Usage: blender.sh check_bl.py -- [items] [poses=...]   -> check.json (exit 1 if a hard check fails)"""
import sys; sys.path.insert(0, '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/blender')
sys.path.insert(0, '/home/teknetik/code/ao2/art/hero_base_20261120/armour')
import blib as B
import gear as G
import bpy, bmesh, json, hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from glbinfo import Glb
H = B.H
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict(a.split('=', 1) for a in A if '=' in a); ITEMS = [a for a in A if '=' not in a] or (B.PACKS + [B.BELT])
POSES = OPT.get('poses', 'rest,neutral,idle:0,idle:50,walk:25,walk:75,run:25,run:75,clip:aim_95:50,clip:rifle_573:50').split(',')
COL = B.Path('/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Art/Imported/Meshy/colonist.glb')
SOCK = {'field_backpack': ['pouch'], 'frame_pack': ['pouch', 'frame', 'molle_1', 'molle_2'],
        'warden_patrol_pack': ['pouch', 'frame', 'molle_1', 'molle_2', 'molle_3', 'molle_4'],
        'warden_assault_ruck': ['pouch', 'pouch_2', 'frame'] + [f'molle_{i}' for i in range(1, 7)] + ['scabbard'],
        'webbing_belt': ['holster', 'pouch', 'pouch_2']}
BUDGET = {'webbing_belt': (6000, 8000)}
ref = Glb(str(COL)); rn, ribm = ref.skin()
out = {'body': {'colonist_glb': str(COL), 'sha256': hashlib.sha256(open(COL, 'rb').read()).hexdigest(), 'joints': len(rn)},
       'armour': {'carrier': str(B.CARRIER), 'vest': str(B.VEST)}, 'pieces': {}}
ok = True
VARS = [(it, v) for it in ITEMS for v in ('', '_bare') if (B.OUT / f'BL_{it}{v}.glb').exists()]
for it, var in VARS:
    for suf in (var, var + '_LOD1'):
        p = B.OUT / f'BL_{it}{suf}.glb'; g = Glb(str(p)); s = g.summary(); s.pop('material_json', None)
        names, ibm = g.skin(); d = max(abs(a - b) for ma, mb in zip(ibm, ribm) for a, b in zip(ma, mb)) if len(ibm) == len(ribm) else 9
        nodes = [n.get('name') for n in g.j['nodes']]
        sock = {sid: (sid in nodes) for sid in SOCK[it]}
        par = {}
        for k, n in enumerate(g.j['nodes']):
            for ch in n.get('children', []):
                if g.j['nodes'][ch].get('name') in SOCK[it]: par[g.j['nodes'][ch]['name']] = n.get('name')
        mats = g.j.get('materials', [])
        lo_b, hi_b = BUDGET.get(it, (15000, 25000))
        tri_ok = (lo_b <= s['triangles'] <= hi_b) if not suf.endswith('LOD1') else True
        c = dict(file=p.name, bytes=s['bytes'], joints=len(names), joint_names_equal=names == rn, ibm_max_diff=d, triangles=s['triangles'],
                 vertices=s['vertices'], max_influences=s['max_influences'], unweighted=s['unweighted'], not_normalised=s['not_normalised'],
                 weighted_bones=s['weighted_bones'], animations=s['animations'], sockets_present=sock, socket_parent_joint=par,
                 metallicFactor=[m.get('pbrMetallicRoughness', {}).get('metallicFactor', 1.0) for m in mats],
                 images=[(i['name'], i['mime'], i['w'], i['h'], i['bytes']) for i in s['images']], triangles_in_budget=tri_ok)
        hard = [c['joint_names_equal'], d < 1e-4, c['max_influences'] <= 4, c['unweighted'] == 0, c['not_normalised'] == 0,
                c['animations'] == 0, all(sock.values()), tri_ok]
        c['pass'] = all(hard); ok &= c['pass']; out['pieces'][f'{it}{suf}'] = c
        B.log('FILE', it + suf, 'PASS' if c['pass'] else 'FAIL', json.dumps({k: c[k] for k in ('triangles', 'ibm_max_diff', 'max_influences', 'unweighted', 'sockets_present', 'socket_parent_joint')}))

arm, body = H.load_hero()
car = B.load_armour(arm, B.CARRIER); vest = B.load_armour(arm, B.VEST)
got = {it + v: G.load_piece(arm, B.OUT / f'BL_{it}{v}.glb') for it, v in VARS}


def bvh_of(o):
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world); bm.normal_update()
    t = BVHTree.FromBMesh(bm); bm.free(); return t


def under(piece, bb, ab):
    n = 0
    for w in H.eval_world_verts(piece):
        hit = bb.find_nearest(w, 0.06)
        if hit[0] is None: continue
        dvec = w - hit[0]
        if dvec.length < 1e-6: continue
        if ab.ray_cast(w, dvec.normalized(), 0.15)[0] is not None: n += 1
    return n


motion = {}
for pose in POSES:
    H.set_pose(arm, body, pose); bpy.context.view_layer.update(); row = {}
    bb = bvh_of(body); cb = bvh_of(car); vb = bvh_of(vest)
    for it, (mesh, emp) in got.items():
        r = dict(body=H.posed_penetration(mesh, body), carrier=H.posed_penetration(mesh, car), vest=H.posed_penetration(mesh, vest),
                 under_carrier=under(mesh, bb, cb), under_vest=under(mesh, bb, vb))
        pb = bvh_of(mesh); drift = {}
        for sid, e in emp.items():
            hit = pb.find_nearest(e.matrix_world.translation, 0.3)
            drift[sid] = round((hit[0] - e.matrix_world.translation).length * 1000, 1) if hit[0] is not None else None
        r['socket_off_surface_mm'] = drift; row[it] = r
        B.log('POSE %-20s %-20s body %s car %s vest %s under c/v %d/%d drift max %s' % (pose, it, r['body'], r['carrier'], r['vest'],
              r['under_carrier'], r['under_vest'], max([x for x in drift.values() if x is not None], default=None)))
    motion[pose] = row
out['poses'] = motion
out['notes'] = ['pass = hard file checks: 54 joints with the names and inverse bind matrices of colonist.glb, <= 4 normalised influences, '
                'no unweighted vertices, no animations, every catalog socket present as a node, LOD0 triangles in budget '
                '(packs 15-25k, belt 6-8k). Penetration is reported, not gated.',
                'body/carrier/vest = piece vertices inside that surface by the nearest-surface sign: inside / deeper than 3 mm / deepest mm. '
                'The carrier and vest are worn at the same time here only for measuring; in the game one or neither is worn.',
                'under_* = piece vertices within 6 cm of the skin with that armour further out on the line from the skin.',
                'socket_off_surface_mm: distance from each attach empty (bone-parented) to the skinned piece in that pose; '
                'about 0 in the rest pose, growth shows how far a module would part from the pack.']
(B.BL / 'check.json').write_text(json.dumps(out, indent=1))
B.log('CHECK overall', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
