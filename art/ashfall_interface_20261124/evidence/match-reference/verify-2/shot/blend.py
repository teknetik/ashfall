"""50 % blend and an outline overlay of a game frame over concept 3 at 1920 x 1080.

Usage: blend.py FRAME.png C3.png COVER_ARM.png OUT_PREFIX
OUT_PREFIX-blend.png: 50 % blend, whole frame, halved.
OUT_PREFIX-outline.png: concept 3 with the game arm mask's outline in magenta and the game workspace corners in cyan
(from nothing: corners are drawn from the frame's own bright outline is not attempted; only the arm).
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

frame = Image.open(sys.argv[1]).convert("RGB")
c3 = Image.open(sys.argv[2]).convert("RGB").resize(frame.size, Image.LANCZOS)
cov = np.asarray(Image.open(sys.argv[3]).convert("RGB")).astype(int)
out = sys.argv[4]
b = Image.blend(frame, c3, 0.5)
b.resize((frame.width // 2, frame.height // 2), Image.LANCZOS).save(out + "-blend.png")
m = (cov[..., 0] > 200) & (cov[..., 2] > 200) & (cov[..., 1] < 60)
mi = Image.fromarray((m * 255).astype(np.uint8))
edge = np.asarray(mi.filter(ImageFilter.FIND_EDGES)) > 0
edge = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
c = np.asarray(c3).copy()
c[edge] = (255, 0, 255)
Image.fromarray(c).resize((frame.width // 2, frame.height // 2), Image.LANCZOS).save(out + "-outline.png")
print("done")
