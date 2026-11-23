import sys;sys.path.insert(0,'../tools')
import numpy as np
from runtime import Shipped
s=Shipped('ScavengerGun');r=s.rig;d=s.lod[0];P=d['P'];k=(P[:,2]<-.1)&(P[:,1]>1.3)
print('back', P[k].min(0),P[k].max(0))
from collections import Counter
print(Counter([r.names[i] for i in d['J'][k,0]]))
_,g=np.unique(P.round(5),axis=0,return_inverse=True);g=g.ravel();I=g[d['I']]
e=np.sort(np.vstack([I[:,[0,1]],I[:,[1,2]],I[:,[2,0]]]),1);u,c=np.unique(e,axis=0,return_counts=True)
print('open edges',(c==1).sum(),'nonmanifold',(c>2).sum(),'of',len(u))
e=np.vstack([I[:,[0,1]],I[:,[1,2]],I[:,[2,0]]]);_,c=np.unique(e,axis=0,return_counts=True);print('same-direction duplicate edges (flipped tris)',(c>1).sum())
at=np.zeros((g.max()+1,3));at[g]=P
u,i,c=np.unique(e,axis=0,return_index=True,return_counts=True);b=at[u[c>1][:,0]]
import collections
print(collections.Counter(tuple(x) for x in (b/.2).round().astype(int)).most_common(8))
