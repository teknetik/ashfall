"""Print the journal block of a QA snapshot, one mission a line (read-only helper)."""
import json, sys

with open(sys.argv[1]) as f:
    snap = json.load(f)
j = snap.get("journal") or {}
for k, v in j.items():
    if k != "missions":
        print(k, "=", v)
for m in j.get("missions", []):
    print(json.dumps(m))
lat = snap.get("lattice")
if lat:
    print("lattice:", json.dumps({k: lat[k] for k in lat if k in ("bootSeen", "used", "max", "modules", "online", "tier", "minimap")})[:800])
s = snap.get("session") or {}
print("credits", s.get("credits"), "state", s.get("state"))
flags = s.get("flags") or snap.get("flags")
if flags:
    print("flags:", flags)
print("keys:", list(snap.keys()))
