"""Original deterministic material fields, not a photograph or baked lighting.
2k colour; 1k scalar/normal. Local patch/edge storytelling is separate geometry.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
OUT=Path(__file__).resolve().parent.parent/'export/textures'
OUT.mkdir(parents=True,exist_ok=True)
PALETTE={'ivory':((191,181,155),.73,.12),'indigo':((68,88,111),.71,.12),'ochre':((171,120,64),.70,.12),'steel':((74,80,82),.58,.72),'alloy':((154,158,153),.46,.85),'rubber':((39,44,45),.88,0),'seat':((82,71,58),.91,0),'cargo':((145,147,125),.80,.05),'canvas':((160,126,84),.93,0),'bluecloth':((67,84,103),.94,0),'rust':((111,70,41),.92,.12)}
for i,(name,(rgb,rough,metal)) in enumerate(PALETTE.items()):
    rng=np.random.default_rng(291126+i)
    n=2048
    coarse=Image.fromarray(rng.integers(0,256,(64,64),dtype=np.uint8)).resize((n,n),Image.Resampling.BICUBIC)
    broad=(np.asarray(coarse,dtype=np.float32)-128)/128
    micro=rng.normal(0,1,(n,n)).astype(np.float32)
    field=broad*3.0+micro*.95
    if name in ['canvas','bluecloth','seat']:
        yy,xx=np.indices((n,n));field+=((xx%8<2)*1.7+(yy%8<2)*1.3)
    base=np.clip(np.array(rgb,dtype=np.float32)[None,None,:]+field[:,:,None],0,255).astype(np.uint8)
    im=Image.fromarray(base)
    im.save(OUT/f'{name}_base.png',optimize=True)
    n=1024
    noise=rng.normal(0,1,(n,n)).astype(np.float32)
    height=noise*.15
    if name in ['canvas','bluecloth','seat']:
        yy,xx=np.indices((n,n));height+=((xx%4==0)*.5+(yy%4==0)*.45)
    dy,dx=np.gradient(height)
    normal=np.stack([-dx,-dy,np.ones_like(dx)],axis=-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray(np.clip((normal*.5+.5)*255,0,255).astype(np.uint8)).save(OUT/f'{name}_normal.png',optimize=True)
    orm=np.zeros((n,n,3),dtype=np.uint8);orm[:,:,0]=255;orm[:,:,1]=np.clip(rough*255+noise*3,0,255);orm[:,:,2]=int(metal*255)
    Image.fromarray(orm).save(OUT/f'{name}_orm.png',optimize=True)
    print(name,flush=True)
print('Road Hauler original fields complete; no paid generation or baked illumination.')
