"""Round 3 (CHANGES-3.md item 4): where the first KeyCap of the bottom hint row sits, measured on the rendered pictures
and on the accepted start menu's board (menu/board.png), so the rows can be compared pixel for pixel.

For each picture: the region x 126-172, y 960-1070 (the first cap, Tab or Enter, at left 128); rows whose brightest
pixel passes a luminance threshold are the cap's outline and glyph; the first and last such rows are its top and
bottom edge. Prints top, bottom, height and centre.
Run: python3 -I hintrow.py IMAGE ...
"""
import subprocess
import sys

import numpy as np


def read(path):
    out = subprocess.run(['magick', path, '-crop', '46x110+126+960', '+repage', '-colorspace', 'gray', '-depth', '8', 'gray:-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(110, 46).astype(float)


def main():
    for path in sys.argv[1:]:
        g = read(path)
        rows = np.where(g.max(axis=1) > 120)[0]
        if rows.size == 0:
            print(f'{path}: no cap found')
            continue
        top, bottom = 960 + rows[0], 960 + rows[-1]
        print(f'{path.split("/")[-1]:40s} cap rows {top}-{bottom}  height {bottom - top + 1}  centre {(top + bottom + 1) / 2:.1f}')


if __name__ == '__main__':
    main()
