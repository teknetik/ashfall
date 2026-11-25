"""Estimate the pause lettering contrast if the game blends the shade in linear light (KIT.md 'Linear blending'):
the #shade rgba(2,8,9,0.58) and the left StartupMenuShade over the 13:00 backdrop, sRGB blend (board) vs linear blend."""
import subprocess
B = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/'
BG = B + 'boards/system/assets/ward-courtyard-1300.jpg'
OV = B + 'menu/overlay-left.png'

def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def enc(l):
    l = max(0.0, min(1.0, l))
    return 255 * (l * 12.92 if l <= 0.0031308 else 1.055 * l ** (1 / 2.4) - 0.055)
def lum(rgb):
    return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2])
def ratio(a, b):
    a, b = max(a, b), min(a, b); return (a + .05) / (b + .05)

def region(png, x, y, w, h):
    raw = subprocess.run(['magick', png, '-crop', f'{w}x{h}+{x}+{y}', '+repage', '-blur', '0x1', '-depth', '8', 'rgb:-'],
                         capture_output=True, check=True).stdout
    px = []
    for i in range(0, len(raw), 3):
        k = i // 3; px.append((x + k % w, y + k // w, tuple(raw[i:i + 3])))
    return px

ovraw = subprocess.run(['magick', OV, '-crop', '2048x1+0+4', '+repage', '-depth', '8', 'rgba:-'], capture_output=True, check=True).stdout
ov = [(tuple(ovraw[i:i + 3]), ovraw[i + 3] / 255) for i in range(0, len(ovraw), 4)]

def composite(p, x, linear):
    layers = [((2, 8, 9), 0.58), ov[min(2047, int(x * 2048 / 1920))]]
    if linear:
        c = [lin(v) for v in p]
        for col, a in layers:
            c = [a * lin(cv) + (1 - a) * v for cv, v in zip(col, c)]
        return tuple(enc(v) for v in c)
    c = list(p)
    for col, a in layers:
        c = [a * cv + (1 - a) * v for cv, v in zip(col, c)]
    return tuple(c)

for name, (x, y, w, h, fg, op) in {
    'command idle (grey 0.7)': (128, 400, 330, 380, (0xA2, 0xB1, 0xB3), 0.7),
    'keys labels (white-dim)': (772, 380, 220, 330, (0xC8, 0xDC, 0xDF), 1.0),
    'hold/state words (grey)': (490, 400, 80, 200, (0xA2, 0xB1, 0xB3), 1.0),
}.items():
    for linear in (False, True):
        best = max((composite(p, px, linear) for px, py, p in region(BG, x, y, w, h)), key=lum)
        txt = tuple(op * f + (1 - op) * b for f, b in zip(fg, best)) if not linear else \
            tuple(enc(op * lin(f) + (1 - op) * lin(b)) for f, b in zip(fg, best))
        print(f'{name:26s} {"linear" if linear else "sRGB  "} bg {tuple(round(v) for v in best)} ratio {ratio(lum(txt), lum(best)):.2f}')
