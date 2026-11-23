"""Contact sheet of the generated textures: channels as a lit preview."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
D=Path(__file__).resolve().parents[1]; T=D.parents[2]/'unity/AthenHill/Assets/AthenHill/Art/BurnZones/Atmosphere/Textures'
tiles=[]
for p in sorted(T.glob('Burn_*.png')):
    a=np.asarray(Image.open(p)).astype(np.float32)/255;A=a[...,3:];n=p.stem[5:]
    h,w=A.shape[:2];bg=np.indices((h,w)).sum(0)//32%2;bg=(.34+.12*bg)[...,None]*np.array([1,.9,.75])
    if n in('Flame','Jet','Blast'):
        t=a[...,:1];c=np.concatenate([np.clip(t*1.6+.5,0,1.2),np.clip(t*1.2-.02,0,1)**1.3,np.clip(t*1.6-.8,0,1)],2)
        c=c*(1-a[...,1:2])+a[...,1:2]*np.array([.1,.08,.07]);o=c*A+bg*(1-A)
    elif n=='HazeNoise':o=a[...,:3]
    elif n in('Streak','Spark','Glint'):o=bg*.3+a[...,:1]*1.2+a[...,1:2]*np.array([1,.6,.2])
    else:
        x=a[...,0]*2-1;y=a[...,1]*2-1;z=np.sqrt(np.clip(1-x*x-y*y,0,1))
        l=np.clip((x*-.5+y*.65+z*.57)*.7+.4,0,1.2)[...,None]*a[...,2:3];o=l*np.array([.85,.75,.5])*A+bg*(1-A)
    im=Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).resize((640,max(80,int(640*h/w))))
    ImageDraw.Draw(im).text((6,6),n,fill=(0,255,255));tiles.append(im)
cols=4;rows=[tiles[i:i+cols] for i in range(0,len(tiles),cols)]
sheet=Image.new('RGB',(cols*650,sum(max(i.height for i in r)+10 for r in rows)),(20,20,20));y=0
for r in rows:
    for i,im in enumerate(r):sheet.paste(im,(i*650,y))
    y+=max(i.height for i in r)+10
sheet.save(D/'review/flipbooks.png',optimize=True)
