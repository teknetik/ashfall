"""On-screen lettering size and outline clipping for every visible text element in the Anchor panel of a layout dump.

  python3 measure.py LAYOUT.json W H [CORNERS.json] [--all]

Panel units (870 x 563) map to screen pixels by the homography of the four corners (anchor json: viewport x, y up; else
the final shot quad scaled to W x H). Font px on screen = fontSize x the local vertical scale at the element's centre.
Lists elements under 12 px (or all with --all), and elements a corner chamfer or the beam cut would clip (cornerCut
0.0166 m of 0.3229 m = 44.7 units; beam cut 0.28 W x 0.06 H).
"""
import json
import sys

PW, PH = 870.0, 563.0
C = 0.0166 / 0.3229 * PW
CW, CH = 0.28 * PW, 0.06 * PH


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
            why.append('outside panel')
        if x + y < C:
            why.append('TL chamfer')
        if x - y > PW - C:
            why.append('TR chamfer')
        if x + y > PW + PH - C:
            why.append('BR chamfer')
        if y > (PH - CH) + CH / CW * x and x < CW:
            why.append('beam cut')
    return sorted(set(why))


def main():
    d = json.load(open(sys.argv[1]))
    w, h = float(sys.argv[2]), float(sys.argv[3])
    rest = [a for a in sys.argv[4:] if not a.startswith('--')]
    if rest:
        cs = json.load(open(rest[0]))['corners']
        dst = [(c[0] * w, (1 - c[1]) * h) for c in cs]
    else:
        q = [(913, 140), (1765, 110), (1766, 674), (899, 645)]
        dst = [(x * w / 1920, y * h / 1080) for x, y in q]
    H = homography([(0, 0), (PW, 0), (PW, PH), (0, PH)], dst)
    show_all = '--all' in sys.argv
    rows = []
    for e in d['elements']:
        if e.get('panel') != 'anchor' or not e.get('visible'):
            continue
        t = e.get('text')
        b = e.get('bounds')
        if not t or not b or b[2] <= 0 or b[3] <= 0:
            continue
        if e.get('type') not in ('Label', 'Button', 'TextElement', 'TextField'):
            continue
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        p0, p1 = H(cx, cy - 0.5), H(cx, cy + 0.5)
        sy = ((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2) ** 0.5
        px = e.get('fontSize', 0) * sy
        clip = clipped(b[0], b[1], b[0] + b[2], b[1] + b[3])
        rows.append((px, e.get('name'), t.replace('\n', ' ')[:48], e.get('fontSize'), b, clip))
    rows.sort(key=lambda r: r[0])
    for px, name, t, fs, b, clip in rows:
        if show_all or px < 12 or clip:
            print('%5.1f px  fs %4.1f  %-34s %-50r units x %.0f-%.0f y %.0f-%.0f %s' % (
                px, fs or 0, name, t, b[0], b[0] + b[2], b[1], b[1] + b[3], ' '.join(clip)))


if __name__ == '__main__':
    main()
