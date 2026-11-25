"""Print a compact view of a QA snapshot's map and journal blocks (read-only helper for the apps boards)."""
import json, sys

path = sys.argv[1]
with open(path) as f:
    snap = json.load(f)
m = snap.get("map") or {}
for p in m.get("places", []):
    pos = p.get("position") or [0, 0]
    print(f"{p['id']:28s} {p['name']:28s} {p['kind']:11s} shown={int(p.get('shown', 0))} disc={int(p.get('discovered', 0))} clr={int(p.get('cleared', 0))} ({pos[0]:.1f},{pos[1]:.1f})")
print("tracked:", json.dumps(m.get("tracked")))
print("respawn:", m.get("respawn"), "downed:", m.get("lastDowned"))
for k in ("journal", "home", "session"):
    v = snap.get(k)
    if v is not None:
        s = json.dumps(v)
        print(k, ":", s[:1500])
