"""List visible Anchor-panel elements whose name or class matches a pattern, with bounds in panel units.

  python3 els.py FRAME-layout.json PATTERN [--text]
"""
import json
import re
import sys


def main():
    d = json.load(open(sys.argv[1]))
    pat = re.compile(sys.argv[2])
    for e in d['elements']:
        if e.get('panel') != 'anchor' or not e.get('visible'):
            continue
        key = '%s %s %s' % (e.get('name') or '', ' '.join(e.get('classes') or []), e.get('type'))
        if not pat.search(key):
            continue
        b = e.get('bounds') or [0, 0, 0, 0]
        if b[2] <= 0 or b[3] <= 0:
            continue
        t = (e.get('text') or '').replace('\n', ' ')[:50]
        print('%-34s %-14s x %6.1f-%6.1f y %6.1f-%6.1f (%5.1f x %5.1f) fs %-4s %r %s' % (
            (e.get('name') or '')[:34], e.get('type')[:14], b[0], b[0] + b[2], b[1], b[1] + b[3], b[2], b[3],
            e.get('fontSize'), t, ' '.join(e.get('classes') or [])[:60]))


if __name__ == '__main__':
    main()
