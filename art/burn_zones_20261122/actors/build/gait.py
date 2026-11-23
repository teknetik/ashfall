import sys; sys.path.insert(0,'tools')
import numpy as np
from glb import Glb
from anim import *
g=Glb('rig/hound/v2/rigged_character_glb_rigged_character.glb');r=Rig.load(g)
p=g.j['meshes'][0]['primitives'][0];A=p['attributes']
P=g.acc(A['POSITION']).astype(float);J=np.array(r.skin_to_rig)[np.hstack([g.acc(A['JOINTS_0']),g.acc(A['JOINTS_1'])]).astype(int)];W=np.hstack([g.acc(A['WEIGHTS_0']),g.acc(A['WEIGHTS_1'])]).astype(float)
J,W=top4(J,W);W=W.astype(float)
T=['LeftHindToeBase','RightHindToeBase','LeftFrontToeBase','RightFrontToeBase']
dom=J[:,0]
for i,n in ((2,'000007'),(1,'000002'),(9,'000033'),(8,'000021'),(0,'000001'),(5,'000015'),(4,'000014'),(7,'000018'),(3,'000013')):
    ts,q,t=r.sample(f'rig/hound/v2/animations_{i}_animation_glb_animation_{i+1}.glb')
    wq,wp=r.fk(q,t);print('##',n,len(ts),'hips',wp[0,r.ix['Hips']].round(3),'seam',np.abs(wp[0]-wp[-1]).max().round(4))
    V=np.stack([r.skin(q[f],t[f],P,J,W) for f in range(len(ts))])[:,::1]
    print(' all min', np.round([V[f,:,1].min() for f in range(0,len(ts),max(1,len(ts)//12))],3).tolist())
    for nm in T:
        s=np.where(dom==r.ix[nm])[0];low=V[:,s,1].min(1);p_=wp[:,r.ix[nm]]
        dz=np.gradient(p_[:,2])*30
        con=low<low.min()+.025
        run=''.join('#' if c else '.' for c in con[::max(1,len(ts)//60)])
        print(f'  {nm:18s}',run,'low',low.min().round(3),'stance vz',np.median(dz[con]).round(2),'zrange',p_[:,2].min().round(2),p_[:,2].max().round(2))
