"""Contrast of overlay lettering against the brightest backdrop pixels behind it (review only).
Reads the rendered board; for each region reports the 90th/99th percentile backdrop luminance (pixels that are not
lettering: those far from the text colour) and the WCAG ratio of the text colour against them."""
import subprocess, sys

T = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/trade/png/"

def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def lum(r, g, b):
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)

def ratio(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)

def pixels(png, x, y, w, h):
    out = subprocess.run(["magick", png, "-crop", "%dx%d+%d+%d" % (w, h, x, y), "+repage", "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout
    return [tuple(out[i:i + 3]) for i in range(0, len(out), 3)]

regions = [
    # board, label, x, y, w, h, text rgb
    ("loot-scrap-heap-day.png", "hint row (white-dim caption)", 1170, 522, 560, 22, (0xC8, 0xDC, 0xDF)),
    ("loot-scrap-heap-day.png", "selection line (white-dim caption)", 1170, 400, 300, 20, (0xC8, 0xDC, 0xDF)),
    ("loot-scrap-heap-day.png", "pinned sub-line (white-dim caption)", 1194, 443, 300, 18, (0xC8, 0xDC, 0xDF)),
    ("loot-scrap-heap-day.png", "pack readout (cyan-bright label)", 1270, 372, 470, 24, (0xCF, 0xFB, 0xFF)),
    ("loot-droid-pack-full.png", "result line (amber-text caption)", 1194, 426, 540, 34, (0xF4, 0xCF, 0x8E)),
    ("locker-main.png", "selection line (white-dim)", 60, 912, 300, 20, (0xC8, 0xDC, 0xDF)),
    ("locker-main.png", "hint row (white-dim)", 60, 990, 620, 22, (0xC8, 0xDC, 0xDF)),
    ("locker-main.png", "locker heading count (caption)", 1230, 142, 80, 20, (0xC8, 0xDC, 0xDF)),
    ("locker-full-larger-text.png", "refusal (amber-text)", 60, 918, 430, 22, (0xF4, 0xCF, 0x8E)),
]
for png, label, x, y, w, h, text in regions:
    px = pixels(T + png, x, y, w, h)
    tl = lum(*text)
    # backdrop: pixels whose colour is far from the lettering colour
    back = [p for p in px if p[0] - p[2] > 25]
    ls = sorted(lum(*p) for p in back) or [0]
    p90 = ls[int(0.90 * (len(ls) - 1))]
    p99 = ls[int(0.99 * (len(ls) - 1))]
    mx = ls[-1]
    bright = max(back, key=lambda p: lum(*p)) if back else None
    print("%-28s %-38s n=%5d  bg p90 L=%.3f (%.2f:1)  p99 L=%.3f (%.2f:1)  max %s L=%.3f (%.2f:1)" % (
        png, label, len(back), p90, ratio(tl, p90), p99, ratio(tl, p99), bright, mx, ratio(tl, mx)))
