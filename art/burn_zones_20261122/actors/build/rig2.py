import sys;sys.path.insert(0,'tools')
import numpy as np
from glb import Glb
from anim import *
import strip,glob
rows=[]
for n,h in(('gun',1.8),('blade',1.74)):
  M=f'../../../meshy/burn-zones-actors-20261122/{n}/a2/'
  g=Glb(M+'rigged.glb');r=Rig.load(g)
  pr=g.j['meshes'][0]['primitives'][0];A=pr['attributes'];P=g.acc(A['POSITION']).astype(float);I=g.acc(pr['indices']).reshape(-1,3).astype(int)
  J=np.array(r.skin_to_rig)[g.acc(A['JOINTS_0']).astype(int)];W=g.acc(A['WEIGHTS_0']).astype(float);W/=W.sum(1,keepdims=True)
  print('##',n,r.N,P.min(0).round(3),P.max(0).round(3),len(I),[k for k in A])
  for i,b in enumerate(r.names):
    if 'Hand' in b and b[-1] in'234': continue
    print(' ',b,'<',r.names[r.parent[i]] if r.parent[i]>=0 else '-',r.wp0[i].round(3),round(float((W*(J==i)).sum()),0))
  for c in sorted(glob.glob(M+'basic_*.glb')):
    ts,q,t=r.sample(c);print(c.split('/')[-1],ts[-1],t[0,0].round(3),t[-1,0].round(3))
    for v in('left','front'):
      rows.append((n+' '+c.split('/')[-1]+' '+v,[strip.frame(r.skin(q[k],t[k],P,J,W),I[::4],v,(-.8,.8,-.05,1.95),105) for k in np.linspace(0,len(ts)-1,7).astype(int)]))
strip.strip(rows,sys.argv[1])
