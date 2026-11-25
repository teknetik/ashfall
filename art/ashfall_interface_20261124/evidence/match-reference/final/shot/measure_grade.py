"""Arm against scene brightness for review-2 finding 2 (25 Nov 2026, task refine-rig).

The arm mask comes from a frame with the arm drawn in flat magenta and the HUD hidden (qaArmFlat, qaHideHud), so it is
exact at any hour. For each frame named, the arm's mean colour and luminance (forearm: rows 0.62-0.88 H, columns
0.16-0.45 W; hand: rows 0.64-0.88 H, columns 0.59-0.78 W) against the ground round it (rows 0.62-0.88 H, columns
0.05-0.75 W, outside the mask dilated by 6 px), as in review-2/shot/measure.py. Concept 3's boxes are printed for scale.

  uv run --offline --with numpy --with pillow python measure_grade.py RUN MASKFRAME FRAME [FRAME ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ART = Path(__file__).resolve().parents[4]


def a(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def flat_mask(path):
    A = a(path)
    m = (A[..., 0] > 200) & (A[..., 1] < 70) & (A[..., 2] > 200)
    grown = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(13))) > 0
    return m, grown


def measure(run, mask_name, names):
    m, grown = flat_mask(run / (mask_name + '.png'))
    H, W = m.shape
    fore = np.zeros_like(m); fore[int(.62 * H):int(.88 * H), int(.16 * W):int(.45 * W)] = True
    hand = np.zeros_like(m); hand[int(.64 * H):int(.88 * H), int(.59 * W):int(.78 * W)] = True
    ground = np.zeros_like(m); ground[int(.62 * H):int(.88 * H), int(.05 * W):int(.75 * W)] = True
    ground &= ~grown
    out = {}
    print('mask %s: %d arm pixels' % (mask_name, int(m.sum())))
    for n in names:
        A = a(run / (n + '.png'))
        fm, hm = m & fore, m & hand
        f, hd, g = A[fm].mean(0), A[hm].mean(0), A[ground].mean(0)
        fl, hl, gl = lum(A[fm]).mean(), lum(A[hm]).mean(), lum(A[ground]).mean()
        out[n] = dict(forearm=f.round().tolist(), forearmLum=round(float(fl), 1), hand=hd.round().tolist(), handLum=round(float(hl), 1),
                      ground=g.round().tolist(), groundLum=round(float(gl), 1), ratio=round(float(fl / gl), 3))
        print('  %-18s forearm RGB %s lum %5.1f | hand %s lum %5.1f | ground %s lum %5.1f | forearm/ground %.3f' % (
            n, f.round().astype(int).tolist(), fl, hd.round().astype(int).tolist(), hl, g.round().astype(int).tolist(), gl, fl / gl))
    return out


def main():
    run = Path(sys.argv[1])
    measure(run, sys.argv[2], sys.argv[3:])
    c3 = np.asarray(Image.open(ART / 'concepts/concept-3-corrected-reference.png').convert('RGB').resize((1920, 1080))).astype(np.float32)
    f, g = c3[800:900, 560:780].reshape(-1, 3), c3[700:800, 100:500].reshape(-1, 3)
    print('c3 forearm box RGB %s lum %.0f | ground box RGB %s lum %.0f | ratio %.3f' % (
        f.mean(0).round().astype(int).tolist(), lum(f).mean(), g.mean(0).round().astype(int).tolist(), lum(g).mean(), lum(f).mean() / lum(g).mean()))


if __name__ == '__main__':
    main()
