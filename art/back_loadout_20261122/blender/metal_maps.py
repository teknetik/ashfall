"""Side-by-side base colour | metallic (B of the metallicRoughness map) for each Rodin source, 512 px, to judge
whether fabric is marked metallic. Usage: uv run --with numpy --with pillow python metal_maps.py OUTDIR items..."""
import sys, json, struct, io
import numpy as np
from PIL import Image
R = '/home/teknetik/code/ao2-packs/art/back_loadout_20261122/rodin/'
out = sys.argv[1]
for it in sys.argv[2:]:
    b = open(R + it + '/model.glb', 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); bin_ = b[28 + jl:]
    ims = {}
    for im in j['images']:
        v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0)
        ims[im['name']] = Image.open(io.BytesIO(bin_[o:o + v['byteLength']])).convert('RGB').resize((512, 512))
    base = np.array(ims['texture_diffuse']); mr = np.array(ims['texture_metallic-texture_roughness'])
    met = np.repeat(mr[..., 2:3], 3, 2)
    Image.fromarray(np.concatenate([base, met], 1)).save(f'{out}/{it}.png')
    print(it, 'metal>0.5 share %.3f' % (mr[..., 2] > 127).mean())
