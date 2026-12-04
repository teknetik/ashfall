"""Droid models and clips -> port/export/combat/droids/<id>.glb and droid-visuals.json (+ droids-validation.json).

python3 port/tools/combat/build_droids.py [id ...]

Sources (read only): the droid prefabs, their visual prefabs and models, the Editor installers that wired them
(OuterBermsInstaller/OuterBermsRobotPass: worker, scrap drone; BermsExpanseInstall: gunner, lancer; NextLevelEnemiesInstall:
reaper, sentinel; BurnActorsBuilder20261122: hound, scavengers). Bone names of sockets come from those installers; the
local transforms of the objects they added (optic lights/glows) are read from the prefab YAML.
"""
import json, re, sys
from pathlib import Path
import numpy as np

import ulib
from ulib import G, S
import droidglb as D

OUT = ulib.OUT / 'droids'
A = 'Assets/AthenHill/'
OB = A + 'Prefabs/OuterBerms/'
UNREAL_ROOT = '/Game/Ashfall/Ported/Combat/Droids'
ROLES = ['idle', 'walk', 'run', 'attack', 'hit', 'death', 'aim', 'strafeLeft', 'strafeRight']


def real_tf(prefab_path, go_name):
    """Local (t, r, s) of a real (non-stripped) GameObject's transform in a prefab, Unity space."""
    P = S.prefab(prefab_path)
    hits = []
    for go, tf in P.go_tf.items():
        if P.go_name(go) == go_name:
            body = P.body(tf)
            v = lambda k, n: S.vec(re.search(r'\n  ' + k + r': \{([^}]*)\}', body).group(1), n)
            hits.append((v('m_LocalPosition', 3), v('m_LocalRotation', 4), v('m_LocalScale', 3)))
    if len(hits) != 1: raise SystemExit('%s: %d objects named %s' % (prefab_path, len(hits), go_name))
    return hits[0]


def u2g(trs):
    t, r, s = trs
    return ulib.u2g_t(t), ulib.u2g_q(r), s


def anim_clips(folder, mapping):
    return {role: {'from_anim': A + folder + f + '.anim'} for role, f in mapping.items()}


MELEE = {'idle': 'idle', 'walk': 'walk', 'run': 'run', 'attack': 'attack', 'hit': 'hit', 'death': 'death'}
RANGED = dict(MELEE, aim='aim', strafeLeft='strafe_left', strafeRight='strafe_right')

SPECS = {}


def spec(id, **kw):
    SPECS[id] = kw


# ---- walkers on the worker model ----------------------------------------------------------------------------------
for wid, mat in (('FeralWorkerDroid', 'RB_WorkerDroid'), ('FeralDepotForeman', 'RB_ForemanDroid')):
    spec(wid, prefab=OB + wid + '.prefab', kind='skinned', model=A + 'Art/OuterBerms/WorkerDroid.glb',
         sharesModelWith='FeralWorkerDroid' if wid != 'FeralWorkerDroid' else None,
         meshTransform=((0, 0, 0), (0, 0, 0, 1), (1, 1, 1)),
         skinned=['char1'], rigid=[], drop=[], mats={'*': A + 'Art/OuterBerms/Materials/%s.mat' % mat},
         clips={r: {'from_base': r} for r in MELEE},
         # OuterBermsInstaller.BuildWorkerDroid: the eye light ('Optic glow') sits under the first bone named *head* (Head)
         added=[('socket_eye', 'Head', u2g(real_tf(OB + 'FeralWorkerDroid.prefab', 'Optic glow')), 'Optic glow (eyeLight, weak-point anchor)')],
         sockets={'eye': 'socket_eye', 'weakAnchor': 'socket_eye', 'feet': ['LeftToeBase', 'RightToeBase']},
         glow=[mat])

spec('FeralGunnerDroid', prefab=OB + 'FeralGunnerDroid.prefab', kind='skinned', model=A + 'Art/OuterBerms/Ranged/Models/FeralGunner.glb',
     meshTransform=real_tf(OB + 'Visuals/FeralGunnerVisual.prefab', 'Visual'),
     skinned=['char1'], rigid=['ForearmGun'], drop=[],
     mats={'char1': A + 'Art/OuterBerms/Ranged/Materials/FR_FeralGunner.mat', 'ForearmGun': A + 'Art/OuterBerms/Ranged/Materials/FR_FeralGunnerGun.mat'},
     clips=anim_clips('Art/OuterBerms/Ranged/Clips/FeralGunner/', dict(RANGED, attack='fire')),
     # BermsExpanseInstall: 'Optic light' re-parented to the bone named Head
     added=[('socket_eye', 'Head', u2g(real_tf(OB + 'FeralGunnerDroid.prefab', 'Optic light')), 'Optic light (eyeLight, weak-point anchor)')],
     sockets={'eye': 'socket_eye', 'weakAnchor': 'socket_eye', 'muzzle': 'Muzzle', 'feet': 'toe*2'},
     glow=['FR_FeralGunner'])

spec('FeralScrapReaper', prefab=OB + 'FeralScrapReaper.prefab', kind='skinned', model=A + 'Art/OuterBerms/NextLevel/Models/ScrapReaper.glb',
     meshTransform=real_tf(OB + 'Visuals/ScrapReaperVisual.prefab', 'Visual'),
     skinned=['output_unwrapped'], rigid=[], drop=[], mats={'*': A + 'Art/OuterBerms/NextLevel/Materials/NL_ScrapReaper.mat'},
     clips=anim_clips('Art/OuterBerms/NextLevel/Clips/ScrapReaper/', MELEE),
     # NextLevelEnemiesInstall.BuildDroid: optic glow sphere and 'Optic light' under Find("head")
     added=[('socket_eye', 'head', u2g(real_tf(OB + 'FeralScrapReaper.prefab', 'Optic light')), 'Optic light (eyeLight, weak-point anchor)'),
            ('socket_glow', 'head', u2g(real_tf(OB + 'FeralScrapReaper.prefab', 'Optic glow')), 'Optic glow sphere (glow renderer)')],
     spheres=[('socket_glow', A + 'Art/OuterBerms/NextLevel/Materials/NL_OpticGlow.mat')],
     sockets={'eye': 'socket_eye', 'weakAnchor': 'socket_eye', 'feet': ['ball_l', 'ball_r']},
     glow=['NL_OpticGlow'])

spec('FeralLancerDrone', prefab=OB + 'FeralLancerDrone.prefab', kind='rigid', model=A + 'Art/OuterBerms/Ranged/Models/FeralLancer.glb',
     meshTransform=((0, 0, 0), (0, 0, 0, 1), (1, 1, 1)),
     skinned=[], rigid=['Body', 'Lens cap', 'Rotor A', 'Rotor B', 'Rotor C', 'Rotor D'], drop=[],
     mats={'*': A + 'Art/OuterBerms/Ranged/Materials/FR_FeralLancer.mat', 'Lens cap': A + 'Art/OuterBerms/Ranged/Materials/FR_FeralLancerLens.mat'},
     clips={},
     # 'Optic light' is a child of the droid root (visual root is identity at the droid root)
     added=[('socket_eye', 'FeralLancer', u2g(real_tf(OB + 'FeralLancerDrone.prefab', 'Optic light')), 'Optic light (eyeLight, weak-point anchor)')],
     sockets={'eye': 'socket_eye', 'weakAnchor': 'socket_eye', 'muzzle': 'Muzzle', 'rotors': ['Rotor A', 'Rotor B', 'Rotor D', 'Rotor C']},
     glow=['FR_FeralLancerLens'], blurDiscs=OB + 'Visuals/FeralLancerVisual.prefab')

spec('FeralPostSentinel', prefab=OB + 'FeralPostSentinel.prefab', kind='rigid', model=A + 'Art/OuterBerms/NextLevel/Models/PostSentinel.glb',
     meshTransform=((0, 0, 0), (0, 0, 0, 1), (1, 1, 1)),
     skinned=[], rigid=['Body', 'Wheel'], drop=[], mats={'*': A + 'Art/OuterBerms/NextLevel/Materials/NL_PostSentinel.mat'},
     clips={},
     added=[('socket_eye', 'Head', u2g(real_tf(OB + 'FeralPostSentinel.prefab', 'Optic light')), 'Optic light (eyeLight, weak-point anchor)'),
            ('socket_glow', 'Head', u2g(real_tf(OB + 'FeralPostSentinel.prefab', 'Optic glow')), 'Optic glow sphere (glow renderer)')],
     spheres=[('socket_glow', A + 'Art/OuterBerms/NextLevel/Materials/NL_OpticGlow.mat')],
     sockets={'eye': 'socket_eye', 'weakAnchor': 'socket_eye', 'muzzle': 'Muzzle', 'wheel': 'Wheel'},
     glow=['NL_OpticGlow'])

spec('FeralScrapDrone', prefab=OB + 'FeralScrapDrone.prefab', kind='rigid', model=None,
     meshTransform=real_tf(OB + 'FeralScrapDrone.prefab', 'ScrapDrone rig'),
     clips={}, glow=['RB_ScrapDroneLens'],
     sockets={'eye': 'socket_eye', 'weakAnchor': 'socket_eye', 'rotors': ['Rotor A', 'Rotor B']})

for bid, feet, weapon in (('CinderHound', ['LeftFrontToeBase', 'RightFrontToeBase', 'LeftHindToeBase', 'RightHindToeBase'], None),
                          ('ScavengerBlade', ['LeftToeBase', 'RightToeBase'], 'PryBarBlade'),
                          ('ScavengerGun', ['LeftToeBase', 'RightToeBase'], 'ScrapLongGun')):
    mats = {'*': A + 'Art/BurnZones/Actors/Materials/%s.mat' % bid}
    if weapon: mats[weapon] = A + 'Art/BurnZones/Actors/Materials/ScavengerWeapons.mat'
    spec(bid, prefab=A + 'Prefabs/BurnZones/%s.prefab' % bid, kind='skinned', model=A + 'Art/BurnZones/Actors/Models/%s.glb' % bid,
         meshTransform=real_tf(A + 'Prefabs/BurnZones/%s.prefab' % bid, 'Visual'),
         skinned=[bid + '_LOD0'], rigid=[weapon] if weapon else [], drop=[bid + '_LOD1'], mats=mats,
         clips=anim_clips('Art/BurnZones/Actors/Clips/%s/' % bid, RANGED if bid == 'ScavengerGun' else MELEE),
         added=[], weakFromHead='Head',
         sockets=dict({'weakAnchor': 'Head', 'feet': feet}, **({'muzzle': 'Muzzle'} if bid == 'ScavengerGun' else {})),
         glow=[bid] if bid == 'CinderHound' else [])


# ---------------------------------------------------------------------------------------------------------------------
def droids_json():
    return {r['id']: r for r in json.loads((ulib.OUT / 'droids.json').read_text())['droids']}


def build_scrap_drone(d, sp):
    """FeralScrapDrone has no glTF model in use: 'ScrapDrone rig' (MeshRenderer, ScrapDrone_Body.asset), its children
    Rotor A/B (ScrapDrone_RotorA/B.asset, each with a 'Blur disc' quad) and 'Lens glow' (ScrapDrone_Lens.asset), built by
    OuterBermsRobotPass.ApplyDrone. The GLB root is the rig; its transform under the droid root is meshTransform."""
    pf = sp['prefab']; M = A + 'Art/OuterBerms/Meshes/'
    mat = A + 'Art/OuterBerms/Materials/RB_ScrapDrone.mat'; lens = A + 'Art/OuterBerms/Materials/RB_ScrapDroneLens.mat'
    root = d.add_node('ScrapDrone_rig', None)
    parts = []
    for nm, asset in (('Rotor A', 'ScrapDrone_RotorA'), ('Rotor B', 'ScrapDrone_RotorB')):
        t, r, s = u2g(real_tf(pf, nm)); k = d.add_node(nm, root, t, r, s); parts.append((k, M + asset + '.asset', mat))
    t, r, s = u2g(real_tf(pf, 'Lens glow')); k = d.add_node('Lens glow', root, t, r, s); parts.append((k, M + 'ScrapDrone_Lens.asset', lens))
    parts.append((root, M + 'ScrapDrone_Body.asset', mat))
    # 'Optic glow' (eye light, weak-point anchor) is a child of Visual, not of the rig: express it in rig space
    rig = G.trs(*sp['meshTransform']); eye = G.trs(*real_tf(pf, 'Optic glow'))
    t, r, s = S.mat_to_tr(np.linalg.inv(rig) @ eye)
    t, r, s = u2g((t, r, s)); d.add_node('socket_eye', root, t, r, s)
    for k, asset, m in parts:
        d.add_unity_mesh(ulib.read_mesh_asset(asset), k, material=m, tag=Path(asset).stem)
    blur = []
    for nm in ('Rotor A', 'Rotor B'):
        # Blur disc under each rotor: quad +-1 in X/Z, local (0, .004, 0), uniform scale = radius in rotor space
        pass
    return blur


def blur_discs(prefab_path, rotor_parent_space=None):
    """Blur disc quads (RB_RotorDisc, +-1 on X/Z) under rotors: their local offset and uniform scale (= radius)."""
    P = S.prefab(prefab_path); out = []
    for go, tf in P.go_tf.items():
        if P.go_name(go) != 'Blur disc': continue
        body = P.body(tf); v = lambda k, n: S.vec(re.search(r'\n  ' + k + r': \{([^}]*)\}', body).group(1), n)
        fa = P.father(tf)
        if P.d[fa][1]:
            parent = 'stripped:%s' % P.stripped_info(fa)[1]
        else:
            parent = P.go_name(P.go_of(fa))
        out.append({'parent': parent, 'localPosition': v('m_LocalPosition', 3), 'radius': v('m_LocalScale', 3)[0]})
    return out


def run(ids):
    OUT.mkdir(parents=True, exist_ok=True)
    dj = droids_json()
    manifest = {'schema': 'ashfall-port/combat/droid-visuals/1', 'space': 'unity', 'droids': {}}
    mp = ulib.OUT / 'droid-visuals.json'
    if mp.exists() and ids:
        manifest = json.loads(mp.read_text())
    validation = {}
    for did in ids or list(SPECS):
        sp = SPECS[did]; rec = dj[did]
        d = D.Droid(ulib.apath(sp['model']) if sp['model'] else None)
        if sp['model']:
            d.from_source(drop_names=sp['drop'])
            for nm, parent, (t, r, s), _why in sp['added']:
                d.add_node(nm, d.find(parent), t, r, s)
            mat_for = lambda nm, _mi, m=sp['mats']: m.get(nm, m.get('*'))
            if sp['skinned']: d.take_skinned(sp['skinned'], mat_for)
            for nm in sp['rigid']: d.take_rigid(nm, mat_for)
            for node, mat in sp.get('spheres', []):
                d.add_unity_mesh(ulib.unity_sphere(), d.find(node), material=mat, tag='Sphere(builtin 10207)')
            if sp.get('weakFromHead'):
                # BurnActorsBuilder: weak.anchor = Head, offset in the head's rotation frame (rest pose)
                W = d.world(); h = d.find(sp['weakFromHead'])
                off = np.array(rec['droidWeakPoint']['offset'], float)
                Hu = ulib.g2u_m(W[h]); R = Hu[:3, :3] / np.linalg.norm(Hu[:3, :3], axis=0)
                pu = Hu[:3, 3] + R @ off
                pg = np.array(ulib.u2g_t(pu)); loc = np.linalg.inv(W[h]) @ np.append(pg, 1)
                d.add_node('socket_weakpoint', h, loc[:3])
        else:
            build_scrap_drone(d, sp)
        glb = OUT / (did + '.glb')
        rep = d.build(glb, did + '_Mesh', sp['clips'])
        rec_out, val = describe(did, sp, rec, d, rep, glb)
        manifest['droids'][did] = rec_out; validation[did] = val
        print('%-18s joints %3d prims %d clips %s  %.1f MB' % (did, rep['joints'], len(rep['primitives']), [c['role'] for c in rep['clips']], glb.stat().st_size / 1e6))
    mp.write_text(json.dumps(manifest, indent=1))
    vp = ulib.OUT / 'droids-validation.json'
    old = json.loads(vp.read_text()) if vp.exists() and ids else {}
    old.update(validation); vp.write_text(json.dumps(old, indent=1))


def unity_tr(M):
    t, r, s = S.mat_to_tr(M)
    return {'position': [round(x, 6) for x in t], 'rotation': [round(x, 7) for x in r], 'scale': [round(x, 6) for x in s]}


def describe(did, sp, rec, d, rep, glb):
    """Manifest entry (Unity space, relative to the droid root) and validation of the written GLB."""
    names = d.out_names
    W = d.world()
    root_scale = rec['rootScale'][0]
    MT = G.trs(*sp['meshTransform'])            # Unity: droid root -> GLB root space
    def u_world(Wg):                             # glTF world (GLB space) -> Unity, droid-root space
        return MT @ ulib.g2u_m(Wg)
    # idle t=0 pose
    idle = next((c for c in rep['clips'] if c['role'] == 'idle'), None)
    Wi = W
    if idle:
        over = {}
        for node, path, t, v in idle['tracks']:
            n = d.nodes[node]; cur = over.get(node, [n['t'], n['r'], n['s']])
            k = {'translation': 0, 'rotation': 1, 'scale': 2}[path]; cur[k] = list(v[0]); over[node] = cur
        Wi = d.world({k: tuple(v) for k, v in over.items()})
    def bone(name):
        k = d.find(name); return k, names[k]
    def socket(name):
        k, bn = bone(name)
        return {'bone': bn, 'rest': unity_tr(u_world(W[k])), 'idle0': unity_tr(u_world(Wi[k]))}
    sk = sp['sockets']; sockets = {}
    if sk.get('eye'): sockets['eye'] = socket(sk['eye'])
    if sk.get('muzzle'): sockets['muzzle'] = socket(sk['muzzle'])
    if sk.get('wheel'): sockets['wheel'] = socket(sk['wheel'])
    sockets['rotors'] = [socket(r) for r in sk.get('rotors', [])]
    feet = sk.get('feet', [])
    if feet == 'toe*2':
        feet = [d.nodes[i]['orig'] for i in d.preorder() if 'toe' in d.nodes[i]['orig'].lower()][:2]
    sockets['feet'] = [socket(f) for f in feet]
    wp = rec.get('droidWeakPoint') or {}
    weak = {'anchor': socket(sk['weakAnchor']), 'offset': wp.get('offset'), 'radius': wp.get('radius'),
            'damageMultiplier': wp.get('damageMultiplier'), 'depthTolerance': wp.get('depthTolerance'), 'label': wp.get('label'),
            'offsetFrame': 'anchor bone rotation (Unity: anchor.rotation * offset, world metres)'}
    try: weak['centre'] = socket('socket_weakpoint')
    except KeyError: weak['centre'] = weak['anchor'] if not any(wp.get('offset') or [0]) else None
    sockets['weakPoint'] = weak
    # top bone: highest original-skeleton joint (or any node for rigid models) in rest pose
    cand = d.joints[:len(d.skin_joints)] if d.skin_joints else [k for k in range(len(d.nodes)) if not d.nodes[k]['name'].startswith('socket_')]
    top = max(cand, key=lambda k: u_world(W[k])[1, 3])
    sockets['top'] = socket(d.nodes[top]['orig'])
    # height: skinned vertices at idle t=0 (rest for rigid models)
    j, b = G.read(glb)
    pos = []; Ws = Wi
    jm = [Ws[n] @ d.ibm[k] for k, n in enumerate(d.joints)]
    for p in d.prims:
        Ms = np.stack([jm[x] for x in range(len(jm))])
        acc = np.zeros_like(p['position'])
        for c in range(4):
            w = p['weights'][:, c]; m = w > 0
            if not m.any(): continue
            Mj = Ms[p['joints'][m, c]]
            acc[m] += w[m, None] * (np.einsum('nij,nj->ni', Mj[:, :3, :3], p['position'][m]) + Mj[:, :3, 3])
        pos.append(acc)
    P = np.concatenate(pos); Pu = np.c_[-P[:, 0], P[:, 1], P[:, 2]]
    Pu = Pu @ MT[:3, :3].T + MT[:3, 3]
    bounds = {'min': Pu.min(0).round(4).tolist(), 'max': Pu.max(0).round(4).tolist()}
    # validation: rest consistency (world * IBM == I for every joint), clip lengths, channel targets
    dev = max(float(np.abs(W[n] @ d.ibm[k] - np.eye(4)).max()) for k, n in enumerate(d.joints))
    clips = {c['role']: round(c['seconds'], 5) for c in rep['clips']}
    joints_set = set(d.joints)
    bad = [c['role'] for c in rep['clips'] if any(t[0] not in joints_set for t in c['tracks'])]
    val ={'glb': str(glb.relative_to(ulib.ROOT)), 'bytes': glb.stat().st_size, 'joints': len(d.joints), 'originalSkinJoints': len(d.skin_joints),
           'restVsInverseBindMaxDev': dev, 'clipSeconds': clips, 'channelsOffSkeleton': bad,
           'primitives': rep['primitives'], 'materials': rep['materials'],
           'glbCheck': {'nodes': len(j['nodes']), 'skins': len(j['skins']), 'meshes': len(j['meshes']), 'animations': [a['name'] for a in j.get('animations', [])]}}
    roles = [r for r in ROLES if r in sp['clips']]
    fd = rec['feralDroid']
    missing = [r for r in ROLES if fd.get(r) and r not in sp['clips']]
    rec_out = {
        'id': did, 'prefab': sp['prefab'], 'kind': fd.get('kind'), 'kindName': {0: 'Walker', 1: 'Hover', 2: 'Wheeled'}.get(fd.get('kind')),
        'meshKind': 'skeletal (rigid parts as bones)' if sp['kind'] == 'rigid' else 'skeletal',
        'glb': str(glb.relative_to(ulib.ROOT)), 'modelSource': sp['model'] or 'prefab meshes (Art/OuterBerms/Meshes/ScrapDrone_*.asset)',
        'sharesModelWith': sp.get('sharesModelWith'),
        'unreal': {'skeletalMesh': '%s/%s/SK_%s' % (UNREAL_ROOT, did, did), 'skeleton': '%s/%s/SKEL_%s' % (UNREAL_ROOT, did, did),
                   'animations': {r: '%s/%s/A_%s_%s' % (UNREAL_ROOT, did, did, r) for r in roles}},
        'clips': {r: {'seconds': clips[r], 'source': next(c['source'] for c in rep['clips'] if c['role'] == r)} for r in roles},
        'missingClips': missing,
        'rootScale': rec['rootScale'],
        'meshTransform': {'position': list(sp['meshTransform'][0]), 'rotation': list(sp['meshTransform'][1]), 'scale': list(sp['meshTransform'][2]),
                          'note': 'Unity local transform of the GLB root under the droid root (the prefab root carries FeralDroid). '
                                  'Apply under the actor root scale (rootScale). Unreal: convert with the contract P mapping, then the mesh component '
                                  'needs the -90 degree yaw like characters (GLB faces glTF +Z = Unity +Z = Unreal +Y).'},
        'heightM': round(float(Pu[:, 1].max()) * root_scale, 4), 'heightPose': 'idle t=0' if idle else 'rest',
        'boundsUnscaled': bounds,
        'sockets': sockets,
        'sockets_note': 'Unity space, metres, relative to the droid root at rootScale 1 (multiply positions by rootScale); rest = model '
                        'bind pose, idle0 = first frame of the idle clip. "bone" is the Unreal bone name (sanitised node name).',
        'axes': {'rotorSpin': 'local +Y (Unity), alternate rotors counter-rotate (FeralDroid.Rotors)',
                 'wheelRoll': 'local +X (Unity), degrees = distance / wheelRadius (FeralDroid.WheelSpin)'},
        'glowMaterialSlots': sp['glow'],
        'materialSlots': sorted({m['slot'] for m in rep['materials']}),
        'boneCount': len(d.joints), 'boneNames': rep['boneNames'],
    }
    if sp.get('blurDiscs'):
        rec_out['rotorBlurDiscs'] = blur_discs(sp['blurDiscs'])
    if did == 'FeralScrapDrone':
        rec_out['rotorBlurDiscs'] = blur_discs(sp['prefab'])
    return rec_out, val


if __name__ == '__main__':
    run(sys.argv[1:])
