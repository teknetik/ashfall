"""List visible layout elements whose bounds contain a point (smallest first).

usage: python at.py LAYOUT.json X Y [maxarea]
"""
import json, sys

d = json.load(open(sys.argv[1]))
x, y = float(sys.argv[2]), float(sys.argv[3])
mx = float(sys.argv[4]) if len(sys.argv) > 4 else 1e12
hits = []
for e in d["elements"]:
    if not e.get("visible"):
        continue
    b = e["bounds"]
    if b[0] <= x <= b[0] + b[2] and b[1] <= y <= b[1] + b[3]:
        a = b[2] * b[3]
        if a <= mx:
            hits.append((a, e))
hits.sort(key=lambda t: t[0])
for a, e in hits[:25]:
    b = e["bounds"]
    print(f"{e['name'][:30]:30s} {e['type'][:16]:16s} [{b[0]:.0f},{b[1]:.0f},{b[2]:.0f},{b[3]:.0f}] "
          f"{' '.join(e.get('classes', []))[:70]} | {str(e.get('text'))[:30]!r} panel={e.get('panel')}")
