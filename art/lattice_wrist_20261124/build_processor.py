#!/usr/bin/env python3
"""Author the wearable Lattice processor as a rigid glTF in metre units.

The wrist bone supplies orientation in Unity. Model +Y is dorsal and +Z
runs from elbow to fingers. Materials are authored PBR values without decals.
"""
import json
import math
import struct
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
OUTPUT = PROJECT / "unity/AthenHill/Assets/AthenHill/Resources/Lattice/WristProcessor.glb"

MATERIALS = (
    ("Oxidised case", (0.20, 0.12, 0.058), 0.72, 0.55, None),
    ("Bronze edge", (0.29, 0.20, 0.095), 0.78, 0.38, None),
    ("Blackened steel", (0.059, 0.062, 0.052), 0.68, 0.52, None),
    ("River canvas webbing", (0.10, 0.089, 0.053), 0.0, 0.86, None),
    ("Green lens", (0.011, 0.028, 0.018), 0.26, 0.22, (0.013, 0.040, 0.024)),
    ("Phosphor", (0.05, 0.25, 0.085), 0.0, 0.4, (0.10, 0.51, 0.19)),
    ("Link emitter", (0.09, 0.31, 0.29), 0.0, 0.27, (0.16, 0.55, 0.48)),
    ("Stitching", (0.24, 0.22, 0.14), 0.0, 0.85, None),
)


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def face(mesh, material, *points):
    a, b = subtract(points[1], points[0]), subtract(points[2], points[0])
    raw = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    magnitude = math.sqrt(sum(x * x for x in raw))
    normal = tuple(x / magnitude for x in raw)
    group = mesh.setdefault(material, [])
    for i in range(1, len(points) - 1):
        group.extend((points[j], normal) for j in (0, i, i + 1))


def case(mesh, material, x, z, width, length, bottom, top, corner, taper=0):
    """An eight-sided casing with a chamfer in plan and an optional top bevel."""
    def ring(y, trim):
        a, b = width / 2 - trim, length / 2 - trim
        r = min(corner, a * .8, b * .8)
        return tuple((x + dx, y, z + dz) for dx, dz in (
            (-a + r, -b), (-a, -b + r), (-a, b - r), (-a + r, b),
            (a - r, b), (a, b - r), (a, -b + r), (a - r, -b)))

    base = ring(bottom, 0)
    brim = ring(top - taper, 0)
    crown = ring(top, taper)
    for i in range(8):
        j = (i + 1) % 8
        face(mesh, material, base[i], base[j], brim[j], brim[i])
        if taper:
            face(mesh, material, brim[i], brim[j], crown[j], crown[i])
    face(mesh, material, *crown)
    face(mesh, material, *reversed(base))


def band(mesh, material, inner_x, inner_y, thickness, z, width):
    sides = 32
    lo, hi = z - width / 2, z + width / 2

    def point(i, outer, depth):
        angle = i * math.tau / sides
        wall = thickness if outer else 0
        return (math.cos(angle) * (inner_x + wall), math.sin(angle) * (inner_y + wall), depth)

    for i in range(sides):
        j = i + 1
        face(mesh, material, point(i, True, lo), point(j, True, lo), point(j, True, hi), point(i, True, hi))
        face(mesh, material, point(j, False, lo), point(i, False, lo), point(i, False, hi), point(j, False, hi))
        face(mesh, material, point(i, False, lo), point(j, False, lo), point(j, True, lo), point(i, True, lo))
        face(mesh, material, point(j, False, hi), point(i, False, hi), point(i, True, hi), point(j, True, hi))


def device():
    strap, housing = {}, {}
    band(strap, 3, .0485, .0395, .003, 0, .041)
    for z in (-.017, .017):
        band(strap, 7, .0515, .0425, .00065, z, .0012)
    # Raised backing, bolted bronze shell and a separate bezel over the lens.
    case(housing, 2, 0, 0, .081, .090, .036, .055, .012, .003)
    case(housing, 0, 0, .001, .087, .086, .049, .064, .010, .005)
    case(housing, 1, 0, .001, .077, .075, .061, .067, .009, .002)
    case(housing, 2, 0, .003, .064, .059, .065, .071, .007, .001)
    case(housing, 4, 0, .004, .056, .050, .069, .072, .005, .001)
    # Three static, staggered phosphor traces and the separate link LED.
    for x, z, width in ((-.005, .016, .033), (-.008, .003, .026), (-.011, -.009, .020)):
        case(housing, 5, x, z, width, .0025, .0719, .0724, .0006)
    case(housing, 6, .023, -.013, .004, .004, .0719, .073, .001)
    for x in (-.024, -.010, .004):
        case(housing, 2, x, -.035, .008, .004, .062, .069, .001, .0008)
    for x in (-.032, .032):
        case(housing, 1, x, -.026, .004, .004, .065, .069, .001, .0008)
    return (("Wrist strap", strap), ("Controller housing", housing))


def build():
    document = {"asset": {"version": "2.0", "generator": "Ward wrist processor"},
                "scene": 0, "scenes": [{"nodes": [0, 1]}], "nodes": [], "meshes": [],
                "materials": [], "bufferViews": [], "accessors": []}
    binary = bytearray()
    for name, rgb, metal, roughness, emission in MATERIALS:
        material = {"name": name, "pbrMetallicRoughness": {
            "baseColorFactor": (*rgb, 1), "metallicFactor": metal, "roughnessFactor": roughness}}
        if emission:
            material["emissiveFactor"] = emission
        document["materials"].append(material)

    def accessor(values, bounds):
        view = len(document["bufferViews"])
        document["bufferViews"].append({"buffer": 0, "byteOffset": len(binary),
                                        "byteLength": len(values) * 12, "target": 34962})
        for value in values:
            binary.extend(struct.pack("<3f", *value))
        record = {"bufferView": view, "componentType": 5126, "count": len(values), "type": "VEC3"}
        if bounds:
            record["min"] = [min(value[i] for value in values) for i in range(3)]
            record["max"] = [max(value[i] for value in values) for i in range(3)]
        document["accessors"].append(record)
        return len(document["accessors"]) - 1

    for name, mesh in device():
        document["nodes"].append({"name": name, "mesh": len(document["meshes"])})
        document["meshes"].append({"name": name, "primitives": [
            {"attributes": {"POSITION": accessor(positions, True), "NORMAL": accessor(normals, False)},
             "material": material, "mode": 4}
            for material, vertices in sorted(mesh.items())
            for positions, normals in [list(zip(*vertices))]
        ]})
    document["buffers"] = [{"byteLength": len(binary)}]
    json_chunk = json.dumps(document, separators=(",", ":")).encode()
    json_chunk += b" " * (-len(json_chunk) % 4)
    chunks = struct.pack("<I4s", len(json_chunk), b"JSON") + json_chunk
    chunks += struct.pack("<I4s", len(binary), b"BIN\x00") + binary
    OUTPUT.write_bytes(struct.pack("<4sII", b"glTF", 2, len(chunks) + 12) + chunks)


if __name__ == "__main__":
    build()
