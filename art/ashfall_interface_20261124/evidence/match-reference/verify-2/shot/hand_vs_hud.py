"""Arm mask (flat magenta cover frame) against the HUD's backed groups.

Usage: hand_vs_hud.py COVER.png LAYOUT.json OUT_PREFIX
Prints the magenta colour found, the mask's bbox, and for every visible HUD element with a background (or named in
WATCH) how many arm pixels lie inside its box. Writes OUT_PREFIX-mask.png (mask in white over a dimmed frame).
"""
import json
import sys

import numpy as np
from PIL import Image

WATCH = {"oc-needs-backing", "oc-needs", "hotbar", "oc-level", "level-block", "oc-xp"}

img = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
d = json.load(open(sys.argv[2]))
out = sys.argv[3]
H, W, _ = img.shape
r, g, b = img[..., 0], img[..., 1], img[..., 2]
mask = (r > 200) & (b > 200) & (g < 60)
ys, xs = np.nonzero(mask)
print("frame", W, H, "mask pixels", mask.sum(), "bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max())
# right-most mask pixels (the fingertips) and lowest mask pixels right of x = 0.55 W
right = xs.max()
print("rightmost column", right, "rows", ys[xs == right].min(), ys[xs == right].max())
sel = xs > 0.55 * W
print("lowest pixel right of 0.55 W: y", ys[sel].max(), "at x", xs[sel][ys[sel].argmax()])

root = next(e for e in d["elements"] if e["name"] == "CityPanel")
sx, sy = W / root["bounds"][2], H / root["bounds"][3]
for e in d["elements"]:
    if e.get("panel") == "anchor" or not e.get("visible"):
        continue
    name = e.get("name") or ""
    if not (e.get("hasBackground") or name in WATCH or name.startswith("slot")):
        continue
    bx = e.get("bounds")
    x0, y0 = int(round(bx[0] * sx)), int(round(bx[1] * sy))
    x1, y1 = int(round((bx[0] + bx[2]) * sx)), int(round((bx[1] + bx[3]) * sy))
    if (x1 - x0) * (y1 - y0) > 0.3 * W * H:
        continue
    x0c, y0c, x1c, y1c = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1c <= x0c or y1c <= y0c:
        continue
    n = int(mask[y0c:y1c, x0c:x1c].sum())
    if n:
        print(f"  {name:28} box x {x0}-{x1} y {y0}-{y1}: {n} arm pixels")

vis = (img * 0.35).astype(np.uint8)
vis[mask] = (255, 255, 255)
Image.fromarray(vis).save(out + "-mask.png")
