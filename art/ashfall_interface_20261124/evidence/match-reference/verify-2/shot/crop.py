"""Nearest-neighbour crops, optionally side by side.

Usage: crop.py OUT.png SCALE IMG:x0,y0,x1,y1 [IMG:x0,y0,x1,y1 ...]
Each crop is scaled by SCALE (nearest) and they are placed left to right with a 6 px gap, top-aligned.
A crop given in the form IMG@WxH:x0,y0,x1,y1 is first resized (Lanczos) to W x H before cropping, so frames of
different sizes can be cut at the same scale.
"""
import sys

from PIL import Image

out, scale = sys.argv[1], float(sys.argv[2])
tiles = []
for spec in sys.argv[3:]:
    path, box = spec.rsplit(":", 1)
    size = None
    if "@" in path:
        path, wh = path.rsplit("@", 1)
        size = tuple(int(v) for v in wh.split("x"))
    im = Image.open(path).convert("RGB")
    if size:
        im = im.resize(size, Image.LANCZOS)
    x0, y0, x1, y1 = (int(v) for v in box.split(","))
    c = im.crop((x0, y0, x1, y1))
    c = c.resize((int(c.width * scale), int(c.height * scale)), Image.NEAREST)
    tiles.append(c)
W = sum(t.width for t in tiles) + 6 * (len(tiles) - 1)
H = max(t.height for t in tiles)
sheet = Image.new("RGB", (W, H), (20, 20, 20))
x = 0
for t in tiles:
    sheet.paste(t, (x, 0))
    x += t.width + 6
sheet.save(out)
print(out, sheet.size)
