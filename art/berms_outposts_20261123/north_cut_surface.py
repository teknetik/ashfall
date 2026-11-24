"""Laminar sandstone with cross-cut sets, clay partings and the district's scanned cliff grain."""
import sys,math
from pathlib import Path
import numpy as np
from PIL import Image


def bake(source,out):
    n=1024;rng=np.random.default_rng(7603)
    v,u=np.mgrid[0:n,0:n]/n;v=1-v
    def seamless(nx,ny):
        tex=rng.uniform(-1,1,(ny,nx));yy=v*ny;xx=u*nx
        x=np.floor(xx).astype(int);y=np.floor(yy).astype(int);a=xx-x;b=yy-y
        a=a*a*(3-2*a);b=b*b*(3-2*b)
        return (tex[y%ny,x%nx]*(1-a)+tex[y%ny,(x+1)%nx]*a)*(1-b)+(tex[(y+1)%ny,x%nx]*(1-a)+tex[(y+1)%ny,(x+1)%nx]*a)*b
    tau=math.tau;small=seamless(100,123);fleck=seamless(470,400)
    form=seamless(5,4);veils=seamless(16,18)
    dip=v+.038*np.sin(tau*u+.63)+.015*np.cos(tau*(2*u+v))+.004*seamless(8,4)
    # Sets of inclined laminae end abruptly against the lower bed of the next set.
    dd=np.mod(dip*3,1.0);setid=np.floor(dip*3).astype(int)%3
    rake=np.choose(setid,[1,-1,1])*.082
    cross=dd+rake*np.sin(tau*u+.96*setid)+.03*np.cos(tau*(u*2+v))
    phase=8*cross+.18*np.sin(tau*cross*2)+.16*np.cos(tau*(cross+u))
    seam=np.exp(-(np.sin(math.pi*phase)/.28)**2)
    rim=np.exp(-((dd-.022)/.028)**2)
    oxide=.52+.39*np.sin(tau*dip*2+1.55*form)+.08*veils
    hue=np.zeros((n,n,3))+[153,111,84]+oxide[:,:,None]*[15,0,-7]
    tan=np.exp(-((dd-.68)/.17)**2)*np.clip(.64+.39*np.sin(tau*(u+v)),.08,1)
    hue+=tan[:,:,None]*[27,30,29]+(7*form+5*veils+4*small-15.5*seam-18*rim)[:,:,None]
    cliff=np.array(Image.open(source).convert('RGB').resize((n,n),Image.Resampling.LANCZOS)).astype(float)
    detail=cliff.mean(axis=2);broad=np.array(Image.fromarray(np.uint8(detail)).resize((30,30),Image.Resampling.BOX).resize((n,n),Image.Resampling.BICUBIC))
    hue+=(.58*(detail-broad)+3*fleck)[:,:,None]
    Image.fromarray(np.uint8(np.clip(hue,0,255))).save(out/'BO_WindCutBeds.jpg',quality=94,subsampling=0)
    height=.014*(detail-broad)+.16*small+.095*fleck-.19*rim-.091*seam
    gy,gx=np.gradient(height)
    norm=np.stack([-gx*1.42,gy*1.42,np.ones_like(gy)],axis=-1)
    norm/=np.linalg.norm(norm,axis=2,keepdims=True)
    Image.fromarray(np.uint8((norm*.5+.5)*255)).save(out/'BO_WindCutBedsNormal.png',optimize=True)


if __name__=="__main__":
    bake(Path(sys.argv[-2]),Path(sys.argv[-1]))
