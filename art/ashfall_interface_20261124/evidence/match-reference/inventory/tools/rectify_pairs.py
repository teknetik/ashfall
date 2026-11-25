"""Rectify the Anchor workspace out of native captures and put it beside concept 1's workspace at the same size.

  python3 rectify_pairs.py RUN_DIR OUT_DIR NAME [NAME ...]

For each NAME, RUN_DIR/NAME.png and RUN_DIR/NAME-anchor.json (written by unity/tools/capture_anchor_inventory_native.py:
the snapshot's anchor.corners, viewport x and y with y up, top-left, top-right, bottom-right, bottom-left) give the
quad; ImageMagick -distort Perspective maps it to 1000 x 759 (concept 1's rectified panel, content/rect-concept1-1000x759.png,
made by the content agent with the same method). Writes OUT_DIR/rect-NAME.png and OUT_DIR/pair-NAME.png (concept left,
ours right, a fraction grid every 0.1 on both).
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CONCEPT = HERE.parents[1] / 'content' / 'rect-concept1-1000x759.png'
W, H = 1000, 759


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def rectify(png, corners, out):
    im = Image.open(png)
    w, h = im.size
    pts = [(c[0] * w, (1 - c[1]) * h) for c in corners]
    targets = [(0, 0), (W, 0), (W, H), (0, H)]
    pairs = '  '.join('%.3f,%.3f %d,%d' % (x, y, u, v) for (x, y), (u, v) in zip(pts, targets))
    subprocess.run(['magick', str(png), '-virtual-pixel', 'black', '-define', 'distort:viewport=%dx%d+0+0' % (W, H),
                    '-filter', 'Lanczos', '-distort', 'Perspective', pairs, '+repage', str(out)], check=True)


def grid(im, label):
    m = 34
    c = Image.new('RGB', (im.width + m, im.height + m), (12, 12, 12))
    c.paste(im.convert('RGB'), (m, m))
    d = ImageDraw.Draw(c, 'RGBA')
    f = font(13)
    for i in range(11):
        x = m + i * im.width / 10
        y = m + i * im.height / 10
        d.line([(x, m), (x, c.height)], fill=(255, 0, 255, 60))
        d.line([(m, y), (c.width, y)], fill=(255, 0, 255, 60))
        d.text((x - 8, 14), '%.1f' % (i / 10), fill=(255, 220, 0), font=f)
        d.text((2, y - 7), '%.1f' % (i / 10), fill=(255, 220, 0), font=f)
    d.text((m + 4, 0), label, fill=(255, 255, 255), font=f)
    return c


def main():
    run, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    concept = grid(Image.open(CONCEPT).resize((W, H)), 'concept 1 workspace, rectified (u, v)')
    for name in sys.argv[3:]:
        a = json.loads((run / (name + '-anchor.json')).read_text())
        corners = a.get('corners')
        if not corners:
            print('no corners', name)
            continue
        rect = out / ('rect-%s.png' % name)
        rectify(run / (name + '.png'), corners, rect)
        ours = grid(Image.open(rect), 'ours %s, rectified; panel %s' % (name, a.get('panelSize')))
        pair = Image.new('RGB', (concept.width + ours.width + 20, max(concept.height, ours.height)), (0, 0, 0))
        pair.paste(concept, (0, 0))
        pair.paste(ours, (concept.width + 20, 0))
        pair.save(out / ('pair-%s.png' % name))
        print('wrote', out / ('pair-%s.png' % name))


if __name__ == '__main__':
    main()
