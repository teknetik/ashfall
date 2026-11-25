"""Montage of enlarged windows with a labelled pixel grid, for reading landmarks.

  montage.py KEY OUTNAME HALF SCALE STEP cx,cy [cx,cy ...]   (up to 4 windows, 2 x 2; optional overlay lines from
  out/overlay-KEY.json if it exists: {"lines": [[x0,y0,x1,y1,"#rrggbb"], ...], "points": [[x,y,"#rrggbb"], ...]})
"""
import sys
import os
import json
import numpy as np
from PIL import Image, ImageDraw
from common import load, OUT, font

key, name = sys.argv[1], sys.argv[2]
half, scale, step = int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
centres = [tuple(map(int, s.split(','))) for s in sys.argv[6:]]
a = load(key)
ov = None
p = os.path.join(OUT, f'overlay-{key}.json')
if os.path.exists(p) and os.environ.get('NO_OVERLAY') != '1':
    ov = json.load(open(p))
tile = round(2 * half * scale)
cols = 2 if len(centres) > 1 else 1
rows = (len(centres) + 1) // 2
canvas = Image.new('RGB', (cols * tile + (cols - 1) * 6, rows * tile + (rows - 1) * 6), (40, 40, 40))
f = font(12)
for i, (cx, cy) in enumerate(centres):
    x0, y0 = cx - half, cy - half
    x1, y1 = cx + half, cy + half
    pad = np.zeros((2 * half, 2 * half, 3), np.uint8)
    sx0, sy0, sx1, sy1 = max(0, x0), max(0, y0), min(a.shape[1], x1), min(a.shape[0], y1)
    pad[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = a[sy0:sy1, sx0:sx1]
    im = Image.fromarray(pad).resize((tile, tile), Image.LANCZOS)
    d = ImageDraw.Draw(im, 'RGBA')
    for x in range((x0 // step + 1) * step, x1, step):
        px = (x - x0) * scale
        d.line([(px, 0), (px, tile)], fill=(255, 0, 255, 90), width=1)
        if x % (step * 2) == 0:
            d.text((px + 2, 2), str(x), fill=(255, 255, 0), font=f)
    for y in range((y0 // step + 1) * step, y1, step):
        py = (y - y0) * scale
        d.line([(0, py), (tile, py)], fill=(255, 0, 255, 90), width=1)
        if y % (step * 2) == 0:
            d.text((2, py + 2), str(y), fill=(255, 255, 0), font=f)
    if ov:
        for x_0, y_0, x_1, y_1, col in ov.get('lines', []):
            d.line([((x_0 - x0) * scale, (y_0 - y0) * scale), ((x_1 - x0) * scale, (y_1 - y0) * scale)], fill=col,
                   width=2)
        for x_, y_, col in ov.get('points', []):
            X, Y = (x_ - x0) * scale, (y_ - y0) * scale
            d.ellipse([X - 4, Y - 4, X + 4, Y + 4], outline=col, width=2)
    canvas.paste(im, ((i % 2) * (tile + 6), (i // 2) * (tile + 6)))
canvas.save(os.path.join(OUT, name))
print(os.path.join(OUT, name), canvas.size)
