"""Bake the ridge bird's body, face and feather tracts in one original 1024px atlas."""
from pathlib import Path
import math

import numpy as np
from PIL import Image

ART=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"


def smooth(low,high,x):
    t=np.clip((x-low)/(high-low),0,1)
    return t*t*(3-2*t)


def blend(a,b,t):
    return np.asarray(a)*(1-t[...,None])+np.asarray(b)*t[...,None]


def bake():
    n=1024
    y,x=np.mgrid[0:n,0:n]
    u=(x+.5)/n
    v=1-(y+.5)/n
    rng=np.random.default_rng(33615)
    def coat(angle,length,face=False):
        top=-np.cos(2*math.pi*angle)
        wave=.043*np.sin(angle*math.tau*11+length*7)+.020*np.sin(length*93+angle*36)
        blue=blend((36,44,52),(57,82,93),smooth(.42,1,top+length*.20))
        base=blend((223,209,179),(117,99,84),smooth(-.60,.06,top+wave))
        base=blend(base,blue,smooth(-.07,.32,top+wave))
        if face:
            cheek=(1-smooth(.24,.43,top+wave))*(1-smooth(.47,.84,length))
            base=blend(base,(175,102,62),cheek*.94)
            mask=(1-smooth(.04,.20,abs(top-.14-length*.08)))*(1-smooth(.49,.80,length))
            base=blend(base,(35,38,40),mask)
            brow=(1-smooth(.02,.14,abs(top-.40+wave*.9)))*(1-smooth(.36,.69,length))
            base=blend(base,(211,173,119),brow*.65)
            base=blend(base,(230,215,179),(1-smooth(-.85,-.43,top))*smooth(.36,.82,length))
        else:
            base=blend(base,(191,129,81),smooth(.67,.88,length)*smooth(.06,.70,top))
        # Staggered short rounded tips, with narrower filaments directed along the tract.
        rows=length*(14 if face else 17)
        lateral=angle*(39 if face else 33)+(np.floor(rows)%2)*.5
        point=(rows%1)-(.84-.45*(2*(lateral%1)-1)**2)
        tips=np.exp(-point*point/.012)*8.5-np.exp(-(point+.10)**2/.020)*9.1
        filaments=np.sin(2*math.pi*(angle*280+length*12+1.3*np.sin(length*23)))*1.7
        mottling=4*np.sin(37*length+11*angle)*np.sin(49*angle+11*length)
        return base+(tips+filaments+mottling)[...,None]
    canvas=coat(u,v/.47)
    head=coat(u*2,(v-.52)/.48,True)
    canvas=np.where(((v>.51)&(u<.5))[...,None],head,canvas)
    fx=(u-.5)*2;fy=(v-.52)/.48
    across=abs(fx*2-1)
    feather=blend((34,42,52),(82,92,100),.30+.55*smooth(.15,.95,across))
    feather=blend(feather,(152,141,119),smooth(.83,.99,across)*.68)
    feather=blend(feather,(177,157,119),smooth(.80,1,fy)*.72)
    shaft=np.exp(-((fx-.5)/.011)**2)*(.85-.42*fy)
    feather=blend(feather,(157,141,119),shaft)
    barbs=np.sin(2*math.pi*(fy*82+across*14+.6*np.sin(fy*15)))*3.0
    canvas=np.where(((v>.51)&(u>=.5))[...,None],feather+barbs[...,None],canvas)
    for i,col in enumerate([(35,31,32),(89,70,58),(181,138,93),(235,223,194)]):
        canvas=np.where(((v>=.47)&(v<=.52)&(u>=i/4)&(u<(i+1)/4))[...,None],col,canvas)
    canvas+=rng.normal(0,2,(n,n,1))
    Image.fromarray(np.uint8(np.clip(canvas,0,255))).save(ART/"BO_RidgePlumage.jpg",quality=94,subsampling=0)


if __name__=="__main__":bake()
