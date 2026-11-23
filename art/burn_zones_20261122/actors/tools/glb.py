"""Minimal GLB reading and writing for the actor pipeline (numpy only)."""
import json, struct
import numpy as np
from pathlib import Path

WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
KIND = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}


class Glb:
    def __init__(self, path):
        b = Path(path).read_bytes()
        n = struct.unpack('<I', b[12:16])[0]
        self.j = json.loads(b[20:20 + n])
        self.bin = b[20 + n + 8:]

    def acc(self, i):
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        n, dt = WIDTH[a['type']], KIND[a['componentType']]
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        size = n * np.dtype(dt).itemsize
        stride = v.get('byteStride', size)
        if stride == size:
            out = np.frombuffer(self.bin, dt, a['count'] * n, start).reshape(-1, n)
        else:
            raw = np.frombuffer(self.bin, np.uint8, stride * (a['count'] - 1) + size, start)
            out = np.stack([raw[k * stride:k * stride + size] for k in range(a['count'])]).view(dt).reshape(-1, n)
        if a.get('normalized'):
            out = out.astype(np.float32) / np.iinfo(dt).max
        return out

    def image(self, i):
        v = self.j['bufferViews'][self.j['images'][i]['bufferView']]
        o = v.get('byteOffset', 0)
        return self.bin[o:o + v['byteLength']]

    def maps(self):
        """base, mr, normal image bytes of the first material."""
        m, t = self.j['materials'][0], self.j['textures']
        p = m['pbrMetallicRoughness']
        def src(x):
            e = t[x['index']]
            return self.image(e['source'] if 'source' in e else next(iter(e['extensions'].values()))['source'])
        return dict(base=src(p['baseColorTexture']), mr=src(p['metallicRoughnessTexture']), normal=src(m['normalTexture']))


class Writer:
    def __init__(self):
        self.bin = bytearray()
        self.j = dict(asset=dict(version='2.0', generator='burn_zones_20261122/actors'), scene=0, scenes=[dict(nodes=[])],
                      nodes=[], bufferViews=[], accessors=[])

    def node(self, name, parent=None, **kw):
        self.j['nodes'].append(dict(name=name, **{k: (v.tolist() if hasattr(v, 'tolist') else v) for k, v in kw.items() if v is not None}))
        i = len(self.j['nodes']) - 1
        if parent is None:
            self.j['scenes'][0]['nodes'].append(i)
        else:
            self.j['nodes'][parent].setdefault('children', []).append(i)
        return i

    def add(self, arr, typ, comp, target=None, minmax=False, normalized=False):
        arr = np.ascontiguousarray(np.asarray(arr, KIND[comp]))
        while len(self.bin) % 4:
            self.bin.append(0)
        v = dict(buffer=0, byteOffset=len(self.bin), byteLength=arr.nbytes)
        if target:
            v['target'] = target
        self.bin.extend(arr.tobytes())
        self.j['bufferViews'].append(v)
        a = dict(bufferView=len(self.j['bufferViews']) - 1, componentType=comp, count=len(arr), type=typ)
        if minmax:
            r = arr.reshape(len(arr), -1)
            a['min'], a['max'] = r.min(0).tolist(), r.max(0).tolist()
        if normalized:
            a['normalized'] = True
        self.j['accessors'].append(a)
        return len(self.j['accessors']) - 1

    def save(self, path):
        while len(self.bin) % 4:
            self.bin.append(0)
        if self.bin:
            self.j['buffers'] = [dict(byteLength=len(self.bin))]
        js = json.dumps(self.j, separators=(',', ':')).encode()
        while len(js) % 4:
            js += b' '
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(self.bin)) +
                         struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(self.bin), b'BIN\x00') + bytes(self.bin))
