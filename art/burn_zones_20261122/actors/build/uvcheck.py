import sys; sys.path.insert(0,'tools')
from glb import Glb
import numpy as np
M='../../../meshy/burn-zones-actors-20261122/'
for n in('gun','blade'):
    s={}
    for f in('rigged','retexture_r1'):
        g=Glb(f'{M}{n}/a1/{f}.glb');p=g.j['meshes'][0]['primitives'][0]
        uv=g.acc(p['attributes']['TEXCOORD_0']);i=g.acc(p['indices']).ravel()
        c=uv[i].astype(float).reshape(-1,3,2).mean(1);s[f]=(c,len(i)//3)
    a,b=[np.unique(np.round(v[0],4),axis=0) for v in s.values()]
    print(n,[v[1] for v in s.values()],[np.abs(v[0][:5]).round(4).tolist() for v in s.values()])
    A={tuple(x) for x in a};B={tuple(x) for x in b};print(len(A&B),len(A),len(B))
