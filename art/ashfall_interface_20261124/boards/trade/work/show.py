#!/usr/bin/env python3
import json, os, sys
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")))
items = {i["id"]: i for i in d["items"]}
which = sys.argv[1] if len(sys.argv) > 1 else None
for fn, t in d["traders"].items():
    if which and which not in fn:
        continue
    s = t["shop"]
    print(f"\n=== {t['name']} [{t['file']}:{s['line']}] title={s.get('title')!r} sub={s.get('subtitle')!r} supplies={s['supplies']} parts={s['parts']} salvage={s['salvage']} mags={s['magazines']} stock={s['stockTags']} excl={s['excludeTags']} made={s['buysMade']}")
    print(" BUY:")
    for b in t["buy"]:
        i = items[b["id"]]
        print(f"   {b['id']:28} {i['name']:34} {b['price']:>5} cr ({b['priceKind']}) {b['category']:9} {i['weightKg']}kg stack{i['maxStack']} r{i['rarity']} L{i['line']} icon={i['icon']}")
    print(" SELL:")
    for b in t["sell"]:
        i = items[b["id"]]
        print(f"   {b['id']:28} {i['name']:34} {b['price']:>5} cr {b['route']:8} {b['category']:9} {i['weightKg']}kg r{i['rarity']} L{i['line']}")
    if t["magazines"]:
        print(" MAGS:")
        for m in t["magazines"]:
            i = items[m["id"]]
            print(f"   {m['id']:28} {i['name']:40} {m['price']} cr L{i['line']} icon={i['icon']}")
