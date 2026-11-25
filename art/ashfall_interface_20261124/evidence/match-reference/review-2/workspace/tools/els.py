"""Print elements of a native layout JSON (uiSnapshot dump) whose name matches any of the given substrings.

  python3 els.py LAYOUT.json SUBSTR [SUBSTR ...]      (use '*' to list every key once, '@keys' for the key set)
"""
import json
import sys

d = json.load(open(sys.argv[1]))
els = d['elements']
pats = sys.argv[2:]
if pats == ['@keys']:
    keys = set()
    for e in els:
        keys |= set(e.keys())
    print(sorted(keys))
    print(d['width'], d['height'], d['state'], d.get('focused'))
    sys.exit()
for e in els:
    n = e.get('name') or ''
    if any(p == '*' or p in n for p in pats):
        out = {k: e.get(k) for k in ('name', 'type', 'visible', 'text', 'bounds', 'fontSize', 'screenCenter', 'screen',
                                     'classes', 'panel') if k in e}
        print(json.dumps(out)[:700])
