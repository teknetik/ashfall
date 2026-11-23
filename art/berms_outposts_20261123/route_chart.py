"""Print the waystation wall chart from the game's surveyed terrain and actual cairn routes."""
import json
import math
import re
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE=Path(__file__).resolve().parent
ART=HERE.parents[1]/"unity/AthenHill/Assets/AthenHill/Art"
OUT=ART/"BermsOutposts"
NAME="BO_WaystationChart"
W,H=2048,1360
FONTS=Path("/usr/share/fonts/liberation")

def font(family,size):
    return ImageFont.truetype(str(FONTS/(family+".ttf")),size)

def main():
    ink=(43,54,47); red=(145,55,39); grey=(105,103,81)
    paper=Image.new("RGB",(W,H),(215,207,175))
    survey=json.loads((ART/"WorldMap/WorldMapSurvey.json").read_text())["layers"][0]
    raw=Image.open(ART/"WorldMap/WorldMap_berms.png")
    def source(x,z):
        return ((x-survey["xMin"])*raw.width/survey["width_m"],
                (survey["zMin"]+survey["height_m"]-z)*raw.height/survey["height_m"])
    # Equal scale on both axes and north up, as on the player's map.
    minx,maxz=-552,187
    scale=3.43
    x0,y0=65,232
    mw,mh=1918,954
    crop=(*source(minx,maxz),*source(minx+mw/scale,maxz-mh/scale))
    relief=ImageOps.grayscale(raw.crop(crop).resize((mw,mh),Image.Resampling.LANCZOS))
    relief=ImageOps.colorize(relief,(115,112,90),(216,206,174),blackpoint=20,whitepoint=173)
    paper.paste(relief,(x0,y0))
    draw=ImageDraw.Draw(paper)
    mono=font("LiberationMono-Regular",27); small=font("LiberationMono-Regular",23)
    label=font("LiberationSans-Bold",31)
    def xy(x,z): return (round(x0+(x-minx)*scale), round(y0+(maxz-z)*scale))
    draw.text((63,38),"WARD  /  WARDEN SURVEY",font=mono,fill=red)
    draw.text((57,71),"Outer Berms",font=font("LiberationSerif-Bold",94),fill=ink)
    draw.text((65,175),"WESTERN CAIRN ROUTES",font=font("LiberationSans-Bold",34),fill=ink)
    draw.text((1982,90),"WAYSTATION COPY",font=font("LiberationMono-Bold",35),fill=ink,anchor="ra")
    draw.text((1982,151),"FIELD SHEET   04",font=mono,fill=grey,anchor="ra")
    draw.rectangle((x0,y0,x0+mw,y0+mh),outline=ink,width=4)
    for x in range(-550,1,50):
        px,_=xy(x,0);draw.line((px,y0+4,px,y0+mh-4),fill=(157,151,125),width=1)
        draw.text((px+4,y0+5),str(abs(x)),font=font("LiberationMono-Regular",16),fill=grey)
    for z in range(-50,186,50):
        _,py=xy(0,z);draw.line((x0+4,py,x0+mw-4,py),fill=(157,151,125),width=1)
    routes=json.loads((HERE.parent/"berms_expanse_20261002/sites.json").read_text())["routes"]
    for r in routes[:4]:
        pts=[xy(*q) for q in r]
        for a,b in zip(pts,pts[1:]):
            length=math.dist(a,b)
            for n in range(0,int(length),25):
                q=[tuple(a[j]+(b[j]-a[j])*min(1,t/length) for j in [0,1]) for t in [n,n+15]]
                draw.line(q,fill=red,width=5)
        for x,y in pts: draw.ellipse((x-4,y-4,x+4,y+4),fill=red)
    for x,z,name,dx,dy in [(-266,52,"WAYSTATION",13,-37),(-486,-24,"WEST FANS",14,7),
            (-302,140,"AQUIFER DERRICK",17,-35),(-330,8,"RELAY KNOLL",-170,66),(-104,12,"DEPOT RISE",14,13),
            (-64,0,"WEST GATE",16,28)]:
        px,py=xy(x,z)
        draw.rectangle((px-8,py-8,px+8,py+8),fill=ink,outline=(226,215,180),width=2)
        draw.text((px+dx,py+dy),name,font=label,fill=ink,stroke_width=3,stroke_fill=(206,196,161))
    ax,ay=x0+mw-64,y0+45
    draw.text((ax,ay),"N",font=label,fill=ink,anchor="ma")
    draw.polygon([(ax,ay+42),(ax-11,ay+88),(ax,ay+78),(ax+11,ay+88)],fill=ink)
    draw.line((69,1219,1979,1219),fill=ink,width=2)
    draw.line((73,1273,185,1273),fill=red,width=5)
    draw.text((207,1255),"MARKED CAIRN TRAIL",font=small,fill=ink)
    draw.rectangle((705,1261,724,1280),fill=ink)
    draw.text((750,1255),"FIELD STATION",font=small,fill=ink)
    for i in range(4):
        a=1554+round(i*25*scale)
        draw.rectangle((a,1264,1554+round((i+1)*25*scale),1279),fill=ink if i%2==0 else (213,203,167),outline=ink,width=2)
    draw.text((1553,1282),"0",font=small,fill=ink);draw.text((1897,1282),"100 m",font=small,fill=ink,anchor="ra")
    a=np.array(paper,dtype=np.float32);rng=np.random.default_rng(29)
    noise=rng.normal(0,1.75,(H,W,1))
    for x in [W//3,2*W//3]:
        a[:,x-3:x+2]*=.97;a[:,x+2:x+5]+=4
    a[H//2-2:H//2+2]*=.97
    output=OUT/(NAME+".jpg")
    Image.fromarray(np.clip(a+noise,0,255).astype("uint8")).save(output,quality=94,subsampling=0)
    # Stable new GUIDs leave the survey UI texture and the original paper material independently editable.
    def guid(name):return uuid.uuid5(uuid.NAMESPACE_URL,"ashfall/outer-berms/waystation/"+name).hex
    src=ART/"WestGate/Textures/WG_PaperMap_BaseMap.jpg.meta"
    meta=re.sub(r"(?m)^guid: .*","guid: "+guid(output.name),src.read_text())
    Path(str(output)+".meta").write_text(meta)
    orig=ART/"WestGate/Materials/WG_PaperMap.mat"
    mat=orig.read_text().replace("m_Name: WG_PaperMap","m_Name: "+NAME)
    mat=mat.replace("17cde0b87796517d19ccf0441d11c9a1",guid(output.name))
    mat=re.sub(r"(?m)^    - _BumpScale: .*","    - _BumpScale: 0.18",mat)
    (OUT/(NAME+".mat")).write_text(mat)
    (OUT/(NAME+".mat.meta")).write_text(re.sub(r"(?m)^guid: .*","guid: "+guid(NAME+".mat"),Path(str(orig)+".meta").read_text()))

if __name__=="__main__": main()
