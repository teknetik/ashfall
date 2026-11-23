import sys;sys.path.insert(0,'tools')
import numpy as np,glob
from glb import Glb
from anim import *
import strip
M='../../../meshy/burn-zones-actors-20261122/'
rows=[]
def load(n,a):
    g=Glb(f'{M}{n}/{a}/rigged.glb');r=Rig.load(g);p=g.j['meshes'][0]['primitives'][0];A=p['attributes']
    return r,g.acc(A['POSITION']).astype(float),g.acc(p['indices']).reshape(-1,3).astype(int),np.array(r.skin_to_rig)[g.acc(A['JOINTS_0']).astype(int)],g.acc(A['WEIGHTS_0']).astype(float)
for n,a,cl in(('gun','a1',('idle_2','strafe_left_525','strafe_right_526')),('gun','a2',('hit_178','death_183')),('blade','a1',('idle_335','attack_128','attack_alt_219')),('blade','a2',('run_512','hit_171','death_184'))):
    r,P,I,J,W=load(n,a)
    for c in cl:
        ts,q,t=r.sample(f'{M}{n}/{a}/{c}.glb');ks=np.linspace(0,len(ts)-1,12).astype(int);V=[r.skin(q[k],t[k],P,J,W/W.sum(1,keepdims=True)) for k in ks]
        rows.append((f'{n} {a} {c} {ts[-1]:.2f}s hips {t[0,0].round(2)} -> {t[-1,0].round(2)}',[strip.frame(v-np.array([t[k,0,0],0,t[k,0,2]]),I[::(8 if a=="a2" else 3)],'q',(-.85,.85,-.1,1.95),80) for v,k in zip(V,ks)]))
strip.strip(rows,sys.argv[1])
