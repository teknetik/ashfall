import sys;sys.path.insert(0,'tools')
import numpy as np
from anim import *
from scav_clips import Body,LEGS
for n in('gun','blade'):
  B=Body(n)
  for a,c in(('a2','basic_walking'),('a2','basic_running'))+((('a2','run_512'),) if n=='blade' else ()):
    q,t=B.src(a,c);F=len(q)-1;d=(t[-1,0]-t[0,0]);print('##',n,c,F/30,'root',d.round(2),'rate',(d/(F/30)).round(2))
    t[:,0]-=(d*np.array([1,0,1]))*np.linspace(0,1,F+1)[:,None]
    wq,wp=B.R.fk(q,t)
    for s,ch in LEGS.items():
      P,J,W=B.sole[s];V=np.stack([B.R.skin(q[f],t[f],P,J,W) for f in range(F)]);i=np.argmin(V[:,:,1],1)
      low=V[:,:,1].min(1);g=V[:,:,1].min()
      # velocity of the vertex that is on the ground
      vv=np.array([V[(f+1)%F,i[f],2]-V[f-1,i[f],2] for f in range(F)])*-15
      az=wp[:,B.R.ix[ch[2]],2];va=(np.roll(az,-1)-np.roll(az,1))*-15
      k=low<g+.025
      print(s,'low',low.round(3).tolist());print('  ankle',va.round(2).tolist());print('  contact',vv[k].round(2).tolist(),'zrange',np.ptp(az).round(2),'med',np.median(vv[k]).round(2))
