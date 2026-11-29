"""Original painted yard lettering. CPU Pillow, Noto Sans (SIL OFL 1.1).

Outputs only to programme staging; import after owner handoff. No copied logo,
external generation or paid service. Seeded chips are concentrated at edges.
"""
from pathlib import Path
import json,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=Path(__file__).resolve().parent;R=H.parents[1];OUT=H/'staged-signs';OUT.mkdir(exist_ok=True)
FONT=R/'art/hall_district_20260930/fonts/NotoSans-Bold.ttf'
SIGNS=[('arrival','KARAVEEN','UNLOAD / EXCHANGE / REST'),('packing','PACKING & RETURNS','SORT / LASH / LOAD'),('trade','TRAVELLERS EXCHANGE','CLOTH / WATER / STORES'),('repair','CART REPAIRS','WHEELS / AXLES / PATCHES')]
rows=[]
for key,title,subtitle in SIGNS:
    r=random.Random('karaveen-sign-'+key);im=Image.new('RGB',(2048,512),(51,58,53));d=ImageDraw.Draw(im)
    for _ in range(20000):
        x=r.randrange(2048);y=r.randrange(512);v=r.randrange(-7,8);d.point((x,y),fill=(51+v,58+v,53+v))
    d.rectangle((21,21,2026,490),outline=(130,116,87),width=5)
    mask=Image.new('L',im.size,0);md=ImageDraw.Draw(mask)
    for text,y,size in [(title,70,150),(subtitle,316,66)]:
        font=ImageFont.truetype(str(FONT),size);bounds=md.textbbox((0,0),text,font=font);tw=bounds[2]-bounds[0]
        if tw>1870:
            font=ImageFont.truetype(str(FONT),round(size*1870/tw));bounds=md.textbbox((0,0),text,font=font);tw=bounds[2]-bounds[0]
        md.text(((2048-tw)/2,y-bounds[1]),text,fill=235,font=font)
    # Small lost flakes leave the lettering readable at walking distance.
    for _ in range(2400):
        x=r.randrange(2048);y=r.randrange(512);md.ellipse((x,y,x+r.randrange(1,5),y+r.randrange(1,4)),fill=0)
    im.paste((211,197,157),(0,0),mask)
    for _ in range(850):
        x=r.randrange(2048);y=r.choice([r.randrange(0,28),r.randrange(483,512)])
        d.line((x,y,x+r.randrange(2,22),y+r.randrange(-4,5)),fill=(109,83,57),width=r.randrange(1,4))
    for x in [48,2000]:
        for y in [48,464]:d.ellipse((x-10,y-10,x+10,y+10),fill=(89,81,65),outline=(27,29,25),width=3)
    im.save(OUT/(key+'.png'));rows.append(dict(key=key,title=title,subtitle=subtitle,pixels=[2048,512],font=str(FONT.relative_to(R)),licence='SIL OFL 1.1; original typography and seeded wear'))
(H/'sign-provenance.json').write_text(json.dumps(rows,indent=2));print('Prepared original sign textures:',len(rows))
