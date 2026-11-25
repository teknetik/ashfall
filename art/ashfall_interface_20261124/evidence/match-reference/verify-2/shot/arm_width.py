"""Vertical extent of the arm mask at chosen columns, and where it enters the frame.

Usage: arm_width.py COVER_ARM.png x1,x2,...
"""
import sys

import numpy as np
from PIL import Image

cov = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
m = (cov[..., 0] > 200) & (cov[..., 2] > 200) & (cov[..., 1] < 60)
H, W = m.shape
for x in (int(v) for v in sys.argv[2].split(",")):
    ys = np.nonzero(m[:, x])[0]
    if len(ys):
        print(f"x {x}: y {ys.min()}-{ys.max()} extent {ys.max() - ys.min() + 1} (touches bottom: {ys.max() == H - 1})")
left = np.nonzero(m[:, 0])[0]
print("left edge rows:", (left.min(), left.max()) if len(left) else None)
bottom = np.nonzero(m[H - 1, :])[0]
print("bottom edge cols:", (bottom.min(), bottom.max()) if len(bottom) else None)
print("arm share of frame:", round(m.mean(), 4))
