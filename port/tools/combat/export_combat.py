"""Export the Outer Berms combat data from the Unity project (read-only) to port/export/combat/.

    python3 port/tools/combat/export_combat.py

Writes (all Unity space: metres, Unity axes, quaternions [x,y,z,w]; C# serialized field names kept):
  droids.json   one record per droid prefab under Prefabs/OuterBerms (FeralDroid, Health, DroidThreat, DroidWeakPoint,
                LootSource and the DroidBolt prefab it fires), plus the bolt prefabs on their own.
  world.json    every DroidEncounter (spawns with world positions), SalvageNode, WardenWaystation, RangeTarget,
                RangeResetStation, BermsTutorial and the player's PlayerCombat tuning from the saved scene.
  report.json   counts and anything that could not be resolved.
Reuses port/tools/characters/unity_scene.py (read-only import)."""
import json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'characters'))
import numpy as np
import unity_scene as U

ROOT = U.ROOT
_orig_init = U.Scene.__init__
def _init(self, path=U.SCENE):
    # model files (.fbx/.glb) referenced as prefab sources are not YAML: treat them as empty documents
    raw = Path(path).read_bytes()
    if not raw.startswith(b'%YAML'):
        self.text = ''; self.d = {}; self.go_comps = {}; self.go_tf = {}; self.wcache = {}; self.children = {}; self.model = str(path); return
    _orig_init(self, path)
U.Scene.__init__ = _init
OUT = ROOT / 'port/export/combat'
OB = 'Assets/AthenHill/Prefabs/OuterBerms'

G = {  # script guids
    'FeralDroid': '2c4f6c5dd728a2d29aa85662ea768fa7', 'Health': '7dcea789fccaa31e384460bea9b8a725',
    'DroidThreat': '4a4d1e9f949a43a4a92605d6327ca5c8', 'DroidWeakPoint': 'c6414e76fd28e33ecad8b5dec2255eb3',
    'LootSource': '2dbf691e0934149e7bc17a1a53215348', 'DroidBolt': '594333aaa0ff435ea92867f93528e400',
    'DroidEncounter': '26a553c1ff65d4f6dbf0112e0105e089', 'SalvageNode': 'c880082a8845edfaf87525edfa72d67c',
    'SalvageCache': '4eebc150f4369464793556b57a57b824', 'WardenWaystation': '3598ae33b8ce4617fa6d92a53eb910e2',
    'RangeTarget': '93fee5e23aeb1ab2d8433a149f267cba', 'RangeResetStation': '68315b91cd409935db4f8c369e7e83db',
    'BermsTutorial': 'ad301e5df1cfbec2ea5fc7a694e6711c', 'PlayerCombat': '659c92d18e241492f9f3cb0f90c5c167',
    'WorldInteractable': '5e84c252aa8195609bd9a07158772638',
}
SKIP = {'m_ObjectHideFlags', 'm_CorrespondingSourceObject', 'm_PrefabInstance', 'm_PrefabAsset', 'm_GameObject',
        'm_Enabled', 'm_EditorHideFlags', 'm_Script', 'm_Name', 'm_EditorClassIdentifier', '__doc', '__fid', '__overrides'}
problems = []


def scalar(v):
    v = v.strip()
    if v == '': return None
    if v.startswith('{'):
        inner = v.strip('{}')
        if 'fileID' in inner:
            fid, guid = U.parse_ref(v)
            return {'ref': fid, 'guid': guid} if fid != '0' else None
        try:
            d = dict(p.strip().split(': ') for p in inner.split(','))
            keys = [k for k in 'xyzw' if k in d] or [k for k in 'rgba' if k in d]
            if keys: return [float(d[k]) for k in keys]
        except ValueError:
            pass
        return v
    if v == '[]': return []
    try:
        return int(v) if re.fullmatch(r'-?\d+', v) else float(v)
    except ValueError:
        return U.yaml_str(v)


def value(raw):
    """A field's raw text (fields() joins block lines) -> JSON value (lists of scalars or of small dicts)."""
    if '\n' not in raw: return scalar(raw)
    first, rest = raw.split('\n', 1)
    if first.strip(): return scalar(first)
    items = []
    for line in rest.split('\n'):
        if not line.strip(): continue
        s = line.strip()
        if s.startswith('- '):
            body = s[2:]
            if re.match(r'^\w+: ', body) and not body.startswith('{'):
                k, _, v = body.partition(': '); items.append({k: scalar(v)})
            else:
                items.append(scalar(body))
        elif items and isinstance(items[-1], dict) and re.match(r'^\w+: ', s):
            k, _, v = s.partition(': '); items[-1][k] = scalar(v)
        elif items and isinstance(items[-1], dict) and re.match(r'^\w+:$', s):
            items[-1][s[:-1]] = None
    return items


def comp_fields(f):
    return {k: value(v) for k, v in f.items() if k not in SKIP and isinstance(v, str)}


def asset_of(ref):
    """{'ref','guid'} -> Assets/... path (or None)."""
    if not ref or not isinstance(ref, dict) or not ref.get('guid'): return None
    return U.guid_path(ref['guid'])


def resolve_refs(fields, doc, keep_scene=True):
    """Replace object references: assets by their path (and '#fileID' when not the main object), scene objects by
    their hierarchy path."""
    def fix(v):
        if isinstance(v, dict) and set(v) == {'ref', 'guid'}:
            if v['guid']:
                p = U.guid_path(v['guid'])
                return {'asset': p, 'fileID': v['ref']}
            fid = v['ref']
            if fid in doc.d:
                cls = doc.cls(fid)
                tf = fid if cls in ('4', '224') else (doc.go_tf.get(fid) if cls == '1' else doc.tf_of_comp(fid) if not doc.d[fid][1] else None)
                return {'scene': doc.path(tf) if tf else None, 'fileID': fid}
            return {'scene': None, 'fileID': fid}
        if isinstance(v, list): return [fix(x) for x in v]
        if isinstance(v, dict): return {k: fix(x) for k, x in v.items()}
        return v
    return {k: fix(v) for k, v in fields.items()}


def find_comp(doc, go, guid):
    for c in doc.go_comps.get(go, []):
        if doc.cls(c) == '114' and ('guid: ' + guid) in doc.body(c)[:600]: return c
    return None


def root_go(doc):
    for fid, (cls, st, body) in doc.d.items():
        if cls == '4' and not st and re.search(r'\n  m_Father: \{fileID: 0\}', body): return doc.go_of(fid), fid
    return None, None


def local_path(doc, tf, root_tf):
    if tf in ('0', None): return ''
    try:
        full = doc.path(tf)
    except Exception:
        return '?'
    rootp = doc.path(root_tf) if root_tf else ''
    full = full or ''
    if rootp and full.startswith(rootp): full = full[len(rootp):].lstrip('/')
    return full


def _safe_local(pf, inst, rtf):
    try:
        return tr(np.linalg.inv(pf.world(rtf)) @ pf.instance_world(inst))
    except Exception as e:
        problems.append('instance local %s' % e); return None


def tr(M):
    p, q, s = U.mat_to_tr(M)
    return {'position': [round(x, 5) for x in p], 'rotation': [round(x, 6) for x in q], 'scale': [round(x, 5) for x in s]}


# ---------------------------------------------------------------------------------------------------- prefabs
def variant_record(path, pf):
    """A prefab variant: the base prefab's record with this variant's overrides applied to its components."""
    inst = next(fid for fid, (cls, st, body) in pf.d.items() if cls == '1001' and 'm_TransformParent: {fileID: 0}' in body)
    src = pf.instance_source(inst)
    rec = prefab_record(src)
    rec = json.loads(json.dumps(rec, default=str))
    rec['id'] = Path(path).stem; rec['prefab'] = path; rec['variantOf'] = src
    sguid = re.search(r'm_SourcePrefab: \{fileID: (-?\d+), guid: (\w+)', pf.body(inst)).group(2)
    ov = pf.instance_overrides(inst)
    applied = []
    for key, comp in list(rec.items()):
        if not isinstance(comp, dict) or '__fid' not in comp: continue
        for prop, (val, obj) in ov.get((comp['__fid'], sguid), {}).items():
            if '.' in prop and prop.split('.')[0] in comp and isinstance(comp[prop.split('.')[0]], list) and prop.split('.')[1] in 'xyzwrgba':
                base, c = prop.split('.', 1); i = 'xyzw'.index(c) if c in 'xyzw' else 'rgba'.index(c)
                if i < len(comp[base]): comp[base][i] = scalar(val); applied.append(prop)
            elif '.' not in prop and '[' not in prop:
                if obj and obj.strip() not in ('', '{fileID: 0}'):
                    r = scalar(obj); comp[prop] = {'asset': asset_of(r), 'fileID': r['ref']} if isinstance(r, dict) and r.get('guid') else {'overrideRef': obj}
                else:
                    comp[prop] = scalar(val)
                applied.append(prop)
    rt, rg = U.Scene.instance_root_ids(pf, inst) if hasattr(pf, 'instance_root_ids') else (None, None)
    t, r, sc = pf.instance_root_local(inst)
    rec['rootScale'] = sc
    rec['variantOverrides'] = sorted(set(applied))
    return rec


def prefab_record(path):
    pf = U.prefab(path)
    go, rtf = root_go(pf)
    if go is None: return variant_record(path, pf)
    rec = {'id': Path(path).stem, 'prefab': path, 'rootScale': None}
    rec['rootScale'] = U.mat_to_tr(pf.world(rtf))[2]
    for name in ('FeralDroid', 'Health', 'DroidThreat', 'DroidWeakPoint', 'LootSource', 'DroidBolt', 'RangeTarget', 'SalvageNode', 'SalvageCache'):
        c = find_comp(pf, go, G[name])
        if not c: continue
        f = resolve_refs(comp_fields(U.fields(pf.body(c))), pf)
        # scene refs inside the prefab: keep the path relative to the prefab root plus the local transform
        for k, v in list(f.items()):
            if isinstance(v, dict) and 'scene' in v and v.get('scene'):
                tf = v['fileID'] if pf.cls(v['fileID']) in ('4',) else pf.go_tf.get(v['fileID']) if pf.cls(v['fileID']) == '1' else pf.tf_of_comp(v['fileID'])
                if tf:
                    v['path'] = local_path(pf, tf, rtf)
                    v['local'] = tr(np.linalg.inv(pf.world(rtf)) @ pf.world(tf))
        f['__fid'] = c
        rec[name[0].lower() + name[1:]] = f
    # renderers and colliders, for the importer's visuals (names only; geometry comes from the model files)
    rec['hierarchy'] = []
    for fid, (cls, st, body) in pf.d.items():
        if cls == '4' and not st:
            rec['hierarchy'].append({'path': local_path(pf, fid, rtf), 'local': tr(np.linalg.inv(pf.world(rtf)) @ pf.world(fid)),
                                     'active': pf.go_active(pf.go_of(fid))})
    meshes = []
    for fid, (cls, st, body) in pf.d.items():
        if cls in ('137', '33'):  # SkinnedMeshRenderer, MeshFilter
            m = re.search(r'\n  m_Mesh: (\{[^}]*\})', body)
            ref = scalar(m.group(1)) if m else None
            meshes.append({'kind': 'skinned' if cls == '137' else 'static', 'go': local_path(pf, pf.tf_of_comp(fid), rtf) if pf.tf_of_comp(fid) else None,
                           'mesh': {'asset': asset_of(ref), 'fileID': ref['ref']} if ref else None})
        if cls == '1001':
            src = pf.instance_source(fid)
            try:
                nm = pf.instance_name(fid) if src and src.endswith('.prefab') else (U.yaml_str(pf.mods(fid).get(next((k for k in pf.mods(fid) if k[1] == 'm_Name'), None), ('', None))[0]) if any(k[1] == 'm_Name' for k in pf.mods(fid)) else None)
            except Exception as e:
                nm = None
            meshes.append({'kind': 'prefabInstance', 'source': src, 'name': nm,
                           'parent': local_path(pf, pf.instance_parent(fid), rtf), 'local': _safe_local(pf, fid, rtf)})
    rec['meshes'] = meshes
    cols = []
    for fid, (cls, st, body) in pf.d.items():
        if cls in ('65', '136', '135'):
            t = pf.tf_of_comp(fid)
            f = U.fields(body)
            cols.append({'type': {'65': 'box', '136': 'capsule', '135': 'sphere'}[cls], 'go': local_path(pf, t, rtf) if t else None,
                         'local': tr(np.linalg.inv(pf.world(rtf)) @ pf.world(t)) if t else None,
                         'isTrigger': f.get('m_IsTrigger', '0').strip() == '1',
                         'center': scalar(f.get('m_Center', '')), 'size': scalar(f.get('m_Size', '')),
                         'radius': scalar(f.get('m_Radius', '')), 'height': scalar(f.get('m_Height', '')), 'direction': scalar(f.get('m_Direction', ''))})
    rec['colliders'] = cols
    rb = [fid for fid, (cls, st, b) in pf.d.items() if cls == '54']
    rec['rigidbody'] = bool(rb)
    return rec


def droids():
    out, bolts = [], {}
    extra = set()
    try:
        for e in json.load(open(OUT / 'world.json'))['encounters']:
            for sp in e['spawns']:
                if sp['prefab'] and not sp['prefab'].startswith(OB + '/'): extra.add(sp['prefab'])
    except FileNotFoundError:
        pass
    files = [OB + '/' + p.name for p in sorted((ROOT / 'unity/AthenHill' / OB).glob('*.prefab'))] + sorted(extra)
    for rel in files:
        rec = prefab_record(rel)
        if 'feralDroid' in rec:
            bp = (rec['feralDroid'].get('boltPrefab') or {}).get('asset') if isinstance(rec['feralDroid'].get('boltPrefab'), dict) else None
            if bp: bolts[bp] = None
            out.append(rec)
        elif 'droidBolt' in rec:
            bolts[rel] = rec
    for bp in list(bolts):
        if bolts[bp] is None: bolts[bp] = prefab_record(bp)
    return out, [v for v in bolts.values() if v]


# ---------------------------------------------------------------------------------------------------- scene
def scene_components(sc, guid):
    """(anchor, fields, path, world matrix, active) for every component with this script in the saved scene: plain
    components, stripped (overridden) prefab-instance components, and prefab instances whose source prefab root or
    any child carries the script (with the instance's overrides applied)."""
    seen = []
    for fid, (cls, st, body) in sc.d.items():
        if cls != '114': continue
        if not st:
            if ('guid: ' + guid) not in body[:600]: continue
            f = U.resolve_fields(sc, fid); tf = sc.tf_of_comp(fid)
            seen.append(('c' + fid, f, sc.path(tf), sc.world(tf), sc.active_in_hierarchy(tf), fid))
    handled = set()
    for inst, (cls, st, body) in sc.d.items():
        if cls != '1001': continue
        src = sc.instance_source(inst)
        if not src or not src.endswith('.prefab'): continue
        try:
            pf = U.prefab(src)
        except Exception as e:
            problems.append('prefab %s: %s' % (src, e)); continue
        rgo, rtf = root_go(pf)
        for c in pf.go_comps.get(rgo, []) + [x for g, cs in pf.go_comps.items() if g != rgo for x in cs]:
            if pf.cls(c) != '114' or pf.d[c][1] or ('guid: ' + guid) not in pf.body(c)[:600]: continue
            pguid = re.search(r'm_SourcePrefab: \{fileID: (-?\d+), guid: (\w+)', body).group(2)
            ov = sc.instance_overrides(inst).get((c, pguid), {})
            f = U.apply_overrides(U.fields(pf.body(c)), ov); f['__doc'] = pf
            ctf = pf.tf_of_comp(c)
            M = sc.instance_world(inst) @ (np.linalg.inv(pf.world(rtf)) @ pf.world(ctf))
            nm = sc.anchor_path(('pi', inst)); lp = local_path(pf, ctf, rtf)
            seen.append(('i' + inst + ':' + c, f, nm + ('/' + lp if lp else ''), M, sc.anchor_active(('pi', inst)), None))
            handled.add(inst)
    return seen


def world():
    sc = U.Scene()
    w = {'schema': 'ashfall-port/combat-world/1', 'scene': 'Assets/AthenHill/Scenes/AthenHill.unity'}

    def base(entry):
        key, f, path, M, active, fid = entry
        r = {'path': path, 'active': bool(active)}; r.update(tr(M))
        return r, f

    def scene_point(ref):
        """A scene transform reference -> its world position/rotation."""
        if not isinstance(ref, dict) or ref.get('guid') or ref.get('ref') in (None, '0'): return None
        fid = ref['ref']
        if fid not in sc.d: return None
        cls = sc.cls(fid)
        tf = fid if cls == '4' else sc.go_tf.get(fid) if cls == '1' else sc.tf_of_comp(fid)
        if not tf: return None
        r = {'path': sc.path(tf)}; r.update(tr(sc.world(tf))); return r

    encs = []
    for e in scene_components(sc, G['DroidEncounter']):
        r, f = base(e)
        raw = comp_fields(f)
        r['fields'] = {k: v for k, v in raw.items() if k not in ('spawns', 'player', 'session')}
        r['spawns'] = []
        for s in raw.get('spawns') or []:
            pref = s.get('prefab') if isinstance(s, dict) else None
            pt = scene_point(s.get('point')) if isinstance(s, dict) else None
            r['spawns'].append({'prefab': asset_of(pref), 'droid': Path(asset_of(pref)).stem if asset_of(pref) else None, 'point': pt})
        r['id'] = r['path']
        encs.append(r)
    w['encounters'] = encs

    def simple(name, drop=()):
        out = []
        for e in scene_components(sc, G[name]):
            r, f = base(e)
            r['fields'] = {k: v for k, v in resolve_refs(comp_fields(f), sc).items() if k not in drop}
            r['id'] = r['path']
            out.append(r)
        return out

    w['salvageNodes'] = simple('SalvageNode', ('crafting', 'readyLight', 'readyMotes'))
    w['waystations'] = simple('WardenWaystation', ('session', 'player', 'foundLights'))
    for ws in w['waystations']:
        ref = ws['fields'].get('respawnPoint')
        if isinstance(ref, dict) and ref.get('fileID'): ws['respawn'] = scene_point({'ref': ref['fileID'], 'guid': None})
    w['rangeTargets'] = simple('RangeTarget', ('clang', 'sparks'))
    w['rangeResetStations'] = simple('RangeResetStation', ('session',))
    tut = simple('BermsTutorial', ('session', 'combat'))
    for t in tut:
        F = t['fields']
        for k in ('locker', 'briefingWarden', 'gateMarker', 'firstContact', 'depot'):
            ref = F.get(k)
            if isinstance(ref, dict) and ref.get('fileID'): t[k] = scene_point({'ref': ref['fileID'], 'guid': None})
        t['targets'] = [x.get('scene') if isinstance(x, dict) else None for x in (F.get('targets') or [])]
    w['tutorial'] = tut
    pc = simple('PlayerCombat')
    for p in pc:
        ref = p['fields'].get('respawnPoint')
        if isinstance(ref, dict) and ref.get('fileID'): p['respawn'] = scene_point({'ref': ref['fileID'], 'guid': None})
    w['playerCombat'] = pc
    w['worldInteractables'] = [x for x in simple('WorldInteractable') if any(s in x['path'] for s in ('Range', 'range', 'locker', 'Locker', 'Waystation', 'waystation'))]
    return w


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w = world()
    json.dump(w, open(OUT / 'world.json', 'w'), indent=1)
    d, bolts = droids()
    json.dump({'schema': 'ashfall-port/combat-droids/1', 'droids': d, 'bolts': bolts}, open(OUT / 'droids.json', 'w'), indent=1, default=str)
    rep = {'droids': [x['id'] for x in d], 'bolts': [x['id'] for x in bolts],
           'counts': {k: len(v) for k, v in w.items() if isinstance(v, list)},
           'encounterSpawns': sum(len(e['spawns']) for e in w['encounters']), 'problems': problems}
    json.dump(rep, open(OUT / 'report.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
