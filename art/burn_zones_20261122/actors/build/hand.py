import sys;sys.path.insert(0,'tools')
import numpy as np
from scav_mesh import make_rig
import strip
r,g=make_rig('blade')
z=np.load('build/blade/mesh.npz');P=z['l0_P'];I=z['l0_I'].astype(int);J=z['l0_J'];W=z['l0_W'];names=[str(n) for n in z['joints']]
print([n for n in names if 'Hand' in n])
rows=[]
for S,side in (('Left','L'),('Right','R')):
    f,k,n=g.rest[side];h=r.wp0[r.ix[S+'Hand']]
    fw=np.zeros(len(P))
    for c in range(4):
        fw+=np.where(np.isin(np.array(names)[J[:,c]],[S+'HandMiddle1',S+'HandMiddle2',S+'HandMiddle3',S+'HandThumb1',S+'HandThumb2',S+'HandThumb3']),W[:,c],0)
    m=fw>.3
    d=P[m]-h
    print(S,'finger verts',m.sum(),'along f',np.percentile(d@f,[0,50,100]).round(3),'k',np.percentile(d@k,[0,50,100]).round(3),'n',np.percentile(d@n,[0,50,100]).round(3))
    for b in ('HandMiddle1','HandMiddle2','HandMiddle3','HandThumb1','Hand_End'):
        if S+b in r.ix:print('  ',b,np.round((r.wp0[r.ix[S+b]]-h)@np.stack([f,k,n],1),3))
    # histogram across k for verts beyond knuckle (.07 along f)
    sel=(P-h)@f>.075;sel&=np.linalg.norm(P-h,axis=1)<.25
    kk=((P[sel]-h)@k);nn=((P[sel]-h)@n)
    hst,ed=np.histogram(kk,bins=24);print('  k hist',hst.tolist(),ed[[0,-1]].round(3))
    # image: view along f (looking at finger tips) project k,n
    q=(P-h)
    loc=np.stack([q@k,q@f*-1,q@n],1)
    keep=np.linalg.norm(q,axis=1)<.25
    tri=I[keep[I].all(1)]
    rows.append((S+' palm view',[strip.frame(np.stack([q@k,-(q@f),q@n],1),tri,'front',(-.12,.12,-.24,.02),1200),strip.frame(np.stack([q@k,-(q@f),q@n],1),tri,'right',(-.12,.12,-.24,.02),1200)]))
strip.strip(rows,'/tmp/claude-1000/-home-teknetik--claude-spares-spare-LGMMeO/9e49eb8a-4337-4c5e-91cb-d4323e4ab608/scratchpad/ref.png')
