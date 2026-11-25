#!/usr/bin/env python3
"""Query data.json: recipes by id with their lines, items by id. Usage: q.py DATA.json recipe|item ID..."""
import json, sys
d = json.load(open(sys.argv[1]))
kind = sys.argv[2]
for wanted in sys.argv[3:]:
    if kind == "recipe":
        for r in d["recipes"]:
            if r["id"] == wanted:
                print(json.dumps({k: v for k, v in r.items()}, ensure_ascii=False))
    else:
        for i in d["items"]:
            if i["id"] == wanted or i["name"] == wanted:
                print(json.dumps({k: i[k] for k in ("id", "name", "description", "icon", "tags", "rarity", "weightKg", "_line")} | {"descLine": i["_lines"].get("description")}, ensure_ascii=False))
