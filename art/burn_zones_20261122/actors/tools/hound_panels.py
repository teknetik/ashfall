"""Hound sheet v2 -> Rodin panels: four equal cells at one scale; the belly protrusion is painted out of both profiles.
uv run --offline --with pillow python tools/hound_panels.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance
H = Path(__file__).resolve().parents[1]
im = Image.open(H / 'concept/hound_sheet_v2.png').convert('RGB')
W, T = im.size
k = W / 1800
d = ImageDraw.Draw(im)
for poly, bg in (([(553, 221.5), (566, 221), (581, 224), (593, 229), (596, 243), (553, 243)], (480, 330)),
                 ([(1247, 720), (1232, 718), (1218, 721), (1205, 728), (1202, 742), (1247, 742)], (1300, 830))):
    d.polygon([(x * k, y * k) for x, y in poly], fill=im.getpixel((int(bg[0] * k), int(bg[1] * k))))
out = H / 'concept/hound_v2'
out.mkdir(exist_ok=True)
boxes = {'1_front': (1170, 12, 1530, 500), '2_left': (55, 12, 835, 500), '3_back': (270, 508, 630, 1003), '4_right': (970, 508, 1740, 1003)}
row = []
for name, b in boxes.items():
    p = im.crop(tuple(int(v * k) for v in b))
    p.save(out / f'panel_{name}.png')
    row.append(p.resize((int(p.width * 600 / p.height), 600)))
prev = Image.new('RGB', (sum(p.width + 8 for p in row), 600), 'white')
x = 0
for p in row:
    prev.paste(p, (x, 0)); x += p.width + 8
prev.save(out / 'preview.jpg')
