"""Local grade of the chosen generation into the shipping key art (part 2, review fixes 3, 6 and 15). No new generation.

Steps, all on the generated source (about 1670 x 942) before any resize:
  1. centre-crop to exactly 16:9;
  2. arch clean-up: a 5 px median blended into the left arch face (x < 25 % of the width, feathered over 6 %), which
     removes the cellular "wormy" stone texture and the faint vertical streaks the generator left there;
  3. saturation down (the generation is far more saturated than the concepts), less so in bright warm lamp pools;
  4. tone: a slight black lift so the darkest 2 % sit at about 6/255 (the concepts' depth) instead of crushed at 3,
     and a highlight shoulder that brightens the lamp pools and the tree uplight (p98 up from about 129 to 150);
  5. clarity: large-radius local contrast on luminance (radius 24 px, 18 %), which takes the haze off the middle
     distance without a halo;
  6. Lanczos to 2560 x 1440 and a light unsharp mask (radius 1.2, 45 %, threshold 2), as part 1 did.
Writes OUT (default ../keyart-2560.png) and OUT with -1920 (a 1920 x 1080 copy for the boards' 100 % checks).

Usage: uv run --with pillow --with numpy python grade_art.py SOURCE.png [OUT.png]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

MENU = Path(__file__).resolve().parent.parent
src = Path(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else MENU / 'keyart-2560.png'

img = Image.open(src).convert('RGB')
w, h = img.size
target = 16 / 9
if w / h > target:
    nw = round(h * target); x0 = (w - nw) // 2; img = img.crop((x0, 0, x0 + nw, h))
else:
    nh = round(w / target); y0 = (h - nh) // 2; img = img.crop((0, y0, w, y0 + nh))
w, h = img.size

a = np.asarray(img).astype(np.float32) / 255.0

# 2. arch clean-up (median, feathered mask on the left arch face)
med = np.asarray(img.filter(ImageFilter.MedianFilter(5))).astype(np.float32) / 255.0
x = np.arange(w)[None, :, None] / w
mask = np.clip((0.25 - x) / 0.06, 0, 1) * 0.65
a = a * (1 - mask) + med * mask


def lum(c):
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


# 3. saturation: blend toward luminance; keep more chroma where it is bright and warm (lamp pools, uplit tree)
L = lum(a)[..., None]
warm = np.clip((a[..., 0:1] - a[..., 2:3]) * 3.0, 0, 1) * np.clip((L - 0.25) / 0.35, 0, 1)
keep = 0.72 + 0.20 * warm
a = L + (a - L) * keep

# 4. tone on luminance, applied as a ratio so hues hold
L = lum(a)
lift = 0.012
L2 = lift + L * (1 - lift)
hi = np.clip(L2 - 0.35, 0, None)
L2 = L2 + 1.05 * hi * np.clip(1 - L2, 0, None)
ratio = (L2 / np.maximum(L, 1e-4))[..., None]
a = a * ratio
# lift the very darkest pixels toward the halo teal rather than grey (keeps the shadows teal-black)
halo = np.array([2, 8, 9], np.float32) / 255.0
a = np.maximum(a, halo * 0.9)

# 5. clarity: large-radius local contrast on luminance
L = lum(a)
Limg = Image.fromarray(np.clip(L * 255, 0, 255).astype(np.uint8))
blur = np.asarray(Limg.filter(ImageFilter.GaussianBlur(24))).astype(np.float32) / 255.0
mid = np.clip(1 - np.abs(L - 0.4) / 0.45, 0, 1)  # strongest in the midtones
Lc = L + 0.18 * (L - blur) * mid
a = a * (np.maximum(Lc, 0) / np.maximum(L, 1e-4))[..., None]

# 7. moon: the generated maria read as a face (two eye sockets and a mouth) at 100 %. Inside the disc, blend toward a
# blurred copy and lift the dark spots toward the disc's mean, keeping a faint texture.
L = lum(a)
rx0, rx1, ry0, ry1 = int(0.885 * w), int(0.955 * w), int(0.07 * h), int(0.19 * h)
reg = L[ry0:ry1, rx0:rx1]
disc = reg > 0.3
if disc.sum() > 200:
    ys, xs = np.nonzero(disc)
    cy, cx = ys.mean() + ry0, xs.mean() + rx0
    r = np.sqrt(disc.sum() / np.pi)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    m = np.clip((r - 1.5 - d) / 2.0, 0, 1)[..., None]
    soft = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255.0
    inside = a[m[..., 0] > 0.5]
    mean = inside.mean(0) if len(inside) else a.mean((0, 1))
    moon = 0.35 * a + 0.30 * soft + 0.35 * np.maximum(soft, mean * 0.97)
    a = a * (1 - m) + moon * m
    print(f'moon softened at ({cx:.0f}, {cy:.0f}) r {r:.1f}')

a = np.clip(a, 0, 1)
graded = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
big = graded.resize((2560, 1440), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=45, threshold=2))
big.save(out, optimize=True)
small = graded.resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.0, percent=35, threshold=2))
small.save(out.with_name(out.stem.replace('-2560', '') + '-1920.png'), optimize=True)
print(f'{src.name}: crop {w}x{h} -> {out} (2560x1440) and 1920x1080 copy')
