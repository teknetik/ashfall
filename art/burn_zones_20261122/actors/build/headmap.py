import sys;import numpy as np
from PIL import Image,ImageDraw
n=sys.argv[1];y0,y1,z0,z1,x1=map(float,sys.argv[2:7])
P=np.load(f'build/{n}/position.npy').reshape(-1,3)[:,[0,2,1]]*[1,1,-1]
C=np.asarray(Image.open(f'build/{n}/'+(sys.argv[8] if len(sys.argv)>8 else 'base.png')).convert('RGB')).reshape(-1,3).astype(float)
C=(255*(C/255)**.6)
px=1600
ims=[]
for h,d,lim in((2,0,(z0,z1)),(0,2,(-x1,x1)),(2,1,(z0,z1))):
    a,b=lim;ax=1 if d!=1 else 0;c0,c1=(y0,y1) if ax==1 else(-x1,x1)
    k=(P[:,2]>z0)&(P[:,2]<z1)&(P[:,1]>y0)&(P[:,1]<y1)&(np.abs(P[:,0])<x1)
    Q=P[k];c=C[k];o=np.argsort(Q[:,d]);Q=Q[o];c=c[o]
    w,hh=int((b-a)*px),int((c1-c0)*px);im=np.full((hh+2,w+2,3),225.)
    u=((Q[:,h]-a)*px).astype(int).clip(0,w-1);v=((c1-Q[:,ax])*px).astype(int).clip(0,hh-1)
    for dx,dy in((1,1),(0,1),(1,0),(0,0)):im[v+dy,u+dx]=c
    im=Image.fromarray(im.astype(np.uint8));D=ImageDraw.Draw(im)
    for g in np.arange(np.ceil(a*20)/20,b,.05):
        x=(g-a)*px;D.line((x,0,x,hh),fill=(0,120,255));D.text((x+2,3),f'{g:.2f}',fill=(0,90,255))
    for g in np.arange(np.ceil(c0*20)/20,c1,.05):
        y=(c1-g)*px;D.line((0,y,w,y),fill=(255,80,0));D.text((3,y+2),f'{g:.2f}',fill=(255,80,0))
    ims.append(im)
o=Image.new('RGB',(sum(i.width+5 for i in ims),max(i.height for i in ims)),'white');x=0
for i in ims:o.paste(i,(x,0));x+=i.width+5
o.save(sys.argv[7])
