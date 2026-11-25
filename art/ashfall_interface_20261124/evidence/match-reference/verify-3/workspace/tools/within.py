"""List visible anchor elements whose bounds lie inside a rectangle (panel units), with text.

  python3 within.py LAYOUT.json X0 Y0 X1 Y1 [--text]
"""
import json
import sys


def main():
    d = json.load(open(sys.argv[1]))
    x0, y0, x1, y1 = (float(v) for v in sys.argv[2:6])
    only_text = '--text' in sys.argv
    for e in d['elements']:
        if e.get('panel') != 'anchor' or not e.get('visible'):
            continue
        b = e.get('bounds') or [0, 0, 0, 0]
        if b[2] <= 0 or b[3] <= 0:
            continue
        if not (b[0] >= x0 and b[1] >= y0 and b[0] + b[2] <= x1 and b[1] + b[3] <= y1):
            continue
        t = (e.get('text') or '').replace('\n', ' ')[:60]
        if only_text and not t.strip():
            continue
        vb = e.get('viewBounds')
        vs = (' view y %.0f-%.0f' % (vb[1], vb[1] + vb[3])) if vb else ''
        print('%-30s %-12s x %6.1f-%6.1f y %7.1f-%7.1f fs %-4s %r%s %s' % (
            (e.get('name') or '')[:30], e.get('type')[:12], b[0], b[0] + b[2], b[1], b[1] + b[3],
            e.get('fontSize'), t, vs, ' '.join(e.get('classes') or [])[:50]))


if __name__ == '__main__':
    main()
