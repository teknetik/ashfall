"""Make the seamless, fine-grained painted metal finishes used on Pip."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parent
rng = np.random.default_rng(2404)
n = 512
y,x=np.mgrid[:n,:n]
def field(k):
    tile=rng.normal(size=(k,k))
    ix=x*k/n; iy=y*k/n
    i=ix.astype(int); j=iy.astype(int)
    px=ix-i;py=iy-j
    px=px*px*(3-2*px);py=py*py*(3-2*py)
    return ((1-px)*(1-py)*tile[j,i]+px*(1-py)*tile[j,(i+1)%k]
            +(1-px)*py*tile[(j+1)%k,i]+px*py*tile[(j+1)%k,(i+1)%k])
grain=field(13)*.027+field(61)*.015+rng.normal(0,.012,(n,n))
scratches=Image.new("L",(n,n))
draw=ImageDraw.Draw(scratches)
for _ in range(160):
    px,py=rng.integers(0,n,2);dx=rng.integers(-8,10);dy=rng.integers(-4,5)
    for ox in (-n,0,n):
        for oy in (-n,0,n):
            draw.line((px+ox,py+oy,px+ox+dx,py+oy+dy),fill=int(rng.integers(26,115)),width=1)
scratches=np.asarray(scratches)/255.
for name,color in dict(porcelain=(193,177,145),repair=(67,130,119),iron=(116,119,111),gunmetal=(75,80,72)).items():
    pixels=np.array(color)[None,None,:]*(1+grain[:,:,None])
    strength=scratches[:,:,None]
    worn=np.array([101,95,78]) if name in ('porcelain','repair') else np.array([172,166,145])
    Image.fromarray(np.uint8(np.clip(pixels*(1-strength)+worn*strength,0,255))).save(root/f"finish-{name}.png")
