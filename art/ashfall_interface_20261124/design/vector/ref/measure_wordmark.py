"""Measure the concept-1 wordmark: letter extents, stroke weights, slopes.

Run from design/vector:  uv run --with pillow --with numpy python ref/measure_wordmark.py
Prints measurements in source pixels (concept 1 is 1672 x 941).
"""
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../../concepts/concept-1-first-person-anchor.png"

X0, Y0, W, H = 82, 13, 340, 48
im = Image.open(SRC).convert("RGB").crop((X0, Y0, X0 + W, Y0 + H))
a = np.asarray(im).astype(float)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
# letters are near-white/grey; embers are orange (r >> b). Count both as ink for extents.
white = (lum > 120) & (np.abs(r - b) < 60)
orange = (r > 150) & (r - b > 70)
ink = white | orange

np.set_printoptions(linewidth=250)


def runs(mask1d):
    out, start = [], None
    for i, v in enumerate(mask1d):
        if v and start is None:
            start = i
        if not v and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(mask1d) - 1))
    return out


rows = white.sum(axis=1)
print("row ink counts (white only):")
for y, c in enumerate(rows):
    print(f"  y={y + Y0:3d} {c:4d} " + "#" * (c // 4))

ys = np.where(rows > 20)[0]
top, bot = ys.min(), ys.max()
print(f"cap top y={top + Y0} bottom y={bot + Y0} height={bot - top + 1}")

print("\nper-row runs of ink (white|orange), x in source px:")
for y in range(top - 1, bot + 2):
    rr = runs(ink[y])
    rr = [(s + X0, e + X0) for s, e in rr if e - s >= 1]
    print(f"  y={y + Y0:3d}: " + " ".join(f"{s}-{e}" for s, e in rr))

# sub-pixel edges on selected rows using luminance crossing at 50 % between bg and fg
print("\nsub-pixel edge crossings (lum = 128) on rows:")
for y in range(top, bot + 1, 3):
    line = lum[y]
    xs = []
    for x in range(1, W):
        p, q = line[x - 1], line[x]
        if (p - 128) * (q - 128) < 0:
            t = (128 - p) / (q - p)
            xs.append(round(X0 + x - 1 + t, 1))
    print(f"  y={y + Y0:3d}: {xs}")

# save a threshold image for visual check
out = np.zeros((H, W, 3), dtype=np.uint8)
out[white] = (255, 255, 255)
out[orange] = (255, 140, 0)
Image.fromarray(out).resize((W * 6, H * 6), Image.NEAREST).save(HERE / "c1_wordmark_mask_x6.png")
print("wrote c1_wordmark_mask_x6.png")
