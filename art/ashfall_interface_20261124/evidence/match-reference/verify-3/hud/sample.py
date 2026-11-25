"""verify-3 hud: mean colour and luma of small boxes in a frame.

  uv run --with pillow --with numpy python sample.py IMAGE x,y,w,h,label [...]
"""
import sys

import numpy as np
from PIL import Image


def main():
    with Image.open(sys.argv[1]) as img:
        im = np.asarray(img.convert('RGB')).astype(np.float64)
    for spec in sys.argv[2:]:
        p = spec.split(',')
        x, y, w, h = (int(v) for v in p[:4])
        b = im[y:y + h, x:x + w].reshape(-1, 3)
        L = 0.2126 * b[:, 0] + 0.7152 * b[:, 1] + 0.0722 * b[:, 2]
        print('%-28s mean %s  luma mean %.0f  p10 %.0f  p90 %.0f' % (
            ','.join(p[4:]), [int(v) for v in b.mean(0)], L.mean(), np.percentile(L, 10), np.percentile(L, 90)))


if __name__ == '__main__':
    main()
