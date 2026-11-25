"""Add a game-like bloom to review renders (near-white pixels blurred and added back), in place.
Run: uv run --with pillow --with numpy python bloom.py renders/a.png [renders/b.png ...]
Only for review images: it stands in for the bloom the game's camera applies to emissive parts. The threshold (0.88 of
display white) is above the exposure card (about 0.75), so lit matte surfaces do not glow; run it once per render.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

THRESHOLD = 0.88

for path in sys.argv[1:]:
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, np.float32) / 255.0
    lum = a.max(-1, keepdims=True)
    bright = np.clip((lum - THRESHOLD) / (1.0 - THRESHOLD), 0, 1) * a
    b = Image.fromarray((bright * 255).astype(np.uint8))
    g = sum(np.asarray(b.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0 * w
            for r, w in ((4, 0.35), (12, 0.35), (30, 0.3)))
    out = 1 - (1 - a) * (1 - np.clip(g * 0.9, 0, 1))  # screen blend
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(path)
    print("bloom", path)
