"""Enlarged crops on one normalised grid (x from the left, y from the top, 0..1), for any picture.

Every picture is first resampled to 1920 x 1080 so pixel values agree between the 1672 x 941 concepts and the game's
1920 x 1080 frames. Rulers sit in margins outside the picture (labels every 0.01, ticks every 0.005); faint grid
lines cross the picture every STEP.

  python3 grid.py IMAGE x0 y0 x1 y1 STEP SCALE OUT [IMAGE2 OUT2 ...]
"""
import sys
from PIL import Image, ImageDraw, ImageFont

M = 46


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def crop(src, x0, y0, x1, y1, step, scale, out):
    im = Image.open(src).convert('RGB').resize((1920, 1080), Image.LANCZOS)
    box = (round(x0 * 1920), round(y0 * 1080), round(x1 * 1920), round(y1 * 1080))
    c = im.crop(box)
    c = c.resize((round(c.width * scale), round(c.height * scale)), Image.LANCZOS)
    canvas = Image.new('RGB', (c.width + M, c.height + M), (10, 10, 10))
    canvas.paste(c, (M, M))
    d = ImageDraw.Draw(canvas, 'RGBA')
    f = font(11)

    def gx(v):
        return M + (v * 1920 - box[0]) * scale

    def gy(v):
        return M + (v * 1080 - box[1]) * scale

    k0, k1 = int(x0 / 0.005) - 1, int(x1 / 0.005) + 2
    for k in range(k0, k1):
        v = k * 0.005
        if v < x0 or v > x1:
            continue
        px = gx(v)
        big = k % 2 == 0
        d.line([(px, M - (14 if big else 7)), (px, M)], fill=(255, 255, 255), width=1)
        if big:
            d.text((px - 14, 4), '%.2f' % v, fill=(255, 220, 0), font=f)
    k0, k1 = int(y0 / 0.005) - 1, int(y1 / 0.005) + 2
    for k in range(k0, k1):
        v = k * 0.005
        if v < y0 or v > y1:
            continue
        py = gy(v)
        big = k % 2 == 0
        d.line([(M - (14 if big else 7), py), (M, py)], fill=(255, 255, 255), width=1)
        if big:
            d.text((2, py - 6), '%.2f' % v, fill=(255, 220, 0), font=f)
    n0, n1 = int(x0 / step) - 1, int(x1 / step) + 2
    for n in range(n0, n1):
        v = n * step
        if x0 <= v <= x1:
            d.line([(gx(v), M), (gx(v), canvas.height)], fill=(255, 0, 255, 90), width=1)
    n0, n1 = int(y0 / step) - 1, int(y1 / step) + 2
    for n in range(n0, n1):
        v = n * step
        if y0 <= v <= y1:
            d.line([(M, gy(v)), (canvas.width, gy(v))], fill=(255, 0, 255, 90), width=1)
    canvas.save(out)
    return canvas.size


if __name__ == '__main__':
    a = sys.argv[1:]
    x0, y0, x1, y1, step, scale = map(float, a[1:7])
    print(crop(a[0], x0, y0, x1, y1, step, scale, a[7]))
    rest = a[8:]
    for i in range(0, len(rest), 2):
        print(crop(rest[i], x0, y0, x1, y1, step, scale, rest[i + 1]))
