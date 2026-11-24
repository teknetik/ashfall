"""Colour and bump atlas for broken surfaces and weathered longitudinal fibre in the western wash."""
import math
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def bake(dest):
    w=1536;h=768
    y,x=np.mgrid[0:h,0:h].astype(float)
    x=(x+.5)/h;y=1-(y+.5)/h
    rng=np.random.default_rng(4218)
    def field(nx,ny):
        small=Image.fromarray(rng.integers(0,256,(ny,nx),dtype=np.uint8))
        return (np.array(small.resize((h,h),Image.Resampling.BICUBIC),dtype=float)-127)/127
    fine=field(380,380);grain=field(650,650);cloud=field(8,9)
    dx=(x-.471)*2.12;dy=(y-.535)*2.22
    r=np.hypot(dx,dy);a=np.arctan2(dy,dx)
    # Flattened growth rings follow a slowly wandering pith. Small irregularities
    # are shared by the iron-rich latewood and the band beside it.
    radius=r*(1+.049*np.sin(3*a+.9*r)+.024*np.sin(7*a-2*r)+.012*np.cos(12*a+2*r))+.014*field(9,9)+.0026*fine
    phase=radius*22+1.05*np.sin(radius*7.8)+.28*np.sin(radius*29.7)+.034*cloud
    line=np.exp(-((np.sin(math.pi*phase))/.295)**2)
    fine_rings=np.exp(-((np.sin(math.pi*(phase*3+.51)))/.38)**2)
    purple=field(6,4);hematite=np.clip(.39+.41*np.sin(phase*.83+purple)+.19*cloud,0,1)
    amber=np.clip(.44+.42*np.cos(radius*11-1.6*cloud)+.25*field(5,6),0,1)
    end=np.zeros((h,h,3))+[139,108,84]
    end+=hematite[:,:,None]*[25,-13,-9]+amber[:,:,None]*[30,23,8]
    end+=(18*cloud+6*fine+4*grain-27*line-6*fine_rings)[:,:,None]
    # Iron-dark fractures taper inwards from the outside. A few were filled with pale silica.
    cracks=np.zeros_like(r);veins=np.zeros_like(r)
    for i in range(12):
        theta=rng.uniform(-math.pi,math.pi); reach=rng.uniform(.27,.93)
        bending=.04*np.sin(r*10+theta)+.010*np.sin(43*r-3*theta)+.003*field(22,22)
        ad=np.abs(np.arctan2(np.sin(a-theta-bending),np.cos(a-theta-bending)))
        width=.003+.012*np.clip(r-reach,0,1)
        mask=np.exp(-(ad*r/width)**2)*np.clip((r-reach)*15,0,1)
        cracks=np.maximum(cracks,mask)
        if i%4==0:veins=np.maximum(veins,mask)
    end-=cracks[:,:,None]*[56,47,35]
    end+=veins[:,:,None]*[115,122,119]
    # Stone replacement crosses the rings in angular, partly transparent silica pockets.
    quartz=np.clip((field(14,16)+.56*field(37,31)+.27*field(112,117)-.60)*1.9,0,.74)
    end=end*(1-quartz[:,:,None])+np.array([192,180,165])*quartz[:,:,None]
    end+=np.clip((field(46,50)+.6*field(116,108)-.86)*1.8,0,1)[:,:,None]*[19,13,8]
    # Ribboned grey weathering on the outside has no annual-ring cross section.
    longitudinal=field(6,74);fibres=field(16,299);rind_cloud=field(8,8)
    warp=.014*field(7,11)+.011*np.sin(TAU*x+4*y)
    grooves=np.maximum(0,np.cos(TAU*((y+warp)*21+.46*np.sin(y*26)+.29*np.cos(x*9+y*23))))**8
    ash=np.clip(.45+.55*rind_cloud+.3*longitudinal,0,1)
    side=np.zeros_like(end)+[114,87,67]
    side+=ash[:,:,None]*[34,38,37]+(10*longitudinal+10*fibres+8*grain-20*grooves)[:,:,None]
    oxide=np.clip((field(13,11)+.8*field(29,38)+.35*field(110,93)-.23)*1.8,0,1)
    weather=np.clip((field(19,21)+.48*field(52,73)-.48)*2,0,.85)
    side+=oxide[:,:,None]*[14,-21,-29]+weather[:,:,None]*[31,34,34]
    for j in range(58):
        # Broken rind scales. Individual fractures end at a change in fibre.
        cx,cy=rng.uniform(0,1,2);span=rng.uniform(.017,.073);bend=rng.uniform(-.45,.45)
        length=(x-cx)/span
        dy=(y-cy)-bend*(x-cx)-.0025*np.sin(length*5+j)
        fissure=np.exp(-(dy/.00125)**2)*np.clip(1-np.abs(length**3),0,1)
        side-=fissure[:,:,None]*[44,37,32]
    # UVs use the left square for end grain and the right square for the longitudinal rind.
    data=np.concatenate([end,side],axis=1)
    Image.fromarray(np.uint8(np.clip(data,0,255))).save(dest/'BO_SilicifiedWood.jpg',quality=94,subsampling=0)
    height=np.concatenate([.13*cloud+.045*fine+.032*grain-.18*line-.38*cracks+.35*veins,
                           .38*longitudinal+.20*fibres-.46*grooves+.043*grain],axis=1)
    gy,gx=np.gradient(height)
    n=np.stack([-gx*2.15,gy*2.15,np.ones_like(gy)],axis=2)
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    Image.fromarray(np.uint8((n*.5+.5)*255)).save(dest/'BO_SilicifiedWoodNormal.png',optimize=True)


TAU=math.tau
if __name__=="__main__":
    bake(Path(sys.argv[-1]))
