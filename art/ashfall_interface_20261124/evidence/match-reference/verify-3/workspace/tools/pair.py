"""Two crops side by side at the same pixel scale (both rectified pictures are 1305 px wide, so a crop keeps its
scale); each crop is enlarged by K. One picture at a time through ImageMagick.

  python3 pair.py OUT.png K LEFT.png:x0:y0:x1:y1 RIGHT.png:x0:y0:x1:y1   (pixels of each picture)
"""
import subprocess
import sys
from pathlib import Path


def crop(spec, k, out):
    path, x0, y0, x1, y1 = spec.rsplit(':', 4)
    x0, y0, x1, y1 = (int(float(v)) for v in (x0, y0, x1, y1))
    subprocess.run(['magick', path, '-crop', '%dx%d+%d+%d' % (x1 - x0, y1 - y0, x0, y0), '+repage',
                    '-resize', '%d%%' % round(k * 100), out], check=True)


def main():
    out, k = Path(sys.argv[1]), float(sys.argv[2])
    a, b = out.with_suffix('.a.png'), out.with_suffix('.b.png')
    crop(sys.argv[3], k, str(a))
    crop(sys.argv[4], k, str(b))
    subprocess.run(['magick', str(a), '(', str(b), '-background', '#080808', '-gravity', 'west', '-splice', '12x0', ')',
                    '-background', '#080808', '+append', str(out)], check=True)
    a.unlink()
    b.unlink()
    print('wrote', out)


if __name__ == '__main__':
    main()
