import numpy as np
for n in('hound','gun','blade'):
    z=np.load(f'build/{n}/mesh.npz');I=z['l0_I'].astype(int);P=z['l0_P'];J=z['l0_J'];nm=z['joints'];d=nm[J[I[:,0],0]]
    a=np.linalg.norm(np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]),axis=1)/2
    g={}
    for k,f in(('head',lambda s:s in('Head','Jaw','head_end','headfront','LeftEar','RightEar')),('handfoot',lambda s:'Hand' in s or 'Toe' in s or 'mixamo' in s)):g[k]=np.array([f(s) for s in d])
    g['rest']=~g['head']&~g['handfoot']
    print(n,{k:(int(v.sum()),round(float(a[v].sum()),3)) for k,v in g.items()})
