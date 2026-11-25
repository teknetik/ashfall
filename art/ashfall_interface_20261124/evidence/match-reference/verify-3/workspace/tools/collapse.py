"""Find lettering laid out narrower than its text: collapsed columns (a few glyphs a line) and single-line labels whose
box is much narrower than the text (overflowing their own box). Panel units; anchor panel only; visible elements,
in view or scrolled out of it (the flag says which).

  python3 collapse.py LAYOUT.json [...]
"""
import json
import sys
from pathlib import Path

TEXT = ('Label', 'Button', 'TextElement')


def main():
    for p in sys.argv[1:]:
        d = json.loads(Path(p).read_text())
        hits = []
        for e in d['elements']:
            if e.get('panel') != 'anchor' or not e.get('visible') or e.get('type') not in TEXT:
                continue
            t = (e.get('text') or '').strip()
            fs = e.get('fontSize') or 0
            b = e.get('bounds')
            if not t or fs < 4 or not b or b[2] <= 0 or b[3] <= 0:
                continue
            lines = b[3] / (fs * 1.2)
            vb = e.get('viewBounds')
            inview = 'in view' if (not vb or (b[1] + b[3] > vb[1] and b[1] < vb[1] + vb[3] and vb[3] > 0)) else 'below/above fold'
            # a collapsed column: more than 3 lines and fewer than ~4 glyph widths across
            if lines > 3.2 and b[2] < fs * 2.4:
                hits.append('  COLUMN %.1f x %.1f (%.0f lines, fs %s) %r [%s] %s' % (b[2], b[3], lines, fs, t[:30], inview,
                                                                                   e.get('name') or ''))
            # single line of caps far wider than its box: about 0.62 fs per glyph
            elif lines < 1.5 and len(t) > 4 and b[2] < 0.62 * fs * len(t) * 0.6:
                hits.append('  NARROW %.1f wide for %d glyphs (fs %s, ~%.0f needed) %r [%s] %s' % (
                    b[2], len(t), fs, 0.55 * fs * len(t), t[:30], inview, e.get('name') or ''))
        print('== %s: %d' % (Path(p).name.replace('-layout.json', ''), len(hits)))
        for h in hits:
            print(h)


if __name__ == '__main__':
    main()
