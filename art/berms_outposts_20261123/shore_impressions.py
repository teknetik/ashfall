"""Paint four original South Ridge bedding planes and bake their shallow relief into tangent normals."""
from pathlib import Path
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from mineral_surface import periodic_noise

ART = Path(__file__).resolve().parents[2] / "unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"
SIZE = 768


def frond(draw, base, length, lean, seed):
    rng=random.Random(seed)
    def stem(t):
        return (base[0]+length*(lean*t+.15*math.sin(2.5*t)*t),base[1]-length*t)
    draw.line([stem(t/90) for t in range(91)],fill=202,width=max(2,int(length*.011)))
    for j in range(18):
        t=.09+j*.047
        x,y=stem(t)
        for side in (-1,1):
            spread=length*(.049+.244*math.sin(math.pi*(t*.93+.045)))*(1-.69*t)*rng.uniform(.87,1.08)
            lift=length*(.045+.090*(1-t))
            twig=[]
            for i in range(12):
                u=i/11
                twig.append((x+side*spread*u,y-lift*(.62*u+.38*u*u)))
            draw.line(twig,fill=218,width=max(2,int(length*.005)))
            for i in range(1,10):
                u=i/10
                px=x+side*spread*u; py=y-lift*(.62*u+.38*u*u)
                long=length*(.009+.046*math.sin(math.pi*u))*(1-.61*t)
                for sign in (-1,1):
                    if rng.random()<.065:continue
                    vx=side*long*.73;vy=sign*long*.64-long*.29
                    nx,ny=-vy*.20,vx*.20
                    draw.polygon([(px,py),(px+.40*vx+nx,py+.40*vy+ny),(px+.79*vx+nx*.6,py+.79*vy+ny*.6),
                                  (px+vx,py+vy),(px+.64*vx-nx*.72,py+.64*vy-ny*.72)],fill=rng.randrange(171,245))


def fan(draw, center, length, azimuth, opening, seed):
    rng=random.Random(seed)
    def point(a,r):return center[0]+math.cos(a)*r, center[1]+math.sin(a)*r
    angles=np.linspace(azimuth-opening/2,azimuth+opening/2,85)
    def tip(a):
        t=(a-azimuth)/opening
        return length*(.97-.74*t*t+.055*math.sin(26*t+.6)+.023*math.sin(91*t))
    edge=[point(a,tip(a)) for a in angles]
    draw.polygon([center,*edge],fill=70)
    for k in range(13):
        a=angles[1]+(angles[-2]-angles[1])*k/12
        stem=[point(a,0),point(a+.048,.27*tip(a)),point(a,.49*tip(a))]
        draw.line(stem,fill=185,width=3)
        for branch in (-1,1):
            b=a+branch*.034
            mid=point(b,tip(b)*.72)
            draw.line([stem[-1],mid],fill=205,width=3)
            for sub in (-1,1):
                c=b+sub*.015
                draw.line([mid,point(c,tip(c)*rng.uniform(.935,.996))],fill=215,width=2)
    stemangle=azimuth+math.pi
    draw.line([point(stemangle+.07,length*.34),point(stemangle,length*.16),center],fill=196,width=6)


def build_masks(rng):
    masks=[Image.new('L',(SIZE,SIZE)) for _ in range(4)]
    d=ImageDraw.Draw(masks[0])
    frond(d,(294,690),560,.18,33)
    frond(d,(595,566),304,-.35,86)
    d=ImageDraw.Draw(masks[1])
    fan(d,(350,524),303,-1.64,1.75,91)
    fan(d,(482,416),158,-.38,1.05,16)
    # Narrow branching channels merge rather than crossing at every bifurcation.
    d=ImageDraw.Draw(masks[2])
    def trail(x,y,a,n,step,w,level):
        for i in range(n):
            a+=rng.uniform(-.14,.17)
            nx=x+math.cos(a)*step;ny=y+math.sin(a)*step
            d.line([(x,y),(nx,ny)],fill=177,width=max(2,round(w)))
            d.ellipse((nx-w*.48,ny-w*.48,nx+w*.48,ny+w*.48),fill=177)
            if level and i in (n//3,2*n//3):
                trail(nx,ny,a+(1 if i==n//3 else -1)*rng.uniform(.51,.81),n//2,step*.93,w*.71,level-1)
            x,y=nx,ny
    trail(130,554,-.50,27,18,14,2)
    trail(610,503,-2.12,17,14,11,2)
    return masks


def bake():
    rng=np.random.default_rng(40479)
    v,u=(np.indices((SIZE,SIZE))+.5)/SIZE
    # Reuse local mineral detail from the same CC0 Cliff Side scan as the arch.
    cliff = ART.parent / "BermsVariety/Rock/BV_CliffSide_BaseMap.jpg"
    with Image.open(cliff) as original:
        grain_source = original.convert("L").resize((SIZE*2,SIZE*2),Image.Resampling.LANCZOS)
    colour=Image.new('RGB',(SIZE*2,SIZE*2))
    normals=colour.copy()
    outlines=random.Random(19037)
    for i,mask in enumerate(build_masks(outlines)):
        coarse=periodic_noise(rng,u,v,5)
        veins=periodic_noise(rng,u,v,16)
        sand=periodic_noise(rng,u,v,105)
        grain=rng.normal(0,1.9,u.shape)
        band=np.sin(83*v+16*u+3.4*coarse+2*veins)
        left,upper=(i%2)*SIZE,(i//2)*SIZE
        sample=grain_source.crop((left,upper,left+SIZE,upper+SIZE))
        # Remove the large shadow bands of the cliff face and retain the flakes and joints.
        raw=np.asarray(sample,dtype=float)
        local=raw-np.asarray(sample.filter(ImageFilter.GaussianBlur(15)),dtype=float)
        mineral=raw-np.asarray(sample.filter(ImageFilter.GaussianBlur(92)),dtype=float)
        level=.55*coarse+.27*veins+.18*sand
        base=np.array([121,98,75])+(level[:,:,None])*np.array([94,89,80])
        base+=(grain+2.5*band+.83*local+.36*mineral-13)[:,:,None]
        # Splitting a shale bed leaves angular flakes, thin oxidised margins and exposed grey chips.
        flakes=Image.new('L',(SIZE,SIZE),128)
        spalls=ImageDraw.Draw(flakes)
        for _ in range(390):
            x,y=outlines.uniform(-12,SIZE),outlines.uniform(-12,SIZE)
            w=outlines.uniform(3,46);h=w*outlines.uniform(.07,.34)
            pts=[(x,y),(x+.26*w,y-h),(x+.82*w,y-.72*h),(x+w,y+.14*h),(x+.41*w,y+.61*h)]
            shade=outlines.randrange(58,195)
            spalls.polygon(pts,fill=shade)
            if w>22:spalls.line(pts[:3],fill=max(0,shade-58),width=1)
        flake=(np.asarray(flakes,dtype=float)-128)/128
        stone_seam=np.exp(-((np.sin((18*v+3*u+veins*1.8+coarse*1.2)*math.pi))/.12)**2)
        base+=(18*flake-5.6*stone_seam)[:,:,None]
        # Mineral breaks remove little sections of the carbon film, leaving the relief below it.
        film=np.asarray(mask.filter(ImageFilter.GaussianBlur(.6)),dtype=float)/255
        film*=np.clip(1.26-.62*sand+(veins-.5)*1.0,0,1)
        # Pale mineral breaks cross both the matrix and the preserved frond.
        film*=np.clip(.94+.58*(sand-.50)+.012*local, .16,1)
        h=.004*local+.17*veins+.21*sand+.035*band+.013*grain+.10*flake-.045*stone_seam
        if i==3:
            phase=math.tau*(v*9.7+1.1*u+.68*np.sin(5*u+v)+.49*coarse+.12*veins)
            ridges=((1+np.cos(phase))*.5)**2.1
            base+=(13*ridges-9*(1-ridges))[:,:,None]
            h+=1.4*ridges
        elif i==2:
            h+=3.4*film
            base-=film[:,:,None]*np.array([39,43,45])
            cast_edge=np.maximum(0,np.gradient(film,axis=0))
            base+=cast_edge[:,:,None]*np.array([48,43,31])
        else:
            h-=1.8*film
            base-=film[:,:,None]*np.array([119,101,75])
        gy,gx=np.gradient(h)
        normal=np.stack((-gx,gy,np.ones_like(u)),axis=2)
        normal/=np.linalg.norm(normal,axis=2,keepdims=True)
        pos=((i%2)*SIZE,(i//2)*SIZE)
        colour.paste(Image.fromarray(np.uint8(np.clip(base,0,255))),pos)
        normals.paste(Image.fromarray(np.uint8((normal*.5+.5)*255)),pos)
    colour.save(ART/'BO_ShoreImpressions.jpg',quality=94,subsampling=0)
    normals.save(ART/'BO_ShoreImpressionsNormal.png')


if __name__=='__main__':
    bake()
