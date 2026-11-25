"""List the visible panels (elements with a background) and named elements of a native capture's layout json, to find
the old interface's rectangles (read-only helper). Usage: python3 -I list_layout.py LAYOUT.json [name ...]"""
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
names = set(sys.argv[2:])
for e in d["elements"]:
    if not e.get("visible"):
        continue
    b = e.get("bounds") or [0, 0, 0, 0]
    if b[2] <= 0 or b[3] <= 0:
        continue
    if (names and e.get("name") in names) or (not names and e.get("hasBackground") and e.get("name")):
        print(f'{e.get("name"):28} {e.get("type"):16} [{b[0]:.0f}, {b[1]:.0f}, {b[2]:.0f}, {b[3]:.0f}]  {str(e.get("text"))[:40]!r}')
