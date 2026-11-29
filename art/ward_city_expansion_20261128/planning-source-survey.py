"""Read-only, CPU-only planning snapshot; never imports Unity or changes assets."""
import copy
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCENE = ROOT / 'unity/AthenHill/Assets/AthenHill/Scenes/AthenHill.unity'
HERE = Path(__file__).resolve().parent


def blocks(text):
    pieces = re.split(r'^--- !u!(\d+) &(-?\d+)([^\n]*)\n', text, flags=re.M)
    for i in range(1, len(pieces), 4):
        kind, ident, flags, body = pieces[i:i + 4]
        yield int(kind), int(ident), flags, body


def field(body, key):
    match = re.search(r'^  ' + re.escape(key) + r': (.*)$', body, re.M)
    return match.group(1) if match else None


def ref(body, key):
    value = field(body, key)
    return int(re.search(r'fileID: (-?\d+)', value).group(1)) if value else 0


def vector(body, key, default):
    value = field(body, key)
    return [float(x) for x in re.findall(r'[xyzw]: ([^,}]+)', value)] if value else default


def matrix(p, q, s):
    x, y, z, w = q
    rotation = np.array([
        [1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)],
        [2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)],
        [2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)],
    ])
    result = np.eye(4)
    result[:3, :3] = rotation @ np.diag(s)
    result[:3, 3] = p
    return result


def components(v, keys):
    return [v[k] for k in keys]


def main():
    raw = SCENE.read_bytes()
    scene_blocks = list(blocks(raw.decode()))
    gos, transforms = {}, {}
    for kind, ident, flags, body in scene_blocks:
        if 'stripped' in flags:
            continue
        if kind == 1:
            gos[ident] = {'name': yaml.safe_load(field(body, 'm_Name') or "''"),
                          'active': field(body, 'm_IsActive') == '1'}
        elif kind == 4:
            transforms[ident] = {
                'go': ref(body, 'm_GameObject'), 'parent': ref(body, 'm_Father'),
                'matrix': matrix(vector(body, 'm_LocalPosition', [0, 0, 0]),
                                 vector(body, 'm_LocalRotation', [0, 0, 0, 1]),
                                 vector(body, 'm_LocalScale', [1, 1, 1])),
            }

    def world(ident):
        tr = transforms[ident]
        return world(tr['parent']) @ tr['matrix'] if tr['parent'] in transforms else tr['matrix']

    def path(ident):
        tr = transforms[ident]
        prefix = path(tr['parent']) + '/' if tr['parent'] in transforms else ''
        return prefix + gos.get(tr['go'], {}).get('name', '?')

    def active(ident):
        tr = transforms[ident]
        return gos.get(tr['go'], {}).get('active', False) and (
            active(tr['parent']) if tr['parent'] in transforms else True)

    prefabs = ROOT / 'unity/AthenHill/Assets/AthenHill/Prefabs'
    sources = {}
    for folder in ['WardBuildings', 'PerimeterWalls', 'WestGateArches', 'WardLife', 'Hydroponics']:
        for p in (prefabs / folder).glob('*.prefab'):
            guid = re.search(r'^guid: (\w+)', Path(str(p) + '.meta').read_text(), re.M).group(1)
            data = {}
            for kind, ident, flags, body in blocks(p.read_text()):
                if kind in [1, 4, 65] and 'stripped' not in flags:
                    data[ident] = (kind, next(iter(yaml.load(body, Loader=yaml.CSafeLoader).values())))
            sources[guid] = (p, data)

    rows = []
    for kind, ident, flags, body in scene_blocks:
        if kind != 1001:
            continue
        source = field(body, 'm_SourcePrefab') or ''
        match = re.search(r'guid: (\w+)', source)
        if not match or match.group(1) not in sources:
            continue
        source_path, base = sources[match.group(1)]
        data = copy.deepcopy(base)
        instance = next(iter(yaml.load(body, Loader=yaml.CSafeLoader).values()))
        mod = instance['m_Modification']
        for override in mod.get('m_Modifications', []):
            target = data.get(override['target']['fileID'])
            if not target:
                continue
            keys = override['propertyPath'].split('.')
            obj = target[1]
            for key in keys[:-1]:
                obj = obj.get(key, {}) if isinstance(obj, dict) else {}
            if isinstance(obj, dict) and keys[-1] in obj:
                old = obj[keys[-1]]
                if keys[0] in ['m_LocalPosition', 'm_LocalRotation', 'm_LocalScale']:
                    obj[keys[-1]] = float(override['value'])
                else:
                    obj[keys[-1]] = type(old)(override['value']) if isinstance(old, (float, int)) else override['value']
        pt = {key: value for key, (k, value) in data.items() if k == 4}
        go_to_t = {value['m_GameObject']['fileID']: key for key, value in pt.items()}
        parent = mod['m_TransformParent']['fileID']
        parent_world = world(parent) if parent in transforms else np.eye(4)
        parent_path = path(parent) if parent in transforms else '<root-or-unresolved>'
        parent_active = active(parent) if parent in transforms else parent == 0

        def prefab_world(t):
            tr = pt[t]
            local = matrix(components(tr['m_LocalPosition'], 'xyz'),
                           components(tr['m_LocalRotation'], 'xyzw'),
                           components(tr['m_LocalScale'], 'xyz'))
            father = tr['m_Father']['fileID']
            return (prefab_world(father) if father in pt else parent_world) @ local

        def prefab_active(t):
            tr = pt[t]
            go = data.get(tr['m_GameObject']['fileID'])
            father = tr['m_Father']['fileID']
            return bool(go and go[1].get('m_IsActive', 0)) and (
                prefab_active(father) if father in pt else parent_active)

        roots = [t for t, v in pt.items() if v['m_Father']['fileID'] == 0]
        root_t = roots[0] if roots else None
        bounds = []
        count = 0
        for cid, (k, collider) in data.items():
            if k != 65 or not collider.get('m_Enabled') or collider.get('m_IsTrigger'):
                continue
            t = go_to_t.get(collider['m_GameObject']['fileID'])
            if t is None or not prefab_active(t):
                continue
            verts = np.array([[x, y, z, 1.] for x in [-.5, .5] for y in [-.5, .5] for z in [-.5, .5]])
            verts[:, :3] = verts[:, :3] * components(collider['m_Size'], 'xyz') + components(collider['m_Center'], 'xyz')
            bounds.append((prefab_world(t) @ verts.T).T[:, :3])
            count += 1
        if not root_t:
            continue
        name = data.get(pt[root_t]['m_GameObject']['fileID'], (0, {}))[1].get('m_Name')
        verts = np.concatenate(bounds) if bounds else None
        rows.append({'scene_prefab_id': ident, 'source': str(source_path.relative_to(ROOT)),
                     'parent': parent_path, 'name': name, 'active': prefab_active(root_t),
                     'root_position': prefab_world(root_t)[:3, 3].tolist(),
                     'active_box_count': count,
                     'active_box_bounds_xyz': [verts.min(axis=0).tolist(), verts.max(axis=0).tolist()] if verts is not None else None,
                     'removed_components': len(mod.get('m_RemovedComponents', []))})

    normal_obstacles = []
    normal_go_to_t = {v['go']: k for k, v in transforms.items()}
    for kind, ident, flags, body in scene_blocks:
        if kind != 65 or 'stripped' in flags:
            continue
        t = normal_go_to_t.get(ref(body, 'm_GameObject'))
        if t is None:
            continue
        object_path = path(t)
        if not re.search('boundary|quonset|hydroponics|gate|north wall', object_path, re.I):
            continue
        verts = np.array([[x, y, z, 1.] for x in [-.5, .5] for y in [-.5, .5] for z in [-.5, .5]])
        verts[:, :3] = verts[:, :3] * vector(body, 'm_Size', [0, 0, 0]) + vector(body, 'm_Center', [0, 0, 0])
        verts = (world(t) @ verts.T).T[:, :3]
        normal_obstacles.append({'path': object_path, 'active': active(t),
                                 'enabled': field(body, 'm_Enabled') == '1',
                                 'bounds_xyz': [verts.min(axis=0).tolist(), verts.max(axis=0).tolist()]})

    result = {'source': str(SCENE.relative_to(ROOT)), 'sha256': hashlib.sha256(raw).hexdigest(),
              'scope': 'Provisional saved-source snapshot during owner qualification. Selected prefab families only; resolves serialized transform/property overrides and active normal parent chains. BoxColliders only; excludes MeshColliders, imported renderer bounds, nested prefab colliders and removed-component effects. No physics/ground/clearance claim. Old disabled instances remain reported as inactive.',
              'instances': rows, 'normal_box_obstacles': normal_obstacles}
    (HERE / 'planning-prefab-bounds.json').write_text(json.dumps(result, indent=2) + '\n')
    for row in rows:
        if row['active'] and (row['source'].split('/')[-2] == 'WardBuildings' or 'North wall' in row['parent']):
            print(row['parent'], row['name'], row['root_position'], row['active_box_bounds_xyz'])


if __name__ == '__main__':
    main()
