"""Darkening of each HUD backing over sand: luma inside a glyph-free patch vs bare sand just outside.

usage: python fills.py IMG
Patches are hand-picked for the 1300-03 first-person frame (bright sand everywhere in the lower half).
"""
import sys
import numpy as np
from PIL import Image

im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float64)
L = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]

def m(x, y, w, h):
    return L[y:y + h, x:x + w].mean()

pairs = {
    # name: (inside patch, outside patch)
    "vitals block (right part)": ((380, 505, 90, 12), (380, 540, 90, 12)),
    "mission block (lower)": ((250, 372, 120, 14), (420, 372, 60, 14)),
    "level plate": ((120, 1040, 200, 8), (120, 1062, 200, 8)),
    "needs plate": ((1560, 1040, 160, 6), (1480, 870, 80, 12)),
    "hotbar cell 6": ((995, 1005, 40, 30), (995, 950, 40, 20)),
    "key hints (none)": ((1650, 880, 40, 8), (1650, 850, 40, 8)),
}
for k, (a, b) in pairs.items():
    i, o = m(*a), m(*b)
    print(f"{k:28s} inside {i:6.1f}  outside {o:6.1f}  darkening {100 * (1 - i / o):5.1f} %")
