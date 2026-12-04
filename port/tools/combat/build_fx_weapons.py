"""Player weapons, combat props and FX numbers.

python3 port/tools/combat/build_fx_weapons.py
  -> port/export/combat/weapons/{ScrapPistol,FieldRifle}.glb, weapons.json
  -> port/export/combat/props/{RangeTargetPlate,RangeTargetStand}.glb (SalvageCache.glb comes from fbx_to_glb.py, Blender)
  -> port/export/combat/fx.json
All numbers Unity space (metres, Unity axes, quaternions [x,y,z,w]); colours linear unless a field says Gamma.
"""
import json, re, shutil
from pathlib import Path
import numpy as np

import ulib
from ulib import G, S
from compose import Builder
import droidglb as D

A = 'Assets/AthenHill/'
OUT = ulib.OUT


def trs_of(body):
    v = lambda k, n: S.vec(re.search(r'\n  ' + k + r': \{([^}]*)\}', body).group(1), n)
    return {'position': v('m_LocalPosition', 3), 'rotation': v('m_LocalRotation', 4), 'scale': v('m_LocalScale', 3)}


def ov_trs(props):
    g = lambda k, n, d: [float(props.get('%s.%s' % (k, c), (str(dv), None))[0]) for c, dv in zip('xyzw'[:n], d)]
    return {'position': g('m_LocalPosition', 3, (0, 0, 0)), 'rotation': g('m_LocalRotation', 4, (0, 0, 0, 1)), 'scale': g('m_LocalScale', 3, (1, 1, 1))}


# ---------------------------------------------------------------------------------------------------- glb helpers
def merge_static(src, out, nodes=None):
    """Static GLB with every mesh node's primitives in ONE mesh at identity (node transforms dropped: Unity draws these
    meshes on objects at identity under the weapon node), source glTF materials/textures kept byte for byte."""
    j, b = G.read(ulib.apath(src)); B = Builder(); vmap = {}; amap = {}
    def view(i):
        if i not in vmap: vmap[i] = B.copy_view(j['bufferViews'][i], b)
        return vmap[i]
    def acc(i):
        if i not in amap:
            a = dict(j['accessors'][i]); a['bufferView'] = view(a['bufferView']); B.accessors.append(a); amap[i] = len(B.accessors) - 1
        return amap[i]
    prims = []; W = G.world(j)
    for i, n in enumerate(j['nodes']):
        if 'mesh' not in n or (nodes and n.get('name') not in nodes): continue
        M = W[i]; ident = np.allclose(M, np.eye(4), atol=1e-7)
        for p in j['meshes'][n['mesh']]['primitives']:
            q = dict(p); q['attributes'] = {}
            for k, v in p['attributes'].items():
                if ident or k not in ('POSITION', 'NORMAL', 'TANGENT'):
                    q['attributes'][k] = acc(v); continue
                a = G.accessor(j, b, v).astype(float)
                if k == 'POSITION': a = D._xform(M, a)
                elif k == 'NORMAL': a = D._nxform(M, a)
                else: a = np.c_[D._nxform(M, a[:, :3]), a[:, 3:4]]
                q['attributes'][k] = D.add_typed(B, a, 5126, {3: 'VEC3', 4: 'VEC4'}[a.shape[1]], k == 'POSITION')
            if 'indices' in q:
                if not ident and np.linalg.det(M[:3, :3]) < 0:
                    ix = G.accessor(j, b, p['indices'])[:, 0].astype(np.int64).reshape(-1, 3)[:, [0, 2, 1]].reshape(-1)
                    q['indices'] = D.add_typed(B, ix, 5125, 'SCALAR')
                else: q['indices'] = acc(q['indices'])
            prims.append(q)
    imgs = []
    for im in j.get('images', []):
        im = dict(im)
        if 'bufferView' in im: im['bufferView'] = view(im['bufferView'])
        imgs.append(im)
    o = {'asset': {'version': '2.0', 'generator': 'ashfall-port combat/build_fx_weapons.py merge_static'}, 'scene': 0,
         'scenes': [{'nodes': [0]}], 'nodes': [{'name': Path(out).stem, 'mesh': 0}], 'meshes': [{'name': Path(out).stem, 'primitives': prims}]}
    for k in ('materials', 'textures', 'samplers', 'extensionsUsed', 'extensionsRequired'):
        if k in j: o[k] = j[k]
    if imgs: o['images'] = imgs
    for m in o.get('materials', []):
        if not m.get('name'): m['name'] = Path(out).stem + '_mat'
    o['accessors'] = B.accessors; o['bufferViews'] = B.views; o['buffers'] = [{'byteLength': len(B.bin)}]
    G.write(out, o, bytes(B.bin))
    tris = sum(j['accessors'][p['indices']]['count'] // 3 for p in prims)
    return {'file': str(Path(out).relative_to(ulib.ROOT)), 'source': src, 'primitives': len(prims), 'triangles': tris,
            'materialSlots': [m.get('name') for m in o.get('materials', [])]}


# ---------------------------------------------------------------------------------------------------- FX dump
def mat_summary(path):
    if not path or not path.endswith('.mat'): return {'path': path}
    m = ulib.read_mat(path); c = m['colors']
    r = {'path': path, 'name': m['name'], 'shader': m['shader'], 'textures': {k: v['path'] for k, v in m['textures'].items()}}
    for k in ('_BaseColor', '_Color', '_EmissionColor', '_TintColor'):
        if k in c: r[k.strip('_') + 'Linear'] = [round(x, 5) for x in ulib.srgb_to_linear(c[k])]
    for k in ('_Surface', '_Blend', '_Cull', '_SoftParticlesEnabled'):
        if k in m['floats']: r[k.strip('_')] = m['floats'][k]
    return r


def refs(body, key='m_Materials'):
    m = re.search(r'\n  ' + key + r':\n((?:  - .*\n)*)', body)
    return [ulib.guid_path(g) for g in re.findall(r'guid: (\w+)', m.group(1))] if m else []


def curve_keys(b):
    return [{'time': float(t), 'value': float(v)} for t, v in re.findall(r'time: ([\d.eE+-]+)\n\s+value: ([\d.eE+-]+)', b)]


def line_params(body):
    p = ulib.block(body, 'm_Parameters')
    r = {'widthMultiplier': ulib.scalar('\n' + p, 'widthMultiplier'), 'widthCurve': curve_keys(ulib.block('\n' + p, 'widthCurve', 4)),
         'colorGradient': ulib.gradient(ulib.block('\n' + p, 'colorGradient', 4)), 'numCapVertices': ulib.scalar('\n' + p, 'numCapVertices'),
         'numCornerVertices': ulib.scalar('\n' + p, 'numCornerVertices')}
    return r


def component(doc, cid):
    cls, st, body = doc.d[cid]
    if cls == '198': return 'ParticleSystem', ulib.particle_system(body)
    if cls == '199': return 'ParticleSystemRenderer', {'renderMode': ulib.scalar(body, 'm_RenderMode'), 'materials': [mat_summary(p) for p in refs(body)],
                                                       'maxParticleSize': ulib.scalar(body, 'm_MaxParticleSize'), 'lengthScale': ulib.scalar(body, 'm_LengthScale'),
                                                       'velocityScale': ulib.scalar(body, 'm_VelocityScale'), 'enabled': bool(ulib.scalar(body, 'm_Enabled'))}
    if cls == '96':
        r = {'time': ulib.scalar(body, 'm_Time'), 'minVertexDistance': ulib.scalar(body, 'm_MinVertexDistance'), 'emitting': ulib.scalar(body, 'm_Emitting'),
             'materials': [mat_summary(p) for p in refs(body)], 'enabled': bool(ulib.scalar(body, 'm_Enabled'))}
        r.update(line_params(body)); return 'TrailRenderer', r
    if cls == '120':
        r = {'useWorldSpace': ulib.scalar(body, 'm_UseWorldSpace'), 'materials': [mat_summary(p) for p in refs(body)], 'enabled': bool(ulib.scalar(body, 'm_Enabled'))}
        r.update(line_params(body)); return 'LineRenderer', r
    if cls == '108':
        c = re.search(r'\n  m_Color: (\{[^}]*\})', body).group(1)
        return 'Light', {'lightType': {0: 'spot', 1: 'directional', 2: 'point'}.get(int(ulib.scalar(body, 'm_Type'))), 'colorLinear': [round(x, 5) for x in ulib.srgb_to_linear(ulib.col(c))],
                         'colorGamma': ulib.col(c), 'intensity': ulib.scalar(body, 'm_Intensity'), 'range': ulib.scalar(body, 'm_Range'),
                         'spotAngle': ulib.scalar(body, 'm_SpotAngle'), 'innerSpotAngle': ulib.scalar(body, 'm_InnerSpotAngle'), 'enabled': bool(ulib.scalar(body, 'm_Enabled'))}
    if cls == '23': return 'MeshRenderer', {'materials': [mat_summary(p) for p in refs(body)], 'enabled': bool(ulib.scalar(body, 'm_Enabled')), 'castShadows': ulib.scalar(body, 'm_CastShadows')}
    if cls == '33':
        m = re.search(r'm_Mesh: \{fileID: (-?\d+)(?:, guid: (\w+))?', body)
        builtin = {'10202': 'Cube', '10206': 'Cylinder', '10207': 'Sphere', '10208': 'Capsule', '10209': 'Plane', '10210': 'Quad'}
        return 'MeshFilter', {'mesh': builtin.get(m.group(1), ulib.guid_path(m.group(2)) if m.group(2) and m.group(2) != '0000000000000000e000000000000000' else m.group(1))}
    if cls == '114':
        f = S.fields(body); script = ulib.guid_path((re.search(r'm_Script: \{fileID: \d+, guid: (\w+)', body) or [None, None])[1]) if 'm_Script' in body else None
        keep = {k: v for k, v in f.items() if not k.startswith('m_')}
        return 'MonoBehaviour', {'script': script, 'fields': {k: (v if len(v) < 400 else v[:400] + '...') for k, v in keep.items()}}
    if cls == '82':
        return 'AudioSource', {'clip': (refs(body, 'm_audioClip') or [None])[0] if False else ulib.guid_path((re.search(r'm_(?:audioClip|Resource): \{fileID: \d+, guid: (\w+)', body) or [None, ''])[1] or ''),
                               'volume': ulib.scalar(body, 'm_Volume'), 'minDistance': ulib.scalar(body, 'MinDistance'), 'maxDistance': ulib.scalar(body, 'MaxDistance'), 'loop': ulib.scalar(body, 'Loop')}
    return None, None


def dump_tree(doc, tf, path=''):
    """Every real GameObject under tf with its local transform and FX-relevant components."""
    out = []
    cls, st, body = doc.d[tf]
    if st: return out
    go = doc.go_of(tf); nm = doc.go_name(go); p = (path + '/' + nm) if path else nm
    comps = []
    for c in doc.go_comps.get(go, []):
        k, v = component(doc, c)
        if k: comps.append({'type': k, **v})
    out.append({'path': p, 'active': doc.go_active(go), 'local': trs_of(body), 'components': comps})
    for ch in doc.children.get(tf, []):
        if ch.startswith('pi:'):
            inst = ch[3:]; ov = doc.instance_overrides(inst)
            root = next((pp for (t, g), pp in ov.items() if 'm_LocalEulerAnglesHint.x' in pp or 'm_LocalPosition.x' in pp), {})
            nm2 = next((pp['m_Name'][0] for (t, g), pp in ov.items() if 'm_Name' in pp), None)
            out.append({'path': p + '/' + (nm2 or '<instance>'), 'prefabInstance': doc.instance_source(inst), 'local': ov_trs(root)})
        else:
            out += dump_tree(doc, ch, p)
    return out


def prefab_fx(path):
    P = S.prefab(path)
    root = next((tf for go, tf in P.go_tf.items() if not P.d[tf][1] and P.father(tf) == '0'), None)
    if root is None:   # prefab variant: dump the base prefab (the variant's overrides are in droids.json)
        inst = next(fid for fid, (c, st, b) in P.d.items() if c == '1001' and 'm_TransformParent: {fileID: 0}' in b)
        base = P.instance_source(inst); r = prefab_fx(base); r['prefab'] = path; r['variantOf'] = base; return r
    return {'prefab': path, 'objects': dump_tree(P, root)}


# ---------------------------------------------------------------------------------------------------- weapons
def weapons():
    sc = S.Scene(); wd = OUT / 'weapons'; wd.mkdir(parents=True, exist_ok=True)
    def go_named(name):
        hits = [g for g in sc.go_tf if sc.go_name(g) == name]; assert len(hits) == 1, (name, hits); return hits[0]
    def local(go): return trs_of(sc.body(sc.go_tf[go]))
    def inst_under(tf, src):
        for ch in sc.children.get(tf, []):
            if ch.startswith('pi:') and sc.instance_source(ch[3:]) == src: return ch[3:]
    res = {'schema': 'ashfall-port/combat/weapons/1', 'space': 'unity',
           'note': 'Holder = the Unity GameObject PlayerCombat.heldPistol / heldRifle, a child of the colonist bone RightHand. '
                   'holderLocal is in that bone\'s local frame (Unity); its 1.043 scale cancels the colonist\'s 0.9585 mesh scale, so in Unreal '
                   'attach to the RightHand bone of SK_colonist with the converted holderLocal (contract P mapping) under the 0.9585 mesh component. '
                   'meshLocal places the static mesh under the holder; muzzleLocal / supportGripLocal are holder-relative. The grip point is the '
                   'holder origin (OuterBermsInstaller.AttachPistol solved the mesh offset so the grip sits there).',
           'weapons': {}}
    # pistol: holder -> ScrapPistol.glb instance (renderer disabled) -> 'Rebuilt pistol (Steady Hands)' (pistol_hand.glb meshes)
    h = go_named('Berms held pistol'); htf = sc.go_tf[h]
    inst = inst_under(htf, A + 'Art/OuterBerms/ScrapPistol.glb'); ov = sc.instance_overrides(inst)
    node = ov_trs(next(pp for (t, g), pp in ov.items() if t == '3447742079981357586'))
    reb = [g for g in sc.go_tf if sc.go_name(g) == 'Rebuilt pistol (Steady Hands)' and sc.father(sc.go_tf[g]) in [f for f, (c, s, b) in sc.d.items() if s and ('m_PrefabInstance: {fileID: %s}' % inst) in b]]
    assert len(reb) == 1, reb
    parts = [sc.go_name(sc.go_of(c)) for c in sc.children.get(sc.go_tf[reb[0]], []) if not c.startswith('pi:')]
    rep = merge_static(A + 'Art/Bench/Pistol/pistol_hand.glb', wd / 'ScrapPistol.glb')
    mz = go_named('Muzzle') if False else None
    muzzle = next(sc.go_of(c) for c in sc.children.get(htf, []) if not c.startswith('pi:') and sc.go_name(sc.go_of(c)) == 'Muzzle')
    flash = [c for c in sc.children.get(sc.go_tf[muzzle], []) if not c.startswith('pi:')]
    res['weapons']['ScrapPistol'] = {
        'unrealStaticMesh': '/Game/Ashfall/Ported/Combat/Weapons/SM_ScrapPistol', 'glb': rep['file'], 'triangles': rep['triangles'], 'materialSlots': rep['materialSlots'],
        'visibleModel': 'Rebuilt pistol (Steady Hands): pistol_hand.glb meshes %s at identity under the ScrapPistol.glb node (whose own renderer is disabled; '
                        'the PistolMods.glb mod parts under it are inactive by default and not exported)' % parts,
        'unityField': 'PlayerCombat.heldPistol', 'parentBone': 'RightHand', 'holderLocal': local(h), 'meshLocal': node,
        'muzzleLocal': local(muzzle), 'muzzleField': 'PlayerCombat.muzzlePoint', 'thirdPersonFlash': dump_tree(sc, flash[0]) if flash else None,
        'activeByDefault': sc.go_active(h)}
    # rifle: holder -> FieldRifle.glb instance; children Support grip, Rifle muzzle
    h = go_named('Berms held rifle'); htf = sc.go_tf[h]
    inst = inst_under(htf, A + 'Resources/WeaponPreviews/FieldRifle.glb'); ov = sc.instance_overrides(inst)
    node = ov_trs(next(pp for (t, g), pp in ov.items() if t == '3447742079981357586'))
    rep = merge_static(A + 'Resources/WeaponPreviews/FieldRifle.glb', wd / 'FieldRifle.glb')
    kid = {sc.go_name(sc.go_of(c)): sc.go_of(c) for c in sc.children.get(htf, []) if not c.startswith('pi:')}
    res['weapons']['FieldRifle'] = {
        'unrealStaticMesh': '/Game/Ashfall/Ported/Combat/Weapons/SM_FieldRifle', 'glb': rep['file'], 'triangles': rep['triangles'], 'materialSlots': rep['materialSlots'],
        'visibleModel': 'Resources/WeaponPreviews/FieldRifle.glb (Meshy field rifle)', 'unityField': 'PlayerCombat.heldRifle', 'parentBone': 'RightHand',
        'holderLocal': local(h), 'meshLocal': node, 'muzzleLocal': local(kid['Rifle muzzle']), 'muzzleField': 'PlayerCombat.rifleMuzzle',
        'supportGripLocal': local(kid['Support grip']), 'activeByDefault': sc.go_active(h)}
    # muzzle positions in each mesh's own local space too (handy for a socket on the static mesh)
    for w in res['weapons'].values():
        M = G.trs(w['meshLocal']['position'], w['meshLocal']['rotation'], w['meshLocal']['scale'])
        p = np.linalg.inv(M) @ np.append(w['muzzleLocal']['position'], 1)
        w['muzzleInMeshSpace'] = [round(float(x), 6) for x in p[:3]]
    pc = json.loads((OUT / 'world.json').read_text())['playerCombat'][0]['fields']
    res['hipMuzzleFallback'] = {'muzzleOffset': pc.get('muzzleOffset'), 'note': 'PlayerCombat.muzzleOffset (player-root space) when no muzzle transform'}
    # player FX objects referenced by PlayerCombat (scene objects)
    pb = sc.body(next(c for c, (k, st, b) in sc.d.items() if k == '114' and 'weaponSounds:' in b))
    fx = {}
    for field in ('tracer', 'thirdPersonFlash', 'muzzleLight', 'impactSparks'):
        fid = re.search(r'\n  ' + field + r': \{fileID: (-?\d+)\}', pb).group(1)
        go = sc.go_of(fid) if sc.d[fid][0] != '1' else fid
        fx[field] = dump_tree(sc, sc.go_tf[go])
    for k in ('tracerSeconds', 'recoilDegreesPerPoint', 'recoilRecoverFraction', 'recoilRecoverSeconds'):
        fx[k] = float(re.search(r'\n  ' + k + r': ([\d.eE+-]+)', pb).group(1))
    (OUT / 'weapons.json').write_text(json.dumps(res, indent=1))
    return res, fx


# ---------------------------------------------------------------------------------------------------- props
def restyle(src_file, out, slot_mats):
    """Bake a geometry GLB (from fbx_to_glb.py) into one node/mesh and give every primitive the glTF version of its
    Unity material: slot_mats = {node name: [unity mat per primitive]}."""
    j, b = G.read(src_file); W = G.world(j); B = Builder(); mats = ulib.GltfMaterials(B); prims = []
    for i, n in enumerate(j['nodes']):
        if 'mesh' not in n: continue
        for k, p in enumerate(j['meshes'][n['mesh']]['primitives']):
            a = p['attributes']; M = W[i]
            pos = D._xform(M, G.accessor(j, b, a['POSITION']).astype(float)); nrm = D._nxform(M, G.accessor(j, b, a['NORMAL']).astype(float))
            ix = G.accessor(j, b, p['indices'])[:, 0].astype(np.int64)
            attrs = {'POSITION': D.add_typed(B, pos, 5126, 'VEC3', True), 'NORMAL': D.add_typed(B, nrm, 5126, 'VEC3')}
            if 'TEXCOORD_0' in a: attrs['TEXCOORD_0'] = D.add_typed(B, G.accessor(j, b, a['TEXCOORD_0']).astype(float), 5126, 'VEC2')
            prims.append({'attributes': attrs, 'indices': D.add_typed(B, ix, 5125, 'SCALAR'), 'mode': 4,
                          'material': mats.from_unity(slot_mats[n['name']][k])})
    o = {'asset': {'version': '2.0', 'generator': 'ashfall-port combat/build_fx_weapons.py restyle'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
         'nodes': [{'name': Path(out).stem, 'mesh': 0}], 'meshes': [{'name': Path(out).stem, 'primitives': prims}],
         'materials': mats.materials, 'textures': mats.textures, 'images': mats.images, 'samplers': mats.samplers}
    if mats.extensions: o['extensionsUsed'] = sorted(mats.extensions)
    o['accessors'] = B.accessors; o['bufferViews'] = B.views; o['buffers'] = [{'byteLength': len(B.bin)}]
    G.write(out, o, bytes(B.bin))
    allp = np.concatenate([G.accessor(*G.read(out), q['attributes']['POSITION']) for q in prims[:0]] or [np.zeros((1, 3))])
    return {'file': str(Path(out).relative_to(ulib.ROOT)), 'primitives': len(prims), 'materialSlots': [m['name'] for m in mats.materials], 'materials': mats.report}


def props():
    pd = OUT / 'props'; pd.mkdir(parents=True, exist_ok=True); r = {}
    P = S.prefab(A + 'Prefabs/OuterBerms/RangeTarget.prefab')
    pivot = next(tf for go, tf in P.go_tf.items() if P.go_name(go) == 'Plate pivot')
    for name, src in (('RangeTargetPlate', A + 'Art/Checkpoint/SteelTargetPlate.glb'), ('RangeTargetStand', A + 'Art/Checkpoint/SteelTargetStand.glb')):
        rep = merge_static(src, pd / (name + '.glb')); r[name] = rep
    r['RangeTargetPlate']['localInPrefab'] = 'under "Plate pivot" %s (the pivot tips on a hit); glb root identity' % trs_of(P.body(pivot))
    r['RangeTargetStand']['localInPrefab'] = 'under the RangeTarget root, identity'
    r['RangeTarget_note'] = 'Art/OuterBerms/RangeTarget.glb (Meshy) is inactive in the prefab and not exported.'
    geom = OUT / 'cache/SalvageCache_geom.glb'
    if not geom.exists(): raise SystemExit('run fbx_to_glb.py first (see its header) to make ' + str(geom))
    L = A + 'Art/Loot/SalvageCache/'
    r['SalvageCache'] = restyle(geom, pd / 'SalvageCache.glb', {'SalvageCache_Body_LOD0': [L + 'MI_SalvageCache_Body.mat', L + 'MI_SalvageCache_Vial.mat'],
                                                                'SalvageCache_Core_LOD0': [L + 'MI_SalvageCache_Core.mat']})
    r['SalvageCache'].update({'source': L + 'SalvageCache.fbx', 'localInPrefab': 'instance "Salvage bundle" at the SalvageCache root, identity',
                              'note': 'FBX converted by fbx_to_glb.py (headless Blender 5.2, LOD0 only, +Y up); Unity material overrides applied '
                                      '(renderers: body slots [Body, Vial], core [Core], core casts no shadow). glowRenderers in Unity: SalvageCache.glowRenderers '
                                      '(see fx.json props.SalvageCache MonoBehaviour fields).'})
    r['SalvageHeapNode'] = {'file': None, 'note': 'the SalvageHeapNode prefab has no mesh: only "Search marker light" (y 1.1) and "Search motes"; '
                                                 'the heaps are scene dressing (see fx.json props.SalvageHeapNode)'}
    return r


def main():
    w, player_fx = weapons()
    pr = props()
    fx = {'schema': 'ashfall-port/combat/fx/1', 'space': 'unity', 'colours': 'linear unless *Gamma',
          'note': 'Per prefab: every GameObject (path, active, local TRS) with ParticleSystem (main/emission/shape/colour numbers), '
                  'ParticleSystemRenderer / MeshRenderer / TrailRenderer / LineRenderer (with material colours), Light, MeshFilter '
                  '(built-in primitive names), MonoBehaviour fields (raw strings). Bolt cores are Unity built-in spheres scaled by the Core transform.',
          'bolts': {}, 'fxPrefabs': {}, 'droids': {}, 'props': {}, 'player': player_fx}
    for p in ('Prefabs/BermsExpanse/DroidBolt_Gunner', 'Prefabs/BermsExpanse/DroidBolt_Lancer', 'Prefabs/OuterBerms/DroidBolt_Sentinel', 'Prefabs/BurnZones/DroidBolt_Scavenger'):
        fx['bolts'][p.split('/')[-1]] = prefab_fx(A + p + '.prefab')
    for p in ('HitFlash', 'CriticalFlash', 'DroidDeathBurst'):
        fx['fxPrefabs'][p] = prefab_fx(A + 'Prefabs/FX/%s.prefab' % p)
    for p in Path(ulib.UNITY / (A + 'Prefabs/BurnZones/FX')).glob('*.prefab'):
        fx['fxPrefabs']['BurnZones/' + p.stem] = prefab_fx(A + 'Prefabs/BurnZones/FX/' + p.name)
    for r in json.loads((OUT / 'droids.json').read_text())['droids']:
        fx['droids'][r['id']] = prefab_fx(r['prefab'])
    for p in ('RangeTarget', 'SalvageCache', 'SalvageHeapNode'):
        fx['props'][p] = prefab_fx(A + 'Prefabs/OuterBerms/%s.prefab' % p)
    fx['meshes'] = pr
    # convenience summary: aim lasers and bolt look numbers
    summ = {}
    for did, d in fx['droids'].items():
        for o in d['objects']:
            for c in o.get('components', []):
                if c['type'] == 'LineRenderer':
                    summ[did] = {'object': o['path'], 'widthMultiplier': c['widthMultiplier'], 'widthCurve': c['widthCurve'], 'colorGradient': c['colorGradient'],
                                 'material': c['materials'][0] if c['materials'] else None,
                                 'runtime': 'FeralDroid: widthMultiplier = lerp(0.012, 0.035, p*p) while winding up; end point lerps toward the target'}
    fx['aimLasers'] = summ
    bs = {}
    for bid, b in fx['bolts'].items():
        s = {}
        for o in b['objects']:
            for c in o.get('components', []):
                if o['path'].endswith('/Core') and c['type'] == 'MeshRenderer': s['coreScale'] = o['local']['scale']; s['coreMaterial'] = c['materials'][0]
                if c['type'] == 'MeshFilter' and o['path'].endswith('/Core'): s['coreMesh'] = c['mesh']
                if c['type'] == 'TrailRenderer': s['trail'] = {k: c[k] for k in ('time', 'widthMultiplier', 'widthCurve', 'colorGradient', 'minVertexDistance')}; s['trailMaterial'] = c['materials'][0] if c['materials'] else None
                if c['type'] == 'ParticleSystem':
                    s.setdefault('particles', {})[o['path'].split('/')[-1]] = {'startColor': c['startColor'], 'startSize': c['startSize'], 'startLifetime': c['startLifetime'],
                                                                              'duration': c['duration'], 'looping': c['looping'], 'emission': c['emission']}
                if c['type'] == 'Light': s.setdefault('lights', {})[o['path'].split('/')[-1]] = c
        bs[bid] = s
    fx['boltSummary'] = bs
    (OUT / 'fx.json').write_text(json.dumps(fx, indent=1, default=float))
    print('weapons', list(w['weapons']), 'props', [k for k in pr if not k.endswith('_note')], 'bolts', list(bs), 'aimLasers', list(summ))


if __name__ == '__main__':
    main()
