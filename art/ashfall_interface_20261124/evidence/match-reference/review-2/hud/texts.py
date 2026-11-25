"""List visible text elements in a capture's layout json: bounds, font size, text.

usage: python texts.py LAYOUT.json [minsize] [filter-substring]
"""
import json, sys

d = json.load(open(sys.argv[1]))
mx = float(sys.argv[2]) if len(sys.argv) > 2 else 999
flt = sys.argv[3] if len(sys.argv) > 3 else None
print("size", d["width"], d["height"], "state", d.get("state"))
for e in d["elements"]:
    t = e.get("text")
    if not e.get("visible") or t in (None, ""):
        continue
    b = e["bounds"]
    if b[2] <= 0 or b[3] <= 0:
        continue
    if e.get("fontSize", 0) > mx:
        continue
    if flt and flt not in json.dumps(e):
        continue
    print(f"{e['name'][:28]:28s} {e['type'][:10]:10s} fs={e.get('fontSize',0):5.1f} "
          f"x={b[0]:7.1f} y={b[1]:7.1f} w={b[2]:6.1f} h={b[3]:5.1f} op={e.get('opacity','')} "
          f"{' '.join(e.get('classes', []))[:60]:60s} | {t[:70]!r}")
