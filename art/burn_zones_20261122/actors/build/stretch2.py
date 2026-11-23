import sys;sys.path.insert(0,'tools')
import numpy as np
from runtime import Shipped,CLIPS
from collections import Counter
for name,cl in [(n,c) for n,c in CLIPS.items() if n in sys.argv[1:] or len(sys.argv)<2]:
    s=Shipped(name);r=s.rig;L=s.lod[0];P=L['P'];I=L['I']
    a,b=I.ravel(),np.roll(I,-1,1).ravel();e0=np.linalg.norm(P[a]-P[b],axis=1)
    worst=np.zeros(len(a));where=['']*len(a)
    for c in cl:
        _,q,t,_=s.clip(c)
        for f in range(0,len(q),2):
            v=r.skin(q[f],t[f],P,L['J'],L['W']);d=np.linalg.norm(v[a]-v[b],axis=1)-e0
            m=d>worst
            worst[m]=d[m]
            for k in np.where(m)[0]:where[k]=c
    top=np.argsort(-worst)[:300]
    print('##',name,'edges >5cm',(worst>.05).sum(),'>8cm',(worst>.08).sum(),'max',worst.max().round(3))
    cnt=Counter((where[k],r.names[L['J'][a[k],0]],r.names[L['J'][b[k],0]]) for k in top if worst[k]>.05)
    for x,n in cnt.most_common(12):print('  ',n,x)
    for k in top[:6]:print('   ',worst[k].round(3),where[k],P[a[k]].round(3),P[b[k]].round(3),[(r.names[j],round(float(w),2)) for j,w in zip(L['J'][a[k]],L['W'][a[k]]) if w>.05],[(r.names[j],round(float(w),2)) for j,w in zip(L['J'][b[k]],L['W'][b[k]]) if w>.05])
