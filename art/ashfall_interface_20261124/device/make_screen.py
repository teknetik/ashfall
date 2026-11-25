"""Make the screen textures: textures/AnchorScreen_Emissive.png (printed screen layer, emission map of AnchorGlass)
and textures/AnchorGlass_ORM.png (smudged roughness). The glass UV is planar: u = toward the hand (screen right in
first person), v = toward the little finger (screen up), 0-1 over the 50 x 44 mm screen. The lettering is upright for
the wearer; the Anchor mark itself is a separate mesh (AnchorMark) and is worn inverted.

Run: uv run --with pillow --with numpy python make_screen.py
Font: Sofia Sans Semi Condensed (SIL OFL), the project's own UI font in unity/.../UI/Fonts.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
FONT = os.path.join(HERE, "..", "..", "..", "unity", "AthenHill", "Assets", "AthenHill", "UI", "Fonts",
                    "SofiaSansSemiCondensed-SemiBold.ttf")
W_MM, H_MM, C_MM = 50.0, 44.0, 8.0   # screen (right x up) and corner cut
N = 1024
SS = 2  # supersample


def px(x, y):
    """screen mm (origin at the centre, x right, y up) to pixel"""
    return ((x / W_MM + 0.5) * N * SS, (0.5 - y / H_MM) * N * SS)


def main():
    os.makedirs(TEX, exist_ok=True)
    img = Image.new("L", (N * SS, N * SS), 0)
    d = ImageDraw.Draw(img)
    lw = lambda mm: max(1, int(round(mm / W_MM * N * SS)))  # noqa: E731
    # faint grid, 4 mm
    for x in np.arange(-24.0, 25.0, 4.0):
        d.line([px(x, -22), px(x, 22)], fill=11, width=lw(0.12))
    for y in np.arange(-20.0, 21.0, 4.0):
        d.line([px(-25, y), px(25, y)], fill=11, width=lw(0.12))
    # ring and ticks round the mark
    cx, cy = 0.0, 0.0
    r = 15.5
    pts = [px(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 241)]
    d.line(pts, fill=70, width=lw(0.22))
    for k in range(36):
        t = math.radians(k * 10)
        r1 = r + (1.4 if k % 3 == 0 else 0.7)
        d.line([px(cx + r * math.cos(t), cy + r * math.sin(t)), px(cx + r1 * math.cos(t), cy + r1 * math.sin(t))],
               fill=120 if k % 3 == 0 else 70, width=lw(0.22))
    # corner brackets along the cut corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = (sx * (W_MM / 2 - 1.6), sy * (H_MM / 2 - C_MM - 0.4))
            b = (sx * (W_MM / 2 - C_MM - 0.4), sy * (H_MM / 2 - 1.6))
            d.line([px(*a), px(*b)], fill=150, width=lw(0.35))
    # The only text is the device's own name. Nothing on this printed layer states a value (charge, signal, a
    # reading): it cannot change, so it would be false most of the time. Live content belongs to the game.
    f_big = ImageFont.truetype(FONT, int(2.9 / H_MM * N * SS))
    d.text(px(-14.5, 19.9), "ANCHOR", font=f_big, fill=205)
    d.line([px(-2.0, 17.7), px(14.5, 17.7)], fill=95, width=lw(0.2))
    # bottom ruler: even ticks, every fifth longer
    for k in range(31):
        x = -14.5 + k * 29.0 / 30
        L = 1.5 if k % 5 == 0 else 0.8
        d.line([px(x, -19.4), px(x, -19.4 + L)], fill=150 if k % 5 == 0 else 100, width=lw(0.2))
    # side scale ticks
    for k in range(-8, 9):
        y = k * 1.8
        L = 1.6 if k % 4 == 0 else 0.8
        d.line([px(-23.2, y), px(-23.2 + L, y)], fill=110, width=lw(0.2))
        d.line([px(23.2, y), px(23.2 - L, y)], fill=110, width=lw(0.2))
    img = img.resize((N, N), Image.LANCZOS)
    glow = img.filter(ImageFilter.GaussianBlur(6))
    a = np.asarray(img, np.float32) / 255.0
    g = np.asarray(glow, np.float32) / 255.0
    v = np.clip(a + 0.35 * g, 0, 1)
    col = np.array([0.30, 0.86, 1.0], np.float32)
    rgb = (np.clip(v[..., None] * col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)  # sRGB
    Image.fromarray(rgb, "RGB").save(os.path.join(TEX, "AnchorScreen_Emissive.png"))

    # glass ORM: R 1, G roughness 0.10 with soft smudges toward 0.22, B 0
    M = 512
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:M, 0:M] / M
    sm = np.zeros((M, M), np.float32)
    for _ in range(6):
        cx_, cy_, s_ = rng.uniform(0.1, 0.9), rng.uniform(0.1, 0.9), rng.uniform(0.06, 0.18)
        sm += np.exp(-((xx - cx_) ** 2 + (yy - cy_) ** 2) / (2 * s_ ** 2)) * rng.uniform(0.3, 0.8)
    noise = np.asarray(Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize((M, M), Image.BICUBIC),
                       np.float32) / 255.0
    sm = np.clip(sm * (0.4 + noise), 0, 1)
    rough = np.clip(0.10 + 0.12 * sm, 0, 1)
    orm = np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], -1)
    Image.fromarray((orm * 255).astype(np.uint8), "RGB").save(os.path.join(TEX, "AnchorGlass_ORM.png"))
    print("RESULT ok")


if __name__ == "__main__":
    main()
