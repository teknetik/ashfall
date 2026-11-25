"""Crop regions out of rectified frames (panel units, 870 x 563) and enlarge them.

  python3 crop.py OUT_DIR SCALE ENLARGE NAME:FRAME.png:x0:y0:x1:y1 [...]

FRAME is a rectified image at SCALE pixels per panel unit; x0..y1 are panel units. ENLARGE is the enlargement factor
(point sampling, so pixels stay honest).
"""
import subprocess
import sys
from pathlib import Path


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    s = float(sys.argv[2])
    k = float(sys.argv[3])
    for arg in sys.argv[4:]:
        name, frame, x0, y0, x1, y1 = arg.rsplit(':', 5)
        x0, y0, x1, y1 = (float(v) for v in (x0, y0, x1, y1))
        geo = '%dx%d+%d+%d' % (round((x1 - x0) * s), round((y1 - y0) * s), round(x0 * s), round(y0 * s))
        subprocess.run(['magick', frame, '-crop', geo, '+repage', '-filter', 'point', '-resize', '%d%%' % round(k * 100),
                        str(out / (name + '.png'))], check=True)
        print('wrote', name, geo)


if __name__ == '__main__':
    main()
