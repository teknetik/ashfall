"""Crop of a picture with the outline of a skin.py mask drawn on it, enlarged, with a pixel grid.

  maskview.py KEY MASKNAME X0 Y0 X1 Y1 SCALE STEP OUTNAME      (MASKNAME: skin, sleeve or coverArm)
"""
import sys
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from common import load, OUT, font

key, mname = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(int, sys.argv[3:7])
scale, step, name = float(sys.argv[7]), int(sys.argv[8]), sys.argv[9]
a = load(key).copy()
m = np.load(os.path.join(OUT, f'skin-{key}.npz'))[mname]
e = m & ~ndi.binary_erosion(m, np.ones((3, 3)))
a[e] = [255, 0, 255]
im = Image.fromarray(a[y0:y1, x0:x1]).resize((round((x1 - x0) * scale), round((y1 - y0) * scale)), Image.NEAREST)
d = ImageDraw.Draw(im, 'RGBA')
f = font(12)
for x in range((x0 // step + 1) * step, x1, step):
    px = (x - x0) * scale
    d.line([(px, 0), (px, im.height)], fill=(255, 255, 0, 70), width=1)
    d.text((px + 2, 2), str(x), fill=(255, 255, 0), font=f)
for y in range((y0 // step + 1) * step, y1, step):
    py = (y - y0) * scale
    d.line([(0, py), (im.width, py)], fill=(255, 255, 0, 70), width=1)
    d.text((2, py + 2), str(y), fill=(255, 255, 0), font=f)
im.save(os.path.join(OUT, name))
print(os.path.join(OUT, name), im.size)
