"""100 % crops of a key-art image for judging it at full size.

Usage: uv run --with pillow python crops.py IMAGE OUTDIR [scale]
Boxes are fractions of the image (x0, y0, x1, y1); 'scale' enlarges with nearest sampling (default 1).
"""
import sys
from pathlib import Path
from PIL import Image

BOXES = {
    'hero': (0.64, 0.58, 0.76, 0.98),
    'stalls': (0.26, 0.40, 0.56, 0.90),
    'tower-dish': (0.86, 0.20, 1.00, 0.52),
    'conduit': (0.42, 0.25, 0.66, 0.45),
    'yard': (0.78, 0.58, 1.00, 0.86),
    'arch': (0.00, 0.10, 0.30, 0.90),
    'sky-ring': (0.62, 0.02, 0.96, 0.30),
}

src = Path(sys.argv[1])
out = Path(sys.argv[2])
scale = int(sys.argv[3]) if len(sys.argv) > 3 else 1
out.mkdir(parents=True, exist_ok=True)
im = Image.open(src).convert('RGB')
w, h = im.size
for name, (a, b, c, d) in BOXES.items():
    box = (round(a * w), round(b * h), round(c * w), round(d * h))
    crop = im.crop(box)
    if scale > 1:
        crop = crop.resize((crop.width * scale, crop.height * scale), Image.NEAREST)
    crop.save(out / f'{src.stem}-{name}.png')
    print(name, box)
