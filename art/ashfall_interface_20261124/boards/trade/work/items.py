#!/usr/bin/env python3
"""Item facts for the boards: name, description, prices, weight, stack, rarity, tags, icon class and the icon's image file
(from the .<icon> { background-image: url(...) } rules in UI/*.uss), each with the catalog line. Read-only.
Usage: items.py id [id ...]   (no ids: every item, one line each; writes work/icons.json either way)"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = "/home/teknetik/code/ao2/.claude/worktrees/ashfall-interface/unity/AthenHill/Assets/AthenHill"
d = json.load(open(os.path.join(HERE, "data.json")))
items = {i["id"]: i for i in d["items"]}

icons = {}
for root, _, files in os.walk(A + "/UI"):
    for f in files:
        if not f.endswith(".uss"):
            continue
        p = os.path.join(root, f)
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            for m in re.finditer(r"\.([a-z0-9-]+-icon)\s*\{\s*background-image:\s*url\(\"([^\"]+)\"\)", line):
                cls, url = m.group(1), m.group(2)
                path = os.path.normpath(os.path.join(os.path.dirname(p), url))
                icons.setdefault(cls, {"file": path, "uss": p.replace(A + "/", "A/") + ":" + str(n)})
json.dump(icons, open(os.path.join(HERE, "icons.json"), "w"), indent=1)

ids = sys.argv[1:] or list(items)
for i in ids:
    it = items.get(i)
    if not it:
        print("MISSING", i); continue
    ic = icons.get(it["icon"] or "pack-icon", {})
    if len(sys.argv) > 1:
        print(f"== {i} (CityCatalog.asset:{it['line']}) name={it['name']!r} buy={it['buyPrice']} sell={it['sellPrice']} parts={it['partsPrice']} "
              f"kg={it['weightKg']} stack={it['maxStack']} rarity={it['rarity']} sellOnly={it['sellOnly']} start={it['startingQuantity']} tags={it['tags']}")
        print(f"   icon={it['icon']} file={ic.get('file')} exists={os.path.exists(ic.get('file',''))}")
        print(f"   desc={it['description']!r}")
    else:
        print(f"{i:30} {it['name']!r:44} len={len(it['name'] or '')}")
