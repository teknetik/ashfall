"""Bake two pages for the waystation folio, using the actual plate and fossil from the Berms."""
from pathlib import Path
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from shore_impressions import build_masks

ART = Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"
SIZE = (2048, 1152)


def font(family, size):
    return ImageFont.truetype("/usr/share/fonts/"+family,size)


def bake():
    rng=np.random.default_rng(311)
    width,height=SIZE
    y,x=np.indices((height,width))
    gutter=abs(x-width/2)
    edge=np.minimum.reduce([x,width-1-x,y,height-1-y])
    fibre=rng.normal(0,1.95,(height,width))+.74*np.sin(y*1.32+x*.018)
    colour=np.array([231,220,188])+(fibre-13*np.exp(-edge/28)-18*np.exp(-gutter/27))[:,:,None]
    paper=Image.fromarray(np.uint8(np.clip(colour,0,255)))
    draw=ImageDraw.Draw(paper)
    serif=font("liberation/LiberationSerif-Bold.ttf",97)
    small=font("liberation/LiberationMono-Regular.ttf",31)
    hand=font("gsfonts/Z003-MediumItalic.otf",67)
    ink=(45,48,42)
    sienna=(128,75,52)
    for left,head,num in [(85,"WAYSTATION FIELD NOTES","22"),(1109,"SPECIMEN RECORD","23")]:
        draw.text((left,58),head,font=small,fill=sienna)
        draw.line((left,112,left+836,112),fill=sienna,width=3)
        draw.text((left+411,1081),num,font=small,fill=sienna,anchor="mm")
    draw.text((85,146),"South Ridge",font=serif,fill=ink)
    draw.text((1109,146),"Split fan leaf",font=serif,fill=ink)
    # Develop the original field photograph as a tonal pencil study with hatched shadows.
    with Image.open(ART/"BO_DunePrints.jpg") as contacts:
        scan=ImageOps.fit(contacts.crop((21,27,491,477)).convert("L"),(788,485))
    mono=np.asarray(scan,dtype=float)
    soft=np.asarray(scan.filter(ImageFilter.GaussianBlur(3.0)),dtype=float)
    yy,xx=np.indices(mono.shape)
    line=np.clip((soft-mono-2)/38,0,1)
    shade=(1-mono/255)**1.4
    hatch=np.where((xx*1.0+yy*.46)%7<1.35,.75,.17)
    cross=np.where((xx*.35-yy)%8<1,.53,0)
    fade=np.clip(np.minimum.reduce([xx,787-xx,yy,484-yy])/49,0,1)
    graphite=fade*np.clip(.75*line+shade*(.22+hatch+.43*cross*shade),0,.97)
    def transfer(mask, position, tint):
        opacity=Image.fromarray(np.uint8(np.clip(mask*255,0,255)))
        paper.paste(Image.new("RGB",opacity.size,tint),position,opacity)
    transfer(graphite,(107,283),(54,53,45))
    # The field drawing records the same radial fan and smaller leaf visible at the joint.
    specimen=build_masks(random.Random(19037))[1].crop((94,121,696,664)).resize((728,574),Image.Resampling.LANCZOS)
    pigment=np.asarray(specimen,dtype=float)/255
    yy,xx=np.indices(pigment.shape)
    texture=.81+.14*np.sin(xx*.73+yy*.22)+rng.normal(0,.055,pigment.shape)
    transfer(pigment*texture,(1153,238),(41,47,42))
    # Indicate the fracture as a field annotation, in the same rust-coloured pencil as the folio heading.
    draw=ImageDraw.Draw(paper)
    def joint(y):
        v=1-y/768
        u=.45+.055*math.sin(11*v)+.042*math.cos(19*v)+.020*math.sin(37*v)
        return 1153+(768*u-94)*728/602,238+(y-121)*574/543
    for py in range(203,600,12):
        draw.line([joint(py),joint(py+5)],fill=sienna,width=2)
    draw.line([joint(269),(1740,279),(1828,279)],fill=sienna,width=2)
    draw.text((1830,255),"join",font=font("gsfonts/Z003-MediumItalic.otf",42),fill=sienna)
    for left,lines in [(96,["Walk beneath the arch.","Look down at the pale shale."]),
                       (1104,["The veins meet across","the break in the stone."])]:
        for row,line in enumerate(lines):
            draw.text((left,805+row*85),line,font=hand,fill=ink,stroke_width=1,stroke_fill=ink)
    paper.save(ART/"BO_FieldFolio.jpg",quality=95,subsampling=0)


if __name__=="__main__":
    bake()
