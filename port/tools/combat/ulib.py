"""Read-only helpers for the combat asset export (plain python3 + numpy; Unity project is never written).

- Unity .mat reader and conversion to a glTF material (textures embedded; URP mask maps converted with ImageMagick)
- Unity Mesh .asset (YAML, uncompressed) decoder
- ParticleSystem / TrailRenderer / LineRenderer field readers for fx.json
- WAV header reader (length in seconds)
Everything returned is in Unity space unless a function says glTF.
"""
import json, re, struct, subprocess, sys, hashlib
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'characters'))
import glblib as G            # noqa: E402
import unity_scene as S       # noqa: E402

ROOT = HERE.parents[2]
UNITY = ROOT / 'unity/AthenHill'
OUT = ROOT / 'port/export/combat'
CACHE = OUT / 'cache'


def apath(unity_path):
    """'Assets/...' -> absolute file."""
    return UNITY / unity_path


def guid_path(g):
    return S.guid_path(g)


# ------------------------------------------------------------------------------------------------ colours
def srgb_to_linear(c):
    """Unity serialises colour fields in gamma space; the contract wants linear. Works for HDR (>1) too
    (Unity's GammaToLinearSpace extends the sRGB curve)."""
    def one(x):
        x = float(x)
        if x <= 0.04045: return x / 12.92
        return ((x + 0.055) / 1.055) ** 2.4
    c = list(c)
    return [one(x) for x in c[:3]] + [float(x) for x in c[3:]]


def col(s):
    """'{r: 1, g: 0.5, b: 0, a: 1}' -> [r, g, b, a] floats (as serialised: gamma)."""
    d = dict(p.strip().split(': ') for p in s.strip().strip('{}').split(','))
    return [float(d[k]) for k in 'rgba' if k in d]


# ------------------------------------------------------------------------------------------------ materials
def read_mat(unity_path):
    t = apath(unity_path).read_text(errors='replace')
    name = re.search(r'\nMaterial:\n(?:  .*\n)*?  m_Name: (.*)', t).group(1).strip()
    sh =re.search(r'm_Shader: \{fileID: (-?\d+)(?:, guid: (\w+))?', t)
    shader = (guid_path(sh.group(2)) or 'guid:' + sh.group(2)) if sh and sh.group(2) else ('builtin:%s' % sh.group(1) if sh else None)
    if sh and sh.group(2) == '933532a4fcc9baf4fa0491de14d08ed7': shader = 'Universal Render Pipeline/Lit'
    if sh and sh.group(2) == '650dd9526735d5b46b79224bc6e94025': shader = 'Universal Render Pipeline/Unlit'
    tex = {}
    for m in re.finditer(r'    - (\w+):\n        m_Texture: \{fileID: (-?\d+)(?:, guid: (\w+))?[^}]*\}\n        m_Scale: \{([^}]*)\}\n        m_Offset: \{([^}]*)\}', t):
        if m.group(3):
            tex[m.group(1)] = {'path': guid_path(m.group(3)), 'scale': S.vec(m.group(4), 2), 'offset': S.vec(m.group(5), 2)}
    floats = {m.group(1): float(m.group(2)) for m in re.finditer(r'(?m)^    - (\w+): (-?[\d.eE+-]+)$', t)}
    colors = {m.group(1): col(m.group(2)) for m in re.finditer(r'(?m)^    - (\w+): (\{r: [^}]*\})', t)}
    kw = re.search(r'm_ValidKeywords:\n((?:  - .*\n)*)', t)
    keywords = [k.strip()[2:] for k in kw.group(1).splitlines()] if kw else []
    return {'path': unity_path, 'name': name, 'shader': shader, 'textures': tex, 'floats': floats, 'colors': colors, 'keywords': keywords}


def _image_file(unity_tex_path):
    """Original image bytes (png/jpg) or a PNG conversion in the cache for anything else."""
    p = apath(unity_tex_path)
    ext = p.suffix.lower()
    if ext in ('.png', '.jpg', '.jpeg'):
        return p, ('image/png' if ext == '.png' else 'image/jpeg')
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / (hashlib.sha1(str(p).encode()).hexdigest()[:12] + '_' + p.stem + '.png')
    if not out.exists() or out.stat().st_mtime < p.stat().st_mtime:
        subprocess.run(['magick', str(p), str(out)], check=True)
    return out, 'image/png'


def mask_to_metal_rough(unity_tex_path, smoothness_scale):
    """URP _MetallicGlossMap (R metallic, A smoothness) -> glTF metallicRoughness (G roughness = 1 - A*s, B metallic).
    ImageMagick, CPU only, cached."""
    src, _ = _image_file(unity_tex_path)
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(('%s|%.4f' % (src, smoothness_scale)).encode()).hexdigest()[:12]
    out = CACHE / ('%s_%s_mr.png' % (key, Path(unity_tex_path).stem))
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    # (the mpr: form lost the alpha channel: checked 2 Dec 2026, worker mask A mean 0.38 came out as 0)
    cmd = ['magick', str(src),
           '(', '-clone', '0', '-channel', 'R', '-separate', '+channel', '-evaluate', 'set', '100%', ')',
           '(', '-clone', '0', '-channel', 'A', '-separate', '+channel', '-evaluate', 'multiply', '%.6f' % smoothness_scale, '-negate', ')',
           '(', '-clone', '0', '-channel', 'R', '-separate', '+channel', ')',
           '-delete', '0', '-combine', '-depth', '8', 'PNG24:' + str(out)]
    subprocess.run(cmd, check=True)
    return out


class GltfMaterials:
    """Collects glTF materials/textures/images for one output GLB (images embedded through add_image)."""
    def __init__(self, builder):
        self.B = builder; self.materials = []; self.textures = []; self.images = []; self.samplers = [{}]
        self._img = {}; self._mat = {}; self.extensions = set(); self.report = []

    def add_image(self, file, mime):
        file = str(file)
        if file not in self._img:
            data = Path(file).read_bytes()
            self.B._align(); off = len(self.B.bin); self.B.bin += data
            self.B.views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)})
            self.images.append({'bufferView': len(self.B.views) - 1, 'mimeType': mime, 'name': Path(file).stem})
            self.textures.append({'source': len(self.images) - 1, 'sampler': 0})
            self._img[file] = len(self.textures) - 1
        return self._img[file]

    def from_unity(self, unity_mat_path, name=None):
        """glTF material index for a Unity URP Lit/Unlit material (cached per path)."""
        if unity_mat_path in self._mat: return self._mat[unity_mat_path]
        m = read_mat(unity_mat_path); name = name or m['name']
        f, c, t = m['floats'], m['colors'], m['textures']
        base = srgb_to_linear(c.get('_BaseColor', c.get('_Color', [1, 1, 1, 1])))
        g = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [round(x, 6) for x in (base + [1])[:4]]}}
        pbr = g['pbrMetallicRoughness']; used = {}
        bm = t.get('_BaseMap') or t.get('_MainTex')
        if bm and bm['path']:
            pbr['baseColorTexture'] = {'index': self.add_image(*_image_file(bm['path']))}; used['base'] = bm['path']
        metal = f.get('_Metallic', 0.0); smooth = f.get('_Smoothness', f.get('_Glossiness', 0.5))
        mg = t.get('_MetallicGlossMap')
        if mg and mg['path'] and 'Unlit' not in str(m['shader']):
            mr = mask_to_metal_rough(mg['path'], smooth)
            pbr['metallicRoughnessTexture'] = {'index': self.add_image(mr, 'image/png')}
            pbr['metallicFactor'] = 1.0; pbr['roughnessFactor'] = 1.0; used['mask'] = mg['path']
        else:
            pbr['metallicFactor'] = round(metal, 4); pbr['roughnessFactor'] = round(1 - smooth, 4)
        bump = t.get('_BumpMap')
        if bump and bump['path']:
            g['normalTexture'] = {'index': self.add_image(*_image_file(bump['path'])), 'scale': f.get('_BumpScale', 1.0)}; used['normal'] = bump['path']
        emis_on = '_EMISSION' in m['keywords'] or any(x > 0 for x in c.get('_EmissionColor', [0, 0, 0])[:3])
        if emis_on:
            e = srgb_to_linear(c.get('_EmissionColor', [0, 0, 0, 1]))[:3]
            peak = max(e) if max(e) > 0 else 0
            if peak > 0:
                if peak > 1:
                    g['emissiveFactor'] = [round(x / peak, 6) for x in e]
                    g.setdefault('extensions', {})['KHR_materials_emissive_strength'] = {'emissiveStrength': round(peak, 4)}
                    self.extensions.add('KHR_materials_emissive_strength')
                else:
                    g['emissiveFactor'] = [round(x, 6) for x in e]
                em = t.get('_EmissionMap')
                if em and em['path']:
                    g['emissiveTexture'] = {'index': self.add_image(*_image_file(em['path']))}; used['emission'] = em['path']
        if f.get('_Surface', 0) == 1:
            g['alphaMode'] = 'BLEND'
        elif f.get('_AlphaClip', 0) == 1:
            g['alphaMode'] = 'MASK'; g['alphaCutoff'] = f.get('_Cutoff', 0.5)
        if f.get('_Cull', 2) == 0: g['doubleSided'] = True
        if 'Unlit' in str(m['shader']):
            g.setdefault('extensions', {})['KHR_materials_unlit'] = {}; self.extensions.add('KHR_materials_unlit')
        self.materials.append(g); idx = len(self.materials) - 1; self._mat[unity_mat_path] = idx
        self.report.append({'slot': name, 'unityMaterial': unity_mat_path, 'shader': m['shader'], 'textures': used,
                            'baseColorLinear': base[:4], 'metallic': metal, 'smoothness': smooth,
                            'emissionLinear': srgb_to_linear(c.get('_EmissionColor', [0, 0, 0, 1]))[:3] if emis_on else None})
        return idx


# ------------------------------------------------------------------------------------------------ Unity mesh .asset
_FMT = {0: (np.float32, 4), 1: (np.float16, 2), 2: (np.uint8, 1), 3: (np.int8, 1), 4: (np.uint16, 2), 5: (np.int16, 2),
        10: (np.uint32, 4), 11: (np.int32, 4)}


def read_mesh_asset(unity_path):
    """Unity YAML Mesh (uncompressed) -> {'name', 'position', 'normal', 'uv0', 'submeshes': [indices]} in Unity space."""
    t = apath(unity_path).read_text()
    name = re.search(r'\n  m_Name: (.*)', t).group(1).strip()
    if int(re.search(r'm_MeshCompression: (\d+)', t).group(1)) != 0: raise ValueError('compressed mesh: ' + unity_path)
    idx32 = int(re.search(r'm_IndexFormat: (\d+)', t).group(1)) == 1
    ib = bytes.fromhex(re.search(r'\n  m_IndexBuffer: ([0-9a-f]*)', t).group(1))
    indices = np.frombuffer(ib, np.uint32 if idx32 else np.uint16).astype(np.int64)
    vd = re.search(r'  m_VertexData:\n(.*?)\n    _typelessdata: ([0-9a-f]*)', t, re.S)
    n = int(re.search(r'm_VertexCount: (\d+)', vd.group(1)).group(1))
    chans = [tuple(int(x) for x in m.groups()) for m in re.finditer(r'- stream: (\d+)\n\s+offset: (\d+)\n\s+format: (\d+)\n\s+dimension: (\d+)', vd.group(1))]
    data = bytes.fromhex(vd.group(2))
    # stream sizes: each stream is n * stride, streams laid out in order (16-byte aligned)
    streams = sorted({c[0] for c in chans if c[3]})
    stride = {}
    for s in streams:
        stride[s] = max(c[1] + _FMT[c[2]][1] * (c[3] & 15) for c in chans if c[0] == s and c[3])
    base = {}; off = 0
    for s in streams:
        base[s] = off; off += n * stride[s]; off = (off + 15) // 16 * 16
    def channel(i):
        if i >= len(chans) or not chans[i][3]: return None
        s, o, f, d = chans[i]; d &= 15; dt, sz = _FMT[f]
        raw = np.frombuffer(data, np.uint8, count=n * stride[s], offset=base[s]).reshape(n, stride[s])
        return np.frombuffer(raw[:, o:o + sz * d].tobytes(), dt).reshape(n, d).astype(np.float64)
    subs = []
    for m in re.finditer(r'firstByte: (\d+)\n\s+indexCount: (\d+)\n\s+topology: (\d+)\n\s+baseVertex: (\d+)', t):
        fb, cnt, topo, bv = (int(x) for x in m.groups())
        if topo != 0: raise ValueError('non-triangle submesh in ' + unity_path)
        st = fb // (4 if idx32 else 2); subs.append(indices[st:st + cnt] + bv)
    return {'name': name, 'position': channel(0), 'normal': channel(1), 'uv0': channel(4), 'submeshes': subs, 'vertexCount': n}


def unity_sphere(rings=16, segs=24, radius=0.5):
    """Stand-in for Unity's built-in Sphere mesh (radius 0.5), Unity space, outward normals, CW-front (Unity) winding."""
    P, N, UV, I = [], [], [], []
    for r in range(rings + 1):
        th = np.pi * r / rings
        for s in range(segs + 1):
            ph = 2 * np.pi * s / segs
            n = np.array([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)])
            P.append(n * radius); N.append(n); UV.append([s / segs, 1 - r / rings])
    for r in range(rings):
        for s in range(segs):
            a = r * (segs + 1) + s; b = a + segs + 1
            I += [a, a + 1, b, a + 1, b + 1, b]   # Unity front faces are clockwise seen from outside
    return {'name': 'Sphere', 'position': np.array(P), 'normal': np.array(N), 'uv0': np.array(UV), 'submeshes': [np.array(I)]}


def unity_mesh_to_gltf(m):
    """Unity-space mesh -> glTF space (glTFast convention: x negated, v flipped, winding reversed)."""
    p = m['position'].copy(); p[:, 0] *= -1
    nrm = None
    if m.get('normal') is not None: nrm = m['normal'].copy(); nrm[:, 0] *= -1
    uv = None
    if m.get('uv0') is not None: uv = m['uv0'][:, :2].copy(); uv[:, 1] = 1 - uv[:, 1]
    subs = []
    for ix in m['submeshes']:
        tri = ix.reshape(-1, 3)[:, [0, 2, 1]]; subs.append(tri.reshape(-1))
    return {'position': p, 'normal': nrm, 'uv0': uv, 'submeshes': subs}


# ------------------------------------------------------------------------------------------------ transforms
def u2g_t(t):
    return [-t[0], t[1], t[2]]


def u2g_q(q):
    return [q[0], -q[1], -q[2], q[3]]


def g2u_m(M):
    """glTF-space 4x4 -> Unity-space 4x4 (conjugate by diag(-1,1,1))."""
    D = np.diag([-1.0, 1, 1, 1]); return D @ M @ D


# ------------------------------------------------------------------------------------------------ YAML component helpers
def block(body, key, indent=2):
    """Raw text of a nested YAML block `key:` at the given indent."""
    pad = ' ' * indent
    m = re.search(r'\n' + pad + re.escape(key) + r':\n((?:' + pad + r' .*\n|\n)*)', body + '\n')
    return m.group(1) if m else ''


def scalar(body, key):
    m = re.search(r'(?m)^\s*' + re.escape(key) + r': (-?[\d.eE+-]+)$', body)
    return float(m.group(1)) if m else None


def minmax(body, key):
    """MinMaxCurve -> {'mode', 'min', 'max'} (constant/two constants only; curves report their scalar multiplier)."""
    b = block(body, key, 4)
    if not b: return None
    st = int(scalar('\n' + b, 'minMaxState') or 0)
    mx = scalar('\n' + b, 'scalar'); mn = scalar('\n' + b, 'minScalar')
    names = {0: 'constant', 1: 'curve', 2: 'twoCurves', 3: 'twoConstants'}
    return {'mode': names.get(st, st), 'min': mn if st == 3 else mx, 'max': mx}


def gradient(b):
    keys = {int(m.group(1)): col('{' + m.group(2) + '}') for m in re.finditer(r'key(\d): \{([^}]*)\}', b)}
    ct = {int(m.group(1)): int(m.group(2)) / 65535 for m in re.finditer(r'ctime(\d): (\d+)', b)}
    at = {int(m.group(1)): int(m.group(2)) / 65535 for m in re.finditer(r'atime(\d): (\d+)', b)}
    nc = int(re.search(r'm_NumColorKeys: (\d+)', b).group(1)); na = int(re.search(r'm_NumAlphaKeys: (\d+)', b).group(1))
    return {'colorKeys': [{'t': round(ct[i], 4), 'color': [round(x, 5) for x in srgb_to_linear(keys[i][:3])]} for i in range(nc)],
            'alphaKeys': [{'t': round(at[i], 4), 'alpha': keys[i][3]} for i in range(na)]}


def min_max_gradient(b):
    st = int(re.search(r'minMaxState: (\d+)', b).group(1))
    out = {'mode': {0: 'color', 1: 'gradient', 2: 'twoColors', 3: 'twoGradients', 4: 'randomColor'}.get(st, st)}
    out['maxColor'] = [round(x, 5) for x in srgb_to_linear(col(re.search(r'maxColor: (\{[^}]*\})', b).group(1)))]
    out['minColor'] = [round(x, 5) for x in srgb_to_linear(col(re.search(r'minColor: (\{[^}]*\})', b).group(1)))]
    if st in (1, 3):
        mg = re.search(r'maxGradient:\n((?:\s{8}.*\n)*)', b)
        if mg: out['maxGradient'] = gradient(mg.group(1))
    return out


def particle_system(body):
    """Main numbers of a ParticleSystem document (colours linear)."""
    init = block(body, 'InitialModule')
    em = block(body, 'EmissionModule'); sh = block(body, 'ShapeModule'); cm = block(body, 'ColorModule'); sm = block(body, 'SizeModule')
    r = {'duration': scalar(body, 'lengthInSec'), 'looping': bool(scalar(body, 'looping')), 'playOnAwake': bool(scalar(body, 'playOnAwake')),
         'startLifetime': minmax('\n' + init, 'startLifetime'), 'startSpeed': minmax('\n' + init, 'startSpeed'),
         'startSize': minmax('\n' + init, 'startSize'), 'gravityModifier': minmax('\n' + init, 'gravityModifier'),
         'maxParticles': scalar('\n' + init, 'maxNumParticles'),
         'startColor': min_max_gradient(block('\n' + init, 'startColor', 4)),
         'emission': {'enabled': bool(scalar('\n' + em, 'enabled')), 'rateOverTime': minmax('\n' + em, 'rateOverTime'),
                      'bursts': [{'time': float(m.group(1)), 'count': float(m.group(2))} for m in re.finditer(r'time: ([\d.eE+-]+)\n\s+countCurve:\n(?:.*\n)*?\s+scalar: ([\d.eE+-]+)', block('\n' + em, 'm_Bursts', 4))]},
         'shape': {'enabled': bool(scalar('\n' + sh, 'enabled')), 'type': scalar('\n' + sh, 'type'), 'radius': scalar('\n' + block('\n' + sh, 'radius', 4), 'value'), 'angle': scalar('\n' + sh, 'angle')},
         'colorOverLifetime': ({'enabled': True, **min_max_gradient(block('\n' + cm, 'gradient', 4))} if scalar('\n' + cm, 'enabled') else {'enabled': False}),
         'sizeOverLifetime': {'enabled': bool(scalar('\n' + sm, 'enabled'))}}
    return r


# ------------------------------------------------------------------------------------------------ audio
def wav_info(path):
    b = Path(path).read_bytes()
    if b[:4] != b'RIFF' or b[8:12] != b'WAVE': return {'error': 'not a RIFF/WAVE file'}
    i = 12; fmt = None; data = None
    while i + 8 <= len(b):
        cid = b[i:i + 4]; ln = struct.unpack('<I', b[i + 4:i + 8])[0]
        if cid == b'fmt ': fmt = struct.unpack('<HHIIHH', b[i + 8:i + 24])
        elif cid == b'data': data = ln
        i += 8 + ln + (ln & 1)
    if not fmt or data is None: return {'error': 'no fmt/data chunk'}
    fmt_tag, ch, rate, byte_rate, align, bits = fmt
    return {'seconds': round(data / byte_rate, 4), 'channels': ch, 'sampleRate': rate, 'bits': bits, 'format': fmt_tag}
