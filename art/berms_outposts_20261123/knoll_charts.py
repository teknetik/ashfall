"""Draw the relay's circular chart and both scales from the original instruments."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"
FONT=Path("/usr/share/fonts/liberation")
paper=(222,212,178)
ink=(37,49,45)
grid=(136,123,89)
red=(156,50,36)


def bake():
    im=Image.new("RGB",(2048,1024),paper)
    d=ImageDraw.Draw(im)
    def text(x,y,s,size,colour=ink,bold=False):
        face="Bold" if bold else "Regular"
        d.text((x,y),s,font=ImageFont.truetype(str(FONT/f"LiberationSans-{face}.ttf"),size),fill=colour,anchor="mm")
    def polar(t,r):
        return (512+math.sin(t)*r,512-math.cos(t)*r)
    for r in range(100,431,15):
        d.ellipse((512-r,512-r,512+r,512+r),outline=grid,width=3 if (r-100)%75==0 else 1)
    for i in range(144):
        t=i*math.tau/144
        d.line((polar(t,103 if i%6==0 else 225),polar(t,444 if i%6==0 else 432)),fill=grid,width=3 if i%6==0 else 1)
        if i%6==0:
            text(*polar(t,466),f"{i//6:02}",24,bold=True)
    # A regular overnight signal gives way to three distinct excursions early in the shift.
    trace=[]
    for i in range(1330):
        t=i/1329*math.tau*.786
        r=288+19*math.sin(t*3.5)+6*math.sin(t*31)+3*math.cos(t*127)
        for peak,height,width in [(1.73,82,.034),(1.91,60,.051),(2.21,99,.042)]:
            r+=height*math.exp(-((t-peak)/width)**2)
        trace.append(polar(t,r))
    d.line(trace,fill=red,width=6,joint="curve")
    text(512,474,"K N O L L",29,bold=True)
    text(512,511,"RELAY 04",21)
    text(512,548,"24 H",18)
    for j,(unit,descr,scale) in enumerate([("mA","BRIDGE BALANCE",["30","15","0","15","30"]),("V","LINE RETURN",["0","6","12","18","24"])]):
        y=j*512
        d.rounded_rectangle((1038,y+15,2031,y+494),36,outline=grid,width=5)
        cx,cy=1536,y+627
        def meterpt(a,r):
            return cx+r*math.sin(a),cy-r*math.cos(a)
        for i in range(41):
            a=-.86+1.72*i/40
            major=i%5==0
            d.line((meterpt(a,515),meterpt(a,473 if major else 491)),fill=ink,width=5 if major else 2)
            if i%10==0:text(*meterpt(a,431),scale[i//10],38,bold=True)
        d.line([meterpt(-.86+1.72*i/120,515) for i in range(121)],fill=ink,width=4)
        text(cx,y+266,unit,64,bold=True)
        text(cx,y+366,descr,32)
        text(cx,y+425,"RELAY WORKS    •    04",19)
    pix=np.array(im).astype(float)
    rng=np.random.default_rng(42)
    pix+=rng.normal(0,2.3,(1024,2048,1))
    Image.fromarray(np.uint8(np.clip(pix,0,255))).save(ART/"BO_KnollCharts.jpg",quality=95,subsampling=0)


if __name__=="__main__":bake()
