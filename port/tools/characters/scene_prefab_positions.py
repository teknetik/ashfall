"""World transforms of a prefab's instances in a Unity scene YAML (read-only text parse).
python3 scene_prefab_positions.py Scene.unity Prefab.prefab [...]"""
import re, sys, json
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__file__))
import glblib as G

DOC = re.compile(r'^--- !u!(\d+) &(-?\d+)( stripped)?$', re.M)

def docs(text):
    idx = [(m.start(), m.group(1), m.group(2), bool(m.group(3))) for m in DOC.finditer(text)]
    out = {}
    for k, (s, cls, fid, stripped) in enumerate(idx):
        e = idx[k + 1][0] if k + 1 < len(idx) else len(text)
        out[fid] = (cls, stripped, text[s:e])
    return out

def vec(body, key, n):
    m = re.search(r'\n  ' + key + r': \{([^}]*)\}', body)
    if not m: return None
    d = dict(p.strip().split(': ') for p in m.group(1).split(','))
    return [float(d[c]) for c in 'xyzw'[:n]]

def ref(body, key):
    m = re.search(r'\n  ' + key + r': \{fileID: (-?\d+)', body); return m.group(1) if m else None

ASSETS = None
def find_by_guid(guid):
    import subprocess
    r = subprocess.run(['grep', '-rl', '--include=*.meta', '^guid: ' + guid, ASSETS], capture_output=True, text=True).stdout.splitlines()
    return r[0][:-5] if r else None

def prefab_root_transform(prefab_text):
    for fid, (cls, st, body) in docs(prefab_text).items():
        if cls == '4' and re.search(r'\n  m_Father: \{fileID: 0\}', body): return fid, body
    # prefab variant: the root is a stripped transform of the top-level PrefabInstance (m_TransformParent 0)
    D = docs(prefab_text)
    top = [f for f, (c, st, b) in D.items() if c == '1001' and 'm_TransformParent: {fileID: 0}' in b]
    for fid, (cls, st, body) in D.items():
        if cls == '4' and st and top and ('m_PrefabInstance: {fileID: %s}' % top[0]) in body: return fid, body
    if top:
        # old-style variant without stripped docs: Unity's id for an object inside a prefab instance is
        # (source fileID XOR instance fileID) & 0x7FFFFFFFFFFFFFFF
        g = re.search(r'm_SourcePrefab: \{fileID: 100100000, guid: (\w+)', D[top[0]][2]).group(1)
        base = find_by_guid(g); bfid, _ = prefab_root_transform(open(base).read())
        return str((int(bfid) ^ int(top[0])) & 0x7FFFFFFFFFFFFFFF), None
    raise SystemExit('no root transform')

class Scene:
    def __init__(self, path):
        self.text = open(path).read(); self.d = docs(self.text); self.cache = {}
    def mods(self, inst):
        body = self.d[inst][2]; r = {}
        for m in re.finditer(r'- target: \{fileID: (-?\d+), guid: (\w+), type: 3\}\n\s+propertyPath: (.*)\n\s+value: (.*)\n', body):
            r[(m.group(1), m.group(3))] = m.group(4)
        return r
    def name_of_go(self, go):
        if go not in self.d: return None
        m = re.search(r'\n  m_Name: (.*)', self.d[go][2]); return m.group(1) if m else None
    def world(self, tf):
        if tf in ('0', None): return np.eye(4)
        if tf in self.cache: return self.cache[tf]
        cls, stripped, body = self.d[tf]
        if stripped:
            # transform inside a prefab instance: only the instance root is resolvable here
            inst = ref(body, 'm_PrefabInstance'); src = ref(body, 'm_CorrespondingSourceObject')
            M = self.instance_world(inst, src)
        else:
            L = G.trs(vec(body, 'm_LocalPosition', 3), vec(body, 'm_LocalRotation', 4), vec(body, 'm_LocalScale', 3))
            M = self.world(ref(body, 'm_Father')) @ L
        self.cache[tf] = M; return M
    def instance_world(self, inst, root_tf_fid, prefab_root_body=None):
        body = self.d[inst][2]; parent = ref(body.replace('\n    m_TransformParent', '\n  m_TransformParent'), 'm_TransformParent')
        mo = self.mods(inst)
        def get(prop, n, default):
            vals = [mo.get((root_tf_fid, prop + '.' + c)) for c in 'xyzw'[:n]]
            return [float(v) if v is not None else dflt for v, dflt in zip(vals, default)]
        L = G.trs(get('m_LocalPosition', 3, [0, 0, 0]), get('m_LocalRotation', 4, [0, 0, 0, 1]), get('m_LocalScale', 3, [1, 1, 1]))
        return self.world(parent) @ L, parent

def chain(scene, tf):
    names = []
    while tf not in ('0', None):
        cls, st, body = scene.d[tf]
        if st: names.append('<prefab instance child>'); break
        names.append(scene.name_of_go(ref(body, 'm_GameObject'))); tf = ref(body, 'm_Father')
    return '/'.join(reversed(names))

if __name__ == '__main__':
    import os
    ASSETS = os.path.abspath(os.path.join(os.path.dirname(sys.argv[1]), '..', '..'))
    sc = Scene(sys.argv[1]); out = []
    for pf in sys.argv[2:]:
        guid = re.search(r'guid: (\w+)', open(pf + '.meta').read()).group(1)
        root_fid, _ = prefab_root_transform(open(pf).read())
        for fid, (cls, st, body) in sc.d.items():
            if cls == '1001' and ('guid: ' + guid) in body.split('m_SourcePrefab')[-1]:
                (M, parent) = sc.instance_world(fid, root_fid)
                mo = sc.mods(fid); name = next((v for (t, p), v in mo.items() if p == 'm_Name'), None)
                active = next((v for (t, p), v in mo.items() if p == 'm_IsActive'), None)
                s = np.linalg.norm(M[:3, :3], axis=0)
                out.append({'prefab': pf.split('Assets/')[-1], 'instance': fid, 'name': name, 'parentPath': chain(sc, parent), 'isActiveOverride': active,
                            'worldPosition': M[:3, 3].round(3).tolist(), 'worldScale': s.round(3).tolist()})
    print(json.dumps(out, indent=1))
