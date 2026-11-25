"""Side-by-side crops at the same 1080p scale.

  python3 pair.py OUT ZOOM  CONCEPT.png SX0,SY0,SX1,SY1 SCALE  OURS.png X0,Y0,X1,Y1  [LABEL_A] [LABEL_B]

The concept crop (source px) is resized by SCALE (1.1483 takes concept 2a / concept 1 to 1080p) so both halves are in
1080p pixels, then both are enlarged by ZOOM. A 10 px grid tick ruler (1080p px) is drawn along the top and left of
each half, labelled with the 1080p coordinate of the crop's origin + offset.
"""
import sys
from PIL import Image, ImageDraw, ImageFont


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def half(img, box, scale, zoom, origin, label):
    x0, y0, x1, y1 = box
    c = img.crop((x0, y0, x1, y1))
    w = round((x1 - x0) * scale * zoom)
    h = round((y1 - y0) * scale * zoom)
    c = c.resize((w, h), Image.LANCZOS)
    M = 34
    canvas = Image.new('RGB', (w + M, h + M + 18), (12, 12, 12))
    canvas.paste(c, (M, M + 18))
    d = ImageDraw.Draw(canvas, 'RGBA')
    f = font(11)
    d.text((M, 2), label, fill=(255, 230, 120), font=font(13))
    ox, oy = origin
    # ticks every 10 1080p px, labels every 50
    start = int(ox // 10 * 10)
    for X in range(start, int(ox + (x1 - x0) * scale) + 1, 10):
        if X < ox:
            continue
        px = M + (X - ox) * zoom
        big = X % 50 == 0
        d.line([(px, M + 18 - (10 if big else 4)), (px, M + 18)], fill=(255, 255, 255), width=1)
        if big:
            d.text((px - 12, M - 6), str(X), fill=(255, 220, 0), font=f)
            d.line([(px, M + 18), (px, canvas.height)], fill=(255, 0, 255, 60), width=1)
    start = int(oy // 10 * 10)
    for Y in range(start, int(oy + (y1 - y0) * scale) + 1, 10):
        if Y < oy:
            continue
        py = M + 18 + (Y - oy) * zoom
        big = Y % 50 == 0
        d.line([(M - (10 if big else 4), py), (M, py)], fill=(255, 255, 255), width=1)
        if big:
            d.text((0, py - 6), str(Y), fill=(255, 220, 0), font=f)
            d.line([(M, py), (canvas.width, py)], fill=(255, 0, 255, 60), width=1)
    return canvas


def main():
    a = sys.argv[1:]
    out, zoom = a[0], float(a[1])
    cimg = Image.open(a[2]).convert('RGB')
    cbox = tuple(int(v) for v in a[3].split(','))
    cscale = float(a[4])
    oimg = Image.open(a[5]).convert('RGB')
    obox = tuple(int(v) for v in a[6].split(','))
    la = a[7] if len(a) > 7 else 'concept'
    lb = a[8] if len(a) > 8 else 'ours'
    A = half(cimg, cbox, cscale, zoom, (cbox[0] * cscale, cbox[1] * cscale), la)
    B = half(oimg, obox, 1.0, zoom, (obox[0], obox[1]), lb)
    W = A.width + B.width + 12
    H = max(A.height, B.height)
    s = Image.new('RGB', (W, H), (40, 40, 40))
    s.paste(A, (0, 0))
    s.paste(B, (A.width + 12, 0))
    s.save(out)
    print(out, s.size)


if __name__ == '__main__':
    main()
