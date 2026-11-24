"""Paint the petal, waxy leaves, longitudinally ribbed capsules and seed of the wash trumpet."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

def paint(target):
    y,x=np.mgrid[0:1024,0:1024]
    u=(x%512+.5)/512; v=(y%512+.5)/512
    rng=np.random.default_rng(83)
    grain=rng.normal(0,2.4,u.shape)
    def mix(a,b,w):
        w=np.clip(w,0,1)[:,:,None]
        return np.asarray(a)*(1-w)+np.asarray(b)*w
    # The deep throat is visible only inside the open flower. Narrow wine veins fade into its rim.
    petal=mix((110,51,83),(235,201,209),np.minimum(1,v*1.9))
    petal=mix(petal,(248,226,207),v**2*.84)
    vein=np.exp(-((u-.5-.031*np.sin(9*v))/.010)**2)
    vein+=.68*np.exp(-((abs(u-.5)-.07-.24*v+.012*np.sin(15*v))/.007)**2)
    vein+=.35*np.exp(-((abs(u-.5)-.16-.30*v)/.010)**2)
    petal=mix(petal,(135,68,110),vein*(.68-.42*v))
    centre=np.exp(-((u-.50)/.029)**2)
    silver=(.5+.5*np.cos((u-.5)*3.7))*(.34+.30*v)
    leaf=mix((70,102,88),(139,159,139),silver)
    leaf+=(centre*21+4.4*np.sin((u+np.sin(v*7)*.0018)*1173))[:,:,None]
    capsule=mix((117,90,69),(179,143,105),.37+.29*np.cos(u*np.pi*12)+.15*np.sin(v*5))
    pores=np.maximum(0,np.sin(87*u+3*np.cos(v*14))*np.cos(v*124+u*8)-.68)
    capsule-=pores[:,:,None]*49
    seed=mix((47,37,39),(103,72,57),.44+.24*np.sin(u*36)*np.cos(v*27))
    rgb=np.where((y<512)[:,:,None],np.where((x<512)[:,:,None],petal,leaf),np.where((x<512)[:,:,None],capsule,seed))
    Image.fromarray(np.uint8(np.clip(rgb+grain[:,:,None],0,255))).save(target,quality=95,subsampling=0)

if __name__=="__main__":
    dest=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts/BO_DuskCorolla.jpg"
    paint(Path(sys.argv[1]) if len(sys.argv)>1 else dest)
