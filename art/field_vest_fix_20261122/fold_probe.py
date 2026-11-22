"""Are triangles turned over only in the exported rest pose? (H.unpose: each vertex inverse-skinned by its own weights.)"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
from diagnose import Glb, meshes, BODY
body = Glb(BODY); Glb.image = lambda self, tex: None
for path in sys.argv[1:]:
    a = meshes(path, 'rest', body)[0]; b = meshes(path, 'idle', body)[0]; f = a['f']
    def fn(v):
        n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); l = np.linalg.norm(n, axis=1, keepdims=True); return n / (l + 1e-15), l[:, 0] / 2
    (nr, ar), (np_, ap) = fn(a['v']), fn(b['v']); turn = (nr * np_).sum(1)
    _, wi = np.unique(np.round(a['v'], 6), axis=0, return_inverse=True)
    flip = turn < 0; stretch = ap / (ar + 1e-12)
    print(path.split('/')[-1], 'faces turned over between rest and idle:', int(flip.sum()), 'area %.1f cm2' % (ap[flip].sum() * 1e4),
          '| >60 deg:', int((turn < .5).sum()), '| largest turned-over cm2', np.sort(ap[flip])[-5:].round(5) * 1e4)
