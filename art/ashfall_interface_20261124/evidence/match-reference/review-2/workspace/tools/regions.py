"""Region-by-region crops: concept 1 (rectified 1000 x 759) beside ours (rectified at true aspect, 1000 x 647), both at the
same scale per panel width (1 W = 1000 px), enlarged.

  python3 regions.py RECT_DIR OURS_NAME [SCALE]
Writes RECT_DIR/../regions/<OURS_NAME>/<region>.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# name: (concept u0, v0, u1, v1), (ours u0, v0, u1, v1)
REGIONS = {
    '01-header': ((0.0, 0.0, 1.0, 0.078), (0.0, 0.0, 1.0, 0.075)),
    '02-bar': ((0.03, 0.068, 1.0, 0.19), (0.01, 0.066, 1.0, 0.18)),
    '03-figure': ((0.02, 0.19, 0.42, 0.91), (0.0, 0.19, 0.39, 0.935)),
    '04-pack-header-tools': ((0.42, 0.195, 0.99, 0.28), (0.385, 0.195, 0.99, 0.32)),
    '05-grid': ((0.42, 0.265, 0.99, 0.64), (0.385, 0.31, 0.99, 0.63)),
    '06-card': ((0.42, 0.625, 0.99, 0.945), (0.385, 0.62, 0.99, 0.935)),
    '07-footer': ((0.33, 0.925, 1.0, 1.0), (0.33, 0.915, 1.0, 1.0)),
    '08-strip-vs-floor': ((0.02, 0.70, 0.42, 0.92), (0.0, 0.76, 0.39, 0.935)),
    '09-worn-left': ((0.02, 0.2, 0.16, 0.75), (0.0, 0.2, 0.09, 0.9)),
    '10-worn-right': ((0.28, 0.2, 0.42, 0.75), (0.3, 0.2, 0.39, 0.9)),
}


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def crop(im, box):
    u0, v0, u1, v1 = box
    return im.crop((round(u0 * im.width), round(v0 * im.height), round(u1 * im.width), round(v1 * im.height)))


def main():
    rect = Path(sys.argv[1])
    name = sys.argv[2]
    scale = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
    out = rect.parent / 'regions' / name
    out.mkdir(parents=True, exist_ok=True)
    concept = Image.open(rect / 'rect-concept1.png').convert('RGB')
    ours = Image.open(rect / ('rect-%s.png' % name)).convert('RGB')
    f = font(16)
    for region, (cb, ob) in REGIONS.items():
        a = crop(concept, cb)
        b = crop(ours, ob)
        a = a.resize((round(a.width * scale), round(a.height * scale)), Image.LANCZOS)
        b = b.resize((round(b.width * scale), round(b.height * scale)), Image.LANCZOS)
        vertical = a.width > 900
        if vertical:
            c = Image.new('RGB', (max(a.width, b.width), a.height + b.height + 60), (0, 0, 0))
            c.paste(a, (0, 22))
            c.paste(b, (0, a.height + 60))
            d = ImageDraw.Draw(c)
            d.text((4, 2), 'concept 1  %s' % (cb,), fill=(255, 220, 0), font=f)
            d.text((4, a.height + 38), 'ours %s  %s' % (name, ob), fill=(255, 220, 0), font=f)
        else:
            c = Image.new('RGB', (a.width + b.width + 20, max(a.height, b.height) + 24), (0, 0, 0))
            c.paste(a, (0, 24))
            c.paste(b, (a.width + 20, 24))
            d = ImageDraw.Draw(c)
            d.text((4, 2), 'concept 1', fill=(255, 220, 0), font=f)
            d.text((a.width + 24, 2), 'ours %s' % name, fill=(255, 220, 0), font=f)
        c.save(out / ('%s.png' % region))
    print('wrote', out)


if __name__ == '__main__':
    main()
