"""Rectify Anchor workspaces out of native frames (verify-2, workspace lens).

  python3 rect.py OUT_DIR SCALE FRAME.png [...]

Each FRAME.png needs FRAME-anchor.json beside it (corners, viewport x and y-up). Output: OUT_DIR/r-NAME.png at
870*SCALE x 563*SCALE (true aspect). Also writes OUT_DIR/r-concept1.png: concept 1's workspace from the spec's 3.1
corners at the same width and its own aspect (1.318).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]  # art/ashfall_interface_20261124
CONCEPT = ROOT / 'concepts' / 'concept-1-first-person-anchor.png'
C1 = [(0.5156, 0.1126), (0.9575, 0.0983), (0.9121, 0.6993), (0.4659, 0.6642)]
PW, PH = 870.0, 563.0


def size(path):
    out = subprocess.run(['magick', 'identify', '-format', '%w %h', str(path)], capture_output=True, text=True, check=True)
    w, h = out.stdout.split()
    return int(w), int(h)


def rectify(src, corners, w, h, out):
    sw, sh = size(src)
    pts = [(x * sw, y * sh) for x, y in corners]
    targets = [(0, 0), (w, 0), (w, h), (0, h)]
    pairs = '  '.join('%.3f,%.3f %d,%d' % (x, y, u, v) for (x, y), (u, v) in zip(pts, targets))
    subprocess.run(['magick', str(src), '-virtual-pixel', 'black', '-define', 'distort:viewport=%dx%d+0+0' % (w, h),
                    '-filter', 'Lanczos', '-distort', 'Perspective', pairs, '+repage', str(out)], check=True)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    s = float(sys.argv[2])
    w, h = int(round(PW * s)), int(round(PH * s))
    rectify(CONCEPT, C1, w, int(round(w / 1.318)), out / 'r-concept1.png')
    for f in sys.argv[3:]:
        f = Path(f)
        js = f.with_name(f.stem + '-anchor.json')
        a = json.loads(js.read_text())
        corners = [(c[0], 1 - c[1]) for c in a['corners']]
        rectify(f, corners, w, h, out / ('r-%s.png' % f.stem))
        print('wrote', f.stem)


if __name__ == '__main__':
    main()
