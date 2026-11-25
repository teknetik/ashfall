"""Audit the Anchor panel's lettering in layout dumps: on-screen size, corner and beam cuts, rows cut by a scroll view.

  python3 audit.py FRAME-layout.json [...]   (FRAME-anchor.json beside each; the frame size comes from the dump)

Panel units 870 x 563 map to screen pixels by the homography of the four corners in the anchor json (viewport x, y up).
Chamfers as built this round (AnchorTuning.cornerCuts .0035 / .009 / .0045 m of a .3229 m wide surface):
top-left 9.4, top-right 24.2, bottom-right 12.1 units; beam cut 0.28 W x 0.06 H at the bottom-left.
A text element counts as cut by its scroll view when it overlaps the view but sticks out of it by more than 2 units
vertically (half a row showing).
"""
import json
import sys
from pathlib import Path

PW, PH = 870.0, 563.0
M = PW / 0.3229
TL, TR, BR = .0035 * M, .009 * M, .0045 * M
CW, CH = 0.28 * PW, 0.06 * PH
TEXT = ('Label', 'Button', 'TextElement', 'TextField', 'Toggle')


def solve(a, b):
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                for k in range(i, n + 1):
                    m[r][k] -= f * m[i][k]
    return [m[i][n] / m[i][i] for i in range(n)]


def homography(src, dst):
    a, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = solve(a, b)
    return lambda x, y: ((h[0] * x + h[1] * y + h[2]) / (h[6] * x + h[7] * y + 1),
                         (h[3] * x + h[4] * y + h[5]) / (h[6] * x + h[7] * y + 1))


def clipped(x0, y0, x1, y1):
    why = []
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        if x < -0.5 or x > PW + 0.5 or y < -0.5 or y > PH + 0.5:
            why.append('outside-panel')
        if x + y < TL:
            why.append('TL-chamfer')
        if x - y > PW - TR:
            why.append('TR-chamfer')
        if x + y > PW + PH - BR:
            why.append('BR-chamfer')
        if y > (PH - CH) + CH / CW * x and x < CW:
            why.append('beam-cut')
    return sorted(set(why))


def scroll_cut(b, vb):
    if not vb or vb[2] <= 0 or vb[3] <= 0:
        return False
    x0, y0, x1, y1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
    v0, w0, v1, w1 = vb[0], vb[1], vb[0] + vb[2], vb[1] + vb[3]
    overlap = y1 > w0 and y0 < w1 and x1 > v0 and x0 < v1
    return overlap and (y0 < w0 - 2 or y1 > w1 + 2)


def audit(path):
    d = json.loads(Path(path).read_text())
    w, h = d['width'], d['height']
    cs = json.loads(Path(str(path).replace('-layout.json', '-anchor.json')).read_text())['corners']
    dst = [(c[0] * w, (1 - c[1]) * h) for c in cs]
    H = homography([(0, 0), (PW, 0), (PW, PH), (0, PH)], dst)
    small, clips, cuts = [], [], []
    for e in d['elements']:
        if e.get('panel') != 'anchor' or not e.get('visible'):
            continue
        t = (e.get('text') or '').strip()
        b = e.get('bounds')
        if not t or not b or b[2] <= 0 or b[3] <= 0 or e.get('type') not in TEXT:
            continue
        if (e.get('fontSize') or 0) < 4:
            continue  # text kept for tools and screen readers, drawn by a child or an icon (font size 1)
        vb = e.get('viewBounds')
        if vb and (vb[2] <= 0 or vb[3] <= 0):
            continue  # inside a scroll view that is not laid out
        if vb and not (b[1] + b[3] > vb[1] and b[1] < vb[1] + vb[3]):
            continue  # scrolled out of view
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        p0, p1 = H(cx, cy - 0.5), H(cx, cy + 0.5)
        sy = ((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2) ** 0.5
        px = e.get('fontSize', 0) * sy
        label = '%s %r' % (e.get('name') or e.get('type'), t.replace('\n', ' ')[:40])
        if px < 12:
            small.append((px, e.get('fontSize'), label))
        c = clipped(b[0], b[1], b[0] + b[2], b[1] + b[3])
        if c:
            clips.append((label, c, [round(v) for v in b]))
        if scroll_cut(b, vb):
            cuts.append((label, [round(v) for v in b], [round(v) for v in vb]))
    print('== %s (%dx%d)' % (Path(path).name.replace('-layout.json', ''), w, h))
    small.sort()
    if small:
        print('  under 12 px: %d, smallest %.1f px; %s' % (len(small), small[0][0], '; '.join(
            '%.1f %s' % (p, l) for p, fs, l in small[:6])))
    for l, c, b in clips:
        print('  clip %s %s units %s' % (' '.join(c), l, b))
    for l, b, vb in cuts:
        print('  half-row %s units y %d-%d in view y %d-%d' % (l, b[1], b[1] + b[3], vb[1], vb[1] + vb[3]))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        audit(p)
