"""Mean colour of small boxes: python px.py IMAGE x,y,w,h [x,y,w,h ...]"""
import sys
from PIL import Image

im = Image.open(sys.argv[1]).convert("RGB")
for spec in sys.argv[2:]:
    x, y, w, h = map(int, spec.split(","))
    px = list(im.crop((x, y, x + w, y + h)).getdata())
    n = len(px)
    r = sum(p[0] for p in px) / n
    g = sum(p[1] for p in px) / n
    b = sum(p[2] for p in px) / n
    L = 0.2126 * r + 0.7152 * g + 0.0722 * b
    print(spec, "#%02x%02x%02x" % (int(r), int(g), int(b)), "luma %.1f" % L)
