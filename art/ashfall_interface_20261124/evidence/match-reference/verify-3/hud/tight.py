"""verify-3 hud: contrast inside a hand-drawn tight box round a word (same rule as contrast3.py).

  uv run --with pillow --with numpy python tight.py IMAGE x,y,w,h,label [x,y,w,h,label ...]
"""
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, __file__.rsplit('/', 1)[0])
from contrast3 import cr, dilate, luma, rel  # noqa: E402


def main():
    with Image.open(sys.argv[1]) as img:
        im = np.asarray(img.convert('RGB')).astype(np.float64)
    for spec in sys.argv[2:]:
        parts = spec.split(',')
        x, y, w, h = (int(v) for v in parts[:4])
        label = ','.join(parts[4:])
        box = im[y:y + h, x:x + w]
        L = luma(box)
        flat = L.reshape(-1)
        ink = max(6, int(flat.size * .10))
        order = np.argsort(flat)
        med = np.median(flat)
        hi = box.reshape(-1, 3)[order[-ink:]].mean(0)
        lo = box.reshape(-1, 3)[order[:ink]].mean(0)
        if luma(hi) - med >= med - luma(lo):
            col, mask = hi, L >= med + .4 * (luma(hi) - med)
        else:
            col, mask = lo, L <= med - .4 * (med - luma(lo))
        mask = dilate(mask, 2)
        g = box[~mask]
        gl = luma(g)
        o = np.argsort(gl)
        p90, p50 = g[o[int(len(gl) * .9)]], g[o[len(gl) // 2]]
        print('%-34s glyph %s  ground p90 %s -> %.2f:1   p50 %s -> %.2f:1  (ground px %d)' % (
            label, [int(v) for v in col], [int(v) for v in p90], cr(rel(col), rel(p90)), [int(v) for v in p50],
            cr(rel(col), rel(p50)), len(gl)))


if __name__ == '__main__':
    main()
