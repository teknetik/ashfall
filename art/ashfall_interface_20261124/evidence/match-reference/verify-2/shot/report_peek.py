"""Print the structure of a check report: top-level keys and a sample of the results."""
import json
import sys

path = sys.argv[1]
r = json.load(open(path))
print(type(r).__name__)
if isinstance(r, dict):
    for k, v in r.items():
        s = json.dumps(v)
        print(k, type(v).__name__, len(s), s[:300])
