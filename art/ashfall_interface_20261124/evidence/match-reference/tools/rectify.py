"""Rectify a workspace seen in a picture to a flat W x H image with ImageMagick's -distort Perspective, then draw unit
rulers round it (labels every 50 units, ticks every 10) so its inner layout can be read in workspace units.

  python3 rectify.py IMAGE OUT W H TLx,TLy TRx,TRy BRx,BRy BLx,BLy [SCALE]

Corners are normalised (x from the left, y from the top) on the picture resampled to 1920 x 1080. W and H are the
workspace's units; SCALE (default 2) enlarges the result for reading.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

M = 40


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def rectify(src, out, w, h, corners, scale=2.0, rulers=True):
    with tempfile.TemporaryDirectory() as td:
        big = Path(td) / 'big.png'
        Image.open(src).convert('RGB').resize((1920, 1080), Image.LANCZOS).save(big)
        sw, sh = round(w * scale), round(h * scale)
        targets = [(0, 0), (sw, 0), (sw, sh), (0, sh)]
        pairs = []
        for (x, y), (u, v) in zip(corners, targets):
            pairs.append('%.3f,%.3f %.3f,%.3f' % (x * 1920, y * 1080, u, v))
        flat = Path(td) / 'flat.png'
        subprocess.run(['magick', str(big), '-virtual-pixel', 'black', '-define',
                        'distort:viewport=%dx%d+0+0' % (sw, sh), '-filter', 'Lanczos', '-distort', 'Perspective',
                        '  '.join(pairs), '+repage', str(flat)], check=True)
        im = Image.open(flat).convert('RGB')
    if not rulers:
        im.save(out)
        return im.size
    canvas = Image.new('RGB', (im.width + M, im.height + M), (10, 10, 10))
    canvas.paste(im, (M, M))
    d = ImageDraw.Draw(canvas, 'RGBA')
    f = font(12)
    for u in range(0, int(w) + 1, 10):
        px = M + u * scale
        big_tick = u % 50 == 0
        d.line([(px, M - (14 if big_tick else 6)), (px, M)], fill=(255, 255, 255), width=1)
        if big_tick:
            d.text((px - 10, 2), str(u), fill=(255, 220, 0), font=f)
            d.line([(px, M), (px, canvas.height)], fill=(255, 0, 255, 70), width=1)
    for v in range(0, int(h) + 1, 10):
        py = M + v * scale
        big_tick = v % 50 == 0
        d.line([(M - (14 if big_tick else 6), py), (M, py)], fill=(255, 255, 255), width=1)
        if big_tick:
            d.text((2, py - 7), str(v), fill=(255, 220, 0), font=f)
            d.line([(M, py), (canvas.width, py)], fill=(255, 0, 255, 70), width=1)
    canvas.save(out)
    return canvas.size


if __name__ == '__main__':
    a = [v for v in sys.argv[1:] if v != '--plain']
    plain = '--plain' in sys.argv
    w, h = float(a[2]), float(a[3])
    corners = [tuple(map(float, c.split(','))) for c in a[4:8]]
    scale = float(a[8]) if len(a) > 8 else 2.0
    print(rectify(a[0], a[1], w, h, corners, scale, rulers=not plain))
