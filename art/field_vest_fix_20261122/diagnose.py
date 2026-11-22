"""CPU-only diagnosis of a skinned armour GLB on the hero base (numpy z-buffer; no Blender, no GPU).

Each column isolates one cause:
  albedo    texture only, no light                -> painted or projected marks
  flat      face normals, clay                    -> geometry
  smooth    stored vertex normals, clay           -> bad vertex normals
  nmap      vertex normals + normal map, clay     -> bad normal map
  lit       everything
Usage: uv run --offline --with numpy --with pillow python -I diagnose.py OUT.jpg yaw_deg spec [spec...]
  spec = label=path.glb@idle|walk|run (posed by that clip of colonist.glb, frame 0, with the body behind it) or @rest
"""
import io, json, struct, sys
import numpy as np
from PIL import Image, ImageDraw

BODY = '/home/teknetik/code/ao2/unity/AthenHill/Assets/AthenHill/Art/Imported/Meshy/colonist.glb'
CT = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4', 5120: 'i1', 5122: '<i2'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
SIZE = 430


class Glb:
    def __init__(self, path):
        b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
        self.j = json.loads(b[20:20 + n]); self.b = b[28 + n:]

    def acc(self, i):
        a = self.j['accessors'][i]; v = self.j['bufferViews'][a['bufferView']]; d = np.dtype(CT[a['componentType']]); k = NC[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', d.itemsize * k)
        r = np.ndarray((a['count'], k), d, self.b, off, (st, d.itemsize)).astype(np.float64)
        return r / np.iinfo(d).max if a.get('normalized') else r

    def image(self, tex):
        if tex is None: return None
        t = self.j['textures'][tex['index']]
        src = t.get('source', next((e['source'] for e in t.get('extensions', {}).values() if 'source' in e), None))
        v = self.j['bufferViews'][self.j['images'][src]['bufferView']]; o = v.get('byteOffset', 0)
        return np.asarray(Image.open(io.BytesIO(self.b[o:o + v['byteLength']])).convert('RGB')) / 255.0

    def world(self, anim=None, only=None):
        ns = self.j['nodes']; trs = [dict(t=n.get('translation', [0, 0, 0]), r=n.get('rotation', [0, 0, 0, 1]), s=n.get('scale', [1, 1, 1]), m=n.get('matrix')) for n in ns]
        for a in self.j.get('animations', []):
            if anim and a.get('name') == anim:
                for c in a['channels']:
                    k = {'translation': 't', 'rotation': 'r', 'scale': 's'}.get(c['target']['path'])
                    if only is not None and ns[c['target']['node']].get('name') not in only: continue
                    if k: trs[c['target']['node']][k] = self.acc(a['samplers'][c['sampler']]['output'])[0]
        out = [None] * len(ns)
        def walk(i, parent):
            q = trs[i]; m = np.eye(4)
            if q['m']: m = np.array(q['m']).reshape(4, 4).T
            else:
                x, y, z, w = q['r']
                r = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
                m[:3, :3] = r * np.array(q['s']); m[:3, 3] = q['t']
            out[i] = parent @ m
            for c in ns[i].get('children', []): walk(c, out[i])
        for r in self.j['scenes'][self.j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
        return out


def meshes(path, pose, body):
    g = Glb(path); W = g.world(); out = []
    if pose != 'rest':
        bw = body.world(pose); byname = {n.get('name'): bw[i] for i, n in enumerate(body.j['nodes'])}
    for ni, n in enumerate(g.j['nodes']):
        if 'mesh' not in n: continue
        for p in g.j['meshes'][n['mesh']]['primitives']:
            a = p['attributes']; v = g.acc(a['POSITION']); nr = g.acc(a['NORMAL']); uv = g.acc(a['TEXCOORD_0'])
            if pose != 'rest':
                s = g.j['skins'][n['skin']]; ib = g.acc(s['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
                js = np.array([byname[g.j['nodes'][j]['name']] for j in s['joints']]) @ ib
                M = (js[g.acc(a['JOINTS_0']).astype(int)] * g.acc(a['WEIGHTS_0'])[:, :, None, None]).sum(1)
            else: M = np.repeat(W[ni][None], len(v), 0)
            v = np.einsum('nij,nj->ni', M[:, :3, :3], v) + M[:, :3, 3]
            nr = np.einsum('nij,nj->ni', M[:, :3, :3], nr); nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-12
            mat = g.j['materials'][p['material']]
            out.append(dict(v=v, n=nr, uv=uv, f=g.acc(p['indices']).astype(int).reshape(-1, 3),
                            base=g.image(mat.get('pbrMetallicRoughness', {}).get('baseColorTexture')),
                            nmap=g.image(mat.get('normalTexture')), ns=mat.get('normalTexture', {}).get('scale', 1.0)))
    return out


def tex(im, uv):
    h, w = im.shape[:2]
    return im[((uv[:, 1] % 1) * h).astype(int) % h, ((uv[:, 0] % 1) * w).astype(int) % w]


def render(piece, others, yaw):
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    # camera looks from -Z (the back of a glTF character facing +Z)
    R = np.diag([-1., 1., -1.]) @ R
    allv = np.concatenate([m['v'] for m in piece]) @ R.T; lo, hi = allv.min(0), allv.max(0); mid = (lo + hi) / 2
    k = SIZE / (max(hi[0] - lo[0], hi[1] - lo[1]) * 1.05)
    z = np.full((SIZE, SIZE), -1e9); im = np.full((5, SIZE, SIZE, 3), 0.78); L = np.array([-.45, .6, .65]); L /= np.linalg.norm(L)
    for m, main in [(m, True) for m in piece] + [(m, False) for m in others]:
        v = m['v'] @ R.T; n = m['n'] @ R.T
        sx = (v[:, 0] - mid[0]) * k + SIZE / 2; sy = -(v[:, 1] - mid[1]) * k + SIZE / 2
        for f in m['f']:
            x, y = sx[f], sy[f]
            x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), SIZE - 1)
            y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), SIZE - 1)
            if x1 < x0 or y1 < y0: continue
            d = (y[1]-y[2])*(x[0]-x[2]) + (x[2]-x[1])*(y[0]-y[2])
            if abs(d) < 1e-9: continue
            gy, gx = np.mgrid[y0:y1+1, x0:x1+1]; px, py = gx + .5, gy + .5
            a = ((y[1]-y[2])*(px-x[2]) + (x[2]-x[1])*(py-y[2])) / d
            b = ((y[2]-y[0])*(px-x[2]) + (x[0]-x[2])*(py-y[2])) / d
            inside = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
            if not inside.any(): continue
            w = np.stack([a, b, 1-a-b], -1)[inside]; gy, gx = gy[inside], gx[inside]; zz = w @ v[f, 2]
            q = zz > z[gy, gx]
            if not q.any(): continue
            w, gy, gx = w[q], gy[q], gx[q]; z[gy, gx] = zz[q]
            e1, e2 = v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]; fn = np.cross(e1, e2); fn /= np.linalg.norm(fn) + 1e-12
            facing = -1.0 if fn[2] < 0 else 1.0      # double-sided: the shader turns the normal over by winding
            fn = fn * facing
            vn = w @ n[f]; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12; vn *= facing
            uv = w @ m['uv'][f]; col = tex(m['base'], uv) if m['base'] is not None else np.full((len(w), 3), .6)
            mn = vn
            if main and m['nmap'] is not None:
                u1, u2 = m['uv'][f[1]] - m['uv'][f[0]], m['uv'][f[2]] - m['uv'][f[0]]; det = u1[0]*u2[1] - u2[0]*u1[1]
                if abs(det) > 1e-14:
                    T = (e1*u2[1] - e2*u1[1]) / det; B = -(e2*u1[0] - e1*u2[0]) / det
                    T = T - (vn @ T)[:, None] * vn; T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
                    B = B - (vn @ B)[:, None] * vn; B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-12
                    t = tex(m['nmap'], uv) * 2 - 1
                    mn = T * t[:, :1] * m['ns'] + B * t[:, 1:2] * m['ns'] + vn * t[:, 2:]; mn /= np.linalg.norm(mn, axis=1, keepdims=True)
            sh = lambda N: .22 + .85 * np.clip(N @ L, 0, 1)
            tint = np.array([.72, .72, .72] if main else [.38, .45, .58])
            im[0, gy, gx] = col
            im[1, gy, gx] = tint * sh(fn); im[2, gy, gx] = tint * sh(vn)[:, None]
            im[3, gy, gx] = tint * sh(mn)[:, None]; im[4, gy, gx] = col * sh(mn)[:, None]
    return np.clip(im * 255, 0, 255).astype('u1')


def main():
    out, yaw = sys.argv[1], float(sys.argv[2]); specs = sys.argv[3:]; body = Glb(BODY)
    sheet = Image.new('RGB', (SIZE * 5, SIZE * len(specs))); dr = ImageDraw.Draw(sheet)
    for r, sp in enumerate(specs):
        label, rest = sp.split('=', 1); path, pose = rest.rsplit('@', 1)
        ims = render(meshes(path, pose, body), meshes(BODY, pose, body) if pose != 'rest' else [], yaw)
        for c, name in enumerate(('albedo', 'flat', 'smooth', 'nmap', 'lit')):
            sheet.paste(Image.fromarray(ims[c]), (c * SIZE, r * SIZE)); dr.text((c * SIZE + 6, r * SIZE + 6), f'{label}: {name}', fill=(200, 0, 0))
    sheet.save(out, quality=90); print('wrote', out)


if __name__ == "__main__":
    main()
