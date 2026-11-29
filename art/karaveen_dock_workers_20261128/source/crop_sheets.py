"""Deterministic provider-input crops from original, inspected three-view sheets."""
from pathlib import Path
from PIL import Image,ImageOps
H=Path(__file__).resolve().parent.parent
for name in ['loader','runner']:
    image=Image.open(H/f'concept/{name}_sheet_v1.png').convert('RGB')
    d=H/'concept'/name;d.mkdir(exist_ok=True)
    for label,x0,x1 in [('front',0,600),('side',600,920),('back',920,1536)]:
        crop=image.crop((x0,0,x1,1024))
        crop=ImageOps.contain(crop,(1024,1024),Image.Resampling.LANCZOS)
        panel=Image.new('RGB',(1024,1024),(212,212,212));panel.paste(crop,((1024-crop.width)//2,(1024-crop.height)//2))
        panel.save(d/f'panel_{label}.png')
print('CROPPED',6,'provider input panels')
