"""Rectify the Anchor workspace from native frames and concept 1, at true proportions and at concept 1's proportions.

  python3 rectify_review.py OUT_DIR NAME=FRAME.png[@CORNERS.json] [...]

Concept 1: corners from maps/concept-1-spec.md 3.1 (normalised, y from the top), rectified to 1000 x 759 (its own
aspect, 1.318). Ours: 870 x 563 units (SHOT-v2 4), rectified to 1000 x 647 (true aspect 1.544) and to 1000 x 759
(concept's aspect, for fraction comparisons). Corners: the anchor json (viewport x, y up) or the final shot quad.
Writes OUT_DIR/rect-concept1.png, rect-NAME.png, rect759-NAME.png, pair-true-NAME.png.
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[5]  # art/ashfall_interface_20261124
CONCEPT = ROOT / 'concepts' / 'concept-1-first-person-anchor.png'
C1 = [(0.5156, 0.1126), (0.9575, 0.0983), (0.9121, 0.6993), (0.4659, 0.6642)]
# Final shot quad (shot5 / inv4b, 1080p px): TL, TR, BR, BL (virtual)
OURS = [(913 / 1920, 140 / 1080), (1765 / 1920, 110 / 1080), (1766 / 1920, 674 / 1080), (899 / 1920, 645 / 1080)]


def font(size):
    for p in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf', '/usr/share/fonts/noto/NotoSans-Regular.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def rectify(src, corners, w, h, out):
    im = Image.open(src)
    sw, sh = im.size
    pts = [(x * sw, y * sh) for x, y in corners]
    targets = [(0, 0), (w, 0), (w, h), (0, h)]
    pairs = '  '.join('%.3f,%.3f %d,%d' % (x, y, u, v) for (x, y), (u, v) in zip(pts, targets))
    subprocess.run(['magick', str(src), '-virtual-pixel', 'black', '-define', 'distort:viewport=%dx%d+0+0' % (w, h),
                    '-filter', 'Lanczos', '-distort', 'Perspective', pairs, '+repage', str(out)], check=True)
    return Image.open(out).convert('RGB')


def grid(im, label):
    m = 30
    c = Image.new('RGB', (im.width + m, im.height + m), (12, 12, 12))
    c.paste(im, (m, m))
    d = ImageDraw.Draw(c, 'RGBA')
    f = font(12)
    for i in range(11):
        x = m + i * im.width / 10
        y = m + i * im.height / 10
        if y <= c.height:
            d.line([(m, y), (c.width, y)], fill=(255, 0, 255, 55))
            d.text((1, y - 7), '%.1f' % (i / 10), fill=(255, 220, 0), font=f)
        d.line([(x, m), (x, c.height)], fill=(255, 0, 255, 55))
        d.text((x - 8, 12), '%.1f' % (i / 10), fill=(255, 220, 0), font=f)
    d.text((m + 4, 0), label, fill=(255, 255, 255), font=f)
    return c


def corners_from(js):
    a = json.loads(Path(js).read_text())
    return [(c[0], 1 - c[1]) for c in a['corners']]


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    concept = rectify(CONCEPT, C1, 1000, 759, out / 'rect-concept1.png')
    for arg in sys.argv[2:]:
        name, spec = arg.split('=', 1)
        src, _, cj = spec.partition('@')
        corners = corners_from(cj) if cj else OURS
        ours = rectify(Path(src), corners, 1000, 647, out / ('rect-%s.png' % name))
        rectify(Path(src), corners, 1000, 759, out / ('rect759-%s.png' % name))
        a = grid(concept, 'concept 1 workspace, rectified at its own aspect 1.318 (1000 x 759)')
        b = grid(ours, 'ours %s, rectified at true aspect 1.544 (870 x 563 units -> 1000 x 647)' % name)
        pair = Image.new('RGB', (a.width + b.width + 16, max(a.height, b.height)), (0, 0, 0))
        pair.paste(a, (0, 0))
        pair.paste(b, (a.width + 16, 0))
        pair.save(out / ('pair-true-%s.png' % name))
        print('wrote', name)


if __name__ == '__main__':
    main()
