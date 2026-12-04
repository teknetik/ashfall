"""Minimal GLB reader/writer and glTF math helpers (no third-party deps beyond numpy)."""
import json, struct
from pathlib import Path
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def read(path):
    b = Path(path).read_bytes()
    assert b[:4] == b'glTF', path
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    rest = b[20 + n:]
    binc = b''
    if rest:
        ln = struct.unpack('<I', rest[:4])[0]
        binc = rest[8:8 + ln]
    return j, binc

def write(path, j, binc):
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    while len(binc) % 4: binc += b'\0'
    out = struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(binc))
    out += struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(binc), b'BIN\0') + binc
    Path(path).write_bytes(out)

def accessor(j, binc, i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    dt = np.dtype(CT[a['componentType']]); nc = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', 0)
    if stride and stride != dt.itemsize * nc:
        raw = np.frombuffer(binc, np.uint8, count=stride * (a['count'] - 1) + dt.itemsize * nc, offset=off)
        arr = np.stack([np.frombuffer(raw[k * stride:k * stride + dt.itemsize * nc].tobytes(), dt) for k in range(a['count'])])
    else:
        arr = np.frombuffer(binc, dt, count=a['count'] * nc, offset=off).reshape(a['count'], nc)
    if a.get('normalized'):
        arr = arr.astype(np.float64) / np.iinfo(dt).max
    return arr

def quat_to_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def trs(t=(0, 0, 0), r=(0, 0, 0, 1), s=(1, 1, 1)):
    m = np.eye(4); m[:3, :3] = quat_to_mat(np.asarray(r, float)) * np.asarray(s, float); m[:3, 3] = t; return m

def node_local(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    return trs(n.get('translation', (0, 0, 0)), n.get('rotation', (0, 0, 0, 1)), n.get('scale', (1, 1, 1)))

def parents(j):
    p = {}
    for i, n in enumerate(j['nodes']):
        for c in n.get('children', []): p[c] = i
    return p

def world(j, override=None):
    """World matrices of all nodes; override: {node: (t, r, s)} local TRS replacing the node's own."""
    P = parents(j); W = {}
    def get(i):
        if i in W: return W[i]
        n = j['nodes'][i]
        if override and i in override:
            t, r, s = override[i]
            L = trs(t if t is not None else n.get('translation', (0, 0, 0)), r if r is not None else n.get('rotation', (0, 0, 0, 1)), s if s is not None else n.get('scale', (1, 1, 1)))
        else: L = node_local(n)
        W[i] = (get(P[i]) @ L) if i in P else L
        return W[i]
    for i in range(len(j['nodes'])): get(i)
    return W

def sample(times, values, t, rot=False):
    """Linear (slerp-free nlerp for rotation) sampling at time t."""
    if t <= times[0]: return values[0]
    if t >= times[-1]: return values[-1]
    k = np.searchsorted(times, t) - 1; u = (t - times[k]) / (times[k + 1] - times[k])
    a, b = values[k], values[k + 1]
    if rot:
        if np.dot(a, b) < 0: b = -b
        v = a * (1 - u) + b * u; return v / np.linalg.norm(v)
    return a * (1 - u) + b * u
