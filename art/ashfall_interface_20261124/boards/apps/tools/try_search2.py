"""Round 2 probe: which queries give a sealed hit, and which give none (for the search boards)."""
import sys
sys.path.insert(0, "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/art/ashfall_interface_20261124/boards/apps/tools")
import slate_port as sp

for q in ["barrel", "grip", "bored barrel", "linn", "karaveen", "isolation", "pump seal"]:
    hits = sp.search(q, 20)
    print("==", q, len(hits))
    for h in hits[:10]:
        print("  ", h["kind"], h["open"], h["score"], h["path"], "|", h["title"], "|", h["snippet"][:70])
kinds = {}
for p in sp.pages:
    kinds[p["kind"]] = kinds.get(p["kind"], 0) + 1
print(kinds)
ext = [p["path"] for p in sp.pages if "http" in sp.raw(p)]
print("pages with http:", ext[:10])
