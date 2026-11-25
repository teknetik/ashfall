"""Contrast of lettering against its backing in a rectangle (WCAG ratio of near-brightest stroke vs lower-quartile
backing). Usage: python3 -I contrast.py IMAGE x y w h label [x y w h label ...]  (pixels read through ImageMagick)."""
import re
import subprocess
import sys

def lum(c):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

img = sys.argv[1]
args = sys.argv[2:]
pat = re.compile(r"\((\d+(?:\.\d+)?),(\d+(?:\.\d+)?),(\d+(?:\.\d+)?)")
while args:
    x, y, w, h = map(int, args[:4]); label = args[4]; args = args[5:]
    out = subprocess.run(["magick", img, "-crop", f"{w}x{h}+{x}+{y}", "-depth", "8", "txt:-"], capture_output=True, text=True).stdout
    px = []
    for line in out.splitlines()[1:]:
        m = pat.search(line)
        if m:
            px.append(tuple(float(v) for v in m.groups()))
    px.sort(key=lum)
    bg = px[len(px) // 4]
    fg = px[int(len(px) * 0.98)]
    L1, L2 = lum(fg), lum(bg)
    print(f"{label}: text {tuple(int(v) for v in fg)} bg {tuple(int(v) for v in bg)} ratio {(max(L1, L2) + .05) / (min(L1, L2) + .05):.2f}")
