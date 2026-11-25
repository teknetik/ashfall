"""Skin of the forearm and hand, and the arm's silhouette (skin plus sleeve where there is one).

Classifier: one Gaussian per class in f = (ln R - ln G, ln G - ln B, ln mean(R,G,B)) on the picture smoothed with
sigma 1.5 px, trained on 11 x 11 seed boxes read by eye (SEEDS); a pixel is skin when skin is the most likely class and
its Mahalanobis distance to skin is under 3.5. Cleaned: opening 3 x 3, closing 7 x 7, components under 1500 px dropped,
holes under 4000 px filled; only rows below y 560 (the workspace and the HUD's upper half are never arm).
Sleeve (paint-overs only): its own class, kept where connected to the frame's lower-left corner.
Our frame: also the arm mask from ccheck1's own cover frames (cover-1300-arm against -noarm and -noarm1, the check's
rule: > 40 grey levels from both while those two agree; beam off, same pose), the reference for the classifier there.
Writes out/skin-<key>.npz (masks) and out/skin-<key>.png.
"""
import json
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from common import load, OUT, W, H

RUN = '/home/teknetik/.local/state/ward-programme/ashfall-interface-20261124/native/ccheck1/run'
SEEDS = {
    'c3': {
        'skin': [(650, 860), (720, 830), (760, 880), (700, 930), (1180, 720), (1230, 760), (1300, 790), (1350, 835),
                 (1160, 800), (1250, 700), (640, 900), (1120, 760), (1210, 830)],
        'floor': [(300, 700), (500, 760), (450, 650), (1100, 980), (1450, 850), (1400, 700), (850, 960), (700, 700),
                  (1500, 950), (1200, 900), (150, 760), (1000, 660), (1300, 650), (560, 1000)],
        'sleeve': [(200, 950), (350, 880), (500, 900), (100, 1050), (420, 980), (300, 1040), (560, 850)],
        'dark': [(830, 800), (850, 880), (960, 760), (1000, 860), (880, 900), (40, 1000)],
    },
    'g': {
        'skin': [(400, 900), (700, 900), (1300, 850), (1400, 900), (200, 950), (550, 800), (1250, 800), (1480, 1000),
                 (100, 1000), (600, 1000), (1350, 1050)],
        'floor': [(200, 650), (600, 700), (1300, 700), (1600, 800), (1550, 1000), (1000, 1060), (450, 1065),
                  (150, 760), (1200, 720), (850, 680)],
        'dark': [(740, 850), (780, 950), (1050, 820), (1000, 930), (720, 760)],
    },
}
SEEDS['c4'] = SEEDS['c3']


def features(a):
    a = ndi.gaussian_filter(a.astype(np.float32), (1.5, 1.5, 0)) + 1.0
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    return np.stack([np.log(R) - np.log(G), np.log(G) - np.log(B), np.log((R + G + B) / 3)], -1)


def train(F, seeds):
    models = {}
    for cls, pts in seeds.items():
        X = np.concatenate([F[y - 5:y + 6, x - 5:x + 6].reshape(-1, 3) for x, y in pts], 0)
        mu = X.mean(0)
        C = np.cov(X.T) + np.eye(3) * 1e-4
        models[cls] = (mu, np.linalg.inv(C), np.log(np.linalg.det(C)))
    return models


def classify(F, models):
    names = list(models)
    ll, md = [], {}
    for n in names:
        mu, Ci, ld = models[n]
        d = F - mu
        m2 = np.einsum('...i,ij,...j->...', d, Ci, d)
        md[n] = np.sqrt(m2)
        ll.append(-0.5 * m2 - 0.5 * ld)
    best = np.argmax(np.stack(ll, 0), 0)
    return {n: (best == i) for i, n in enumerate(names)}, md


def clean(m, min_area=1500, hole=4000):
    m = ndi.binary_opening(m, np.ones((3, 3)))
    m = ndi.binary_closing(m, np.ones((7, 7)))
    lab, n = ndi.label(m)
    if n:
        sizes = ndi.sum(m, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= min_area
        m = keep[lab]
    holes = ndi.binary_fill_holes(m) & ~m
    lab, n = ndi.label(holes)
    if n:
        sizes = ndi.sum(holes, lab, range(1, n + 1))
        small = np.zeros(n + 1, bool)
        small[1:] = sizes < hole
        m |= small[lab]
    return m


def cover_mask():
    g = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int16).mean(2)
    arm, n0, n1 = g(f'{RUN}/cover-1300-arm.png'), g(f'{RUN}/cover-1300-noarm.png'), g(f'{RUN}/cover-1300-noarm1.png')
    d = lambda a, b: np.abs(a - b) > 40
    m = d(arm, n0) & d(arm, n1) & ~d(n0, n1)
    m[:560] = False
    m = ndi.binary_closing(m, np.ones((5, 5)))
    return clean(m, 3000, 20000)


def main():
    res = {}
    for key in ('c3', 'c4', 'g'):
        a = load(key)
        F = features(a)
        models = train(F, SEEDS[key])
        cls, md = classify(F, models)
        skin = cls['skin'] & (md['skin'] < 3.5)
        skin[:560] = False
        skin = clean(skin)
        out = {'skin': skin}
        if 'sleeve' in cls:
            sl = cls['sleeve'] & (md['sleeve'] < 3.5)
            sl[:700] = False
            sl = clean(sl, 5000, 20000)
            lab, n = ndi.label(sl)
            k = lab[1060, 60] or lab[1070, 300]
            out['sleeve'] = lab == k if k else np.zeros_like(sl)
        if key == 'g':
            ref = cover_mask()
            out['coverArm'] = ref
        np.savez_compressed(os.path.join(OUT, f'skin-{key}.npz'), **out)
        vis = a.copy()
        vis[skin] = (vis[skin] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
        if 'sleeve' in out:
            s = out['sleeve']
            vis[s] = (vis[s] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
        if key == 'g':
            e = ref & ~ndi.binary_erosion(ref, np.ones((3, 3)))
            vis[e] = [0, 255, 0]
        Image.fromarray(vis).resize((960, 540), Image.LANCZOS).save(os.path.join(OUT, f'skin-{key}.png'))
        r = {'skinPixels': int(skin.sum())}
        if key == 'g':
            r['coverArmPixels'] = int(ref.sum())
        res[key] = r
        print(key, r)


if __name__ == '__main__':
    main()
