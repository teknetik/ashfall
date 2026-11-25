"""List lettering a scroll viewport cuts in Anchor layout dumps (task workspace, 25 Nov 2026).

  python3 cuts.py RUN/NAME-layout.json [...]

A text element of the workspace counts as cut when its rectangle overlaps the part left visible by its clipping
ancestors ("viewBounds", NativeQa) and the visible part's top or foot falls inside one of its lines (more than TOL units
from a line boundary; a wrapped paragraph's lines are its height over round(height / (1.2 x size)), the kit's line box).
The same rule is asserted by unity/tools/check_anchor_pages_native.py and check_anchor_inventory_native.py (cut_rows).
"""
import json
import sys
from pathlib import Path

TOL = 2.0


def cut_rows(lay, tol=TOL):
    out = []
    for e in lay.get('elements', []):
        if e.get('panel') != 'anchor' or not e.get('visible'):
            continue
        t = (e.get('text') or '').strip()
        if not t or (e.get('fontSize') or 0) < 4:
            continue
        b, vb = e.get('bounds'), e.get('viewBounds')
        if not b or not vb or vb[3] <= 0 or vb[2] <= 0:
            continue
        size = e.get('fontSize') or 14
        lines = max(1, round(b[3] / (size * 1.2)))
        pitch = b[3] / lines
        cut = False
        for edge, hidden in ((vb[1], vb[1] - b[1]), (vb[1] + vb[3], b[1] + b[3] - (vb[1] + vb[3]))):
            if hidden <= tol:
                continue
            k = (edge - b[1]) / pitch
            if abs(k - round(k)) * pitch > tol:
                cut = True
        if cut:
            out.append({'name': e.get('name') or e.get('type'), 'text': t.replace('\n', ' ')[:48],
                        'y': [round(b[1], 1), round(b[1] + b[3], 1)], 'view': [round(vb[1], 1), round(vb[1] + vb[3], 1)]})
    return out


if __name__ == '__main__':
    for p in sys.argv[1:]:
        cuts = cut_rows(json.loads(Path(p).read_text()))
        print('== %s: %d cut' % (Path(p).name, len(cuts)))
        for c in cuts:
            print('   %-34s %-48r y %s view %s' % (c['name'], c['text'], c['y'], c['view']))
