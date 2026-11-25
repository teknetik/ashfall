"""Labelled side-by-side sheets at one scale (task a3-shot, 25 Nov 2026).

Usage: sheet.py OUT.png SCALE [--crop x0,y0,x1,y1] [--title TEXT] IMAGE=LABEL [IMAGE=LABEL ...]
Every image is first brought to 1920 x 1080 (concept 3 is 1672 x 941 and is resized, as SHOT-v2 does), then cropped to
the box (1080p pixels; default the whole frame), then scaled by SCALE (Lanczos below 1, nearest above). Panels are laid
out left to right with their label above each.
"""
import sys

from PIL import Image, ImageDraw, ImageFont


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main(argv):
    out, scale = argv[0], float(argv[1])
    crop = None
    title = None
    items = []
    i = 2
    while i < len(argv):
        a = argv[i]
        if a == '--crop':
            crop = tuple(int(v) for v in argv[i + 1].split(','))
            i += 2
            continue
        if a == '--title':
            title = argv[i + 1]
            i += 2
            continue
        path, _, label = a.partition('=')
        items.append((path, label or path.rsplit('/', 1)[-1]))
        i += 1
    panels = []
    for path, label in items:
        im = Image.open(path).convert('RGB')
        if im.size != (1920, 1080):
            im = im.resize((1920, 1080), Image.LANCZOS)
        if crop:
            im = im.crop(crop)
        w, h = int(im.width * scale), int(im.height * scale)
        im = im.resize((w, h), Image.LANCZOS if scale < 1 else Image.NEAREST)
        panels.append((im, label))
    pad, head = 10, 30
    top = 34 if title else 0
    W = sum(p.width for p, _ in panels) + pad * (len(panels) + 1)
    H = max(p.height for p, _ in panels) + head + pad + top
    sheet = Image.new('RGB', (W, H), (18, 18, 20))
    d = ImageDraw.Draw(sheet)
    f = font(18)
    if title:
        d.text((pad, 8), title, fill=(255, 255, 255), font=font(20))
    x = pad
    for im, label in panels:
        d.text((x, top + 6), label, fill=(235, 235, 235), font=f)
        sheet.paste(im, (x, top + head))
        x += im.width + pad
    sheet.save(out)
    print(out, sheet.size)


if __name__ == '__main__':
    main(sys.argv[1:])
