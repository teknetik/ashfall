"""Original deterministic tiled PBR surfaces; CPU/Pillow only, no external assets."""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

OUT = Path(__file__).resolve().parent.parent / 'export' / 'textures'
OUT.mkdir(parents=True, exist_ok=True)
N = 1024
rng = np.random.default_rng(281126)
def field(size, blur=0):
    a = Image.fromarray(rng.integers(0,256,(size,size),dtype=np.uint8)).resize((N,N),Image.Resampling.BICUBIC)
    if blur: a = a.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(a,dtype=float)/255
coarse, medium, fine = field(12), field(70), field(400)
pal = {
 'ivory': ((172,160,129),.15,.78), 'indigo': ((61,76,83),.2,.72),
 'ochre': ((144,97,39),.3,.74), 'steel': ((64,65,61),.7,.55),
 'alloy': ((119,120,108),.78,.49), 'rubber': ((34,36,33),0,.91),
 'seat': ((66,58,45),0,.89), 'cargo': ((100,103,77),.15,.82),
}
for name,(rgb,metal,rough) in pal.items():
    base=np.array(rgb,dtype=float)[None,None,:]*(.76+.35*coarse[...,None]+.10*(fine[...,None]-.5))
    if name not in ('rubber','seat'):
        threshold=.70 if name in ('ivory','indigo','ochre') else .79
        chips=(.48*medium+.52*coarse)>threshold
        under=np.stack([81+30*coarse,68+23*coarse,48+21*coarse],axis=-1)
        base=np.where(chips[...,None],under,base)
    # Original scratch marks: short irregular strokes with a dark lip and bare centre.
    im=Image.fromarray(np.uint8(np.clip(base,0,255)))
    if name not in ('rubber','seat'):
        d=ImageDraw.Draw(im); rr=random.Random(name)
        for i in range(120):
            x,y=rr.randrange(N),rr.randrange(N); dx,dy=rr.randint(2,28),rr.randint(-5,5)
            d.line((x,y,x+dx,y+dy),fill=(55,49,39),width=2)
            d.line((x,y,x+dx,y+dy),fill=(115,112,95),width=1)
    im.save(OUT/f'{name}_base.png')
    orm=np.zeros((N,N,3),dtype=np.uint8); orm[...,0]=255
    orm[...,1]=np.uint8(np.clip((rough+.12*(medium-.5))*255,0,255));orm[...,2]=int(metal*255)
    Image.fromarray(orm).save(OUT/f'{name}_orm.png')
    # Actual tangent-space micro-normal map, also exported rather than a Blender-only bump shader.
    gy,gx=np.gradient(fine*.10+medium*.03)
    v=np.stack([-gx,-gy,np.ones_like(gx)],axis=-1);v/=np.linalg.norm(v,axis=-1)[...,None]
    Image.fromarray(np.uint8(np.clip((v*.5+.5)*255,0,255))).save(OUT/f'{name}_normal.png')
print(f'Wrote {len(pal)*3} original 1024px texture maps to {OUT}')
