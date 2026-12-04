#!/usr/bin/env python3
"""Split Pip's rigid model (Resources/PipMaintenance.glb) into one glTF per part plus a joint table, for the Unreal
importer step `vehicles`. Each part sits at identity under its joint in the source (verified on 2 Dec 2026), so a part
file holds one node at identity; all parts share one .bin and the extracted images (no duplicated texture bytes).

Out: port/export/vehicles/pip/{joints.json, pip.bin, img_<i>.<ext>, part_<joint>.gltf}, strut.glb (copied).
Unity space (contract section 2): joint translations/rotations are Unity local values.
"""
import json, shutil, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'unity/AthenHill/Assets/AthenHill/Resources/PipMaintenance.glb'
STRUT = ROOT / 'unity/AthenHill/Assets/AthenHill/Resources/PipLegStrut.glb'
OUT = ROOT / 'port/export/vehicles/pip'


def read_glb(path):
    b = path.read_bytes()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    o = 20 + jl
    bl = struct.unpack('<I', b[o:o + 4])[0]
    return j, b[o + 8:o + 8 + bl]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    j, binc = read_glb(SRC)
    # Images out of the buffer once; the shared .bin keeps only geometry views (images referenced by URI).
    images = []
    for i, im in enumerate(j.get('images', [])):
        bv = j['bufferViews'][im['bufferView']]
        ext = 'png' if im.get('mimeType', 'image/png') == 'image/png' else 'jpg'
        name = 'img_%d.%s' % (i, ext)
        (OUT / name).write_bytes(binc[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
        images.append({'uri': name})
    (OUT / 'pip.bin').write_bytes(binc)
    parents = {}
    for i, n in enumerate(j['nodes']):
        for c in n.get('children', []):
            parents[c] = i
    joints, parts = [], []
    for i, n in enumerate(j['nodes']):
        if 'mesh' in n:
            parts.append((i, n))
            continue
        p = parents.get(i)
        joints.append({'name': n['name'], 'parent': j['nodes'][p]['name'] if p is not None else None,
                       'translation': n.get('translation', [0, 0, 0]), 'rotation': n.get('rotation', [0, 0, 0, 1]),
                       'scale': n.get('scale', [1, 1, 1])})
    out_parts = []
    for i, n in parts:
        joint = j['nodes'][parents[i]]['name']
        g = {k: v for k, v in j.items() if k not in ('nodes', 'scenes', 'scene', 'buffers', 'images')}
        g['asset'] = {'version': '2.0', 'generator': 'ashfall port export_pip.py'}
        g['buffers'] = [{'uri': 'pip.bin', 'byteLength': len(binc)}]
        if images:
            g['images'] = images
        g['meshes'] = [j['meshes'][n['mesh']]]
        g['nodes'] = [{'name': 'part_' + joint, 'mesh': 0}]
        g['scenes'] = [{'nodes': [0]}]
        g['scene'] = 0
        name = 'part_%s.gltf' % joint
        (OUT / name).write_text(json.dumps(g))
        out_parts.append({'joint': joint, 'file': str((OUT / name).relative_to(ROOT))})
    shutil.copyfile(STRUT, OUT / 'strut.glb')
    doc = {'schema': 'ashfall-port/pip-model/1', 'source': str(SRC.relative_to(ROOT)), 'joints': joints, 'parts': out_parts,
           'strut': str((OUT / 'strut.glb').relative_to(ROOT))}
    (OUT / 'joints.json').write_text(json.dumps(doc, indent=1))
    print('joints %d parts %d images %d' % (len(joints), len(out_parts), len(images)))


if __name__ == '__main__':
    sys.exit(main())
