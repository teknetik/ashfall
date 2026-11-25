"""Compare the acceptance tests (test text, asserted flag, pass) of two check reports, per tag.

Usage: accept_diff.py OLD.json NEW.json [--values]
Prints, for every tag and test id, the test wording in each report when it differs, and whether it was asserted.
"""
import json
import sys

old = json.load(open(sys.argv[1]))
new = json.load(open(sys.argv[2]))
show_values = "--values" in sys.argv

oa = old.get("acceptance", {})
na = new.get("acceptance", {})
print("old tags:", sorted(oa))
print("new tags:", sorted(na))


def key(t):
    s = t.lstrip("T")
    try:
        return (0, int(s))
    except ValueError:
        return (1, t)


tags = sorted(set(oa) | set(na))
for tag in tags:
    o = oa.get(tag, {})
    n = na.get(tag, {})
    print("\n=== tag", tag)
    for tid in sorted(set(o) | set(n), key=key):
        ot = o.get(tid)
        nt = n.get(tid)
        if ot is None:
            print(f"  {tid} NEW   asserted={nt.get('asserted')} passed={nt.get('passed')} :: {nt.get('test')}")
            if show_values:
                print("        value:", json.dumps(nt.get("value"))[:400])
            continue
        if nt is None:
            print(f"  {tid} GONE  was asserted={ot.get('asserted')} :: {ot.get('test')}")
            continue
        same = ot.get("test") == nt.get("test") and ot.get("asserted") == nt.get("asserted")
        mark = "same " if same else "CHANGED"
        print(f"  {tid} {mark} passed {ot.get('passed')}->{nt.get('passed')} asserted {ot.get('asserted')}->{nt.get('asserted')}")
        if not same:
            print("      old:", ot.get("test"))
            print("      new:", nt.get("test"))
        if show_values:
            print("        value:", json.dumps(nt.get("value"))[:400])
