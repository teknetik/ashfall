"""Enlarged crop with a fine normalised grid and labels. Usage: finegrid.py IMAGE x0 y0 x1 y1 step scale OUT"""
import sys
from PIL import Image, ImageDraw

src, x0, y0, x1, y1, step, scale, out = sys.argv[1], *map(float, sys.argv[2:8]), sys.argv[8]
im = Image.open(src).convert('RGB').resize((1920, 1080), Image.LANCZOS)
box = (round(x0 * 1920), round(y0 * 1080), round(x1 * 1920), round(y1 * 1080))
c = im.crop(box)
c = c.resize((round(c.width * scale), round(c.height * scale)), Image.LANCZOS)
d = ImageDraw.Draw(c)
k = 0
v = round(x0 / step) * step
while v <= x1 + 1e-9:
    if v >= x0:
        px = (v * 1920 - box[0]) * scale
        major = abs(round(v / (step * 5)) * step * 5 - v) < 1e-6
        d.line([(px, 0), (px, c.height)], fill=(255, 0, 255) if major else (255, 255, 0), width=1)
        if major:
            d.text((px + 2, 2), f'{v:.2f}', fill=(255, 0, 255))
    v += step
v = round(y0 / step) * step
while v <= y1 + 1e-9:
    if v >= y0:
        py = (v * 1080 - box[1]) * scale
        major = abs(round(v / (step * 5)) * step * 5 - v) < 1e-6
        d.line([(0, py), (c.width, py)], fill=(255, 0, 255) if major else (255, 255, 0), width=1)
        if major:
            d.text((2, py + 2), f'{v:.2f}', fill=(255, 0, 255))
    v += step
c.save(out)
print(c.size)
