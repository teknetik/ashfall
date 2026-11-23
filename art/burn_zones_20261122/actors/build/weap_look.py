import sys;sys.path.insert(0,'tools')
import numpy as np
from pathlib import Path
from PIL import Image
import weapons,strip
out=Path('build/out/Actors/Textures');weapons.maps(out)
a=np.asarray(Image.open(out/'ScavengerWeapons_BaseMap.png'));rows=[]
for n in('gun','bar'):
    p=getattr(weapons,n)();P=p['P'].astype(float);I=p['I'].astype(int)
    u=(p['UV'][I].mean(1)*[2047,1023]).astype(int);c=a[u[:,1],u[:,0]]*1.5
    ims=[]
    for v in('right','left','top'):
        im=strip.frame(P,I,v,(-.8,.8,-.2,.2) if v!='top' else (-.8,.8,-.15,.15),520,c)
        ims.append(im)
    for i,im in enumerate(ims):rows.append((f'{n} {i} tris {len(I)}',[im]))
strip.strip(rows,sys.argv[1])
