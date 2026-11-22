"""Render the carrier at each pipeline stage with the same CPU renderer (diagnose.py): where does the tearing enter?
Usage: uv run --offline --with numpy --with pillow python -B stages.py OUT.jpg yaw label=path.(obj|glb)[@pose] ...
OBJ files are the fit stage's (Z up, fitted pose); their texture is the shipped carrier's. Columns: albedo, flat, smooth."""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
import numpy as np
from PIL import Image, ImageDraw
import diagnose as D

SHIPPED = D.Glb(str(HERE.parent / 'rollback/TS_WardenCarrier.glb'))
BASE = SHIPPED.image(SHIPPED.j['materials'][0]['pbrMetallicRoughness']['baseColorTexture'])


def load_obj(path):
    v, t, pairs, idx, faces = [], [], [], {}, []
    for line in open(path):
        p = line.split()
        if not p: continue
        if p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': t.append([float(x) for x in p[1:3]])
        elif p[0] == 'f':
            c = []
            for w in p[1:]:
                q = w.split('/'); k = (int(q[0]) - 1, int(q[1]) - 1)
                if k not in idx: idx[k] = len(pairs); pairs.append(k)
                c.append(idx[k])
            for i in range(1, len(c) - 1): faces.append([c[0], c[i], c[i + 1]])
    v, t = np.array(v), np.array(t); pairs = np.array(pairs); f = np.array(faces)
    pos = v[pairs[:, 0]]; pos = np.stack([pos[:, 0], pos[:, 2], -pos[:, 1]], 1)
    uv = t[pairs[:, 1]].copy(); uv[:, 1] = 1 - uv[:, 1]
    fn = np.cross(pos[f[:, 1]] - pos[f[:, 0]], pos[f[:, 2]] - pos[f[:, 0]]); n = np.zeros((len(v), 3))
    for k in range(3): np.add.at(n, pairs[f[:, k], 0], fn)
    n = n[pairs[:, 0]]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-15
    return [dict(v=pos, n=n, uv=uv, f=f, base=BASE, nmap=None, ns=1.0)]


if __name__ == '__main__':
    out, yaw = sys.argv[1], float(sys.argv[2]); specs = sys.argv[3:]; body = D.Glb(D.BODY)
    S = D.SIZE; sheet = Image.new('RGB', (S * 3, S * len(specs))); dr = ImageDraw.Draw(sheet)
    for r, sp in enumerate(specs):
        label, path = sp.split('=', 1); path, _, pose = path.partition('@')
        m = load_obj(path) if path.endswith('.obj') else D.meshes(path, pose or 'rest', body)
        ims = D.render(m, [], yaw)
        for c, (i, name) in enumerate(((0, 'albedo'), (1, 'flat'), (2, 'smooth'))):
            sheet.paste(Image.fromarray(ims[i]), (c * S, r * S))
            dr.text((c * S + 6, r * S + 6), f'{label} ({len(m[0]["f"])} tris): {name}', fill=(200, 0, 0))
    sheet.save(out, quality=90); print('wrote', out)
