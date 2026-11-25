"""One-off: game-mode contrast of the pause key labels (white-dim 16) for a few key-block positions and shade values."""
import importlib.util
from pathlib import Path

import numpy as np

T = Path(__file__).resolve().parents[2] / 'tools'
spec = importlib.util.spec_from_file_location('contrast', T / 'contrast.py')
cx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cx)
a_left, a_bottom = cx.layers()
for frame in ('ward-courtyard-1300', 'ward-courtyard-2050', 'berms-waystation-1300'):
    bg = cx.read(T.parent / 'assets' / f'{frame}.jpg', 3)
    for shade in (0.62, 0.64, 0.66):
        cx.SHADE_BOARD = shade
        comp = cx.blur(cx.composite(bg, 'game', a_left, a_bottom))
        row = []
        for x in (850, 870, 890):
            region = comp[380:710, x:x + 220]
            L = cx.lum(region)
            iy, ix = np.unravel_index(np.argmax(L), L.shape)
            px = region[iy, ix]
            fg = cx.hexrgb(cx.WDIM)
            row.append(f'x{x} {cx.ratio(cx.lum(fg), cx.lum(px)):.2f}')
        print(frame, shade, '  '.join(row))
