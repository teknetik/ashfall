"""List the Ward Archive manifest compactly (read-only helper for the apps boards)."""
import json, sys

A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill/Resources/Slate/index.json"
with open(A) as f:
    idx = json.load(f)
print("generated", idx.get("generated"), "home", idx.get("home"), "pages", len(idx["pages"]))
want = sys.argv[1] if len(sys.argv) > 1 else None
for p in idx["pages"]:
    if want and want not in p["path"] and want not in p.get("kind", ""):
        continue
    print(f"{p['kind']:7s} {p['path']:48s} gate={p.get('gate',''):28s} | {p['title']} | {p.get('summary','')[:150]} | hint={p.get('lockedHint','')[:90]}")
