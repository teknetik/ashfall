"""Where two pictures differ: a mask of pixels whose colour differs by more than a threshold, its bounding boxes per
region, and a picture with the difference painted red over the first picture.

  python3 diff.py A.png B.png OUT.png [THRESHOLD]

Both are resampled to 1920 x 1080 first. Prints the bounding box of the difference (normalised, y from the top) and
the share of the frame that differs.
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage


def load(p):
    return np.asarray(Image.open(p).convert('RGB').resize((1920, 1080), Image.LANCZOS)).astype(np.int16)


a, b = load(sys.argv[1]), load(sys.argv[2])
thr = int(sys.argv[4]) if len(sys.argv) > 4 else 40
d = np.abs(a - b).sum(axis=2)
mask = d > thr
mask = ndimage.binary_opening(mask, iterations=1)
lab, n = ndimage.label(ndimage.binary_dilation(mask, iterations=6))
print('share differing %.4f' % mask.mean())
boxes = ndimage.find_objects(lab)
big = []
for i, sl in enumerate(boxes):
    area = int((lab[sl] == i + 1).sum())
    if area < 400:
        continue
    y0, y1 = sl[0].start / 1080, sl[0].stop / 1080
    x0, x1 = sl[1].start / 1920, sl[1].stop / 1920
    big.append((area, x0, y0, x1, y1))
big.sort(reverse=True)
for area, x0, y0, x1, y1 in big[:20]:
    print('region area %7d px  x %.3f..%.3f  y %.3f..%.3f' % (area, x0, x1, y0, y1))
out = a.copy()
out[mask] = (out[mask] * 0.3 + np.array([255, 0, 0]) * 0.7).astype(np.int16)
Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(sys.argv[3])
