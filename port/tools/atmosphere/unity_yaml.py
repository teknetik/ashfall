"""Read-only index of a Unity text scene (AthenHill.unity) and of asset GUIDs, for the atmosphere port.

Plain Python (PyYAML with libyaml). Nothing here writes to the Unity project.

    idx = SceneIndex(scene_path)
    doc = idx.doc(file_id)            # parsed body dict of one object (type name -> fields)
    idx.components_with_script(guid)  # [(file_id, body)]
    idx.path_of_gameobject(go_id)     # "Root/Child/..." (Unity hierarchy path, no sibling suffixes)
    idx.world_matrix(go_id)           # 4x4 row-major localToWorld (scene objects; prefab-instance parents approximate)
"""
from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path

import yaml

try:
    _Loader = yaml.CSafeLoader
except AttributeError:  # pragma: no cover
    _Loader = yaml.SafeLoader

REPO = Path(__file__).resolve().parents[3]
UNITY_ASSETS = REPO / "unity" / "AthenHill"
SCENE = UNITY_ASSETS / "Assets" / "AthenHill" / "Scenes" / "AthenHill.unity"

_HEADER = re.compile(r"^--- !u!(\d+) &(-?\d+)( stripped)?\n", re.M)


def guid_map(root: Path = UNITY_ASSETS / "Assets") -> dict:
    """guid -> 'Assets/...' path for every .meta under root."""
    out = {}
    for meta in root.rglob("*.meta"):
        try:
            with open(meta, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.startswith("guid:"):
                        out[line.split()[1].strip()] = "Assets/" + meta.relative_to(root).as_posix()[:-5]
                        break
        except OSError:
            continue
    return out


def script_guid(script_rel: str) -> str:
    """'Weather/WeatherDirector' -> guid of Scripts/<rel>.cs."""
    meta = UNITY_ASSETS / "Assets" / "AthenHill" / "Scripts" / (script_rel + ".cs.meta")
    for line in meta.read_text().splitlines():
        if line.startswith("guid:"):
            return line.split()[1].strip()
    raise KeyError(script_rel)


class SceneIndex:
    def __init__(self, path: Path = SCENE):
        text = path.read_text(encoding="utf-8")
        self.raw = {}      # file_id -> (type_id, stripped, body text)
        parts = _HEADER.split(text)
        for i in range(1, len(parts) - 3, 4):
            self.raw[parts[i + 1]] = (int(parts[i]), bool(parts[i + 2]), parts[i + 3])
        self._parsed = {}
        self._transform_of_go = None
        self._go_of_transform = {}

    # ------------------------------------------------------------------ objects
    def doc(self, fid):
        fid = str(fid)
        if fid not in self._parsed:
            entry = self.raw.get(fid)
            if entry is None:
                self._parsed[fid] = None
            else:
                body = yaml.load(entry[2], Loader=_Loader) or {}
                # one key: the class name
                self._parsed[fid] = next(iter(body.values())) if isinstance(body, dict) and len(body) == 1 else body
        return self._parsed[fid]

    def type_of(self, fid):
        e = self.raw.get(str(fid))
        return e[0] if e else None

    def components_with_script(self, guid):
        out = []
        for fid, (ty, _, body) in self.raw.items():
            if ty == 114 and guid in body:
                d = self.doc(fid)
                if d and (d.get("m_Script") or {}).get("guid") == guid:
                    out.append((fid, d))
        return out

    def ids_of_type(self, type_id):
        return [fid for fid, e in self.raw.items() if e[0] == type_id]

    # ------------------------------------------------------------------ hierarchy
    def _index_transforms(self):
        if self._transform_of_go is not None:
            return
        self._transform_of_go = {}
        for fid, (ty, stripped, body) in self.raw.items():
            if ty in (4, 224) and not stripped:
                m = re.search(r"m_GameObject: \{fileID: (-?\d+)\}", body)
                if m:
                    self._transform_of_go[m.group(1)] = fid
                    self._go_of_transform[fid] = m.group(1)

    def transform_of(self, go_id):
        self._index_transforms()
        return self._transform_of_go.get(str(go_id))

    def go_of_transform(self, tr_id):
        self._index_transforms()
        return self._go_of_transform.get(str(tr_id))

    def name_of(self, go_id):
        d = self.doc(go_id)
        return d.get("m_Name", "") if isinstance(d, dict) else ""

    def active_of(self, go_id):
        d = self.doc(go_id)
        return bool(d.get("m_IsActive", 1)) if isinstance(d, dict) else True

    def parent_transform(self, tr_id):
        d = self.doc(tr_id)
        if not isinstance(d, dict):
            return None
        f = (d.get("m_Father") or {}).get("fileID", 0)
        return str(f) if f else None

    def path_of_gameobject(self, go_id):
        names = []
        tr = self.transform_of(go_id)
        go = str(go_id)
        guard = 0
        while tr and guard < 64:
            names.append(self.name_of(go) if go else "?")
            tr = self.parent_transform(tr)
            go = self.go_of_transform(tr) if tr else None
            guard += 1
        return "/".join(reversed(names))

    def active_in_hierarchy(self, go_id):
        tr = self.transform_of(go_id)
        go = str(go_id)
        while tr:
            if go and not self.active_of(go):
                return False
            tr = self.parent_transform(tr)
            go = self.go_of_transform(tr) if tr else None
        return True

    def local_matrix(self, tr_id):
        d = self.doc(tr_id)
        p = d.get("m_LocalPosition", {"x": 0, "y": 0, "z": 0})
        q = d.get("m_LocalRotation", {"x": 0, "y": 0, "z": 0, "w": 1})
        s = d.get("m_LocalScale", {"x": 1, "y": 1, "z": 1})
        return trs(
            (p["x"], p["y"], p["z"]),
            (q["x"], q["y"], q["z"], q["w"]),
            (s["x"], s["y"], s["z"]),
        )

    def world_matrix(self, go_id):
        tr = self.transform_of(go_id)
        m = identity()
        chain = []
        while tr:
            chain.append(tr)
            tr = self.parent_transform(tr)
        for t in reversed(chain):
            m = mul(m, self.local_matrix(t))
        return m

    def component_of(self, go_id, type_id):
        d = self.doc(go_id)
        for c in d.get("m_Component", []) if isinstance(d, dict) else []:
            fid = str(c["component"]["fileID"])
            if self.type_of(fid) == type_id:
                return fid
        return None


# ---------------------------------------------------------------------- matrices (row-major 4x4 lists)
def identity():
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def trs(p, q, s):
    x, y, z, w = q
    r = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]
    m = identity()
    for i in range(3):
        for j in range(3):
            m[i][j] = r[i][j] * s[j]
        m[i][3] = p[i]
    return m


def position(m):
    return [m[0][3], m[1][3], m[2][3]]


def axis(m, j):
    v = [m[0][j], m[1][j], m[2][j]]
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return [c / n for c in v]


def lossy_scale(m):
    return [math.sqrt(sum(m[i][j] ** 2 for i in range(3))) for j in range(3)]
