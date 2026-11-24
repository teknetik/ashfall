"""Bake toasted crust and a porous cut face for the Fans galley's seed loaf."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

HERE=Path(__file__).resolve().parent
DEST=HERE.parents[1]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts/BO_CampLoaf.jpg"


def bake(dest):
    rng=np.random.default_rng(2718)
    side=1024
    def noise(n):
        tile=Image.fromarray(rng.integers(0,256,(n,n),dtype=np.uint8))
        return (np.asarray(tile.resize((side,side),Image.Resampling.BICUBIC)).astype(float)-127.5)/127.5
    def coloured(dry,toast,mix):
        a,b=map(np.array,(dry,toast))
        return np.uint8(np.clip(a+(b-a)*np.clip(mix,0,1)[:,:,None],0,255))
    yy,xx=np.mgrid[0:side,0:side]
    u=xx/(side-1);v=yy/(side-1)
    # The middle of the UV wrap is the crown of the loaf. Its edges meet at the underside.
    crown=(1-np.cos(2*np.pi*v))*.5
    grain=noise(250);hot=.47+.23*noise(8)+.12*noise(29)+.095*noise(80)+.105*grain+.10*(1-crown)
    scars=np.zeros_like(u)
    for x in (.23,.44,.65,.84):
        dx=u-x-(v-.5)*.39
        curved=dx-(v-.5)**2*.48
        line=np.maximum(0,1-(curved/(.027+.002*noise(90)))**2-((v-.49)/.154)**2)
        scars=np.maximum(scars,line)
    hot+=.27*(scars>.025)-.65*scars**.67
    hot-=np.maximum(0,noise(36)+.34*grain-.24)*.28*crown
    crust=Image.fromarray(coloured((228,191,131),(85,39,16),hot))
    crumb=Image.fromarray(coloured((226,204,154),(162,129,80),.32+.15*noise(18)+.17*grain))
    draw=ImageDraw.Draw(crumb)
    # Pore density and size vary from the soft centre to the dense heel.
    for i in range(5500):
        x,y=rng.uniform(0,side,2)
        r=min(20,rng.lognormal(.84,.74))
        h=r*rng.uniform(.38,.94)
        draw.ellipse((x-r,y-h,x+r,y+h),fill=(159,123,78))
        draw.ellipse((x-r*.85,y-h*.77,x+r*.79,y+h*.47),fill=(132,103,67) if r>4 else (170,137,91))
        if r>5:draw.arc((x-r,y-h,x+r,y+h),8,136,fill=(235,209,160),width=2)
    for _ in range(116):
        x,y=rng.uniform(0,side,2);r=rng.uniform(2,5)
        draw.polygon([(x-r*1.3,y),(x-r*.34,y-r*.72),(x+r,y-r*.60),(x+r*1.23,y),(x-r*.51,y+r*.71)],fill=(104,76,45))
    image=Image.new("RGB",(2048,1024))
    image.paste(crust,(0,0));image.paste(crumb.filter(ImageFilter.GaussianBlur(.35)),(1024,0))
    image.save(dest,quality=94,subsampling=0)


if __name__=="__main__":bake(Path(sys.argv[1]) if len(sys.argv)>1 else DEST)
