"""Prepare the shipping key art: centre-crop to exactly 16:9, scale to 2560 x 1440 with Lanczos, a light unsharp mask
to restore edge contrast lost in the upscale, and save as PNG (sRGB, no alpha).

Usage: uv run --with pillow python prepare_art.py SOURCE.png [OUT.png]
Default OUT is ../keyart-2560.png. Also writes a 100 % crop ../check/keyart-detail-100.png (a 960 x 540 window right
of centre) for looking at it at full size.
"""
import sys
from pathlib import Path
from PIL import Image, ImageFilter

MENU = Path(__file__).resolve().parent.parent
src = Path(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else MENU / "keyart-2560.png"

img = Image.open(src).convert("RGB")
w, h = img.size
target = 16 / 9
if w / h > target:  # too wide: trim the sides
    nw = round(h * target)
    x0 = (w - nw) // 2
    img = img.crop((x0, 0, x0 + nw, h))
else:  # too tall: trim top and bottom equally
    nh = round(w / target)
    y0 = (h - nh) // 2
    img = img.crop((0, y0, w, y0 + nh))
cropped = img.size
img = img.resize((2560, 1440), Image.LANCZOS)
img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=45, threshold=2))
img.save(out, optimize=True)

check = MENU / "check"
check.mkdir(exist_ok=True)
img.crop((1280, 420, 2240, 960)).save(check / "keyart-detail-100.png")
print(f"{src.name}: {w}x{h} -> crop {cropped[0]}x{cropped[1]} -> 2560x1440 -> {out}")
