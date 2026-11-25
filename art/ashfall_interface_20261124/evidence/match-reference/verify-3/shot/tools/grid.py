"""Gridded crop of a frame normalised to 1920x1080: lines every STEP px labelled in 1080p coordinates.

usage: grid.py OUT IMG x0 y0 x1 y1 scale step
"""
import sys
from PIL import Image, ImageDraw

out, img = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
scale, step = float(sys.argv[7]), int(sys.argv[8])
im = Image.open(img).convert('RGB')
if im.size != (1920, 1080):
    im = im.resize((1920, 1080), Image.LANCZOS)
c = im.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * scale), int((y1 - y0) * scale)), Image.LANCZOS)
d = ImageDraw.Draw(c)
for x in range((x0 // step + 1) * step, x1, step):
    X = (x - x0) * scale
    d.line([(X, 0), (X, c.height)], fill=(0, 255, 0), width=1)
    d.text((X + 2, 2), str(x), fill=(0, 255, 0))
for y in range((y0 // step + 1) * step, y1, step):
    Y = (y - y0) * scale
    d.line([(0, Y), (c.width, Y)], fill=(255, 255, 0), width=1)
    d.text((2, Y + 2), str(y), fill=(255, 255, 0))
c.save(out)
print(out)
