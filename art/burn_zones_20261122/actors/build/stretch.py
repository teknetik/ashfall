import sys;sys.path.insert(0,'tools')
import numpy as np
import scav_mesh
from anim import *
from collections import Counter
for n,clip in (('blade','idle'),('blade','attack'),('blade','death'),('gun','strafe_left')):
    r,g=scav_mesh.make_rig(n);z=np.load(f'build/{n}/rig.npz');c=np.load(f'build/{n}/clips.npz')
    P,I,J,W=[z['l1_'+k] for k in'PIJW'];P=P.astype(float);I=I.astype(int)
    q,t=c[clip+'_q'],c[clip+'_t'];worst=np.zeros(len(I)*3)
    for f in (0,4,8,12,14,20,30):
        if f>=len(q):continue
        V=r.skin(q[f],t[f],P,J,W.astype(float));a=I.ravel();b=np.roll(I,-1,1).ravel()
        worst=np.maximum(worst,np.linalg.norm(V[a]-V[b],axis=1)-np.linalg.norm(P[a]-P[b],axis=1))
    s=np.where(worst>.06)[0];a=I.ravel();b=np.roll(I,-1,1).ravel();print('##',n,clip,len(s))
    cnt=Counter()
    for k in s[np.argsort(-worst[s])]:
        cnt[(r.names[J[a[k],0]],r.names[J[b[k],0]])]+=1
    print(cnt.most_common(8))
    for k in s[np.argsort(-worst[s])][:14]:
        print(round(worst[k],3),P[a[k]].round(3),r.names[J[a[k],0]],round(float(W[a[k],0]),2),'|',P[b[k]].round(3),r.names[J[b[k],0]])
