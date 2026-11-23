import sys,io;sys.path.insert(0,'tools')
import numpy as np
from glb import Glb
from PIL import Image,ImageDraw
out=[]
for f,h in (('rodin/gun/v3/model.glb',1.8),('rodin/blade/v2/model.glb',1.74)):
    g=Glb(f);pr=g.j['meshes'][0]['primitives'][0];A=pr['attributes']
    P=g.acc(A['POSITION']).astype(float);I=g.acc(pr['indices']).reshape(-1,3);U=g.acc(A['TEXCOORD_0'])
    print(f,g.j['nodes'][:3],P.min(0),P.max(0),len(I),list(A))
    im=np.asarray(Image.open(io.BytesIO(g.maps()['base'])).convert('RGB'));S=im.shape[0]
    u=(np.clip(U[I].mean(1),0,.9999)*S).astype(int);C=im[u[:,1],u[:,0]]
    P=(P-[0,P[:,1].min(),0])*h/np.ptp(P[:,1])
    V=P[I];n=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    ims=[]
    for x,z,box,px in (((1,0,0),(0,0,1),(-.7,.7,0,1.85),300),((0,0,-1),(1,0,0),(-.5,.5,0,1.85),300),((-1,0,0),(0,0,-1),(-.7,.7,0,1.85),300),((.82,0,-.57),(.57,0,.82),(-.28,.28,h-.5,h+.02),760)):
        x=np.array(x,float);z=np.array(z,float);x0,x1,y0,y1=box
        c=V.mean(1);k=(n@z>0)&(c@x>x0-.02)&(c@x<x1+.02)&(c[:,1]>y0-.02)&(c[:,1]<y1+.02)
        v=V[k];col=(C[k]*(.45+.8*np.clip(n[k]@(z*.8+np.array([0,.5,0])),0,1))[:,None]).clip(0,255).astype(int)
        S2=np.stack([((v@x)-x0)*px,(y1-v[...,1])*px],2).reshape(-1,6);o=np.argsort((v@z).mean(1))
        im2=Image.new('RGB',(int((x1-x0)*px),int((y1-y0)*px)),(190,190,186));d=ImageDraw.Draw(im2)
        for i in o:d.polygon(S2[i].tolist(),fill=tuple(col[i]))
        ims.append(im2)
    out.append(ims)
sheet=Image.new('RGB',(sum(i.width+4 for i in out[0]),sum(max(i.height for i in r)+4 for r in out)),'white');y=0
for r in out:
    x=0
    for i in r:sheet.paste(i,(x,y));x+=i.width+4
    y+=max(i.height for i in r)+4
sheet.save(sys.argv[1])
