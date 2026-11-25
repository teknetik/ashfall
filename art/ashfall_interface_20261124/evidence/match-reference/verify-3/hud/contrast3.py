"""verify-3 hud: contrast of HUD lettering against the brightest ground left round the glyphs.

  uv run --with pillow --with numpy python contrast3.py RUN_DIR FRAME [FRAME...]

Independent of a3-hud/contrast.py. For each visible HUD text element (not the Anchor panel) its window-pixel box
("screen"). Glyph colour: mean of the brightest k pixels, k = the glyphs' likely ink (len(text) * fs^2 * 0.05, at most
12 % of the box). Glyph mask: pixels within 40 % of the way from the box median to the glyph colour (luma), dilated by
2 px to drop antialiasing and halos. Ground: every other pixel of the box. "vs p90" is the contrast of the glyph colour
against the 90th percentile of the ground (the brightest ground right behind the words), "vs med" against its median.
WCAG relative luminance. Dark text (glyph darker than ground) is measured the other way round.
"""
import json
import os
import sys

import numpy as np
from PIL import Image


def rel(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def cr(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx == 0 and dy == 0:
                continue
            s = np.zeros_like(m)
            ys = slice(max(dy, 0), m.shape[0] + min(dy, 0))
            yd = slice(max(-dy, 0), m.shape[0] + min(-dy, 0))
            xs = slice(max(dx, 0), m.shape[1] + min(dx, 0))
            xd = slice(max(-dx, 0), m.shape[1] + min(-dx, 0))
            s[yd, xd] = m[ys, xs]
            out |= s
    return out


def measure(run, frame, only=None):
    with Image.open(os.path.join(run, frame + '.png')) as img:
        im = np.asarray(img.convert('RGB')).astype(np.float64)
    H, W = im.shape[:2]
    lay = json.load(open(os.path.join(run, frame + '-layout.json')))
    tape = next((e.get('screen') or e['bounds'] for e in lay['elements'] if e.get('name') == 'compass-labels'), None)
    rows = []
    for e in lay['elements']:
        t = e.get('text')
        if not t or not str(t).strip() or not e.get('visible') or e.get('panel') == 'anchor':
            continue
        if (e.get('opacity') if e.get('opacity') is not None else 1) < .5:
            continue
        name = e.get('name') or ''
        cls = e.get('classes') or []
        if only and not any(o == name or o in cls for o in only):
            continue
        excl = [x for x in os.environ.get('EXCLUDE', '').split(',') if x]
        if any(name.startswith(x) or any(c.startswith(x) for c in cls) for x in excl):
            continue
        s = e.get('screen') or e['bounds']
        if 'oc-compass-label' in cls and tape and not (tape[0] <= s[0] and s[0] + s[2] <= tape[0] + tape[2]):
            continue
        X, Y, Wd, Hh = (int(round(v)) for v in s)
        X0, Y0 = max(X, 0), max(Y, 0)
        X1, Y1 = min(X + Wd, W), min(Y + Hh, H)
        if X1 - X0 <= 3 or Y1 - Y0 <= 3:
            continue
        box = im[Y0:Y1, X0:X1]
        L = luma(box)
        flat = L.reshape(-1)
        fs = e.get('screenFontSize') or e.get('fontSize') or 14
        ink = int(min(flat.size * .12, max(6, len(str(t).strip()) * fs * fs * .05)))
        med = np.median(flat)
        hi_idx = np.argsort(flat)[-ink:]
        lo_idx = np.argsort(flat)[:ink]
        hi_col = box.reshape(-1, 3)[hi_idx].mean(0)
        lo_col = box.reshape(-1, 3)[lo_idx].mean(0)
        # light or dark lettering: whichever end is further from the median
        if luma(hi_col) - med >= med - luma(lo_col):
            col, thr = hi_col, med + .4 * (luma(hi_col) - med)
            mask = L >= thr
        else:
            col, thr = lo_col, med - .4 * (med - luma(lo_col))
            mask = L <= thr
        mask = dilate(mask, 2)
        ground = box[~mask]
        if ground.shape[0] < 8:
            continue
        gl = luma(ground)
        o = np.argsort(gl)
        p90 = ground[o[int(len(gl) * .9)]]
        gm = ground[o[len(gl) // 2]]
        rows.append(dict(frame=frame, name=name, cls=[c for c in cls if c.startswith('oc-') or c.startswith('af-')][:2],
                         text=str(t)[:44], px=round(fs, 1), vsP90=round(cr(rel(col), rel(p90)), 2),
                         vsMed=round(cr(rel(col), rel(gm)), 2), glyph=[int(v) for v in col], p90=[int(v) for v in p90],
                         at=[X, Y, Wd, Hh]))
    return rows


if __name__ == '__main__':
    run = sys.argv[1]
    frames = [f for f in sys.argv[2:] if not f.startswith('--only=')]
    only = None
    for f in sys.argv[2:]:
        if f.startswith('--only='):
            only = f[7:].split(',')
    allrows = []
    for f in frames:
        allrows += measure(run, f, only)
    allrows.sort(key=lambda r: r['vsP90'])
    limit = int(os.environ.get('LIMIT', '60'))
    for r in allrows[:limit]:
        print('%5.2f:1 p90 %5.2f:1 med %4.1fpx %-26s %-44s %s %s g%s b%s' % (
            r['vsP90'], r['vsMed'], r['px'], (r['name'] or ','.join(r['cls']))[:26], r['text'], r['frame'][:16], r['at'],
            r['glyph'], r['p90']))
    out = os.environ.get('CONTRAST_JSON')
    if out:
        json.dump(allrows, open(out, 'w'), indent=1)
