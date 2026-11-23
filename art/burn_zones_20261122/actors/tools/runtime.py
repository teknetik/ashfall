"""Reads the shipped files back (GLB skin, clip GLBs, PNG maps): what the reviews and checks look at."""
import numpy as np
from pathlib import Path
from glb import Glb
from anim import Rig, qrot, qmul

H = Path(__file__).resolve().parents[1]
OUT = H / 'build/out/Actors'
CLIPS = dict(CinderHound=('idle', 'walk', 'run', 'attack', 'hit', 'death'),
             ScavengerGun=('idle', 'aim', 'attack', 'walk', 'run', 'strafe_left', 'strafe_right', 'hit', 'death'),
             ScavengerBlade=('idle', 'walk', 'run', 'attack', 'hit', 'death'))


class Shipped:
    def __init__(self, name, root=OUT):
        self.name, self.root = name, Path(root)
        g = self.g = Glb(self.root / f'Models/{name}.glb')
        self.rig = Rig.load(g)
        self.lod, self.props = [], []
        j = g.j
        par = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}
        for i, n in enumerate(j['nodes']):
            if 'mesh' not in n:
                continue
            p = j['meshes'][n['mesh']]['primitives'][0]
            A = p['attributes']
            d = dict(P=g.acc(A['POSITION']).astype(float), N=g.acc(A['NORMAL']).astype(float), T=g.acc(A['TANGENT']).astype(float),
                     UV=g.acc(A['TEXCOORD_0']).astype(float), I=g.acc(p['indices']).reshape(-1, 3).astype(int), node=n['name'],
                     tex=j['materials'][p['material']]['name'])
            if 'skin' in n:
                d['J'] = np.array(self.rig.skin_to_rig)[g.acc(A['JOINTS_0']).astype(int)]
                d['W'] = g.acc(A['WEIGHTS_0']).astype(float)
                d['W'] /= d['W'].sum(1, keepdims=True)
                self.lod.append(d)
            else:
                d['bone'] = self.rig.ix[j['nodes'][par[i]]['name']]
                self.props.append(d)

    def clip(self, name):
        r = self.rig
        g = Glb(self.root / f'Source/{self.name}_{name}.glb')
        times = g.acc(g.j['animations'][0]['samplers'][0]['input']).ravel()
        fps = round(1 / float(times[1] - times[0]))
        return (*r.sample(self.root / f'Source/{self.name}_{name}.glb', fps), fps)

    def posed(self, q, t, lod=0):
        """(points, normals, part) per mesh at one frame."""
        r = self.rig
        wq, wp = r.fk(q, t)
        from anim import qinv, qmat
        D = qmul(wq, qinv(r.wq0))
        M = qmat(D)
        d = self.lod[lod]
        N = np.zeros_like(d['N'])
        for c in range(4):
            N += d['W'][:, c:c + 1] * np.einsum('nij,nj->ni', M[d['J'][:, c]], d['N'])
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        out = [(r.skin(q, t, d['P'], d['J'], d['W']), N, d)]
        for p in self.props:
            out.append((wp[p['bone']] + qrot(wq[p['bone']], p['P']), qrot(wq[p['bone']], p['N']), p))
        return out
