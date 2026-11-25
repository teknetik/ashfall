"""Contrast of the pause lettering (no panel behind it, only the shade) against the brightest pixel under each line.

Composites the backdrop and the shade layers itself (numpy, images read through ImageMagick), three ways:
  board      sRGB blending with the board alphas (what the HTML board shows),
  game-raw   linear-light blending with the board alphas (what UI Toolkit would show if the board values were copied:
             the game renders UI in linear colour space, KIT.md "Linear blending"),
  game       linear-light blending with the System tokens' Unity alphas (sys-shade 0.62 -> 0.850; the StartupMenuShade
             curves mapped the same way for the pause shade, SPEC 1).
For each text region: 1 px blur of the composite, the brightest pixel by luminance, the lettering colour blended at
its opacity in the same space, WCAG contrast. Halo not counted.
Run: python3 -I contrast.py [shade board alpha, default 0.62]   (writes work/contrast.json)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

AREA = Path(__file__).resolve().parents[1]
MENU = AREA.parents[1] / 'menu'
SAND = np.array([0xA8, 0x84, 0x62], float)
HALO = np.array([0x02, 0x08, 0x09], float)
SHADE_BOARD = float(sys.argv[1]) if len(sys.argv) > 1 else 0.62


def read(path, channels):
    fmt = 'rgba' if channels == 4 else 'rgb'
    out = subprocess.run(['magick', str(path), '-depth', '8', f'{fmt}:-'], capture_output=True, check=True).stdout
    w, h = (int(v) for v in subprocess.run(['magick', 'identify', '-format', '%w %h', str(path)], capture_output=True, text=True,
                                           check=True).stdout.split())
    return np.frombuffer(out, np.uint8).reshape(h, w, channels).astype(float)


def lin(c):
    c = c / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def enc(l):
    l = np.clip(l, 0, 1)
    return 255 * np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)


def lum(rgb):
    l = lin(rgb)
    return 0.2126 * l[..., 0] + 0.7152 * l[..., 1] + 0.0722 * l[..., 2]


def unity_alpha(a):
    """Vectorised gen_tokens.unity_alpha for the halo colour over reference sand."""
    target = lum(a[..., None] * HALO + (1 - a[..., None]) * SAND)
    yb, yf = lum(SAND), lum(HALO)
    return np.clip(np.maximum(a, (yb - target) / (yb - yf)), 0, 1)


def layers():
    left = read(MENU / 'overlay-left.png', 4)[4]                        # one row, 2048 wide
    xs = np.linspace(0, left.shape[0] - 1, 1920)
    a_left = np.interp(xs, np.arange(left.shape[0]), left[:, 3] / 255)
    bottom = read(MENU / 'overlay-bottom.png', 4)[:, 4]                 # one column, 512 high
    band = int(round(1080 * 0.22))
    ys = np.linspace(0, bottom.shape[0] - 1, band)
    a_bottom = np.zeros(1080)
    a_bottom[1080 - band:] = np.interp(ys, np.arange(bottom.shape[0]), bottom[:, 3] / 255)
    return a_left, a_bottom


def composite(bg, mode, a_left, a_bottom):
    shade = np.full(bg.shape[:2], SHADE_BOARD)
    al = np.broadcast_to(a_left[None, :], bg.shape[:2])
    ab = np.broadcast_to(a_bottom[:, None], bg.shape[:2])
    if mode == 'game':
        shade, al, ab = unity_alpha(shade), unity_alpha(al), unity_alpha(ab)
    if mode == 'board':
        c = bg.copy()
        for a in (shade, al, ab):
            c = a[..., None] * HALO + (1 - a[..., None]) * c
        return c
    c = lin(bg)
    h = lin(HALO)
    for a in (shade, al, ab):
        c = a[..., None] * h + (1 - a[..., None]) * c
    return enc(c)


def blur(img):
    k = np.array([1, 2, 1], float) / 4
    p = np.pad(img, ((1, 1), (1, 1), (0, 0)), mode='edge')
    p = k[0] * p[:-2] + k[1] * p[1:-1] + k[2] * p[2:]
    return k[0] * p[:, :-2] + k[1] * p[:, 1:-1] + k[2] * p[:, 2:]


def ratio(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


WHITE, WDIM, GREY, CYAN = '#EEF2EC', '#C8DCDF', '#A2B1B3', '#8CE6EC'
REGIONS = {  # name: (x, y, w, h, colour, opacity) at 1920 x 1080, from the rendered boards
    'title PAUSED': (128, 250, 170, 40, WHITE, 1.0),
    'location caption': (128, 286, 170, 16, WDIM, 1.0),
    'command idle (grey 0.7)': (128, 350, 360, 420, GREY, 0.7),
    'command focused (white)': (128, 350, 360, 420, WHITE, 1.0),
    'toggle state word (grey)': (535, 520, 40, 80, GREY, 1.0),
    'keys title (cyan)': (620, 352, 60, 16, CYAN, 1.0),
    'keys caps (white)': (620, 380, 250, 330, WHITE, 1.0),          # round 2: block at 620, key cell 250 (one key per cap)
    'keys labels (white-dim)': (870, 380, 220, 330, WDIM, 1.0),
    'bottom hints (white-dim)': (128, 1004, 340, 34, WDIM, 1.0),   # round 3: the row's caps at y 1010-1031 (centre 1021)
}
BOARDS = {'01-pause': 'ward-courtyard-1300', '02-pause-toggle': 'ward-courtyard-2050', '03-pause-berms': 'berms-waystation-1300'}


def main():
    a_left, a_bottom = layers()
    report = {'note': 'WCAG contrast against the brightest pixel under each line after a 1 px blur; halo not counted. '
                      'board = sRGB blend, board alphas; game-raw = linear blend, board alphas; game = linear blend, Unity alphas.'}
    for board, frame in BOARDS.items():
        bg = read(AREA / 'assets' / f'{frame}.jpg', 3)
        rows = {}
        for mode in ('board', 'game-raw', 'game'):
            comp = blur(composite(bg, mode, a_left, a_bottom))
            for key, (x, y, w, h, col, op) in REGIONS.items():
                region = comp[y:y + h, x:x + w]
                L = lum(region)
                iy, ix = np.unravel_index(np.argmax(L), L.shape)
                px = region[iy, ix]
                fg = hexrgb(col)
                txt = op * fg + (1 - op) * px if mode == 'board' else enc(op * lin(fg) + (1 - op) * lin(px))
                rows.setdefault(key, {})[mode] = round(float(ratio(lum(txt), lum(px))), 2)
        report[board] = rows
    out = AREA / 'work' / 'contrast.json'
    out.write_text(json.dumps(report, indent=1))
    for board in BOARDS:
        print(board)
        for key, v in report[board].items():
            print(f'  {key:28s} board {v["board"]:5.2f}   game-raw {v["game-raw"]:5.2f}   game {v["game"]:5.2f}')


if __name__ == '__main__':
    main()
