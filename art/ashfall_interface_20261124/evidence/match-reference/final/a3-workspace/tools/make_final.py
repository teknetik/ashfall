"""Final frames of the workspace pass (task workspace, 25 Nov 2026).

  uv run --offline --with pillow python make_final.py PAGES_RUN INVENTORY_RUN

Copies the chosen captures (with their layout and anchor json) into ../captures, rectifies every one into ../rect at
1.5 pixels per panel unit (the anchor json's corners, ImageMagick perspective, as final/pages/tools/rectify.py), writes
the day and night side-by-sides of the Items page with concept 1 (review-2's rectify_review.py: concept 1 at its own
aspect, ours at the true 1.544, same panel width) and one labelled contact sheet of every rectified frame.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
REVIEW_TOOL = HERE.parents[2] / 'review-2' / 'workspace' / 'tools' / 'rectify_review.py'
PAGES = ['1300-eq-primary', '1300-eq-secondary-socket', '1300-eq-armour', '1300-eq-armour-chest', '1300-implants-socket',
         '1300-stats', '1300-stats-attributes', '1300-craft', '1300-diagnostics', '2030-eq-armour', '2030-diagnostics',
         '1300-large-eq-armour', '1300-large-eq-secondary', '1300-720-eq-secondary', '1300-720-diagnostics']
ITEMS = ['1300-inv-weapon', '2030-inv-weapon', '1300-inv-consumable', '1300-inv-weapon-more', '1300-large-inv-weapon',
         '1300-720-inv-weapon']
W, H = 870, 563


def rectify(png, corners, out, scale=1.5):
    im = Image.open(png)
    iw, ih = im.size
    w, h = round(W * scale), round(H * scale)
    pts = [(c[0] * iw, (1 - c[1]) * ih) for c in corners]
    pairs = '  '.join('%.3f,%.3f %d,%d' % (x, y, u, v) for (x, y), (u, v) in zip(pts, [(0, 0), (w, 0), (w, h), (0, h)]))
    subprocess.run(['magick', str(png), '-virtual-pixel', 'black', '-define', 'distort:viewport=%dx%d+0+0' % (w, h),
                    '-filter', 'Lanczos', '-distort', 'Perspective', pairs, '+repage', str(out)], check=True)


def main():
    pages_run, items_run = Path(sys.argv[1]), Path(sys.argv[2])
    cap, rect = OUT / 'captures', OUT / 'rect'
    cap.mkdir(exist_ok=True)
    rect.mkdir(exist_ok=True)
    chosen = [(n, pages_run) for n in PAGES] + [(n, items_run) for n in ITEMS]
    done = []
    for n, run in chosen:
        if not (run / (n + '.png')).exists():
            print('missing', n)
            continue
        for suffix in ('.png', '-layout.json', '-anchor.json'):
            if (run / (n + suffix)).exists():
                shutil.copy(run / (n + suffix), cap / (n + suffix))
        corners = json.loads((run / (n + '-anchor.json')).read_text()).get('corners')
        if corners:
            rectify(run / (n + '.png'), corners, rect / ('rect-%s.png' % n))
            done.append(n)
    # the Items page beside concept 1, day and night
    args = ['%s=%s@%s' % (n, items_run / (n + '.png'), items_run / (n + '-anchor.json')) for n in ('1300-inv-weapon', '2030-inv-weapon')
            if (items_run / (n + '.png')).exists()]
    tmp = OUT / 'tmp-pairs'
    subprocess.run(['python', str(REVIEW_TOOL), str(tmp)] + args, check=True)
    for n, name in (('1300-inv-weapon', 'side-by-side-day.png'), ('2030-inv-weapon', 'side-by-side-night.png')):
        if (tmp / ('pair-true-%s.png' % n)).exists():
            shutil.copy(tmp / ('pair-true-%s.png' % n), OUT / name)
    shutil.rmtree(tmp, ignore_errors=True)
    # contact sheet: every rectified frame, three across, labelled
    tw, th, pad, label = 580, 375, 10, 22
    cols = 3
    rows = (len(done) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (tw + pad) + pad, rows * (th + label + pad) + pad), (14, 16, 16))
    d = ImageDraw.Draw(sheet)
    for i, n in enumerate(done):
        im = Image.open(rect / ('rect-%s.png' % n)).convert('RGB').resize((tw, th), Image.LANCZOS)
        x, y = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + label + pad)
        sheet.paste(im, (x, y))
        d.text((x + 4, y + th + 4), n, fill=(220, 230, 230))
    sheet.save(OUT / 'contact.png')
    print('wrote', len(done), 'frames; contact.png, side-by-side-day.png, side-by-side-night.png')


if __name__ == '__main__':
    main()
