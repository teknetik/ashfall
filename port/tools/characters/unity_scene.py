"""Read-only parser for the Unity scene YAML (AthenHill.unity): documents, GameObjects, transforms, hierarchy paths,
world matrices (including prefab-instance roots), components and MonoBehaviour fields.
Plain python3 + numpy. Everything stays in Unity space (metres, left-handed, +Y up)."""
import re, os
from pathlib import Path
import numpy as np
import glblib as G

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / 'unity/AthenHill/Assets'
SCENE = ASSETS / 'AthenHill/Scenes/AthenHill.unity'
DOC = re.compile(r'^--- !u!(\d+) &(-?\d+)( stripped)?$', re.M)

_GUIDS = None
def guid_path(guid):
    """Assets/... path for a guid (from the .meta files)."""
    global _GUIDS
    if _GUIDS is None:
        _GUIDS = {}
        cache = ROOT / 'port/export/characters/.guidmap.txt'
        if not cache.exists():
            import subprocess
            out = subprocess.run(['grep', '-r', '--include=*.meta', '-H', '^guid:', '.'], cwd=ASSETS, capture_output=True, text=True).stdout
            cache.write_text(out.replace('.meta:guid: ', ' '))
        for line in cache.read_text().splitlines():
            p, g = line.rsplit(' ', 1); _GUIDS[g] = 'Assets/' + p[2:]
    return _GUIDS.get(guid)

def yaml_str(v):
    """Decode a YAML scalar as Unity writes names: plain, or double-quoted with \\xNN / \\uNNNN escapes."""
    v = v.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return v[1:-1].encode('latin-1', 'backslashreplace').decode('unicode_escape').encode('latin-1').decode('utf-8', 'replace') if False else \
            re.sub(r'\\x([0-9A-Fa-f]{2})|\\u([0-9A-Fa-f]{4})|\\(.)', lambda m: chr(int(m.group(1) or m.group(2), 16)) if (m.group(1) or m.group(2)) else m.group(3), v[1:-1])
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'": return v[1:-1].replace("''", "'")
    return v

def parse_ref(s):
    """'{fileID: 7400000, guid: abc, type: 2}' -> (fileID, guid|None)."""
    m = re.search(r'fileID: (-?\d+)(?:, guid: (\w+))?', s or '')
    return (m.group(1), m.group(2)) if m else ('0', None)

def fields(body):
    """Top-level MonoBehaviour fields: name -> raw string (block values joined)."""
    out = {}; key = None
    for line in body.split('\n')[1:]:
        if line.startswith('  ') and not line.startswith('   ') and not line.startswith('  - '):
            k, _, v = line[2:].partition(':'); key = k; out[key] = v.strip()
        elif key is not None:
            out[key] += '\n' + line
    return out

def vec(s, n):
    d = dict(p.strip().split(': ') for p in s.strip().strip('{}').split(','))
    return [float(d[c]) for c in 'xyzw'[:n]]

class Scene:
    def __init__(self, path=SCENE):
        self.text = Path(path).read_text()
        idx = [(m.start(), m.group(1), m.group(2), bool(m.group(3))) for m in DOC.finditer(self.text)]
        self.d = {}
        for k, (s, cls, fid, st) in enumerate(idx):
            e = idx[k + 1][0] if k + 1 < len(idx) else len(self.text)
            self.d[fid] = (cls, st, self.text[s:e])
        self.go_comps = {}; self.go_tf = {}
        for fid, (cls, st, body) in self.d.items():
            if st: continue
            m = re.search(r'\n  m_GameObject: \{fileID: (-?\d+)\}', body)
            if m:
                self.go_comps.setdefault(m.group(1), []).append(fid)
                if cls in ('4', '224'): self.go_tf[m.group(1)] = fid
        self.wcache = {}
        self.children = {}
        for fid, (cls, st, body) in self.d.items():
            if cls in ('4', '224') and not st:
                f = re.search(r'\n  m_Father: \{fileID: (-?\d+)\}', body)
                if f: self.children.setdefault(f.group(1), []).append(fid)
        # prefab instances parented under a scene transform
        for fid, (cls, st, body) in self.d.items():
            if cls == '1001':
                m = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', body)
                if m: self.children.setdefault(m.group(1), []).append('pi:' + fid)

    def body(self, fid): return self.d[fid][2]
    def cls(self, fid): return self.d[fid][0]
    def go_name(self, go):
        if go not in self.d: return None
        m = re.search(r'\n  m_Name: (.*)', self.d[go][2]); return yaml_str(m.group(1)) if m else None
    def go_active(self, go):
        m = re.search(r'\n  m_IsActive: (\d)', self.d[go][2]); return (m.group(1) == '1') if m else True
    def go_of(self, comp):
        m = re.search(r'\n  m_GameObject: \{fileID: (-?\d+)\}', self.d[comp][2]); return m.group(1) if m else None
    def father(self, tf):
        cls, st, body = self.d[tf]
        if st: return None
        m = re.search(r'\n  m_Father: \{fileID: (-?\d+)\}', body); return m.group(1) if m else '0'
    def path(self, tf):
        names = []
        while tf not in ('0', None):
            cls, st, body = self.d[tf]
            if st:
                inst = re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', body).group(1)
                nm = self.instance_name(inst) or '<prefab>'
                names.append(nm); tf = self.instance_parent(inst); continue
            names.append(self.go_name(self.go_of(tf))); tf = self.father(tf)
        return '/'.join(reversed(names))
    def active_in_hierarchy(self, tf):
        while tf not in ('0', None):
            cls, st, body = self.d[tf]
            if st:
                inst = re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', body).group(1); tf = self.instance_parent(inst); continue
            if not self.go_active(self.go_of(tf)): return False
            tf = self.father(tf)
        return True
    def mods(self, inst):
        body = self.d[inst][2]; r = {}
        for m in re.finditer(r'- target: \{fileID: (-?\d+), guid: (\w+), type: 3\}\n\s+propertyPath: (.*)\n\s+value: (.*)\n(\s+objectReference: (.*)\n)?', body):
            r[(m.group(1), m.group(3))] = (m.group(4), m.group(6))
        return r
    def instance_name(self, inst):
        rt, rg = self.instance_root_ids(inst)
        mo = self.mods(inst)
        v = mo.get((rg, 'm_Name')) if rg else None
        if v is None: v = next(((vv, o) for (t, p), (vv, o) in mo.items() if p == 'm_Name'), None)
        if v is None and rg:
            src = prefab(self.instance_source(inst)); return src.go_name(rg)
        return yaml_str(v[0]) if v else None
    def instance_root_ids(self, inst):
        """(root transform fid, root GameObject fid) of the instance's source prefab."""
        if not hasattr(self, '_rootids'): self._rootids = {}
        if inst not in self._rootids:
            src = self.instance_source(inst); r = (None, None)
            if src:
                pf = prefab(src)
                for fid, (cls, st, body) in pf.d.items():
                    if cls == '4' and not st and re.search(r'\n  m_Father: \{fileID: 0\}', body):
                        r = (fid, pf.go_of(fid)); break
                else:
                    # variant: root is a stripped transform of a nested instance
                    for fid, (cls, st, body) in pf.d.items():
                        if cls == '1001' and 'm_TransformParent: {fileID: 0}' in body:
                            tf, go = pf.instance_root_ids(fid)
                            # ids inside a nested instance: (source id XOR instance id) & 0x7FFF...
                            mk = lambda x: str((int(x) ^ int(fid)) & 0x7FFFFFFFFFFFFFFF) if x else None
                            r = (mk(tf), mk(go)); break
            self._rootids[inst] = r
        return self._rootids[inst]
    def instance_parent(self, inst):
        m = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', self.d[inst][2]); return m.group(1) if m else '0'
    def instance_source(self, inst):
        m = re.search(r'm_SourcePrefab: \{fileID: (-?\d+), guid: (\w+)', self.d[inst][2]); return guid_path(m.group(2)) if m else None
    def instance_root_local(self, inst):
        """Local TRS of the instance root from the overrides (the root transform carries m_LocalPosition etc.)."""
        mo = self.mods(inst); best = self.instance_root_ids(inst)[0]
        if best is None:
            for (t, p), (v, o) in mo.items():
                if p.startswith('m_LocalPosition.'): best = t; break
        def get(prop, n, default):
            vals = [mo.get((best, prop + '.' + c), (None, None))[0] for c in 'xyzw'[:n]]
            return [float(v) if v is not None else d for v, d in zip(vals, default)]
        return get('m_LocalPosition', 3, [0, 0, 0]), get('m_LocalRotation', 4, [0, 0, 0, 1]), get('m_LocalScale', 3, [1, 1, 1])
    def world(self, tf):
        if tf in ('0', None): return np.eye(4)
        if tf in self.wcache: return self.wcache[tf]
        cls, st, body = self.d[tf]
        if st:
            inst = re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', body).group(1)
            M = self.instance_world(inst)   # approximation: the instance root (children of a model prefab are near it)
        else:
            def v(k, n):
                m = re.search(r'\n  ' + k + r': \{([^}]*)\}', body); return vec(m.group(1), n)
            L = G.trs(v('m_LocalPosition', 3), v('m_LocalRotation', 4), v('m_LocalScale', 3))
            M = self.world(self.father(tf)) @ L
        self.wcache[tf] = M; return M
    def instance_world(self, inst):
        t, r, s = self.instance_root_local(inst)
        return self.world(self.instance_parent(inst)) @ G.trs(t, r, s)
    def behaviours(self, script_guid):
        for fid, (cls, st, body) in self.d.items():
            if cls == '114' and not st and ('guid: ' + script_guid) in body[:600]:
                yield fid, fields(body)
    def comps_of_go(self, go, script_guid=None):
        out = []
        for c in self.go_comps.get(go, []):
            if script_guid is None or ('guid: ' + script_guid) in self.d[c][2][:600]: out.append(c)
        return out
    def tf_of_comp(self, comp): return self.go_tf.get(self.go_of(comp))
    def descendants(self, tf):
        out = []; stack = [tf]
        while stack:
            x = stack.pop()
            for c in self.children.get(x, []):
                out.append(c)
                if not c.startswith('pi:'): stack.append(c)
        return out

    # ---- prefab-instance components ---------------------------------------------------------------------------
    def stripped_info(self, fid):
        """(prefabInstance fid, source fileID, source guid) of a stripped document."""
        b = self.d[fid][2]
        inst = re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', b).group(1)
        m = re.search(r'm_CorrespondingSourceObject: \{fileID: (-?\d+), guid: (\w+)', b)
        return inst, m.group(1), m.group(2)
    def instance_overrides(self, inst):
        """{(target fileID, guid): {propertyPath: (value, objectReference)}} of a PrefabInstance."""
        body = self.d[inst][2]; r = {}
        for m in re.finditer(r'- target: \{fileID: (-?\d+), guid: (\w+), type: 3\}\n\s+propertyPath: (.*)\n\s+value: (.*)\n(\s+objectReference: (.*)\n)?', body):
            r.setdefault((m.group(1), m.group(2)), {})[m.group(3)] = (m.group(4), m.group(6))
        return r

    def comp_tf(self, fid):
        """Scene-level anchor transform for a component: its own GO transform, or for a stripped component the
        transform of the prefab instance root (returned as ('pi', inst)) plus the inner path inside the prefab."""
        cls, st, body = self.d[fid]
        if not st: return self.tf_of_comp(fid), ''
        inst, src_fid, guid = self.stripped_info(fid)
        inner = prefab(guid_path(guid)); itf, ipath = inner.comp_tf(src_fid)
        ip = inner.path(itf) if itf else ''
        ip = ip.split('/', 1)[1] if '/' in ip else ''
        if ipath: ip = (ip + '/' + ipath) if ip else ipath
        return ('pi', inst), ip
    def anchor_path(self, anchor):
        if isinstance(anchor, tuple):
            inst = anchor[1]; pp = self.path(self.instance_parent(inst)) if self.instance_parent(inst) != '0' else ''
            nm = self.instance_name(inst) or '<prefab>'
            return (pp + '/' + nm) if pp else nm
        return self.path(anchor)
    def anchor_world(self, anchor):
        if isinstance(anchor, tuple): return self.instance_world(anchor[1])
        return self.world(anchor)
    def anchor_active(self, anchor):
        if isinstance(anchor, tuple):
            inst = anchor[1]
            rg = self.instance_root_ids(inst)[1]
            act = self.mods(inst).get((rg, 'm_IsActive'), ('1', None))[0]
            if rg and act == '1' and (rg, 'm_IsActive') not in self.mods(inst):
                act = '1' if prefab(self.instance_source(inst)).go_active(rg) else '0'
            return act == '1' and self.active_in_hierarchy(self.instance_parent(inst))
        return self.active_in_hierarchy(anchor)

_PREFABS = {}
def prefab(path):
    p = str(ROOT / 'unity/AthenHill' / path) if not str(path).startswith('/') else str(path)
    if p not in _PREFABS: _PREFABS[p] = Scene(p)
    return _PREFABS[p]

def apply_overrides(f, ov):
    f = dict(f)
    for prop, (val, objref) in ov.items():
        if '.' in prop or '[' in prop:
            # array or nested property: keep it as a raw override entry
            f.setdefault('__overrides', {})[prop] = (val, objref); continue
        f[prop] = objref if objref and objref.strip() not in ('', '{fileID: 0}') else val
    return f

def resolve_fields(doc, fid, overrides=()):
    """Fields of a (possibly stripped) MonoBehaviour, with prefab overrides applied outermost-last.
    overrides: list of (target_fid, guid, {prop: (v, o)}) gathered from outer instances."""
    cls, st, body = doc.d[fid]
    if not st:
        f = fields(body); f['__doc'] = doc; f['__fid'] = fid
        return f
    inst, src_fid, guid = doc.stripped_info(fid)
    p = guid_path(guid); inner = prefab(p)
    ov = doc.instance_overrides(inst).get((src_fid, guid), {})
    f = resolve_fields(inner, src_fid)
    return apply_overrides(f, ov)

def mat_to_tr(M):
    """World matrix -> position, rotation quaternion [x,y,z,w], uniform scale."""
    s = np.linalg.norm(M[:3, :3], axis=0); R = M[:3, :3] / s
    w = np.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    if w > 1e-4:
        x = (R[2, 1] - R[1, 2]) / (4 * w); y = (R[0, 2] - R[2, 0]) / (4 * w); z = (R[1, 0] - R[0, 1]) / (4 * w)
    else:
        i = int(np.argmax([R[0, 0], R[1, 1], R[2, 2]]))
        if i == 0:
            x = np.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2; y = (R[0, 1] + R[1, 0]) / (4 * x); z = (R[0, 2] + R[2, 0]) / (4 * x); w = (R[2, 1] - R[1, 2]) / (4 * x)
        elif i == 1:
            y = np.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2; x = (R[0, 1] + R[1, 0]) / (4 * y); z = (R[1, 2] + R[2, 1]) / (4 * y); w = (R[0, 2] - R[2, 0]) / (4 * y)
        else:
            z = np.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2; x = (R[0, 2] + R[2, 0]) / (4 * z); y = (R[1, 2] + R[2, 1]) / (4 * z); w = (R[1, 0] - R[0, 1]) / (4 * z)
    return M[:3, 3].tolist(), [float(x), float(y), float(z), float(w)], s.tolist()

def yaw_deg(q):
    """Unity yaw (degrees about +Y) of a rotation quaternion [x,y,z,w]."""
    x, y, z, w = q
    fx = 2 * (x * z + w * y); fz = 1 - 2 * (x * x + y * y)
    return float(np.degrees(np.arctan2(fx, fz)))
