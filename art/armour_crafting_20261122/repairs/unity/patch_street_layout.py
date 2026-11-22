#!/usr/bin/env python3
"""The street dressing source change that goes with the armoury install: the cart under repair leaves the bay approach
for the south end of the porch, outside the bay's width.

  python3 patch_street_layout.py [--check] [--reverse] [--file PATH]

Edits three placement lines in art/street_dressing_20260930/layout.py, all or none. It does not regenerate layout.json
and does not touch the scene: WardArmouryPass20261122 moves the installed props to the same numbers.
"""
import argparse
import pathlib
import sys

MOVES = [('P(v, "handcart", 15.5, 7.2, 3)', 'P(v, "handcart", 15.58, 5.53, 0)'),
         ('P(v, "toolbox", 15.25, 5.75, 25)', 'P(v, "toolbox", 16.76, 5.4, 4)'),
         ('P(v, "rim_b", 16.3, 6.4, -70, note="a wheel off the cart")', 'P(v, "rim_b", 17.2, 5.38, -86, note="a wheel off the cart")')]

ap = argparse.ArgumentParser()
ap.add_argument('--check', action='store_true')
ap.add_argument('--reverse', action='store_true', help='put the 30 September lines back')
ap.add_argument('--file', type=pathlib.Path,
                default=pathlib.Path(__file__).resolve().parents[3] / 'street_dressing_20260930/layout.py')
args = ap.parse_args()
text, changed = args.file.read_bytes().decode(), 0
for old, new in [(b, a) for a, b in MOVES] if args.reverse else MOVES:
    if text.count(new) == 1 and old not in text:
        continue
    if text.count(old) != 1:
        sys.exit('layout.py: expected line not found once: ' + old)
    text = text.replace(old, new)
    changed += 1
if args.check:
    sys.exit(1 if changed else 0)
if changed:
    args.file.write_bytes(text.encode())
print('%d line(s) changed' % changed)
