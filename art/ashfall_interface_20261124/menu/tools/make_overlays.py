"""Soft dark overlays for the board (part 2, 24 Nov 2026). In the game the same curves are drawn as vertex-colour
gradients by StartupMenuShade (Scripts/Interface/System/StartupMenuArt.cs), so nothing here ships; these PNGs only let
board.html show the same shade. Keep the constants in step with StartupMenuShade.

overlay-left.png   2048 x 8, stretched to the full screen: halo #020809, alpha 0.86 * (1 - smoothstep(0.10, 0.68, u)),
                   so 0.86 at the left edge, about 0.70 at 25 % (x 480 at 1920), about 0.51 at 35 % and 0 from 68 %
                   (review fix 2: the falloff moved out from 0.82 / 62 %).
overlay-bottom.png 8 x 512, stretched across the bottom 22 %: alpha 0.55 * smoothstep(0, 1, v) (0 at the band's top).

Run: uv run --with pillow python make_overlays.py
"""
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent.parent
HALO = (2, 8, 9)
LEFT_ALPHA, LEFT_START, LEFT_END = 0.86, 0.10, 0.68
BOTTOM_ALPHA = 0.55


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def left(w=2048, h=8):
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for x in range(w):
        u = x / (w - 1)
        a = LEFT_ALPHA * (1 - smooth(LEFT_START, LEFT_END, u))
        for y in range(h):
            px[x, y] = HALO + (round(a * 255),)
    img.save(OUT / "overlay-left.png")


def bottom(w=8, h=512):
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for y in range(h):
        v = y / (h - 1)  # 0 at the band's top row
        a = BOTTOM_ALPHA * smooth(0, 1, v)
        for x in range(w):
            px[x, y] = HALO + (round(a * 255),)
    img.save(OUT / "overlay-bottom.png")


left()
bottom()
for u in (0.0, 0.25, 0.35, 0.5, 0.68):
    print("left alpha at %.2f: %.2f" % (u, LEFT_ALPHA * (1 - smooth(LEFT_START, LEFT_END, u))))
