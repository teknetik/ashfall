#!/usr/bin/env python3
"""Crafting depth, phase 0 (PLAN.md section 4): made goods are worth ten times their salvage.

Idempotent and re-runnable after other passes change the catalog (Codex and other sessions edit the same assets):

  python3 art/crafting_depth_20261123/data/apply_data.py          # apply
  python3 art/crafting_depth_20261123/data/apply_data.py --dry    # print the table only

For every item a recipe makes (weapon mods, refined components, armour mods, pack mods; not consumables, armour pieces,
packs or weapons, which have their own prices):
  * tags `made` and `made:<kind>` are added (weapon, component, armour, pack),
  * sellPrice = 10 x its raw-salvage value (wardata.salvage_value), never lowered below what it was,
  * excludeFromTrade is cleared (MerchantStock.CanSell lets only a trader whose ShopProfile.buysMade names the kind buy it).
Traders: Brann buys made:weapon, made:component and made:armour (Torr has no counter yet); Tamsin buys made:pack.
Writes data/values.json (the table) for the wiki generator and the record.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wardata  # noqa: E402

MULTIPLIER = 10
KINDS = [("weapon_mod", "weapon"), ("refined", "component"), ("armour_mod", "armour"), ("pack_mod", "pack")]
BUYERS = {"brann": ["made:weapon", "made:component", "made:armour"], "tamsin": ["made:pack"]}


def kind_of(item):
    tags = item.get("tags") or []
    for tag, kind in KINDS:
        if tag in tags:
            return kind
    return None


def table():
    cat = wardata.catalog()
    craft = wardata.crafting()
    items = wardata.items_by_id(cat)
    makes = wardata.output_recipe(craft["recipes"])
    rows = []
    for iid, r in makes.items():
        it = items.get(iid)
        if not it:
            continue
        kind = kind_of(it)
        if not kind:
            continue
        salvage = wardata.salvage_value(iid, items, makes)
        price = max(int(it.get("sellPrice") or 0), MULTIPLIER * salvage)
        rows.append({"item": iid, "name": it["name"], "recipe": r["id"], "kind": kind, "salvage": salvage,
                     "sellPrice": price, "was": int(it.get("sellPrice") or 0)})
    return sorted(rows, key=lambda x: (x["kind"], x["name"]))


def item_block(text, iid):
    m = re.search(r"^  - id: %s\n" % re.escape(iid), text, re.M)
    if not m:
        raise SystemExit("item not found in catalog: " + iid)
    nxt = re.search(r"^  - id: |^  [a-zA-Z]", text[m.end():], re.M)
    end = m.end() + (nxt.start() if nxt else len(text) - m.end())
    return m.start(), end


def patch_item(text, row):
    a, b = item_block(text, row["item"])
    block = text[a:b]
    block = re.sub(r"^    sellPrice: \d+$", "    sellPrice: %d" % row["sellPrice"], block, count=1, flags=re.M)
    block = re.sub(r"^    excludeFromTrade: \d+$", "    excludeFromTrade: 0", block, count=1, flags=re.M)
    tm = re.search(r"^    tags:\n((?:    - .*\n)*)", block, re.M)
    if tm:
        have = re.findall(r"^    - (.*)$", tm.group(1), re.M)
        add = "".join("    - %s\n" % t for t in ("made", "made:" + row["kind"]) if t not in have)
        block = block[:tm.end()] + add + block[tm.end():]
    return text[:a] + block + text[b:]


def patch_npc(name, tags):
    path = os.path.join(wardata.DATA, "npc_%s.asset" % name)
    text = open(path, encoding="utf-8").read()
    text = re.sub(r"^    buysMade:\n(?:    - .*\n)*", "", text, flags=re.M)
    text = re.sub(r"^    buysMade: \[\]\n", "", text, flags=re.M)
    m = re.search(r"^  shop:\n(?:    .*\n)*", text, re.M)
    if not m:
        raise SystemExit("no shop block in npc_%s.asset" % name)
    ins = "    buysMade:\n" + "".join("    - %s\n" % t for t in tags)
    text = text[:m.end()] + ins + text[m.end():]
    open(path, "w", encoding="utf-8").write(text)


def main():
    rows = table()
    print("%-34s %-10s %8s %6s %6s" % ("item", "kind", "salvage", "was", "now"))
    for r in rows:
        print("%-34s %-10s %8d %6d %6d" % (r["item"], r["kind"], r["salvage"], r["was"], r["sellPrice"]))
    if "--dry" in sys.argv:
        return
    path = os.path.join(wardata.DATA, "CityCatalog.asset")
    text = open(path, encoding="utf-8").read()
    for r in rows:
        text = patch_item(text, r)
    open(path, "w", encoding="utf-8").write(text)
    for name, tags in BUYERS.items():
        patch_npc(name, tags)
    with open(os.path.join(wardata.HERE, "values.json"), "w") as f:
        json.dump({"multiplier": MULTIPLIER, "buyers": BUYERS, "rows": rows}, f, indent=1)
    print("applied: %d items, buyers %s" % (len(rows), ", ".join(BUYERS)))


if __name__ == "__main__":
    main()
