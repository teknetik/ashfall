"""a3-hud task 5: contrast of the lettering that sits over the scene, against the brightest ground behind it.

  uv run --with pillow --with numpy python contrast.py RUN_DIR FRAME [FRAME...]

Method (review-2's contrast_batch.py, with the 720p fix): for each visible HUD text element of the named kinds, its
window-pixel box (the layout's "screen", so 1280 x 720 frames map right); the text colour is the mean of the brightest
6 % of the box; the ground is the darker half of the box (the lettering's backing and whatever shows through it), and
"vs bright" takes the 95th percentile of that half, "vs median" its median. WCAG relative luminance.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

KINDS = {
    'oc-comms-line': 'feed line', 'chat-heading': 'feed heading', 'bark-text': 'bark line', 'bark-speaker': 'bark speaker',
    'radio-text': 'radio line', 'radio-speaker': 'radio speaker', 'oc-enemy-name': 'enemy caption', 'oc-enemy-threat': 'enemy tier',
    'oc-sector': 'sector line', 'oc-compass-label': 'compass letter', 'oc-level-xp': 'XP', 'oc-tag-name': 'nametag',
    'oc-world-mark-label': 'world mark', 'oc-world-mark-distance': 'world mark distance', 'interaction-text': 'prompt',
    'lattice-signal-diagnostic': 'signal read-out', 'oc-return-name': 'resource row', 'oc-link': 'link line',
}


def rel(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def cr(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def kind(e):
    n, cls = e.get('name') or '', e.get('classes') or []
    for k, label in KINDS.items():
        if n == k or k in cls:
            return label
    return None


def measure(run, frame):
    with Image.open(os.path.join(run, frame + '.png')) as img:
        im = np.asarray(img.convert('RGB')).astype(np.float64)
    H, W = im.shape[:2]
    lay = json.load(open(os.path.join(run, frame + '-layout.json')))
    tape = next((e.get('screen') or e['bounds'] for e in lay['elements'] if e.get('name') == 'compass-labels'), None)
    rows = []
    for e in lay['elements']:
        t, k = e.get('text'), kind(e)
        if not k or not e.get('visible') or not t or e.get('panel') == 'anchor' or (e.get('opacity') or 1) < .5:
            continue
        s = e.get('screen') or e['bounds']
        # a compass letter outside the tape is clipped (compass-labels hides overflow): not drawn, not measured
        if k == 'compass letter' and tape and not (tape[0] <= s[0] and s[0] + s[2] <= tape[0] + tape[2]):
            continue
        X, Y, Wd, Hh = (int(round(v)) for v in s)
        if Wd <= 2 or Hh <= 2 or X < 0 or Y < 0 or X + Wd > W or Y + Hh > H:
            continue
        box = im[Y:Y + Hh, X:X + Wd].reshape(-1, 3)
        L = luma(box)
        order = np.argsort(L)
        # the text's own brightest pixels: 6 % of the box, but no more than the glyphs can cover (a short word in a wide
        # fixed box would otherwise pull the ground into the text colour)
        fs = e.get('screenFontSize') or e.get('fontSize') or 14
        k_px = max(4, min(int(len(L) * .06), int(len(t) * fs * fs * .05)))
        if os.environ.get('REVIEW2_METHOD') == '1':  # review-2's own rule: the brightest 6 % of the box, whatever its width
            k_px = max(1, int(len(L) * .06))
        core = box[order[-k_px:]].mean(0)
        inner = box[order[:int(len(L) * .5)]]
        Lb = luma(inner)
        o2 = np.argsort(Lb)
        p95, med = inner[o2[int(len(Lb) * .95)]], inner[o2[len(Lb) // 2]]
        rows.append(dict(frame=frame, kind=k, text=t[:48], px=round((e.get('screenFontSize') or e.get('fontSize') or 0), 1),
                         vsBright=round(cr(rel(core), rel(p95)), 2), vsMedian=round(cr(rel(core), rel(med)), 2), at=[X, Y]))
    return rows


if __name__ == '__main__':
    run = sys.argv[1]
    allrows = []
    for f in sys.argv[2:]:
        allrows += measure(run, f)
    allrows.sort(key=lambda r: r['vsBright'])
    for r in allrows:
        print('%5.2f:1 bright  %5.2f:1 median  %4.1f px  %-20s %-48s %s %s' % (r['vsBright'], r['vsMedian'], r['px'], r['kind'], r['text'], r['frame'], r['at']))
    out = os.environ.get('CONTRAST_JSON')
    if out:
        json.dump(allrows, open(out, 'w'), indent=1)
