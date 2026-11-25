"""How different are concept 3 and concept 4 outside the workspace? Mean absolute difference per band of rows, and the
share of pixels that differ by more than 24 grey levels, on the original 1672 x 941 files (no resampling)."""
import numpy as np
from PIL import Image
from common import SRC

a = np.asarray(Image.open(SRC['c3']).convert('L')).astype(np.int16)
b = np.asarray(Image.open(SRC['c4']).convert('L')).astype(np.int16)
d = np.abs(a - b)
h = a.shape[0]
for y0 in range(0, h, 47):
    band = d[y0:y0 + 47]
    print(f'rows {y0:4d}-{y0 + 46:4d}  mean {band.mean():6.2f}  >24: {(band > 24).mean() * 100:5.1f} %')
# lower region without the workspace: below the workspace's lowest point (c3 BR at 0.61 of the height, c4 0.58)
low = d[int(0.64 * h):]
print('below 0.64 of the height: mean', round(float(low.mean()), 2), ' >24:', round(float((low > 24).mean() * 100), 2), '%')
arm = d[int(0.70 * h):, : int(0.80 * a.shape[1])]
print('arm and device region (y > 0.70, x < 0.80): mean', round(float(arm.mean()), 2), ' >24:',
      round(float((arm > 24).mean() * 100), 2), '%')
