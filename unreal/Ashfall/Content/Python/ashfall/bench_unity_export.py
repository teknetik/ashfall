"""Bench data straight from the Unity project (benches agent, 2 Dec 2026). Plain python3: no unreal import.

    python3 unreal/Ashfall/Content/Python/ashfall/bench_unity_export.py [--repo ~/code/ao2]

Reads (read-only) the AssemblyRecipe assets, the opening job JSON and the bench prefabs under
unity/AthenHill/Assets/AthenHill/Data/Assembly, and writes:

  port/export/benches/recipes/<recipe id>.json   AssemblyRecipeData, C# field names (verb as its enum name)
  port/export/benches/benches.json               one record per bench prefab instance in the scene: the AssemblyBench and
                                                 AssemblySession fields, every AssemblyPart / AssemblyMarker / AssemblyParam
                                                 (fields, object path, local-to-bench matrix), renderers with mesh and
                                                 material asset keys, the cam_bench_* shots, and the bench root's world
                                                 matrix (Unity space) taken from the scene export.

Everything stays in Unity space (contract section 2). This is a stop-gap until the world agent's exporter writes the same
records (see port/NOTES-benches.md, "Data I need exported").
"""
import argparse
import glob
import hashlib
import json
import math
import os
import re
import sys

import yaml

try:
    Loader = yaml.CSafeLoader
except AttributeError:  # pragma: no cover
    Loader = yaml.SafeLoader

ASSET_ROOT = "unity/AthenHill/Assets"
ASSEMBLY = ASSET_ROOT + "/AthenHill/Data/Assembly"
SCRIPTS = ASSET_ROOT + "/AthenHill/Scripts/Assembly"
VERBS = ["Seat", "Turn", "Path", "Window", "Wipe", "Point", "Flick"]
MARKER_KINDS = ["Place", "Mark", "Path", "Zone"]

# bench prefab -> object path of its instance root in the scene (as the scene export writes renderer paths)
INSTANCES = {
    "SteadyHandsBench.prefab": "Steady Hands bench",
    "VestBenchStandIns.prefab": "Repairs armoury interior/Armour bench (vest)",
    "VestServiceBenchStandIns.prefab": "Repairs armoury interior/Armour bench (plate repair)",
    "Jobs/AlloyPlateBench.prefab": "Brann bench jobs/AlloyPlateBench",
    "Jobs/CapacitorCellBench.prefab": "Brann bench jobs/CapacitorCellBench",
    "Jobs/ChargeCellCoreBench.prefab": "Brann bench jobs/ChargeCellCoreBench",
    "Jobs/WoundCoilBench.prefab": "Brann bench jobs/WoundCoilBench",
    "Jobs/FieldHelmetBench.prefab": "Torr bench jobs/FieldHelmetBench",
    "Jobs/FabricationBenchBarrel.prefab": "Fabrication bench/FabricationBenchBarrel",
}


# ------------------------------------------------------------------------------------------------------------ unity yaml
DOC = re.compile(r"^--- !u!(\d+) &(-?\d+)( stripped)?\s*$", re.M)


def read_unity_yaml(path):
    """{fileID: (classId, body dict)} for every document."""
    text = open(path, encoding="utf-8").read()
    out = {}
    heads = list(DOC.finditer(text))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = yaml.load(text[m.end():end], Loader=Loader) or {}
        (kind, value), = body.items() if len(body) == 1 else (("?", body),)
        out[int(m.group(2))] = (int(m.group(1)), value or {})
    return out


def guid_index(repo):
    idx = {}
    for meta in glob.glob(os.path.join(repo, ASSET_ROOT, "**/*.meta"), recursive=True):
        try:
            with open(meta, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.startswith("guid:"):
                        idx[line.split()[1]] = os.path.relpath(meta[:-5], os.path.join(repo, "unity/AthenHill"))
                        break
        except OSError:
            pass
    return idx


def script_guid(repo, name):
    with open(os.path.join(repo, SCRIPTS, name + ".cs.meta")) as f:
        for line in f:
            if line.startswith("guid:"):
                return line.split()[1]
    raise KeyError(name)


# ------------------------------------------------------------------------------------------------------------- matrices
def trs(p, q, s):
    x, y, z, w = q["x"], q["y"], q["z"], q["w"]
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    sc = [s["x"], s["y"], s["z"]]
    m = [[r[i][j] * sc[j] for j in range(3)] + [[p["x"], p["y"], p["z"]][i]] for i in range(3)]
    m.append([0, 0, 0, 1])
    return m


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def inverse(m):
    # general 4x4 inverse (Gauss-Jordan)
    a = [row[:] + [1.0 if i == j else 0.0 for j in range(4)] for i, row in enumerate(m)]
    for c in range(4):
        p = max(range(c, 4), key=lambda r: abs(a[r][c]))
        a[c], a[p] = a[p], a[c]
        d = a[c][c]
        a[c] = [v / d for v in a[c]]
        for r in range(4):
            if r != c:
                f = a[r][c]
                a[r] = [v - f * w for v, w in zip(a[r], a[c])]
    return [row[4:] for row in a]


def flat(m):
    return [round(v, 7) for row in m for v in row]


def unflat(f):
    return [list(f[i * 4:(i + 1) * 4]) for i in range(4)]


# ------------------------------------------------------------------------------------------------------------- recipes
def clean(v):
    """Unity YAML scalars to JSON: empty strings stay strings."""
    if v is None:
        return ""
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    if isinstance(v, list):
        return [clean(x) for x in v]
    return v


def recipe_json(data, source):
    data = clean(data)
    for stage in data.get("stages") or []:
        for step in stage.get("steps") or []:
            for b in ("optional", "recovery", "free", "onLeave"):
                step[b] = bool(step.get(b, 0))
            for a in step.get("actions") or []:
                a["verb"] = VERBS[int(a.get("verb", 0))]
                for b in ("keepHold", "noSpin"):
                    a[b] = bool(a.get(b, 0))
                for f in a.get("faults") or []:
                    f["blocks"] = bool(f.get("blocks", 0))
    data["byproducts"] = [{"itemId": b.get("itemId", ""), "quantity": int(b.get("quantity", 1))} for b in data.get("byproducts") or []]
    data["schema"] = "ashfall-port/data/AssemblyRecipe/1"
    data["source"] = source
    return data


def export_recipes(repo, out_dir, guids):
    os.makedirs(out_dir, exist_ok=True)
    written = {}
    for path in sorted(glob.glob(os.path.join(repo, ASSEMBLY, "assembly_*.asset"))):
        docs = read_unity_yaml(path)
        (_, mb), = [v for v in docs.values() if v[0] == 114]
        rel = os.path.relpath(path, os.path.join(repo, "unity/AthenHill"))
        data = recipe_json(mb["data"], rel)
        data["sourceHash"] = mb.get("sourceHash", "")
        opening = mb.get("openingJob") or {}
        if opening.get("guid"):
            op_path = guids.get(opening["guid"])
            data["openingJob"] = None
            if op_path:
                op = json.load(open(os.path.join(repo, "unity/AthenHill", op_path), encoding="utf-8"))
                op["schema"] = "ashfall-port/data/AssemblyRecipe/1"
                op["source"] = op_path
                json.dump(op, open(os.path.join(out_dir, op["id"] + ".json"), "w"), indent=1)
                data["openingJob"] = op["id"]
                written[op["id"]] = op_path
        json.dump(data, open(os.path.join(out_dir, data["id"] + ".json"), "w"), indent=1)
        written[data["id"]] = rel
    return written


# -------------------------------------------------------------------------------------------------------------- benches
class Prefab:
    def __init__(self, path, guids, scripts):
        self.docs = read_unity_yaml(path)
        self.guids = guids
        self.scripts = scripts
        self.go = {k: v for k, (c, v) in self.docs.items() if c == 1}
        self.tf = {k: v for k, (c, v) in self.docs.items() if c in (4, 224)}
        self.go_tf = {}
        for k, t in self.tf.items():
            self.go_tf[t["m_GameObject"]["fileID"]] = k
        self.root_tf = next(k for k, t in self.tf.items() if t["m_Father"]["fileID"] == 0)
        self._path = {}
        self._local = {}
        self._active = {}

    def name(self, tf):
        return self.go[self.tf[tf]["m_GameObject"]["fileID"]].get("m_Name", "")

    def path(self, tf):
        if tf in self._path:
            return self._path[tf]
        t = self.tf[tf]
        father = t["m_Father"]["fileID"]
        own = self.name(tf)
        if father:
            siblings = [c["fileID"] for c in self.tf[father].get("m_Children", [])]
            same = [c for c in siblings if self.name(c) == own]
            if len(same) > 1:
                own += "#%d" % siblings.index(tf)
            p = self.path(father) + "/" + own
        else:
            p = ""  # the bench root itself
        self._path[tf] = p
        return p

    def local(self, tf):
        """local-to-bench-root matrix (the root's own transform excluded)."""
        if tf in self._local:
            return self._local[tf]
        t = self.tf[tf]
        father = t["m_Father"]["fileID"]
        if not father:
            m = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
        else:
            m = mul(self.local(father), trs(t["m_LocalPosition"], t["m_LocalRotation"], t["m_LocalScale"]))
        self._local[tf] = m
        return m

    def active(self, tf):
        if tf in self._active:
            return self._active[tf]
        t = self.tf[tf]
        own = bool(self.go[t["m_GameObject"]["fileID"]].get("m_IsActive", 1))
        father = t["m_Father"]["fileID"]
        r = own and (self.active(father) if father else True)
        self._active[tf] = r
        return r

    def tf_of(self, ref):
        """A {fileID} reference to a GameObject, a Transform or a component, as its transform's fileID (or None)."""
        fid = (ref or {}).get("fileID", 0)
        if not fid or fid not in self.docs:
            return None
        cls, body = self.docs[fid]
        if cls in (4, 224):
            return fid
        if cls == 1:
            return self.go_tf.get(fid)
        go = (body.get("m_GameObject") or {}).get("fileID")
        return self.go_tf.get(go)

    def resolve(self, v):
        """Field values with object references made readable: local objects as {"path"}, assets as {"asset"}."""
        if isinstance(v, dict):
            if set(v.keys()) >= {"fileID"} and len(v) <= 3 and all(k in ("fileID", "guid", "type") for k in v):
                if v.get("guid"):
                    return {"asset": self.guids.get(v["guid"], v["guid"]), "fileID": v["fileID"]}
                tf = self.tf_of(v)
                return None if tf is None else {"path": self.path(tf)}
            return {k: self.resolve(x) for k, x in v.items()}
        if isinstance(v, list):
            return [self.resolve(x) for x in v]
        return "" if v is None else v

    def behaviours(self, script):
        for k, (c, v) in self.docs.items():
            if c == 114 and (v.get("m_Script") or {}).get("guid") == script:
                tf = self.go_tf[v["m_GameObject"]["fileID"]]
                yield tf, v

    def fields(self, mb):
        return {k: self.resolve(x) for k, x in mb.items() if not k.startswith("m_")}


def read_clip(repo, rel):
    """A legacy AnimationClip as tracks: {path, kind: rotation|position|scale, times[], values[]} (Unity space; the clips are
    baked at 24 fps, so linear interpolation between keys reproduces them)."""
    docs = read_unity_yaml(os.path.join(repo, "unity/AthenHill", rel))
    clip = next(v for c, v in docs.values() if c == 74)
    tracks, length = [], 0.0
    for field, kind in (("m_RotationCurves", "rotation"), ("m_PositionCurves", "position"), ("m_ScaleCurves", "scale")):
        for c in clip.get(field) or []:
            keys = (c.get("curve") or {}).get("m_Curve") or []
            if not keys:
                continue
            comps = "xyzw" if kind == "rotation" else "xyz"
            times = [float(k["time"]) for k in keys]
            values = [[float(k["value"][a]) for a in comps] for k in keys]
            length = max(length, times[-1])
            tracks.append({"path": c.get("path") or "", "kind": kind, "times": times, "values": values})
    return {"length": length, "tracks": tracks}


def _glb_read(path):
    import struct
    data = open(path, "rb").read()
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    off = 20 + n
    blen = struct.unpack_from("<I", data, off)[0]
    return doc, data[off + 8:off + 8 + blen]


def _glb_write(path, doc, binary):
    import struct
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    binary += b"\0" * ((4 - len(binary) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(binary), 0x004E4942)); f.write(binary)


def extract_glb_mesh(src, mesh_name, dst):
    """One mesh of a source GLB as a geometry-only GLB in the exporter's convention (one node, primitives in order, each
    with its own texture-less placeholder material submesh_<i>; skin attributes dropped). The source GLB is already
    in glTF space, which is what the Unity exporter writes back for glTFast imports."""
    doc, binary = _glb_read(src)
    mi = next((i for i, m in enumerate(doc.get("meshes", [])) if m.get("name") == mesh_name), None)
    if mi is None:
        return False
    mesh = doc["meshes"][mi]
    out = {"asset": {"version": "2.0", "generator": "ashfall bench_unity_export"}, "buffers": [], "bufferViews": [], "accessors": [],
           "materials": [], "meshes": [], "nodes": [{"name": mesh_name, "mesh": 0}], "scenes": [{"nodes": [0]}], "scene": 0}
    blob = bytearray(); amap = {}

    def acc(i):
        if i in amap:
            return amap[i]
        a = dict(doc["accessors"][i]); bv = doc["bufferViews"][a["bufferView"]]
        start = bv.get("byteOffset", 0); chunk = binary[start:start + bv["byteLength"]]
        while len(blob) % 4:
            blob.append(0)
        nbv = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(chunk)}
        if "byteStride" in bv:
            nbv["byteStride"] = bv["byteStride"]
        if "target" in bv:
            nbv["target"] = bv["target"]
        blob.extend(chunk)
        out["bufferViews"].append(nbv); a["bufferView"] = len(out["bufferViews"]) - 1
        a.pop("sparse", None)
        out["accessors"].append(a); amap[i] = len(out["accessors"]) - 1
        return amap[i]
    prims = []
    for k, prim in enumerate(mesh["primitives"]):
        attrs = {n: acc(v) for n, v in prim["attributes"].items() if not n.startswith(("JOINTS_", "WEIGHTS_"))}
        np_ = {"attributes": attrs, "material": k, "mode": prim.get("mode", 4)}
        if "indices" in prim:
            np_["indices"] = acc(prim["indices"])
        prims.append(np_)
        out["materials"].append({"name": "submesh_%d" % k})
    out["meshes"].append({"name": mesh_name, "primitives": prims})
    out["buffers"].append({"byteLength": len(blob)})
    _glb_write(dst, out, bytes(blob))
    return True


def extract_unity_mesh(asset_path, local_id, dst):
    """A Unity Mesh sub-asset (.asset YAML, readable, float32 channels in stream 0) as a geometry-only GLB in the exporter's
    convention: X negated on positions and normals, triangle winding reversed, v' = 1 - v, one primitive per submesh."""
    import struct
    docs = read_unity_yaml(asset_path)
    if local_id not in docs or docs[local_id][0] != 43:
        return False
    m = docs[local_id][1]
    # hex blobs straight from the text: YAML would read an all-digit blob as an integer and lose its leading zeros
    text = open(asset_path, encoding="utf-8").read()
    start = text.index("--- !u!43 &%d" % local_id); end = text.find("\n--- ", start + 10); body = text[start:end if end > 0 else len(text)]
    def hexfield(name):
        mm = re.search(r"\n\s*" + name + r":[ ]*([0-9a-fA-F]*)((?:\n[ ]+[0-9a-fA-F]+)*)", body)
        return (mm.group(1) + "".join(mm.group(2).split())) if mm else ""
    vd = m["m_VertexData"]; n = int(vd["m_VertexCount"]); chans = vd["m_Channels"]
    sizes = {0: 4, 1: 2}
    if any(c["dimension"] and (c["stream"] != 0 or c["format"] not in (0,)) for c in chans):
        return False
    stride = sum(c["dimension"] * 4 for c in chans if c["dimension"])
    raw = bytes.fromhex(hexfield("_typelessdata"))
    def channel(i):
        c = chans[i] if i < len(chans) else None
        if not c or not c["dimension"]:
            return None
        return [struct.unpack_from("<%df" % c["dimension"], raw, v * stride + c["offset"]) for v in range(n)]
    pos, nrm, uv = channel(0), channel(1), channel(4)
    ib = bytes.fromhex(hexfield("m_IndexBuffer")); wide = int(m.get("m_IndexFormat", 0)) == 1
    fmt, isz = ("<I", 4) if wide else ("<H", 2)
    blob = bytearray(); out = {"asset": {"version": "2.0", "generator": "ashfall bench_unity_export"}, "buffers": [], "bufferViews": [],
                               "accessors": [], "materials": [], "meshes": [], "nodes": [{"name": m.get("m_Name", "mesh"), "mesh": 0}],
                               "scenes": [{"nodes": [0]}], "scene": 0}
    def add(data, comp, typ, count, target, mn=None, mx=None):
        while len(blob) % 4:
            blob.append(0)
        out["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target})
        blob.extend(data)
        a = {"bufferView": len(out["bufferViews"]) - 1, "componentType": comp, "count": count, "type": typ}
        if mn is not None:
            a["min"], a["max"] = mn, mx
        out["accessors"].append(a)
        return len(out["accessors"]) - 1
    P = [(-x, y, z) for x, y, z in pos]
    attrs = {"POSITION": add(b"".join(struct.pack("<3f", *v) for v in P), 5126, "VEC3", n, 34962,
                             [min(v[i] for v in P) for i in range(3)], [max(v[i] for v in P) for i in range(3)])}
    if nrm:
        attrs["NORMAL"] = add(b"".join(struct.pack("<3f", -x, y, z) for x, y, z in nrm), 5126, "VEC3", n, 34962)
    if uv:
        attrs["TEXCOORD_0"] = add(b"".join(struct.pack("<2f", u[0], 1 - u[1]) for u in uv), 5126, "VEC2", n, 34962)
    prims = []
    for k, sm in enumerate(m["m_SubMeshes"]):
        first, count, base = int(sm["firstByte"]) // isz, int(sm["indexCount"]), int(sm.get("baseVertex", 0))
        idx = [struct.unpack_from(fmt, ib, (first + i) * isz)[0] + base for i in range(count)]
        tri = []
        for i in range(0, count - 2, 3):
            tri += [idx[i], idx[i + 2], idx[i + 1]]
        prims.append({"attributes": attrs, "indices": add(struct.pack("<%dI" % len(tri), *tri), 5125, "SCALAR", len(tri), 34963),
                      "material": k, "mode": 4})
        out["materials"].append({"name": "submesh_%d" % k})
    out["meshes"].append({"name": m.get("m_Name", "mesh"), "primitives": prims})
    out["buffers"].append({"byteLength": len(blob)})
    _glb_write(dst, out, bytes(blob))
    return True


def export_missing_meshes(repo, benches, guids, out_dir):
    """Meshes of bench renderers that were inactive in the Unity scene (so the scene exporter skipped them), taken from
    their source GLB by mesh name (= the renderer's object name). Unity mesh .assets (greybox stand-ins) are listed."""
    os.makedirs(out_dir, exist_ok=True)
    done, failed = {}, {}
    for b in benches:
        for r in b["renderers"]:
            key = r["mesh"]
            if not key or key not in b["meshesMissingFromExport"] or key in done:
                continue
            src = guids.get(key.split("_")[0], "")
            name = r["path"].rsplit("/", 1)[-1].split("#")[0]
            dst = os.path.join(out_dir, key + ".glb")
            if src.endswith(".asset"):
                try:
                    ok_ = extract_unity_mesh(os.path.join(repo, "unity/AthenHill", src), int(key.split("_", 1)[1]), dst)
                except Exception as e:  # noqa: BLE001
                    failed[key] = "unity mesh %s: %r" % (src, e)
                    continue
            elif src.endswith(".glb"):
                ok_ = extract_glb_mesh(os.path.join(repo, "unity/AthenHill", src), name, dst)
            else:
                failed[key] = "source is %s" % src
                continue
            if ok_:
                done[key] = {"source": src, "mesh": name, "file": "port/export/benches/meshes/%s.glb" % key}
            else:
                failed[key] = "no mesh named %s in %s" % (name, src)
    return done, failed


def mesh_key(ref):
    return "%s_%s" % (ref["guid"].lower(), ref["fileID"]) if ref and ref.get("guid") else None


def export_bench(repo, rel_prefab, instance_path, guids, scripts, scene):
    prefab = Prefab(os.path.join(repo, ASSEMBLY, rel_prefab), guids, scripts)
    rec = {"prefab": "Assets/AthenHill/Data/Assembly/" + rel_prefab, "instancePath": instance_path,
           "rootName": prefab.name(prefab.root_tf)}
    bench = list(prefab.behaviours(scripts["AssemblyBench"]))
    session = list(prefab.behaviours(scripts["AssemblySession"]))
    rec["bench"] = prefab.fields(bench[0][1]) if bench else None
    rec["session"] = prefab.fields(session[0][1]) if session else None
    rec["parts"] = []
    for tf, mb in prefab.behaviours(scripts["AssemblyPart"]):
        f = prefab.fields(mb)
        f["path"] = prefab.path(tf)
        f["matrix"] = flat(prefab.local(tf))
        f["activeInPrefab"] = prefab.active(tf)
        f.pop("surface", None)  # picking points: not needed by the Unreal side (it traces collision)
        rec["parts"].append(f)
    rec["markers"] = []
    for tf, mb in prefab.behaviours(scripts["AssemblyMarker"]):
        f = prefab.fields(mb)
        f["kind"] = MARKER_KINDS[int(f.get("kind", 0) or 0)]
        f["path"] = prefab.path(tf)
        f["matrix"] = flat(prefab.local(tf))
        f["points"] = [flat(prefab.local(prefab.tf_of({"fileID": 0} if p is None else {"fileID": 0})))
                       if False else p for p in f.get("points") or []]
        pts = []
        for ref in mb.get("points") or []:
            t = prefab.tf_of(ref)
            if t is not None:
                m = prefab.local(t)
                pts.append([round(m[0][3], 6), round(m[1][3], 6), round(m[2][3], 6)])
        f["pointPositions"] = pts
        rec["markers"].append(f)
    rec["params"] = []
    by_path = {prefab.path(k): k for k in prefab.tf}
    for tf, mb in prefab.behaviours(scripts["AssemblyParam"]):
        f = prefab.fields(mb)
        f["path"] = prefab.path(tf)
        f["matrix"] = flat(prefab.local(tf))
        clip_ref = mb.get("clip") or {}
        root = (f.get("clipRoot") or {}).get("path") if isinstance(f.get("clipRoot"), dict) else None
        if clip_ref.get("guid") and guids.get(clip_ref["guid"]) and root is not None:
            try:
                anim = read_clip(repo, guids[clip_ref["guid"]])
                for tr in anim["tracks"]:
                    full = root + ("/" + tr["path"] if tr["path"] else "")
                    t2 = by_path.get(full)
                    if t2 is None:
                        tr["missing"] = True
                        continue
                    tr["objectPath"] = full
                    tr["foundLocal"] = [prefab.tf[t2]["m_LocalPosition"][a] for a in "xyz"] + [prefab.tf[t2]["m_LocalRotation"][a] for a in "xyzw"] + [prefab.tf[t2]["m_LocalScale"][a] for a in "xyz"]
                    father = prefab.tf[t2]["m_Father"]["fileID"]
                    tr["parentBench"] = flat(prefab.local(father)) if father else flat(prefab.local(prefab.root_tf))
                f["clipTracks"] = anim
            except Exception as e:  # noqa: BLE001
                f["clipError"] = repr(e)
        rec["params"].append(f)
    # renderers (MeshRenderer + MeshFilter on the same GameObject)
    filters = {v["m_GameObject"]["fileID"]: v for k, (c, v) in prefab.docs.items() if c == 33}
    rec["renderers"] = []
    for k, (c, v) in prefab.docs.items():
        if c != 23:
            continue
        go = v["m_GameObject"]["fileID"]
        tf = prefab.go_tf[go]
        mf = filters.get(go)
        rec["renderers"].append({
            "fileID": k, "path": prefab.path(tf), "matrix": flat(prefab.local(tf)),
            "mesh": mesh_key((mf or {}).get("m_Mesh")),
            "materials": [mesh_key(m) for m in v.get("m_Materials") or []],
            "enabled": bool(v.get("m_Enabled", 1)), "activeInPrefab": prefab.active(tf),
            "castShadows": int(v.get("m_CastShadows", 1)),
        })
    # the work surface (its up is the bench normal; the carry plane is above it)
    surf = prefab.tf_of({"fileID": ((bench[0][1].get("surface") or {}).get("fileID", 0))}) if bench else None
    rec["surfaceMatrix"] = flat(prefab.local(surf)) if surf is not None else None
    # cameras
    cams = []
    for k, (c, v) in prefab.docs.items():
        if c != 20:
            continue
        tf = prefab.go_tf[v["m_GameObject"]["fileID"]]
        cams.append({"name": prefab.name(tf), "path": prefab.path(tf), "matrix": flat(prefab.local(tf)),
                     "fovVertical": v.get("field of view", 60), "near": v.get("near clip plane", .01)})
    rec["cameras"] = cams
    # the bench root in the world: from any renderer the scene export placed (W_root = W_r * inverse(L_r))
    rec["rootWorldMatrix"] = None
    by_path = {r["path"]: r for r in scene.get("renderers", [])} if scene else {}
    for r in rec["renderers"]:
        world = by_path.get(instance_path + "/" + r["path"].lstrip("/"))
        if world:
            rec["rootWorldMatrix"] = flat(mul(unflat(world["matrix"]), inverse(unflat(r["matrix"]))))
            rec["rootFrom"] = r["path"]
            break
    if rec["rootWorldMatrix"] is None and scene:
        for cam in rec["cameras"]:
            world = next((c for c in scene.get("cameras", []) if c["path"] == instance_path + "/" + cam["path"].lstrip("/")), None)
            if world:
                q = world["rotation"]
                wm = trs(dict(zip("xyz", world["position"])), dict(zip("xyzw", q)), {"x": 1, "y": 1, "z": 1})
                rec["rootWorldMatrix"] = flat(mul(wm, inverse(unflat(cam["matrix"]))))
                rec["rootFrom"] = "camera " + cam["path"]
                break
    meshes = {m["key"]: m for m in scene.get("meshes", [])} if scene else {}
    rec["meshesMissingFromExport"] = sorted({r["mesh"] for r in rec["renderers"] if r["mesh"] and r["mesh"] not in meshes})
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../..")))
    ap.add_argument("--recipes", action="store_true")
    a = ap.parse_args(argv)
    repo = a.repo
    out = os.path.join(repo, "port/export/benches")
    os.makedirs(out, exist_ok=True)
    guids = guid_index(repo)
    scripts = {n: script_guid(repo, n) for n in ("AssemblyPart", "AssemblyMarker", "AssemblyParam", "AssemblyBench", "AssemblySession")}
    # recipes are exported by the world agent to port/data/assembly (2 Dec 05:20); --recipes writes this reader's copy for comparison
    recipes = export_recipes(repo, os.path.join(out, "recipes"), guids) if a.recipes else {}
    scene_path = os.path.join(repo, "port/export/scene.json")
    scene = json.load(open(scene_path)) if os.path.exists(scene_path) else None
    benches = []
    for rel, inst in INSTANCES.items():
        rec = export_bench(repo, rel, inst, guids, scripts, scene)
        benches.append(rec)
        print("%-38s parts=%3d markers=%3d params=%3d renderers=%3d cams=%2d root=%s missingMeshes=%d" % (
            rel, len(rec["parts"]), len(rec["markers"]), len(rec["params"]), len(rec["renderers"]), len(rec["cameras"]),
            "ok" if rec["rootWorldMatrix"] else "NONE", len(rec["meshesMissingFromExport"])))
    # Brann's tutor (BenchTutorLines.asset): its lines in the audio-table line shape, and the on-screen instruction tables
    try:
        tdocs = read_unity_yaml(os.path.join(repo, ASSET_ROOT, "AthenHill/Audio/ElevenLabs/Bench/Tutor/BenchTutorLines.asset"))
        tmb = next(v for c, v in tdocs.values() if c == 114)
        lines = []
        for l in tmb.get("lines") or []:
            clip = l.get("clip") or {}
            lines.append({"id": clean(l.get("id")), "speaker": "npc_brann", "trigger": clean(l.get("trigger")), "text": clean(l.get("text")),
                          "clip": guids.get(clip.get("guid"), "") if clip.get("guid") else "", "kind": clean(l.get("kind")),
                          "step": clean(l.get("step")), "stage": int(l.get("stage", -1) or -1)})
        tables = {k: {clean(x.get("key")): clean(x.get("value")) for x in (tmb.get(k) or [])} for k in ("actions", "names", "tools", "shots", "prefix", "refused")}
        json.dump({"schema": "ashfall-port/data/BenchTutorLines/1", "source": "Assets/AthenHill/Audio/ElevenLabs/Bench/Tutor/BenchTutorLines.asset",
                   "lines": lines, "tables": tables, "silentSteps": clean(tmb.get("silentSteps") or [])},
                  open(os.path.join(out, "bench_tutor_lines.json"), "w"), indent=1)
        print("tutor: %d lines, %d action instructions" % (len(lines), len(tables["actions"])))
    except Exception as e:  # noqa: BLE001
        print("tutor lines not exported:", repr(e))
    extra, failed = export_missing_meshes(repo, benches, guids, os.path.join(out, "meshes"))
    print("missing part meshes: %d exported from source GLBs, %d not (%s)" % (len(extra), len(failed), sorted(set(failed.values()))[:3]))
    doc = {"schema": "ashfall-port/benches/1", "recipes": recipes, "benches": benches, "extraMeshes": extra, "extraMeshesFailed": failed,
           "sceneSha256": (scene or {}).get("sceneSha256")}
    json.dump(doc, open(os.path.join(out, "benches.json"), "w"), indent=1)
    print("recipes:", len(recipes), "->", out)


if __name__ == "__main__":
    sys.exit(main())
