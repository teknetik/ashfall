"""The linear-light (Unity) alpha that gives a board alpha's look over reference sand, exactly as
design/tools/gen_tokens.py computes tokens.json blending.unity-alpha. Usage: python3 -I unity_alpha.py 0.58 [0.55 ...]"""
import sys

SAND = (0xA8, 0x84, 0x62)   # tokens.json reference-backgrounds.sand (blending.match-over)
HALO = (0x02, 0x08, 0x09)   # palette.halo


def lin(v):
    c = v / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(c):
    r, g, b = (lin(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def unity_alpha(fg, alpha, bg):
    target = lum(tuple(alpha * f + (1 - alpha) * b for f, b in zip(fg, bg)))
    yb, yf = lum(bg), lum(fg)
    return round(min(1.0, max(alpha, (yb - target) / (yb - yf))), 3)


if __name__ == '__main__':
    for a in sys.argv[1:]:
        print(a, '->', unity_alpha(HALO, float(a), SAND))
