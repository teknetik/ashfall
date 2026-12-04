#!/usr/bin/env python3
"""Inspect geometry-only GLBs written by the Unity exporter and compare them with their scene.json mesh records.

  python3 port/tools/inspect_glb.py port/export/meshes/<key>.glb [...] [--scene port/export/scene.json]

Checks: GLB header/chunks, one node at identity, one mesh, primitive count == submeshCount, primitive i uses material
"submesh_<i>", vertex count, and that POSITION min/max equal the Unity bounds after the X flip (x -> -x).
Exit 1 on any failed check.
"""
import json
import os
import struct
import sys


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2 and length == len(data), "bad GLB header"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A, "first chunk is not JSON"
    doc = json.loads(data[20:20 + jlen])
    off = 20 + jlen
    blen, btype = struct.unpack_from("<II", data, off)
    assert btype == 0x004E4942, "second chunk is not BIN"
    return doc, data[off + 8:off + 8 + blen]


def check(path, records):
    problems = []
    doc, bin_ = read_glb(path)
    key = os.path.splitext(os.path.basename(path))[0]
    rec = records.get(key)
    nodes, meshes, mats = doc.get("nodes", []), doc.get("meshes", []), doc.get("materials", [])
    if len(nodes) != 1 or any(k in nodes[0] for k in ("matrix", "translation", "rotation", "scale")):
        problems.append("expected one node at identity")
    if len(meshes) != 1:
        problems.append("expected one mesh")
    prims = meshes[0]["primitives"]
    for i, p in enumerate(prims):
        m = p.get("material")
        if m is None or m >= len(mats) or mats[m].get("name") != "submesh_%d" % i:
            problems.append("primitive %d material is not submesh_%d" % (i, i))
    pos = doc["accessors"][prims[0]["attributes"]["POSITION"]]
    tris = sum(doc["accessors"][p["indices"]]["count"] // 3 for p in prims if p.get("mode", 4) == 4)
    info = {"key": key, "bytes": os.path.getsize(path), "vertices": pos["count"], "primitives": len(prims),
            "materials": [m["name"] for m in mats], "triangles": tris,
            "attributes": sorted(prims[0]["attributes"].keys()), "min": pos["min"], "max": pos["max"],
            "extras": meshes[0].get("extras", {})}
    if rec:
        if rec["vertexCount"] != pos["count"]:
            problems.append("vertexCount %d != %d" % (rec["vertexCount"], pos["count"]))
        if rec["submeshCount"] != len(prims):
            problems.append("submeshCount %d != primitives %d" % (rec["submeshCount"], len(prims)))
        c, s = rec["boundsCenter"], rec["boundsSize"]
        umin = [c[i] - s[i] / 2 for i in range(3)]
        umax = [c[i] + s[i] / 2 for i in range(3)]
        emin = [-umax[0], umin[1], umin[2]]
        emax = [-umin[0], umax[1], umax[2]]
        tol = 1e-3 * max(1.0, max(abs(x) for x in s))
        if any(abs(a - b) > tol for a, b in zip(emin + emax, pos["min"] + pos["max"])):
            problems.append("bounds after X flip %s..%s differ from POSITION %s..%s" % (emin, emax, pos["min"], pos["max"]))
        info["unity"] = {"name": rec["name"], "vertexCount": rec["vertexCount"], "triangleCount": rec["triangleCount"], "submeshCount": rec["submeshCount"]}
    else:
        problems.append("no scene.json record for key")
    info["problems"] = problems
    return info


def main():
    args = sys.argv[1:]
    scene = "port/export/scene.json"
    if "--scene" in args:
        i = args.index("--scene"); scene = args[i + 1]; del args[i:i + 2]
    records = {}
    if os.path.exists(scene):
        records = {m["key"]: m for m in json.load(open(scene))["meshes"]}
    bad = 0
    for p in args:
        info = check(p, records)
        bad += bool(info["problems"])
        print(json.dumps(info))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
