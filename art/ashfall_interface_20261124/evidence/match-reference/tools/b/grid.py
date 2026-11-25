"""Draw a labelled pixel grid over a crop of a picture (1920 x 1080 coordinates) for reading landmarks.

  grid.py KEY X0 Y0 X1 Y1 SCALE STEP OUTNAME
"""
import sys
import os
import numpy as np
from PIL import Image, ImageDraw
from common import load, OUT, font

key = sys.argv[1]
x0, y0, x1, y1 = map(int, sys.argv[2:6])
scale = float(sys.argv[6])
step = int(sys.argv[7])
name = sys.argv[8]
a = load(key)
im = Image.fromarray(a[y0:y1, x0:x1]).resize((round((x1 - x0) * scale), round((y1 - y0) * scale)), Image.LANCZOS)
d = ImageDraw.Draw(im, 'RGBA')
f = font(12)
for x in range((x0 // step + 1) * step, x1, step):
    px = (x - x0) * scale
    d.line([(px, 0), (px, im.height)], fill=(255, 0, 255, 110), width=1)
    d.text((px + 2, 2), str(x), fill=(255, 255, 0), font=f)
for y in range((y0 // step + 1) * step, y1, step):
    py = (y - y0) * scale
    d.line([(0, py), (im.width, py)], fill=(255, 0, 255, 110), width=1)
    d.text((2, py + 2), str(y), fill=(255, 255, 0), font=f)
im.save(os.path.join(OUT, name))
print(os.path.join(OUT, name), im.size)
