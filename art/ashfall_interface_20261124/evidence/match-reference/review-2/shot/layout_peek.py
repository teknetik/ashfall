"""Print HUD element boxes of interest (hotbar, slots, compass, meters, level block) from a capture's layout json,
plus the Anchor workspace's smallest text elements with their screen boxes."""
import json
import sys

lay = json.load(open(sys.argv[1]))
print('size', lay.get('width'), lay.get('height'))
want = sys.argv[2:] or ['hotbar', 'slot1', 'slot10', 'slot0', 'compass', 'survival', 'level', 'xp', 'vitals', 'mission']
for e in lay['elements']:
    n = e.get('name') or ''
    if e.get('panel') == 'anchor':
        continue
    if any(n == w or n.startswith(w) for w in want) and e.get('visible', True):
        print(n, e.get('bounds'), e.get('screen'), e.get('visible'))
print('-- anchor elements with smallest fontSize x scale')
rows = []
for e in lay['elements']:
    if e.get('panel') != 'anchor' or not e.get('visible') or not e.get('text') or not e.get('fontSize') or not e.get('screen'):
        continue
    b, s = e['bounds'], e['screen']
    if b[3] <= 1:
        continue
    rows.append((round(e['fontSize'] * s[3] / b[3], 2), e.get('name'), e['fontSize'], e.get('text')[:30], [round(v) for v in s]))
rows.sort()
for r in rows[:14]:
    print(r)
