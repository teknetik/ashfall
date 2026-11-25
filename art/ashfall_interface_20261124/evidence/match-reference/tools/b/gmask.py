"""Our frame's arm mask, made against the picture itself: tab-first (= concept-3-source-game-frame.png) against the
check's two arm-lowered cover frames (> 40 grey levels from both while those two agree). Also reports how far the
cover-arm frame (the one skin.py used) is from tab-first in the arm region, i.e. whether its pose is the same.
Adds 'frameArm' to out/skin-g.npz.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from common import load, OUT, H, W
from skin import clean

RUN = '/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/ccheck1/run'
g = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int16).mean(2)
f = load('g').astype(np.int16).mean(2)
arm = g(f'{RUN}/cover-1300-arm.png')
n0, n1 = g(f'{RUN}/cover-1300-noarm.png'), g(f'{RUN}/cover-1300-noarm1.png')
d = lambda a, b: np.abs(a - b) > 40
region = np.zeros((H, W), bool)
region[600:, :1600] = True
print('tab-first vs cover-arm, lower region: mean abs', round(float(np.abs(f - arm)[region].mean()), 2),
      ' share > 40:', round(float(d(f, arm)[region].mean()), 4))
print('cover-noarm vs noarm1, lower region: share > 40:', round(float(d(n0, n1)[region].mean()), 4))
m = d(f, n0) & d(f, n1) & ~d(n0, n1)
m[:560] = False
m = ndi.binary_closing(m, np.ones((5, 5)))
m = clean(m, 3000, 20000)
z = dict(np.load(os.path.join(OUT, 'skin-g.npz')))
z['frameArm'] = m
np.savez_compressed(os.path.join(OUT, 'skin-g.npz'), **z)
old = z['coverArm']
print('frameArm px', int(m.sum()), ' coverArm px', int(old.sum()), ' IoU', round(float((m & old).sum() / (m | old).sum()), 3))
vis = load('g').copy()
e = m & ~ndi.binary_erosion(m, np.ones((3, 3)))
e2 = old & ~ndi.binary_erosion(old, np.ones((3, 3)))
vis[e2] = [255, 255, 0]
vis[e] = [255, 0, 255]
Image.fromarray(vis[560:, :1700]).save(os.path.join(OUT, 'gmask.png'))
