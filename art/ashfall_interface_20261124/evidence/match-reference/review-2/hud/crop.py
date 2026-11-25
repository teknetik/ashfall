"""Scratch crop helper for the HUD review.

usage: python crop.py SRC X Y W H SCALE OUT
       python crop.py pair SRC_A AX AY SRC_B BX BY W H SCALE OUT   (A above B, same box size)
Coordinates are in the source image's pixels. SCALE enlarges with nearest neighbour.
"""
import sys
from PIL import Image, ImageDraw

def crop(src, x, y, w, h):
    im = Image.open(src).convert("RGB")
    return im.crop((x, y, x + w, y + h))

def main():
    a = sys.argv[1:]
    if a[0] == "pair":
        _, sa, ax, ay, sb, bx, by, w, h, s, out = a
        ax, ay, bx, by, w, h = map(int, (ax, ay, bx, by, w, h))
        s = float(s)
        A = crop(sa, ax, ay, w, h)
        B = crop(sb, bx, by, w, h)
        W, H = int(w * s), int(h * s)
        A = A.resize((W, H), Image.NEAREST)
        B = B.resize((W, H), Image.NEAREST)
        canvas = Image.new("RGB", (W, H * 2 + 6), (12, 16, 20))
        canvas.paste(A, (0, 0))
        canvas.paste(B, (0, H + 6))
        canvas.save(out)
    else:
        src, x, y, w, h, s, out = a
        x, y, w, h = map(int, (x, y, w, h))
        s = float(s)
        C = crop(src, x, y, w, h)
        if s != 1:
            C = C.resize((int(w * s), int(h * s)), Image.NEAREST if s > 1 else Image.LANCZOS)
        C.save(out)

main()
