#!/usr/bin/env python3
"""Second round: which recipes each magazine teaches, with group names and inputs (from work/data.json)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "data.json")))
IT = {i["id"]: i for i in D["items"]}
print("groups", D["groups"] if not isinstance(D["groups"], list) else D["groups"][:12])
for r in D["recipes"]:
    for u in r.get("unlocks", []):
        if u.get("type") == "magazine":
            ins = ", ".join(f'{i["kind"]}:{i["id"]} x{i["quantity"]}' for i in r["inputs"])
            print(u["id"], "|", r["id"], r["name"], "group", r["group"], "line", r["line"], "|", ins, "| out", r["outputItemId"])
for m in ("mag_packcraft_12", "mag_karaveen_freight_3", "mag_nanoweave_monthly", "mag_ward_armourer"):
    i = IT[m]; print(m, i["name"], i["buyPrice"], i["line"], i["description"][:200])
print(json.dumps(D["made"])[:800])
