"""Line profiles: for each (image, x, y0, y1) print the colours down a column, and the width of the part brighter than
half the peak (a stroke-weight estimate, in source px)."""
import numpy as np
from PIL import Image

C2 = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/concepts/concept-2a-ocular-hud.png'
PLAY = '/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/tune4/run/1300-play.png'
NIGHT = '/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/tune4/run/2030-play.png'
jobs = [
    ('c2 compass baseline x=700 src', C2, 700, 34, 48, 'v'),
    ('ours compass baseline x=800', PLAY, 800, 38, 54, 'v'),
    ('ours compass baseline 20:30 x=800', NIGHT, 800, 38, 54, 'v'),
    ('c2 top frame run x=500 src', C2, 500, 0, 12, 'v'),
    ('ours top frame run x=500', PLAY, 500, 0, 16, 'v'),
    ('c2 vitals bottom line x=300 src', C2, 300, 426, 438, 'v'),
    ('ours hotbar base x=900', PLAY, 900, 1055, 1075, 'v'),
    ('c2 left lens arc y=60 src', C2, 0, 60, 60, 'h'),
    ('ours left diagonal y=150', PLAY, 0, 150, 150, 'h'),
]
for name, path, x, y0, y1, mode in jobs:
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    if mode == 'v':
        col = a[y0:y1, x]
    else:
        col = a[y0, 0:60]
    lum = 0.2126 * col[:, 0] + 0.7152 * col[:, 1] + 0.0722 * col[:, 2]
    i = int(lum.argmax())
    base = float(np.median(lum))
    half = base + (lum[i] - base) / 2
    w = int((lum > half).sum())
    print('%-36s peak #%02x%02x%02x lum %.0f  bg lum %.0f  width>half %d px' % (name, *col[i], lum[i], base, w))
