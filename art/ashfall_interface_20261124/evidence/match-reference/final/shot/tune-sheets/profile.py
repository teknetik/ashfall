import sys
from pathlib import Path

import numpy as np
from PIL import Image

run = Path(sys.argv[1])
for n in sys.argv[2:]:
    A = np.asarray(Image.open(run / (n + '.png')).convert('RGB')).astype(int)
    m = (A[..., 0] > 200) & (A[..., 1] < 70) & (A[..., 2] > 200)
    m[:, :1126] = False
    m[:378, :] = False
    ys, xs = np.nonzero(m)
    t, b = ys.min(), ys.max()
    print(n, 'top row', t, 'x', xs[ys == t].min(), xs[ys == t].max(), '| bottom row', b, 'x', xs[ys == b].min(), xs[ys == b].max())
    print('  ' + ' '.join('%d:%s' % (x, '%d-%d' % (np.nonzero(m[:, x])[0].min(), np.nonzero(m[:, x])[0].max()) if m[:, x].any() else '-') for x in range(1130, 1480, 25)))
