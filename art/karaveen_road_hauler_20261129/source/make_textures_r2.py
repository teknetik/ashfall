"""Original localized lower-panel coating fields. R1 files are preserved.
UV V is normalized bottom→top only on designated lower panels; other surfaces keep1m grain.
No directional illumination or highlights are painted into albedo.
"""
from pathlib import Path
import shutil
import numpy as np
from PIL import Image,ImageFilter
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'export/textures-r2';OUT.mkdir(exist_ok=True)
for p in (ROOT/'export/textures').glob('*.png'):shutil.copy2(p,OUT/p.name)
for index,(name,color) in enumerate([('ivory_lower',(185,173,146)),('indigo_lower',(65,83,104))]):
    rng=np.random.default_rng(291130+index);n=2048
    y,x=np.mgrid[0:n,0:n].astype(np.float32);y=1-y/(n-1);x/=n
    broad=Image.fromarray(rng.integers(0,256,(48,48),dtype=np.uint8)).resize((n,n),Image.Resampling.BICUBIC)
    noise=(np.asarray(broad,dtype=np.float32)-128)/128
    fine=rng.normal(0,1,(n,n)).astype(np.float32)
    # Dirt accumulates near the bottom with interrupted narrow runoff paths.
    skirt=np.clip((.33-y)*3,0,1)*(.65+.35*noise)
    streak=np.zeros((n,n),np.float32)
    for j in range(28):
        u=rng.random();width=rng.uniform(.001,.006);end=rng.uniform(.10,.70)
        streak+=np.exp(-((x-u)/width)**2)*np.clip((end-y)*6,0,1)*rng.uniform(.08,.28)
    grime=np.clip(skirt*.48+streak*.30,0,.62)
    rgb=np.array(color,dtype=np.float32)[None,None,:]*(1-grime[:,:,None])
    rgb+=noise[:,:,None]*2.3+fine[:,:,None]*1.05
    # Very small exposed substrate pits only in the lower handling/abrasion zone.
    pits=(rng.random((n,n))<(.0007+skirt*.0015))&(noise>-.1)
    substrate=np.array((93,86,69),np.float32)
    rgb[pits]=substrate
    Image.fromarray(np.clip(rgb,0,255).astype(np.uint8)).save(OUT/f'{name}_base.png',optimize=True)
    h=Image.fromarray(np.clip(128+noise*4+fine*2-pits*34,0,255).astype(np.uint8)).resize((1024,1024),Image.Resampling.LANCZOS)
    height=(np.asarray(h,dtype=np.float32)-128)/255
    # Image rows run down while UV V runs up, so the tangent-space green derivative changes sign.
    dy,dx=np.gradient(height);normal=np.stack([-dx*3,dy*3,np.ones_like(dx)],axis=-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray(np.clip((normal*.5+.5)*255,0,255).astype(np.uint8)).save(OUT/f'{name}_normal.png',optimize=True)
    g=np.asarray(Image.fromarray(np.clip(grime*255,0,255).astype(np.uint8)).resize((1024,1024)),dtype=np.float32)/255
    p=np.asarray(Image.fromarray((pits*255).astype(np.uint8)).resize((1024,1024),Image.Resampling.NEAREST))>0
    orm=np.zeros((1024,1024,3),np.uint8);orm[:,:,0]=255;orm[:,:,1]=np.clip((.66+g*.32)*255,0,255);orm[:,:,2]=25;orm[p,2]=175;orm[p,1]=155
    Image.fromarray(orm).save(OUT/f'{name}_orm.png',optimize=True)
    print(name,flush=True)
