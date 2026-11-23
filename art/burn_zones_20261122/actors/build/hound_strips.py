import sys; sys.path.insert(0,'tools')
import glob, numpy as np
from glb import Glb
from anim import *
import strip
g=Glb('rig/hound/v2/rigged_character_glb_rigged_character.glb');r=Rig.load(g)
p=g.j['meshes'][0]['primitives'][0];A=p['attributes']
P=g.acc(A['POSITION']).astype(float);I=g.acc(p['indices']).reshape(-1,3).astype(int)
J=np.hstack([g.acc(A['JOINTS_0']),g.acc(A['JOINTS_1'])]).astype(int);W=np.hstack([g.acc(A['WEIGHTS_0']),g.acc(A['WEIGHTS_1'])]).astype(float)
J=np.array(r.skin_to_rig)[J];J,W=top4(J,W);W=W.astype(float)
rows=[]
for f in sorted(glob.glob('rig/hound/v2/animations_*.glb'),key=lambda p:int(p.split('_')[1])):
    ts,q,t=r.sample(f);n=len(ts);name=Glb(f).j['animations'][0]['name']
    ks=np.linspace(0,n-1,8).astype(int)
    rows.append((f'{name}  {ts[-1]:.2f}s  hips z {t[0,0,2]:.2f}->{t[-1,0,2]:.2f}',[strip.frame(r.skin(q[k],t[k],P,J,W),I[::2],'left',(-.9,.95,-.05,1.2),125) for k in ks]))
    print(name,'ok',flush=True)
strip.strip(rows,sys.argv[1])
