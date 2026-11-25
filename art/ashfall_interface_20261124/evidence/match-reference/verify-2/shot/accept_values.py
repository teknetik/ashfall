"""Print chosen acceptance tests' values from a check report.

Usage: accept_values.py REPORT.json T11,T13,T19 [tag substring]
"""
import json
import sys

r = json.load(open(sys.argv[1]))
ids = sys.argv[2].split(",")
want = sys.argv[3] if len(sys.argv) > 3 else ""
for tag, tests in r.get("acceptance", {}).items():
    if want and want not in tag:
        continue
    for tid in ids:
        t = tests.get(tid)
        if t is None:
            continue
        print(f"[{tag}] {tid} passed={t.get('passed')} asserted={t.get('asserted')}")
        print("   ", json.dumps(t.get("value"))[:1500])
