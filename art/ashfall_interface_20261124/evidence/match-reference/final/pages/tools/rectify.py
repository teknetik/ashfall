"""Rectify the Anchor workspace out of native captures of the character pages and Diagnostics.

  python3 rectify.py RUN_DIR OUT_DIR [SCALE] [NAME ...]

For each NAME (default: every <name>.png in RUN_DIR that has <name>-anchor.json), the snapshot's anchor.corners
(viewport x, y with y up: top-left, top-right, bottom-right, bottom-left) map the quad to 870 x 563 panel units times
SCALE (default 1.5) with ImageMagick -distort Perspective. Writes OUT_DIR/rect-NAME.png. With PAIR=1 also writes
OUT_DIR/pair-NAME.png: concept 1's rectified workspace (left) beside ours at the same height.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CONCEPT = HERE.parents[2] / 'content' / 'rect-concept1-1000x759.png'


def rectify(png, corners, out, w, h):
    im = Image.open(png)
    iw, ih = im.size
    pts = [(c[0] * iw, (1 - c[1]) * ih) for c in corners]
    targets = [(0, 0), (w, 0), (w, h), (0, h)]
    pairs = '  '.join('%.3f,%.3f %d,%d' % (x, y, u, v) for (x, y), (u, v) in zip(pts, targets))
    subprocess.run(['magick', str(png), '-virtual-pixel', 'black', '-define', 'distort:viewport=%dx%d+0+0' % (w, h),
                    '-filter', 'Lanczos', '-distort', 'Perspective', pairs, '+repage', str(out)], check=True)


def pair(rect, out):
    ours = Image.open(rect).convert('RGB')
    concept = Image.open(CONCEPT).convert('RGB').resize((round(1000 * ours.height / 759), ours.height))
    c = Image.new('RGB', (concept.width + ours.width + 12, ours.height), (12, 12, 12))
    c.paste(concept, (0, 0))
    c.paste(ours, (concept.width + 12, 0))
    c.save(out)


def main():
    run, out = Path(sys.argv[1]), Path(sys.argv[2])
    scale = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
    names = sys.argv[4:] or sorted(p.name[:-len('-anchor.json')] for p in run.glob('*-anchor.json'))
    out.mkdir(parents=True, exist_ok=True)
    w, h = round(870 * scale), round(563 * scale)
    for n in names:
        meta = json.loads((run / (n + '-anchor.json')).read_text())
        if not meta.get('corners') or not (run / (n + '.png')).exists():
            print('skip', n)
            continue
        r = out / ('rect-%s.png' % n)
        rectify(run / (n + '.png'), meta['corners'], r, w, h)
        if os.environ.get('PAIR') == '1':
            pair(r, out / ('pair-%s.png' % n))
        print('wrote', r)


if __name__ == '__main__':
    main()
