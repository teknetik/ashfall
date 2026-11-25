"""Scratch crops for verify-3 (the shot). One picture at a time.

usage:
  crops.py pair  OUT  LEFT RIGHT  x0 y0 x1 y1  [scale]      # same box from two 1920x1080-normalised frames, side by side
  crops.py one   OUT  IMG  x0 y0 x1 y1 [scale]
  crops.py blend OUT  A B alpha                            # A over B at 1920x1080
Frames that are not 1920x1080 are resampled to it (concept 3 is 1672x941; 720p frames x1.5).
"""
import sys
from PIL import Image, ImageDraw


def load(p):
    im = Image.open(p).convert('RGB')
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.LANCZOS)
    return im


def crop(p, box, scale):
    im = load(p).crop(box)
    if scale != 1:
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.NEAREST if scale >= 2 else Image.LANCZOS)
    return im


def main():
    mode, out = sys.argv[1], sys.argv[2]
    a = sys.argv[3:]
    if mode == 'pair':
        box = tuple(int(v) for v in a[2:6])
        scale = float(a[6]) if len(a) > 6 else 1
        l, r = crop(a[0], box, scale), crop(a[1], box, scale)
        im = Image.new('RGB', (l.width + r.width + 8, l.height), (255, 0, 255))
        im.paste(l, (0, 0))
        im.paste(r, (l.width + 8, 0))
        im.save(out)
    elif mode == 'one':
        box = tuple(int(v) for v in a[1:5])
        scale = float(a[5]) if len(a) > 5 else 1
        crop(a[0], box, scale).save(out)
    elif mode == 'blend':
        A, B = load(a[0]), load(a[1])
        Image.blend(B, A, float(a[2])).save(out)
    print(out)


main()
