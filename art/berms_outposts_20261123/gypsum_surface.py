"""Paint a milky, fibrous cleavage surface for the crystals below the wash pillar."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

def bake(out):
    rng=np.random.default_rng(2704);side=768
    y,x=np.mgrid[0:side,0:side];u=x/side;v=y/side
    def noise(nx,ny):
        sm=Image.fromarray(rng.integers(0,256,(ny,nx),dtype=np.uint8))
        return (np.asarray(sm.resize((side,side),Image.Resampling.BICUBIC),dtype=float)-127)/127
    threads=noise(250,9);milk=noise(16,4)
    bands=np.cos(np.pi*2*(u*34+.073*np.sin(v*6)+.038*milk))
    clouds=noise(9,6);layers=np.maximum(0,noise(4,100)-.28)
    colour=(np.array([202,192,160])+(22*milk+12*threads+3.6*bands+7.5*clouds-12*layers)[:,:,None])
    colour[:,:,2]+=8.6*clouds
    Image.fromarray(np.uint8(np.clip(colour,0,255))).save(out,quality=94,subsampling=0)

if __name__=="__main__":
    out=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts/BO_PillarGypsum.jpg"
    bake(Path(sys.argv[1]) if len(sys.argv)>1 else out)
