import sys;sys.path.insert(0,'tools')
import numpy as np
from glb import Glb
for f in('../../../meshy/burn-zones-actors-20261122/gun/a2/rigged.glb','rodin/gun/v3/model.glb','../../../meshy/burn-zones-actors-20261122/blade/a2/rigged.glb','rodin/blade/v2/model.glb'):
    g=Glb(f);p=g.j['meshes'][0]['primitives'][0];A=p['attributes'];P=g.acc(A['POSITION']);U=g.acc(A['TEXCOORD_0']);I=g.acc(p['indices']).ravel();N=g.acc(A['NORMAL'])
    tri=I.reshape(-1,3);d=(N[tri[:,0]]*N[tri[:,1]]).sum(1)
    print(f[-30:],len(P),len(g.j.get('images',[])),[len(v)//1024 for v in g.maps().values()],g.j['materials'][0],U[I][:3].round(5).tolist(),'nspread',np.degrees(np.arccos(np.median(d).clip(-1,1))))
