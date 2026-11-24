"""Plot the weigh office field card from the same terrain mesh used by the Linux game."""
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/"unity/AthenHill/Assets/AthenHill/Art"
INK=(53,65,56);RED=(145,67,45);PAPER=(223,213,183);OLIVE=(113,123,96)
FONTS=Path("/usr/share/fonts/liberation")


def face(family,size):
    return ImageFont.truetype(str(FONTS/(family+".ttf")),size)


def contours(draw,plot):
    # Intersect the shipping triangle faces with horizontal planes. glTFast reflects X on import.
    with (ART/"BermsExpanse/BermsExpanseGround.glb").open("rb") as f:
        f.seek(12)
        length,_=struct.unpack("<II",f.read(8));doc=json.loads(f.read(length))
        length,_=struct.unpack("<II",f.read(8));binary=f.read(length)
    def accessor(i):
        a=doc["accessors"][i];view=doc["bufferViews"][a["bufferView"]]
        count=a["count"]*(3 if a["type"]=="VEC3" else 1)
        return np.frombuffer(binary,dtype={5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]],
                             count=count,offset=view.get("byteOffset",0)+a.get("byteOffset",0))
    for node in doc["nodes"]:
        if not node["name"].endswith("LOD0"):continue
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            verts=accessor(prim["attributes"]["POSITION"]).reshape(-1,3)
            if verts[:,0].min()>179 or verts[:,0].max()<125 or verts[:,2].min()>119 or verts[:,2].max()<74:continue
            tris=verts[accessor(prim["indices"]).reshape(-1,3)]
            for h in np.arange(-2,10,.5):
                mask=(tris[:,:,1].min(axis=1)<h)&(tris[:,:,1].max(axis=1)>=h)
                for tri in tris[mask]:
                    crossing=[]
                    for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                        if (a[1]<h)==(b[1]<h):continue
                        pt=a+(b-a)*((h-a[1])/(b[1]-a[1]))
                        crossing.append(plot(-pt[0],pt[2]))
                    if len(crossing)==2:
                        major=h%2==0
                        draw.line(crossing,fill=(136,138,103) if major else (171,169,133),width=3 if major else 2)


def bake(target):
    w,h=1536,1024
    im=Image.new("RGB",(w,h),PAPER)
    d=ImageDraw.Draw(im)
    txt=lambda xy,s,size,f="LiberationSans-Regular",colour=INK:d.text(xy,s,font=face(f,size),fill=colour)
    txt((67,49),"NORTHGATE   /   MINERAL TRAMWAY",30,"LiberationMono-Bold")
    txt((1114,53),"FIELD COPY   11-B",27,"LiberationMono-Regular")
    d.line((64,102,1470,102),fill=INK,width=3)
    txt((61,106),"Wash pillar",91,"LiberationSerif-Bold")
    txt((932,155),"OUTCROP   /   SOUTHEAST FACE",28,"LiberationMono-Regular")
    map_im=Image.new("RGB",(868,639),(220,211,182));md=ImageDraw.Draw(map_im)
    def plot(x,z):return ((x+177)*16.3,(116.1-z)*16.3)
    for x in range(-175,-123,5):
        xx,_=plot(x,0);md.line((xx,0,xx,639),fill=(198,192,160))
    for z in range(76,119,5):
        _,yy=plot(0,z);md.line((0,yy,868,yy),fill=(198,192,160))
    contours(md,plot)
    def pointlabel(x,z,label,shift,station=False):
        px,py=plot(x,z)
        md.ellipse((px-6,py-6,px+6,py+6),fill=RED)
        if station:md.rectangle((px-9,py-9,px+9,py+9),outline=INK,width=2)
        md.text((px+shift[0],py+shift[1]),label,font=face("LiberationSans-Bold",24),fill=INK,
                stroke_width=2,stroke_fill=PAPER)
    path=[(-136.046,80.371),(-137,84.5),(-145.0,90.2),(-154.51,96.39),(-157.5,97),(-162.4,102.25)]
    for a,b in zip(path,path[1:]):
        p=np.array(plot(*a));q=np.array(plot(*b));length=np.linalg.norm(q-p)
        for step in np.arange(0,length,14):
            md.line([tuple(p+(q-p)*(step/length)),tuple(p+(q-p)*(min(step+8,length)/length))],fill=RED,width=4)
    pointlabel(*path[0],"Weigh office",(-116,15),True)
    pointlabel(*path[3],"Split block",(12,-14))
    pointlabel(*path[-1],"Seam",(-74,-16))
    px,py=plot(-168.5,110.6)
    md.text((px-56,py-26),"WASH PILLAR",font=face("LiberationMono-Bold",20),fill=INK,stroke_width=2,stroke_fill=PAPER)
    md.polygon([(809,43),(798,85),(809,75),(820,85)],fill=INK)
    md.text((800,10),"N",font=face("LiberationSans-Bold",23),fill=INK)
    md.line((34,597,197,597),fill=INK,width=4)
    for xx in (34,115,197):md.line((xx,590,xx,603),fill=INK,width=3)
    md.text((64,556),"10 m",font=face("LiberationMono-Regular",22),fill=INK)
    im.paste(map_im,(65,240));d.rectangle((65,240,933,879),outline=INK,width=3)
    txt((986,251),"GYPSUM TWINS",34,"LiberationMono-Bold")
    # The inset shows the same forked tips the surveyor would see beneath the ledge.
    for x,y,length,t in [(1136,600,145,-.42),(1199,605,210,-.33),(1226,603,254,-.10),
                         (1235,614,192,.35),(1252,612,196,.60),(1290,613,138,.84)]:
        def v(a,b):return (x+a*np.cos(t)+b*np.sin(t),y+a*np.sin(t)-b*np.cos(t))
        pts=[v(-15,0),v(-20,length*.86),v(-7,length),v(1,length*.94),v(11,length*.985),v(19,length*.84),v(14,4)]
        d.polygon(pts,fill=(206,204,171),outline=INK,width=3)
        d.line([v(-13,6),v(-13,length*.83),v(-7,length)],fill=OLIVE,width=2)
        for a in (-4,4,9):d.line([v(a,12),v(a-2,length*.85)],fill=(150,151,121),width=2)
    txt((986,650),"Follow the pale band",40,"LiberationSerif-Italic")
    txt((986,703),"under the ledge.",40,"LiberationSerif-Italic")
    txt((986,810),"SEAM IN SANDSTONE",27,"LiberationMono-Regular")
    d.line((66,909,1470,909),fill=INK,width=2)
    txt((67,927),"FROM WEIGH OFFICE",31,"LiberationMono-Bold")
    txt((498,919),"310° NW   /   34 m",45,"LiberationSans-Bold",RED)
    txt((1165,930),"CONTOUR  0.5 m",27,"LiberationMono-Regular")
    a=np.asarray(im).astype(float)
    grain=np.random.default_rng(332).normal(0,2.1,(h,w,1))
    Image.fromarray(np.uint8(np.clip(a+grain,0,255))).save(target,quality=95,subsampling=0)


if __name__=="__main__":
    bake(Path(sys.argv[1]) if len(sys.argv)>1 else ART/"BermsOutposts/BO_PillarChart.jpg")
