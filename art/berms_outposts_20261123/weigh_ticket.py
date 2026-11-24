"""Print the Northgate tare ticket and engrave the matching poise scales."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ART=Path(__file__).resolve().parents[2]/"unity/AthenHill/Assets/AthenHill/Art/BermsOutposts"
FONTS=Path("/usr/share/fonts/liberation")


def bake():
    im=Image.new("RGB",(1536,1024),(216,204,166))
    draw=ImageDraw.Draw(im)
    ink=(42,56,52);red=(143,62,43);rules=(126,126,101)
    def text(x,y,s,size,bold=False,colour=ink,mono=False):
        family="LiberationMono" if mono else "LiberationSans"
        style="Bold" if bold else "Regular"
        font=ImageFont.truetype(str(FONTS/f"{family}-{style}.ttf"),size)
        draw.text((x,y),s,font=font,fill=colour,anchor="lm")
    draw.rectangle((28,29,985,989),outline=ink,width=4)
    text(65,97,"NORTHGATE",86,True)
    text(67,179,"M I N E R A L   T R A M W A Y",28)
    draw.line((68,219,942,219),fill=ink,width=6)
    text(67,270,"WEIGH OFFICE   /   No. 11",37,True)
    text(67,345,"WAGON",31);text(447,344,"NG 12",49,True,mono=True)
    text(67,424,"TICKET",31);text(447,423,"00417",49,True,colour=red,mono=True)
    for i,(unit,amount) in enumerate([("GROSS","3 860"),("TARE","1 240"),("NET","2 620")]):
        y=525+i*100
        draw.line((66,y-42,947,y-42),fill=rules,width=2)
        text(67,y,unit,39,True)
        text(446,y,amount,51,True,mono=True)
        text(824,y,"kg",34)
    draw.line((68,795,941,795),fill=ink,width=4)
    text(68,851,"LOAD  /  MIXED ORE",32)
    text(68,930,"KEEP WITH WAGON",31,True,colour=red)
    # Two brass scale strips run vertically in the atlas to retain resolution along the beam.
    strips=Image.new("RGB",(1024,512),(178,146,84))
    d=ImageDraw.Draw(strips)
    for row in range(2):
        y=row*256
        d.rectangle((4,y+4,1018,y+247),outline=ink,width=5)
        for i in range(51):
            x=32+19*i
            d.line((x,y+26,x,y+(108 if i%5==0 else 72)),fill=ink,width=4 if i%5==0 else 2)
            if i%10==0:
                font=ImageFont.truetype(str(FONTS/"LiberationSans-Bold.ttf"),40)
                d.text((x,y+161),str(i//10 if row==0 else i*10),font=font,fill=ink,anchor="mm")
    im.paste(strips.transpose(Image.Transpose.ROTATE_90),(1024,0))
    rng=np.random.default_rng(813)
    result=np.array(im).astype(float)+rng.normal(0,2.3,(1024,1536,1))
    Image.fromarray(np.uint8(np.clip(result,0,255))).save(ART/"BO_WeighTicket.jpg",quality=94,subsampling=0)


if __name__=="__main__":bake()
