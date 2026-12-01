"""Turn Pip's telescoping service strut profile into an embedded glTF mesh (metres, +Y)."""
import json
import math
from pathlib import Path
import struct

output = Path(__file__).resolve().parents[2] / "unity/AthenHill/Assets/AthenHill/Resources/PipLegStrut.glb"
# Axial station, radius and material of the band ending at that station.
profile = [(0, .016, 0), (.003, .020, 0), (.012, .020, 0), (.014, .017, 0),
           (.020, .017, 1), (.022, .015, 0), (.056, .015, 0), (.059, .016, 0),
           (.065, .016, 0), (.067, .011, 2), (.144, .011, 1),
           (.147, .014, 0), (.157, .014, 0), (.160, .011, 0)]
materials = [
    ("Blued sleeve", [.115, .145, .15, 1], .76, .54),
    ("Polished rod", [.48, .47, .42, 1], .82, .32),
    ("Wiper seal", [.029, .026, .023, 1], .05, .82),
]
blob = bytearray()
views, accessors, primitives = [], [], []

def accessor(rows, fmt, component, kind, bounds=False):
    while len(blob) % 4:
        blob.append(0)
    start = len(blob)
    for row in rows:
        blob.extend(struct.pack("<" + fmt, *row))
    views.append(dict(buffer=0, byteOffset=start, byteLength=len(blob)-start))
    entry = dict(bufferView=len(views)-1, componentType=component, type=kind, count=len(rows))
    if bounds:
        entry.update(min=list(map(min, zip(*rows))), max=list(map(max, zip(*rows))))
    accessors.append(entry)
    return len(accessors)-1

for material in range(len(materials)):
    positions, normals, indices = [], [], []
    for (a, r, _), (b, s, finish) in zip(profile, profile[1:]):
        if finish != material:
            continue
        start = len(positions)
        slope = (r-s)/(b-a)
        norm = math.hypot(1, slope)
        for i in range(16):
            x, z = math.cos(i*math.tau/16), math.sin(i*math.tau/16)
            for y, radius in [(a, r), (b, s)]:
                positions.append((radius*x, y, radius*z))
                normals.append((x/norm, slope/norm, z/norm))
            j, k = start + i*2, start + ((i+1) % 16)*2
            indices.extend([(j,), (j+1,), (k,), (k,), (j+1,), (k+1,)])
    if material == 0:
        for station, normal in [(profile[0], -1), (profile[-1], 1)]:
            y, radius, _ = station
            centre = len(positions)
            positions.append((0, y, 0))
            normals.append((0, normal, 0))
            for i in range(16):
                positions.append((radius*math.cos(i*math.tau/16), y, radius*math.sin(i*math.tau/16)))
                normals.append((0, normal, 0))
                j, k = centre + 1 + i, centre + 1 + (i+1) % 16
                indices.extend([(centre,), (j,), (k,)] if normal < 0 else [(centre,), (k,), (j,)])
    primitives.append(dict(material=material, attributes=dict(
        POSITION=accessor(positions, "fff", 5126, "VEC3", True),
        NORMAL=accessor(normals, "fff", 5126, "VEC3")),
        indices=accessor(indices, "H", 5123, "SCALAR")))

doc = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])],
           nodes=[dict(name="Service strut", mesh=0)], meshes=[dict(primitives=primitives)],
           materials=[dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=rgb,
               metallicFactor=metal, roughnessFactor=rough)) for name, rgb, metal, rough in materials],
           accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(blob))])
payload = json.dumps(doc, separators=(",", ":")).encode()
payload += b" " * (-len(payload) % 4)
blob.extend(bytes(-len(blob) % 4))
output.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28+len(payload)+len(blob), len(payload), 0x4e4f534a)
                   + payload + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
