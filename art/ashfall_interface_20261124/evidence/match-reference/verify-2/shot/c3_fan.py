"""Mean colour of concept 3's fan and of a game frame's fan in the same bands (1920 x 1080 scale).

Usage: c3_fan.py C3.png FRAME_DAY.png FRAME_NIGHT.png
Bands: 15 px tall above y = 700 (c3) / 708 (game), x within +-45 px of the fan's middle (c3 x 1000, game x 1005).
"""
import sys

import numpy as np
from PIL import Image

c3 = np.asarray(Image.open(sys.argv[1]).convert("RGB").resize((1920, 1080), Image.LANCZOS)).astype(float)
day = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(float)
night = np.asarray(Image.open(sys.argv[3]).convert("RGB")).astype(float)
for name, im, ly, lx in (("c3", c3, 694, 1000), ("day", day, 708, 1005), ("night", night, 708, 1005)):
    rows = []
    for k in range(5):
        y1 = ly - 15 * k
        a = im[y1 - 15:y1, lx - 45:lx + 45].reshape(-1, 3).mean(0)
        rows.append(f"b{k} {a.round(0).astype(int).tolist()} G-R {a[1] - a[0]:+.0f}")
    print(name, " | ".join(rows))
