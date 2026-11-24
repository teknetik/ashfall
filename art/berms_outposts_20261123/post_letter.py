"""Bake the unfolded note filed with parcel seventeen at the Post relay."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"


def bake():
    width,height=1024,928
    rng=np.random.default_rng(1719)
    y,x=np.indices((height,width))
    edge=np.minimum(np.minimum(x,width-1-x),np.minimum(y,height-1-y))
    fibre=rng.normal(0,1.65,(height,width))+.77*np.sin(y*.92+x*.024)
    fold=np.exp(-((y-height*.51+.007*x)/3.1)**2)*7
    colour=np.array([226,216,183])+ (fibre-fold-10*np.exp(-edge/21))[:,:,None]
    img=Image.fromarray(np.uint8(np.clip(colour,0,255)))
    draw=ImageDraw.Draw(img)
    pen=ImageFont.truetype('/usr/share/fonts/gsfonts/Z003-MediumItalic.otf',91)
    ink=(40,58,61)
    lines=[(65,69,'Ma,'),(73,190,'I found your blue cup.'),(84,309,'The mend held.'),
           (81,435,"I'll bring it home on"),(70,551,'the next water run.'),(129,710,'Love, Nell')]
    for px,py,line in lines:
        draw.text((px,py),line,font=pen,fill=ink,stroke_width=1,stroke_fill=ink)
    stamp=(135,75,56)
    draw.rounded_rectangle((827,743,958,855),radius=12,outline=stamp,width=5)
    draw.text((892,798),'17',font=ImageFont.truetype('/usr/share/fonts/liberation/LiberationMono-Bold.ttf',61),
              anchor='mm',fill=stamp)
    py,px=np.indices((512,512))
    grain=rng.normal(0,2.3,(512,512))+.9*np.sin(py*1.63+px*.065)
    kraft=np.array([178,152,113])+grain[:,:,None]
    Image.fromarray(np.uint8(np.clip(kraft,0,255))).save(ART/'BO_ParcelPaper.jpg',quality=90)
    img.save(ART/'BO_ParcelLetter.jpg',quality=95,subsampling=0)


if __name__=='__main__':
    bake()
