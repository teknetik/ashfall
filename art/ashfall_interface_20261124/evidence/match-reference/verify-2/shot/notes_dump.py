"""Print a check report's notes and the cover read-outs (vertices inside the outline per part).

Usage: notes_dump.py REPORT.json
"""
import json
import sys

r = json.load(open(sys.argv[1]))
for n in r.get("notes", []):
    print("NOTE", n.get("note"), "::", json.dumps(n.get("detail"))[:500])
for tag, c in r.get("cover", {}).items():
    v = c.get("vertices") or {}
    print("COVER", tag, "inside", v.get("inside"), "of", v.get("sampled"),
          [(p.get("name"), p.get("inside"), round(p.get("minGapPixels") or 0, 1)) for p in v.get("parts", [])])
    rest = {k: w for k, w in c.items() if k != "vertices"}
    print("      ", json.dumps(rest)[:400])
