#!/usr/bin/env python3
"""Print the recipes in data.json as one line each (for choosing what the boards show)."""
import json, sys
d = json.load(open(sys.argv[1]))
items = {i["id"]: i for i in d["items"]}
tags = {t.get("tag", t.get("id")): t for t in d["tagLabels"]}
groups = d["groupLabels"]
print("GROUPS", [(g.get("group"), g.get("label"), g["_line"]) for g in groups])
print("STATIONS", [(s["id"], s["name"], s["_line"]) for s in d["stations"]])
print("TAGS", [(k, v.get("label"), v["_line"]) for k, v in tags.items()])
for r in d["recipes"]:
    ins = []
    for x in r.get("inputs") or []:
        nm = items[x["id"]]["name"] if x["kind"] == "item" and x["id"] in items else (tags.get(x["id"], {}).get("label") or x["id"])
        ins.append(f"{nm} x{x['quantity']}" + (f"@{x['stage']}" if x.get("stage") else ""))
    out = items.get(r["outputItemId"], {}).get("name", r["outputItemId"])
    print(f"L{r['_line']} {r['id']} | {r['name']} | grp {r.get('group')} | st {r.get('stationId')} | known {r.get('knownByDefault')} | {r.get('craftSeconds')}s | asm {r.get('assembly','')} | out {out} | in: {', '.join(ins)} | unlocks {r.get('unlocks')} | req {r.get('requirements')} | tools {r.get('requiredTools')} | hint {r.get('lockedHint')!r}")
