"""Collect the final evidence for the character pages and Diagnostics.

  python3 make_final.py RUN_DIR OUT_DIR NAME [NAME ...]

Copies RUN_DIR/NAME.png (whole game frames) to OUT_DIR/captures/, rectifies each one's workspace (rectify.py, 1.5 pixels
per panel unit) into a scratch folder that is removed afterwards, and writes OUT_DIR/contact.png: the rectified
workspaces in a grid of three, each labelled with its capture name (ImageMagick montage).
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rectify  # noqa: E402


def main():
    run, out = Path(sys.argv[1]), Path(sys.argv[2])
    names = sys.argv[3:]
    caps = out / 'captures'
    rect = out / 'rectified'
    caps.mkdir(parents=True, exist_ok=True)
    rect.mkdir(parents=True, exist_ok=True)
    tiles = []
    for n in names:
        src = run / (n + '.png')
        if not src.exists():
            print('missing', n)
            continue
        shutil.copyfile(src, caps / (n + '.png'))
        meta = __import__('json').loads((run / (n + '-anchor.json')).read_text())
        r = rect / ('rect-%s.png' % n)
        rectify.rectify(src, meta['corners'], r, 1305, 845)
        tiles.append((n, r))
    args = ['magick', 'montage']
    for n, r in tiles:
        args += ['-label', n, str(r)]
    args += ['-tile', '3x', '-geometry', '652x422+6+6', '-background', '#111111', '-fill', '#e0e0e0', '-pointsize', '16',
             str(out / 'contact.png')]
    subprocess.run(args, check=True)
    shutil.rmtree(rect)  # the contact sheet carries them; the folder keeps whole frames only
    print('contact', out / 'contact.png', len(tiles), 'frames')


if __name__ == '__main__':
    main()
