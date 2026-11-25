"""Smallest lettering on the workspace in a layout json: fontSize (workspace units) times the local screen scale
(screen box height / bounds height, which for short text rows is the vertical pixels per unit at that place), times a
cap-height ratio of 0.70 (Unity's default sans; measured cap/em for the HUD fonts is 0.69-0.72).
Usage: text_sizes.py LAYOUT.json [LAYOUT.json ...]"""
import json
import sys

CAP = 0.70
for path in sys.argv[1:]:
    d = json.load(open(path))
    rows = []
    for e in d['elements']:
        if e.get('panel') != 'anchor' or not e.get('visible') or not e.get('text') or not e.get('screen'):
            continue
        b = e['bounds']
        s = e['screen']
        if b[3] <= 1 or b[2] <= 1:
            continue
        # projected box is a bounding box of a slightly rotated quad; for a short row its height is dominated by the
        # vertical scale. Use the width ratio as a check too.
        sy = s[3] / b[3]
        sx = s[2] / b[2]
        scale = min(sx, sy)
        cap = e.get('fontSize', 0) * scale * CAP
        rows.append((cap, e.get('fontSize'), round(scale, 3), e['name'], (e.get('text') or '')[:40]))
    rows.sort()
    print(path.split('/')[-1], 'workspace', d.get('width'), d.get('height'), 'texts', len(rows))
    for r in rows[:8]:
        print('  cap %.1f px  font %s  scale %s  %s  %r' % r)
    fonts = sorted(set(r[1] for r in rows))
    print('  font sizes used:', fonts)
