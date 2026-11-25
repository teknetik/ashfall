"""Stack board-and-game pairs (pairs.py) into one sheet per application.

  python3 sheets.py PAIRS_DIR OUT.png TITLE NAME [NAME ...]

Each NAME is a pair-NAME.png in PAIRS_DIR; pairs are stacked top to bottom under a title band, at most 1800 wide."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def font(size):
    for f in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main():
    pairs, out, title, names = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4:]
    ims = []
    for n in names:
        p = pairs / ('pair-%s.png' % n)
        if p.exists():
            im = Image.open(p).convert('RGB')
            if im.width > 1800:
                im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
            ims.append(im)
        else:
            print('missing', p)
    w = max(i.width for i in ims)
    h = 44 + sum(i.height + 10 for i in ims)
    sheet = Image.new('RGB', (w, h), (8, 8, 8))
    ImageDraw.Draw(sheet).text((10, 10), title, fill=(235, 235, 235), font=font(22))
    y = 44
    for i in ims:
        sheet.paste(i, (0, y))
        y += i.height + 10
    sheet.save(out)
    print('wrote', out, sheet.size)


if __name__ == '__main__':
    main()
