"""Paint a thrown ceramic surface with combed slip, iron speckling and exposed biscuit."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image


def bake(out):
    n=1536
    y,x=np.mgrid[:n,:n];u=(x+.5)/n;v=1-(y+.5)/n
    rng=np.random.default_rng(179)
    def noise(width,height):
        layer=Image.fromarray(rng.integers(0,256,(height,width),dtype=np.uint8))
        return (np.asarray(layer.resize((n,n),Image.Resampling.BICUBIC),dtype=float)-128)/128
    def mix(a,b,f):
        f=np.clip(f,0,1)[...,None]
        return np.asarray(a)*(1-f)+np.asarray(b)*f
    speck=rng.normal(0,2.5,(n,n));wash=noise(26,19);kiln=noise(9,7)
    thrown=v+.0014*np.sin(2*np.pi*u)+.0009*np.sin(4*np.pi*u+1)+.00045*wash
    def stripe(h,span):return np.clip((span-np.abs(thrown-h))*n*.68,0,1)
    pale=np.array([208,178,132]);iron=np.array([132,65,43]);blue=np.array([35,97,99])
    skin=mix((147,79,56),(204,126,73),.57+.28*kiln+.15*wash)
    skin=mix(skin,pale,np.clip((thrown-.37)*360,0,1)*np.clip((.75-thrown)*360,0,1))
    # Glaze has pooled at the lower edge. A few narrow runs cross the still-visible register below it.
    runs=np.zeros_like(u)
    for pos,wide,drop in [(.039,.005,.031),(.185,.012,.021),(.216,.006,.048),(.421,.008,.053),
                          (.622,.012,.023),(.707,.007,.041),(.853,.006,.027),(.976,.005,.036)]:
        dx=(u-pos+.5)%1-.5
        runs+=drop*np.exp(-(dx/wide)**2)
    glaze_edge=thrown+runs+.0025*wash
    skin=mix(skin,blue,np.clip((glaze_edge-.765)*260,0,1)*np.clip((.923-thrown)*300,0,1))
    for h,w,ink in [(.233,.010,iron),(.259,.0045,iron),(.366,.012,blue),(.397,.004,iron),
                    (.423,.003,iron),(.704,.003,iron),(.728,.011,blue),(.877,.004,pale),(.906,.003,pale),(.948,.009,iron)]:
        skin=mix(skin,ink,stripe(h,w))
    phase=(u*10+.008*np.sin(2*np.pi*u))%1
    sx=(phase-.5)*2;sy=(thrown-.563)/.117
    # Alternating drawn fans and split fan imprints inside the two narrow slip bands.
    sy=np.where((np.floor(u*10).astype(int)%2)==0,sy,-sy)
    pivot_y=-.70
    def stroke(x0,y0,x1,y1,width):
        dx=x1-x0;dy=y1-y0
        t=np.clip(((sx-x0)*dx+(sy-y0)*dy)/(dx*dx+dy*dy),0,1)
        return np.clip((width-np.hypot(sx-(x0+t*dx),sy-(y0+t*dy)))*120,0,1)
    fan=stroke(0,-.99,0,pivot_y+.09,.031)
    for j in range(-4,5):
        a=j*np.pi/14
        endx=.89*np.sin(a);endy=pivot_y+1.45*np.cos(a)
        fan=np.maximum(fan,stroke(0,pivot_y,endx,endy,.029 if j%2==0 else .016))
        if j<4:
            ang=(j+1)*np.pi/14
            fan=np.maximum(fan,stroke(endx,endy,.89*np.sin(ang),pivot_y+1.45*np.cos(ang),.024))
    skin=mix(skin,blue,fan*(.91+.078*wash))
    # Fine scuffs concentrate where packing rings touch the pot. A few chips expose its biscuit edge.
    contact=np.exp(-((thrown-.112)/.05)**2)+.65*np.exp(-((thrown-.943)/.023)**2)
    wear=np.clip(noise(100,25)*1.83+noise(180,160)*.50-.81,0,1)
    skin=mix(skin,(212,153,96),wear*contact*.68)
    # Light ferrous pinpricks remain visible through the slip.
    speck-=30*(rng.random((n,n))<.014)
    wake=np.cos(thrown*380*np.pi+wash*.50)*1.6
    rgb=skin+(speck+3.8*wash+5*kiln+wake)[...,None]
    Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(out,quality=94,subsampling=0)

if __name__=="__main__":
    out=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts/BO_CaravanSlipware.jpg"
    bake(Path(sys.argv[1]) if len(sys.argv)>1 else out)
