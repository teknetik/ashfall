#!/usr/bin/env python3
"""Read the node hierarchy of a .glb without Blender (pure Python + numpy).

Usage: python3 glb_nodes.py file.glb [--dump]
Library: load(path) -> dict with the JSON, node world matrices (glTF space, +Y up, metres) and the skin joints.
"""
import json
import struct
import sys

import numpy as np


def read_glb(path):
    with open(path, "rb") as f:
        magic, version, length = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF", magic
        clen, ctype = struct.unpack("<II", f.read(8))
        assert ctype == 0x4E4F534A
        js = json.loads(f.read(clen).decode("utf-8"))
        binchunk = None
        rest = f.read(8)
        if len(rest) == 8:
            blen, btype = struct.unpack("<II", rest)
            if btype == 0x004E4942:
                binchunk = f.read(blen)
    return js, binchunk


def trs_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    t = np.array(node.get("translation", [0, 0, 0]), dtype=np.float64)
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    s = np.array(node.get("scale", [1, 1, 1]), dtype=np.float64)
    r = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    m = np.eye(4)
    m[:3, :3] = r * s[None, :]
    m[:3, 3] = t
    return m


def accessor(js, binchunk, idx):
    acc = js["accessors"][idx]
    bv = js["bufferViews"][acc["bufferView"]]
    comp = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[acc["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 0)
    dt = np.dtype(comp)
    if stride and stride != dt.itemsize * n:
        out = np.empty((acc["count"], n), dtype=dt)
        for i in range(acc["count"]):
            out[i] = np.frombuffer(binchunk, dtype=dt, count=n, offset=off + i * stride)
        return out
    return np.frombuffer(binchunk, dtype=dt, count=acc["count"] * n, offset=off).reshape(acc["count"], n)


def load(path):
    js, binchunk = read_glb(path)
    nodes = js["nodes"]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    local = [trs_matrix(n) for n in nodes]
    world = [None] * len(nodes)

    def w(i):
        if world[i] is None:
            world[i] = local[i] if i not in parent else w(parent[i]) @ local[i]
        return world[i]

    for i in range(len(nodes)):
        w(i)
    names = [n.get("name", "node%d" % i) for i, n in enumerate(nodes)]
    return {"json": js, "bin": binchunk, "names": names, "parent": parent, "local": local, "world": world}


def main():
    path = sys.argv[1]
    d = load(path)
    js = d["json"]
    print("asset", js.get("asset"))
    print("scenes", js.get("scenes"))
    print("meshes", [(m.get("name"), len(m["primitives"])) for m in js.get("meshes", [])])
    print("materials", [m.get("name") for m in js.get("materials", [])])
    print("animations", [a.get("name") for a in js.get("animations", [])])
    for si, s in enumerate(js.get("skins", [])):
        print("skin", si, s.get("name"), "joints", len(s["joints"]), "skeleton", s.get("skeleton"))
    for i, n in enumerate(js["nodes"]):
        p = d["parent"].get(i)
        wm = d["world"][i]
        extra = ""
        if "mesh" in n:
            extra += " mesh=%d" % n["mesh"]
        if "skin" in n:
            extra += " skin=%d" % n["skin"]
        print("%3d %-28s parent=%-4s pos=(%.4f, %.4f, %.4f)%s" % (
            i, d["names"][i], p if p is not None else "-", wm[0, 3], wm[1, 3], wm[2, 3], extra))


if __name__ == "__main__":
    main()
