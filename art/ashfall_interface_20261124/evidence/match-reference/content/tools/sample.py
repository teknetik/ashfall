"""Mean and median colour of regions given in panel fractions (u0, v0, u1, v1) on rectified images."""
import sys
import numpy as np
from PIL import Image

O = '/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/evidence/match-reference/content/'
imgs = {'c1': O + 'rect-concept1-1000x759.png', 't4': O + 'rect-ours-tune4-1000x759.png',
        'c3': O + 'rect-ours-c3src-1000x759.png'}
regions = {
    'gap bar-to-sections': (0.45, 0.185, 0.90, 0.198),
    'figure section empty (upper right of head)': (0.20, 0.205, 0.28, 0.22),
    'grid row gap': (0.45, 0.385, 0.95, 0.392),
    'right column below card': (0.70, 0.75, 0.95, 0.85),
    'bar band (between labels)': (0.90, 0.09, 0.95, 0.12),
    'footer band': (0.62, 0.95, 0.70, 0.99),
}
for k, p in imgs.items():
    a = np.asarray(Image.open(p).convert('RGB')).astype(float)
    H, W = a.shape[:2]
    for name, (u0, v0, u1, v1) in regions.items():
        c = a[int(v0 * H):int(v1 * H), int(u0 * W):int(u1 * W)].reshape(-1, 3)
        med = np.median(c, axis=0)
        print('%s  %-44s median #%02x%02x%02x  lum %.0f' % (k, name, *[int(v) for v in med],
                                                              0.2126 * med[0] + 0.7152 * med[1] + 0.0722 * med[2]))
