"""Make the R2 visual mesh importable in-place by glTFast without breaking existing Unity subasset IDs."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import struct
import sys

ART = Path(__file__).resolve().parents[2]
R1 = ART / 'export/yard-mule-r1.glb'
R2 = ART / 'r2/yard-mule-r2.glb'


def read(path):
    with path.open('rb') as f:
        magic, version, size = struct.unpack('<4sII', f.read(12))
        assert (magic, version, size) == (b'glTF', 2, path.stat().st_size)
        n, kind = struct.unpack('<I4s', f.read(8))
        assert kind == b'JSON'
        doc = json.loads(f.read(n))
        n, kind = struct.unpack('<I4s', f.read(8))
        assert kind == b'BIN\0'
        binary = f.read(n)
        assert len(binary) == n and not f.read(1)
    return doc, binary


def make_import(destination):
    original, original_data = read(R1)
    revised, revised_data = read(R2)
    data = bytearray(revised_data[:revised['buffers'][0]['byteLength']])
    original_nodes = {n['name']: n for n in original['nodes']}
    assert set(original_nodes) == {n['name'] for n in revised['nodes']}
    for node in revised['nodes']:
        old_node = original_nodes[node['name']]
        if 'mesh' in node:
            revised['meshes'][node['mesh']]['name'] = original['meshes'][old_node['mesh']]['name']

    # glTFast names scene/prefab subassets using the glTF scene names. Retain the
    # legacy empty scene subassets and the default scene containing the real model.
    current_scene = revised['scenes'][revised['scene']]
    assert current_scene['name'] == original['scenes'][original['scene']]['name']
    assert all(not s.get('nodes') for i, s in enumerate(original['scenes']) if i != original['scene'])
    revised['scenes'] = deepcopy(original['scenes'])
    revised['scene'] = original['scene']
    revised['scenes'][revised['scene']] = current_scene

    # Keep imported material subassets that existing serialized renderers use.
    # The compatibility materials have no assignments on the R2 model.
    existing = {m['name'] for m in revised['materials']}
    def image_bytes(doc, binary, im):
        view = doc['bufferViews'][im['bufferView']]
        pos = view.get('byteOffset', 0)
        return bytes(binary[pos:pos+view['byteLength']])
    images = {(im['name'], image_bytes(revised,data,im)): i for i,im in enumerate(revised['images'])}
    def copy_texture(index):
        tex = deepcopy(original['textures'][index])
        im = original['images'][tex['source']]
        bitstream = image_bytes(original, original_data, im)
        key = (im['name'], bitstream)
        if key not in images:
            data.extend(b'\0' * (-len(data) % 4))
            view = {'buffer': 0,'byteOffset':len(data),'byteLength':len(bitstream)}
            data.extend(bitstream)
            image_copy = dict(im, bufferView=len(revised['bufferViews']))
            revised['bufferViews'].append(view)
            images[key] = len(revised['images'])
            revised['images'].append(image_copy)
        tex['source'] = images[key]
        if 'sampler' in tex:
            tex['sampler'] = revised['samplers'].index(original['samplers'][tex['sampler']])
        if tex not in revised['textures']:
            revised['textures'].append(tex)
        return revised['textures'].index(tex)
    retained = []
    for mat in original['materials']:
        if mat['name'] in existing: continue
        m = deepcopy(mat)
        for block in (m,m.get('pbrMetallicRoughness',{})):
            for name, info in block.items():
                if name.endswith('Texture'):
                    info['index'] = copy_texture(info['index'])
        revised['materials'].append(m)
        retained.append(m['name'])
    revised['buffers'][0]['byteLength'] = len(data)
    data.extend(b'\0' * (-len(data) % 4))
    head = json.dumps(revised,separators=(',',':'),ensure_ascii=False).encode()
    head += b' ' * (-len(head) % 4)
    with destination.open('wb') as f:
        f.write(struct.pack('<4sIIII', b'glTF', 2, 28+len(head)+len(data), len(head), 0x4E4F534A))
        f.write(head)
        f.write(struct.pack('<I4s',len(data),b'BIN\0'))
        f.write(data)
    packaged, checked = read(destination)
    clean, original_r2_bin = read(R2)
    for kind in ('nodes','accessors','animations'):
        assert packaged[kind] == clean[kind]
    for a,b in zip(packaged['meshes'],clean['meshes'],strict=True):
        assert a['primitives'] == b['primitives']
    assert packaged['materials'][:len(clean['materials'])] == clean['materials']
    assert checked[:len(original_r2_bin)] == original_r2_bin
    print(json.dumps({'sha256':hashlib.sha256(destination.read_bytes()).hexdigest(),'retainedMaterialSubassets':retained,
                      'source':R2.name,'sameMeshPrimitives':len(clean['meshes']),'sameNodes':len(clean['nodes']),
                      'sameAnimationChannels':sum(len(a['channels']) for a in clean['animations'])},indent=2))


if __name__ == '__main__':
    make_import(Path(sys.argv[1]))
