"""Paint waxy leaf blades, dry blades, fruit skin and cut flesh for the wash fan palms."""
from pathlib import Path
import numpy as np
from PIL import Image

ART=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"


def bake(out):
    y,x=np.mgrid[0:1024,0:1024]
    rng=np.random.default_rng(3904)
    u=(x%512)/512
    v=(y%512)/512
    centre=np.exp(-((u-.50)/.045)**2)
    fibres=np.sin(2*np.pi*(u*71+.65*np.sin(v*7+u*17)))*2.9
    ribs=np.cos(u*37+v*1.3)*3.2
    age=(v**2*.80+np.maximum(0,abs(u-.5)-.25)*.66)[...,None]
    waxy=(np.array([124,150,119])*(1-age)+np.array([90,114,91])*age
          +(fibres+ribs+centre*19+3.6*np.sin(v*16+u*3))[...,None])
    dry=(np.array([196,156,95])*(1-age)+np.array([119,91,62])*age
          +(fibres*1.5+ribs*1.8+centre*16)[...,None])
    freckle=rng.random((1024,1024))
    spots=np.maximum(0,np.sin(u*63+3*np.sin(v*12))*np.cos(v*31+3*np.sin(u*14))-.54)*46
    fruit=np.stack((171+27*np.sin(v*3),94+20*np.sin(v*3),45+11*np.sin(v*3)),axis=-1)-(spots+freckle*9)[...,None]
    flesh=(np.array([221,187,124])+np.sin(u*64+v*84)[...,None]*3+centre[...,None]*12)
    colour=np.where((y<512)[...,None],np.where((x<512)[...,None],waxy,dry),np.where((x<512)[...,None],fruit,flesh))
    colour+=rng.normal(0,2.4,(1024,1024,1))
    Image.fromarray(np.uint8(np.clip(colour,0,255))).save(out,quality=95,subsampling=0)


if __name__=="__main__":bake(ART/"BO_WashFan.jpg")
