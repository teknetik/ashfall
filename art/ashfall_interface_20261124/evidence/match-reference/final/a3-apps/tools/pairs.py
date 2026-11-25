"""Rectify the Anchor workspace out of native captures of the Map, Journal and Assistant and put each beside its board.

  python3 pairs.py RUN_DIR OUT_DIR [NAME=BOARD ...]

For each NAME (a capture in RUN_DIR with NAME-anchor.json) the workspace quad is rectified to 870 x 563 panel units x 1.5
(ImageMagick -distort Perspective, the pages task's rectify.py), then written beside the board picture
boards/apps/png/BOARD.png scaled to the same height: OUT_DIR/pair-NAME.png (board left, ours right, labelled).
Full-screen captures (the first start) are paired as they are, at 1920 x 1080 scaled to 960 wide.
One picture at a time (memory)."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[6]
sys.path.insert(0, str(HERE.parents[1] / 'pages' / 'tools'))
import rectify as R  # noqa: E402

BOARDS = ROOT / 'art/ashfall_interface_20261124/boards/apps/png'


def font(size):
    for f in ('/usr/share/fonts/TTF/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def band(w, text):
    im = Image.new('RGB', (w, 30), (14, 14, 14))
    ImageDraw.Draw(im).text((8, 6), text, fill=(230, 230, 230), font=font(16))
    return im


def pair(left, right, out, ltext, rtext):
    h = max(left.height, right.height)
    left = left.resize((round(left.width * h / left.height), h))
    right = right.resize((round(right.width * h / right.height), h))
    c = Image.new('RGB', (left.width + right.width + 12, h + 30), (8, 8, 8))
    c.paste(band(left.width, ltext), (0, 0))
    c.paste(band(right.width, rtext), (left.width + 12, 0))
    c.paste(left, (0, 30))
    c.paste(right, (left.width + 12, 30))
    c.save(out)
    return out


def main():
    run, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for arg in sys.argv[3:]:
        name, board = arg.split('=', 1)
        png = run / (name + '.png')
        if not png.exists():
            print('missing', png)
            continue
        meta_path = run / (name + '-anchor.json')
        b = Image.open(BOARDS / (board + '.png')).convert('RGB')
        if meta_path.exists() and (json.loads(meta_path.read_text()).get('corners')):
            rect = out / ('rect-%s.png' % name)
            R.rectify(png, json.loads(meta_path.read_text())['corners'], rect, 1305, 845)
            ours = Image.open(rect).convert('RGB')
            ours = ours.resize((870, 563), Image.LANCZOS)
            b = b.resize((870, 563))
        else:
            ours = Image.open(png).convert('RGB').resize((960, 540), Image.LANCZOS)
            b = b.resize((960, 540))
        print('wrote', pair(b, ours, out / ('pair-%s.png' % name), 'board ' + board, 'game ' + name))


if __name__ == '__main__':
    main()
