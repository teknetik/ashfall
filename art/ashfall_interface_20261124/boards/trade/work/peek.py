#!/usr/bin/env python3
"""Second round: quick look at work/data.json (traders, chips, items asked for on the command line)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "data.json")))
IT = {i["id"]: i for i in D["items"]}
print("keys", list(D.keys()))
for k, v in D["traders"].items():
    print(k, v["shop"]["title"], "buy", len(v["buy"]), "sell", len(v["sell"]))
    if "tamsin" in k or "brann" in k:
        print("  buy:", [(b["id"], b["price"]) for b in v["buy"]])
        print("  sell:", [(b["id"], b["price"]) for b in v["sell"]][:60])
for a in sys.argv[1:]:
    print(a, json.dumps(IT.get(a), indent=1)[:1500])
