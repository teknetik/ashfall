"""List the visible elements of one panel from a native check's *-layout.json: name, type, bounds (x, y, w, h in that
panel's units), font size, text and classes. Used to read our own workspace and HUD numbers exactly.

  python3 layout_dump.py LAYOUT.json [anchor|hud] [NAME_FILTER ...]
"""
import json
import sys

path = sys.argv[1]
which = sys.argv[2] if len(sys.argv) > 2 else 'anchor'
filters = sys.argv[3:]
d = json.load(open(path))
for e in d['elements']:
    panel = e.get('panel', 'hud')
    if panel != which or not e.get('visible'):
        continue
    name = e.get('name') or ''
    text = e.get('text')
    if filters and not any(f in name or (text and f in text) or any(f in c for c in e.get('classes', []))
                           for f in filters):
        continue
    b = e.get('bounds') or [0, 0, 0, 0]
    if b[2] < 1 or b[3] < 1:
        continue
    t = (text or '').replace('\n', ' | ')
    if len(t) > 50:
        t = t[:47] + '...'
    print('%-30s %-14s x %6.1f y %6.1f w %6.1f h %6.1f  fs %4.1f  %-50s %s' % (
        name[:30], e.get('type', '')[:14], b[0], b[1], b[2], b[3], e.get('fontSize') or 0, t,
        ' '.join(e.get('classes', []))[:80]))
