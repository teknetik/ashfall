"""Workspace segmentation, step 1: the teal mask (backing plus lit frame) for each picture, saved as previews.

teal score S = (G + B) / 2 - R. Sand, wall and skin have R > G > B (S < 0); the backing and the frame are teal (S > 0).
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from common import load, OUT

THR = {'c3': 14, 'c4': 14, 'g': 14}
SEED = {'c3': (1300, 350), 'c4': (1300, 300), 'g': (1300, 300)}


def teal_mask(key, thr=None):
    a = load(key).astype(np.float32)
    S = (a[..., 1] + a[..., 2]) / 2 - a[..., 0]
    m = S > (THR[key] if thr is None else thr)
    roi = np.zeros_like(m)
    roi[40:800, 600:1915] = True
    m &= roi
    m = ndi.binary_opening(m, np.ones((3, 3)))
    lab, n = ndi.label(m)
    sx, sy = SEED[key]
    k = lab[sy, sx]
    if k == 0:
        # nearest labelled pixel to the seed
        ys, xs = np.nonzero(lab)
        i = np.argmin((xs - sx) ** 2 + (ys - sy) ** 2)
        k = lab[ys[i], xs[i]]
    comp = lab == k
    comp = ndi.binary_closing(comp, np.ones((9, 9)))
    comp = ndi.binary_fill_holes(comp)
    return S, comp


if __name__ == '__main__':
    for key in ('c3', 'c4', 'g'):
        S, comp = teal_mask(key)
        a = load(key).copy()
        vis = a.copy()
        vis[comp] = (vis[comp] * 0.45 + np.array([255, 0, 255]) * 0.55).astype(np.uint8)
        Image.fromarray(vis).resize((960, 540), Image.LANCZOS).save(os.path.join(OUT, f'ws-mask-{key}.png'))
        print(key, 'mask share', round(comp.mean(), 4))
