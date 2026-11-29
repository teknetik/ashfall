"""Paint one packed PBR trim/panel atlas. Each tile has a function and a UV frame."""
from pathlib import Path
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / 'textures'
OUT.mkdir(exist_ok=True)
SIZE = 512
PAD = 12
rng = np.random.default_rng(4101)
py_rng = random.Random(4101)
y, x = np.mgrid[0:SIZE, 0:SIZE].astype(float)
u = (x - PAD) / (SIZE - 2 * PAD)
v = 1 - (y - PAD) / (SIZE - 2 * PAD)
# Outline in UV space for the two prominent cab cheeks, which are not rectangular.
CHEEK = [(-.17,1.09),(.01,1.39),(.20,1.56),(.29,1.56),(.29,1.08),(.21,1.015),(-.10,1.015)]
TILES = [
    ('bone hood',(174,153,124)), ('nose return',(161,140,111)), ('sill enamel',(142,124,99)), ('dirty indigo',(57,65,69)),
    ('left cheek',(181,159,130)), ('right cheek',(167,146,117)), ('spliced oxide plate',(117,67,48)), ('tool access',(166,145,114)),
    ('rail ivory',(157,139,117)), ('repaired wheel',(112,96,73)), ('driven hub',(95,92,86)), ('tyre shoulders',(56,53,48)),
    ('harness webbing',(140,90,53)), ('case stone',(131,119,102)), ('shutter blades',(63,62,58)), ('seat hide',(72,61,49))
]
def field(n):
    img = Image.fromarray(rng.integers(0,256,(n,n),dtype=np.uint8))
    return np.asarray(img.resize((SIZE,SIZE),Image.Resampling.BICUBIC)).astype(float)/255

def distance(points):
    distances = []
    for (ax,ay),(bx,by) in zip(points,points[1:]+points[:1]):
        dx,dy = bx-ax, by-ay
        t = np.clip(((u-ax)*dx+(v-ay)*dy)/(dx*dx+dy*dy),0,1)
        distances.append(np.hypot(u-ax-t*dx,v-ay-t*dy))
    return np.min(distances,axis=0)

def stamp(img, idx, breaking):
    if idx not in (4,7): return img
    layer = Image.new('L',(SIZE,SIZE))
    draw = ImageDraw.Draw(layer)
    if idx == 4:
        face = ImageFont.truetype('/usr/share/fonts/liberation/LiberationSans-Bold.ttf',83)
        draw.text((243,294),'01',font=face,fill=233,stroke_width=1)
        draw.rectangle((269,292,272,389), fill=0)
        draw.rectangle((321,292,324,389), fill=0)
    else:
        # Maintenance symbol on the hatch: two locking arms / orientation triangle.
        draw.polygon([(360,128),(377,95),(394,128)],outline=215,width=5)
        draw.line([(375,122),(375,111)],fill=215,width=3)
    mask=np.asarray(layer)/255*np.clip((breaking-.20)*2.8,0,1)*.81
    return img*(1-mask[...,None])+np.array([61,59,53])*mask[...,None]

atlas = {name:Image.new('RGB',(SIZE*4,SIZE*4)) for name in ('colour','orm')}
for i,(name,rgb) in enumerate(TILES):
    broad, tide, pits, fine = field(6),field(28),field(145),rng.random((SIZE,SIZE))
    poly=[(0,0),(1,0),(1,1),(0,1)]
    if i in (4,5):
        poly=[((a+.17)/.46,(b-1.015)/.545) for a,b in CHEEK]
        if i==5: poly=[(1-a,b) for a,b in poly]
    edge=distance(poly)
    grime=(.5-broad)*17 + (.5-tide)*11 + (.5-pits)*6 + (.5-fine)*9
    if i in (2,4,5,6,7,8,13):
        grime -= 16*np.maximum(1-v,0)**2
    col=np.array(rgb)[None,None,:] + grime[...,None]
    col=stamp(col,i,pits*.65+tide*.35)
    rough=.70+(broad-.5)*.11+(pits-.5)*.09
    metal=np.full_like(rough,.17)
    if i in (11,12,15):
        metal[:]=0; rough+=.13
        if i==12:
            yarn=4*np.sin(x*2.25)+3*np.sin(y*1.44)
            col+=yarn[...,None]
            col-=np.exp(-((u-.035)/.016)**2)[...,None]*23
            col-=np.exp(-((u-.965)/.016)**2)[...,None]*23
        elif i==11: col+=(6*(tide-.5))[...,None]
    else:
        if i in (9,10,14): metal[:]=.56
        abrasion=(.37*tide+.42*pits+.21*fine)-np.clip(edge*8,0,.46)
        chip=(abrasion>.49)|((pits>.87)&(tide>.77))
        primer=(abrasion>.43)&~chip
        col[primer]=np.stack([100+13*broad,82+13*broad,62+12*broad],-1)[primer]
        exposed=np.stack([74+39*pits,67+36*pits,58+34*pits],-1)
        col[chip]=exposed[chip];metal[chip]=.55;rough[chip]=.59
        # Short streaks below high points, their tint breaks up down the panel.
        for _ in range(9):
            xx,yy=py_rng.uniform(.05,.95),py_rng.uniform(.4,.98)
            stretch=py_rng.uniform(.05,.32)
            rust=np.exp(-((u-xx-.009*(yy-v))/(.004+.006*tide))**2)*np.exp(-np.maximum(yy-v,0)/stretch*2)*((v<yy)&(v>yy-stretch))*tide
            col-=rust[...,None]*[27,36,37]
    im=Image.fromarray(np.clip(col,0,255).astype('uint8'))
    if i not in (11,12,15):
        draw=ImageDraw.Draw(im)
        for _ in range(100):
            sx,sy=py_rng.randrange(SIZE),py_rng.randrange(SIZE)
            width=py_rng.randrange(2,19)
            draw.line((sx,sy,sx+width,sy+py_rng.randrange(-4,5)),fill=tuple(max(0,c-py_rng.randrange(20,43)) for c in rgb))
    xy=(i%4*SIZE,i//4*SIZE)
    atlas['colour'].paste(im,xy)
    packed=np.stack([np.ones_like(rough),rough,metal],-1)
    atlas['orm'].paste(Image.fromarray(np.uint8(np.clip(packed,0,1)*255)),xy)
for name,img in atlas.items():img.save(OUT/f'yard_mule_finish_{name}.png')

# The palm-sized cab screen is readable up close and stays dark at vehicle scale.
lcd=Image.new('RGB',(512,240),(20,32,30))
draw=ImageDraw.Draw(lcd)
font='/usr/share/fonts/liberation/LiberationMono-Bold.ttf'
tiny=ImageFont.truetype(font,20); small=ImageFont.truetype(font,25)
phosphor=(161,180,150); dim=(80,105,90); amber=(204,149,77)
draw.text((19,11),'MULE  /  01',font=small,fill=phosphor)
draw.text((359,14),'DRIVE',font=tiny,fill=dim)
draw.line((18,48,492,48), fill=dim,width=2)
for row,(label,count,col) in enumerate([('CELL',8,phosphor),('TEMP',4,amber)]):
    yy=71+row*63
    draw.text((20,yy+3),label,font=small,fill=phosphor)
    for j in range(10):
        l=117+j*34
        draw.rectangle((l,yy,l+25,yy+30),outline=dim,width=1)
        if j<count:draw.rectangle((l+3,yy+3,l+22,yy+27),fill=col)
draw.line((18,196,492,196),fill=dim)
draw.text((20,204),'SYS',font=tiny,fill=dim)
draw.text((83,204),'READY',font=tiny,fill=phosphor)
for yy in range(0,240,3):
    band=np.asarray(lcd.crop((0,yy,512,yy+1)))*.88
    lcd.paste(Image.fromarray(band.astype('uint8')),(0,yy))
lcd.save(OUT/'yard_mule_display.png')
